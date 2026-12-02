"""Separately versioned, approval-gated image-omission diagnostic. No model imports at import time."""
from collections import Counter
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path

from .analysis_extensions import binary_metrics, modality_interaction, paired_binary, prompt_repeat_summary
from .baseline_contract import build_plan as frozen_plan, PromptSet, render_prompt
from .parse import parse_response

SCOPE='posthoc_text_only_repope_vsr_v1'
EXPECTED_GPU='NVIDIA GeForce RTX 3060 Laptop GPU'


def digest(value):
    return hashlib.sha256(json.dumps(value,sort_keys=True,ensure_ascii=False,separators=(',',':'),allow_nan=False).encode()).hexdigest()


def file_sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def stamp():
    return datetime.now(timezone.utc).isoformat()


def atomic_json(path,value):
    path=Path(path);path.parent.mkdir(parents=True,exist_ok=True)
    temp=path.with_suffix(path.suffix+'.tmp')
    temp.write_text(json.dumps(value,ensure_ascii=False,indent=2,allow_nan=False)+'\n',encoding='utf-8')
    temp.replace(path)


def select_smoke(rows):
    """Four rows per task, two per label; include exactly duplicated RePOPE prompts."""
    selected=[]
    datasets=[d for d in ('repope','vsr') if any(r.source_dataset==d for r in rows)]
    per_class=4//len(datasets)
    for dataset in datasets:
        rr=sorted((r for r in rows if r.source_dataset==dataset),key=lambda r:r.sample_id)
        chosen=[]
        if dataset=='repope':
            groups={}
            for r in rr:groups.setdefault((r.question_en,r.question_vi),[]).append(r)
            for key in sorted(groups):
                group=groups[key]
                if {r.ground_truth for r in group}=={'yes','no'}:
                    chosen=[next(r for r in group if r.ground_truth==label) for label in ('yes','no')]
                    break
        for label in ('yes','no'):
            while sum(r.ground_truth==label for r in chosen)<per_class:
                chosen.append(next(r for r in rr if r.ground_truth==label and r not in chosen))
        selected.extend(chosen)
    assert len(selected)==8 and len({r.sample_id for r in selected})==8
    return {r.sample_id for r in selected}


def build_diagnostic_plan(root,config_path='configs/diagnostics/text_only_v1.json'):
    import yaml
    root=Path(root).resolve();config_path=root/config_path
    config=json.loads(config_path.read_text(encoding='utf-8'))
    if config['scope']!=SCOPE or config['max_new_tokens']!=32 or config['datasets'] not in [['repope','vsr'],['vsr']]:
        raise ValueError('Only the approved preparation scope is supported')
    pin=(root/config['baseline_root']).resolve()
    if not pin.is_relative_to(root) or pin==root:
        raise ValueError('Use the preserved pinned runtime')
    plan=frozen_plan(pin,config['baseline_config'])
    if plan.issues or plan.protocol_hash!=config['baseline_protocol_hash']:
        raise ValueError('Frozen source QA/protocol validation failed')
    manifest='data/main/adjudicated_confirmed_v1/main_reviewed.csv'
    if file_sha(root/manifest)!=config['manifest_sha256'] or file_sha(pin/manifest)!=config['manifest_sha256']:
        raise ValueError('Root/pinned final manifest differs')
    for rel in ['src/vlmbench/parse.py','src/vlmbench/pilot_runtime.py','src/vlmbench/gemma_diagnostic.py','src/vlmbench/baseline_runtime.py','src/vlmbench/baseline_contract.py']:
        if file_sha(root/rel)!=file_sha(pin/rel):
            raise ValueError('Frozen reusable component differs: '+rel)
    prompts_path=root/config['prompts']
    if file_sha(prompts_path)!=config['prompts_sha256']:
        raise ValueError('Condition B prompt file differs')
    prompts=PromptSet.model_validate(yaml.safe_load(prompts_path.read_text(encoding='utf-8')))
    rows=[r for r in plan.rows if r.source_dataset in config['datasets']]
    expected=Counter({d:{'repope':600,'vsr':120}[d] for d in config['datasets']})
    if Counter(r.source_dataset for r in rows)!=expected:
        raise ValueError('Expected complete selected-task rows')
    smoke=select_smoke(rows);grid=[]
    for model in ('qwen','gemma'):
        spec=plan.config.models[model]
        if spec.precision!=('nf4_fp16' if model=='qwen' else 'nf4_bf16'):
            raise ValueError('Unexpected precision')
        for row in sorted(rows,key=lambda r:r.sample_id):
            for language in ('en','vi'):
                prompt=render_prompt(row,language,prompts)
                grid.append(dict(sample_id=row.sample_id,dataset=row.source_dataset,task=row.task,language=language,
                    model=model,model_id=spec.model_id,model_revision=spec.revision,processor_revision=spec.processor_revision,
                    tokenizer_revision=spec.tokenizer_revision,precision=spec.precision,
                    ground_truth=row.ground_truth,prompt_text=prompt,prompt_hash=hashlib.sha256(prompt.encode()).hexdigest(),
                    source_image_sha256=row.image_sha256,source_image_id=row.image_id,
                    source_image_namespace=row.metadata['image_namespace'],smoke_selected=row.sample_id in smoke))
    protected={rel:file_sha(root/rel) for rel in ['src/vlmbench/text_only_diagnostic.py','src/vlmbench/analysis_extensions.py','scripts/run_text_only_diagnostic.py',
        'src/vlmbench/parse.py','src/vlmbench/pilot_runtime.py','src/vlmbench/gemma_diagnostic.py','src/vlmbench/baseline_runtime.py',manifest,config['prompts']]}
    old_provenance=json.loads((root/'reports/stage1/v34/v2/provenance.json').read_text(encoding='utf-8'))['source_sha256']
    for rel,expected_hash in old_provenance.items():
        if rel.endswith('observed_cells.csv') or rel.endswith('qwen.meta.json') or rel.endswith('gemma.meta.json'):
            if file_sha(root/rel)!=expected_hash:raise ValueError('Saved image B provenance changed')
            protected[rel]=expected_hash
    output=(root/config['output']).resolve()
    if not output.is_relative_to(root/'results/diagnostics'):
        raise ValueError('New diagnostic outputs must remain under results/diagnostics')
    identity=dict(scope=SCOPE,configuration=config,config_sha256=file_sha(config_path),source_sha256=protected,
                  baseline_protocol_hash=plan.protocol_hash,grid_hash=digest(grid),
                  generation={**plan.config.generation.model_dump(),'max_new_tokens':32,'seed':plan.config.seed},
                  processor_policy=plan.protocol['processor_policy'],expected_gpu=EXPECTED_GPU,
                  input_modality='text_only',image_input_provided=False,
                  pairing='Source image fields are references for pairing only, never model inputs.',
                  analysis_policy='No new CI; BA interaction on four-way jointly valid samples, with class denominators; all-expected accuracy interaction separately.')
    return dict(root=root,frozen=plan,grid=grid,identity=identity,plan_hash=digest(identity),output=output)


def phase_cells(plan,model,phase):
    if model not in ('qwen','gemma') or phase not in ('smoke','full'):
        raise ValueError('Unknown model/phase')
    return [dict(c,phase=phase,cell_id=digest(dict(model=model,phase=phase,sample_id=c['sample_id'],language=c['language'],plan_hash=plan['plan_hash'])))
            for c in plan['grid'] if c['model']==model and (phase=='full' or c['smoke_selected'])]


def require_authorization(path,plan,model,phase):
    if path is None or not Path(path).is_file():
        raise PermissionError('GPU execution is not approved. Supply a receipt recording explicit user approval for this exact plan/model/phase.')
    auth=json.loads(Path(path).read_text(encoding='utf-8'))
    if (auth.get('approved') is not True or auth.get('approved_by')!='user' or not auth.get('request_evidence')
        or auth.get('plan_hash')!=plan['plan_hash'] or model not in auth.get('models',[]) or phase not in auth.get('phases',[])):
        raise PermissionError('Approval receipt does not authorize this exact run')
    return auth


def checkpoint(path,expected,plan_hash):
    if not Path(path).exists():return []
    byid={c['cell_id']:c for c in expected};seen=set();records=[]
    for line in Path(path).read_text(encoding='utf-8').splitlines():
        r=json.loads(line);key=r['cell_id']
        if key not in byid or key in seen or r['plan_hash']!=plan_hash or r['scope']!=SCOPE:
            raise ValueError('Incompatible/duplicate checkpoint; preserve it')
        if any(r.get(k)!=v for k,v in byid[key].items()) or r.get('image_input_provided') is not False:
            raise ValueError('Checkpoint identity changed')
        p=parse_response(r['raw_response'],r['task'])
        if r['run_status']=='success':
            if r['valid']!=(p.status=='valid') or r['parsed_prediction']!=p.prediction or r['invalid_reason']!=(None if r['valid'] else p.reason):
                raise ValueError('Checkpoint parser mismatch')
            if r.get('input_has_image_tokens') is not False or not r.get('input_hash') or not r.get('input_shape'):
                raise ValueError('Missing text-only provenance')
        elif r['run_status']!='failed' or r['valid'] or r['parsed_prediction'] is not None or not r.get('error'):
            raise ValueError('Malformed failure record')
        seen.add(key);records.append(r)
    return records


def technical_smoke_pass(records,expected):
    """Output labels, refusal, validity rate and accuracy NEVER gate execution."""
    return (len(records)==len(expected) and {r['cell_id'] for r in records}=={r['cell_id'] for r in expected}
            and all(r['run_status']=='success' and r.get('input_has_image_tokens') is False
                    and r.get('image_input_provided') is False for r in records))


def prepare_text_inputs(processor,prompt):
    messages=[{'role':'user','content':[{'type':'text','text':prompt}]}]
    text=processor.apply_chat_template(messages,tokenize=False,add_generation_prompt=True)
    inputs=processor(text=[text],return_tensors='pt',add_special_tokens=False)
    marker_ids=getattr(processor,'_vlmbench_text_only_marker_ids',None)
    if marker_ids is None:
        vocab=processor.tokenizer.get_vocab()
        markers=['<|vision_start|>','<|vision_end|>','<|image_pad|>','<start_of_image>','<end_of_image>','<image_soft_token>']
        marker_ids=frozenset(vocab[t] for t in markers if t in vocab)
        processor._vlmbench_text_only_marker_ids=marker_ids
    ids=inputs['input_ids'][0].tolist()
    if marker_ids.intersection(ids) or any('pixel' in k or 'image_grid' in k for k in inputs):
        raise ValueError('Unexpected image tokens/tensors in text-only input')
    serial={k:v.tolist() for k,v in inputs.items()}
    return inputs,dict(input_hash=digest(serial),input_shape=list(inputs['input_ids'].shape),
                       input_keys=list(inputs),input_has_image_tokens=False,chat_text_hash=hashlib.sha256(text.encode()).hexdigest())


class TextOnlyAdapter:
    def __init__(self,plan,model):
        self.plan,self.alias=plan,model

    def load_model(self):
        from .baseline_runtime import MainAdapter
        import torch
        if not torch.cuda.is_available() or torch.cuda.get_device_name(0)!=EXPECTED_GPU:
            raise RuntimeError('Use the historical RTX 3060 Laptop GPU; no automatic hardware/precision fallback')
        self.native=MainAdapter(self.plan['frozen'],self.alias,True)
        self.native.load_model()
        self.adapter=self.native.adapter
        self.adapter.config.max_new_tokens=32

    def generate(self,prompt):
        import time
        from .gemma_diagnostic import split_terminal_eos
        a=self.adapter;torch=a.torch
        torch.cuda.reset_peak_memory_stats(0);torch.cuda.synchronize(0);start=time.perf_counter()
        inputs,provenance=prepare_text_inputs(a.processor,prompt)
        dtype=torch.float16 if self.alias=='qwen' else a.dtype
        inputs=inputs.to('cuda:0',dtype=dtype)
        generation_start=time.perf_counter()
        kwargs=dict(do_sample=False,max_new_tokens=32)
        if self.alias=='gemma':kwargs.update(return_dict_in_generate=True,output_logits=True)
        with torch.inference_mode():output=a.model.generate(**inputs,**kwargs)
        torch.cuda.synchronize(0);elapsed=(time.perf_counter()-start)*1000
        generation_elapsed=(time.perf_counter()-generation_start)*1000
        sequences=output.sequences if self.alias=='gemma' else output
        length=inputs['input_ids'].shape[-1]
        if not torch.equal(sequences[:,:length],inputs['input_ids']):
            raise RuntimeError('Generation input prefix differs')
        ids=sequences[0,length:].detach().cpu().tolist()
        content,eos=split_terminal_eos(ids,a.model.generation_config.eos_token_id) if self.alias=='gemma' else (ids,[])
        raw=a.processor.batch_decode([content],skip_special_tokens=True,clean_up_tokenization_spaces=False)[0]
        finite=True if self.alias=='qwen' else all(bool(torch.isfinite(step).all().item()) for step in output.logits)
        if not finite:raise RuntimeError('Non-finite raw generation logits; no precision fallback')
        return dict(raw_response=raw,elapsed_ms=elapsed,generation_elapsed_ms=generation_elapsed,peak_allocated_mib=torch.cuda.max_memory_allocated(0)/1024**2,
                    peak_reserved_mib=torch.cuda.max_memory_reserved(0)/1024**2,generated_token_ids=ids,
                    terminal_eos_token_ids=eos,generated_token_count=len(ids),**provenance)

    def unload_model(self):
        if hasattr(self,'native'):self.native.unload_model()


def run_phase(plan,model,phase,*,execute=False,authorization=None,adapter_factory=TextOnlyAdapter):
    if not execute:raise PermissionError('Preparation only. GPU run requires --execute and an exact user approval receipt.')
    auth=require_authorization(authorization,plan,model,phase)
    expected=phase_cells(plan,model,phase)
    output=plan['output']/phase/(model+'.jsonl')
    records=checkpoint(output,expected,plan['plan_hash'])
    if any(r['run_status']=='failed' for r in records):
        raise RuntimeError('Preserve previous failure; automatic retry is disabled')
    if phase=='full':
        for alias in ('qwen','gemma'):
            smoke=phase_cells(plan,alias,'smoke')
            old=checkpoint(plan['output']/'smoke'/(alias+'.jsonl'),smoke,plan['plan_hash'])
            if not technical_smoke_pass(old,smoke):raise RuntimeError('Both technical smoke runs must complete before full execution')
    if len(records)==len(expected):return dict(state='already_complete',recorded=len(records),model_calls=0)
    from .baseline_runtime import code_state
    from .pilot_runtime import safe_error
    output.parent.mkdir(parents=True,exist_ok=True)
    metadata=dict(scope=SCOPE,plan_hash=plan['plan_hash'],identity=plan['identity'],authorization_sha256=file_sha(authorization),
                  actual_source_code_state=code_state(plan['root']),frozen_loader_code_state=code_state(plan['frozen'].root),created_at_utc=stamp())
    meta=output.with_suffix('.meta.json')
    if meta.exists():
        old=json.loads(meta.read_text(encoding='utf-8'))
        if old['plan_hash']!=plan['plan_hash']:raise ValueError('Metadata differs')
    else:atomic_json(meta,metadata)
    adapter=adapter_factory(plan,model);seen={r['cell_id'] for r in records};new_calls=0
    try:
        try:adapter.load_model()
        except Exception as e:
            atomic_json(output.with_suffix('.load_error.json'),dict(scope=SCOPE,plan_hash=plan['plan_hash'],at_utc=stamp(),error=safe_error(e),model_load_succeeded=False))
            raise RuntimeError('Model loading failed; sanitized evidence saved; no automatic fallback') from None
        import torch
        import importlib.metadata
        import platform
        atomic_json(output.with_suffix('.gpu.json'),dict(device=torch.cuda.get_device_name(0),total_memory_bytes=torch.cuda.get_device_properties(0).total_memory,
                    model_loaded=True,plan_hash=plan['plan_hash'],python=platform.python_version(),torch_cuda_version=torch.version.cuda,
                    packages={name:importlib.metadata.version(name) for name in ['torch','transformers','bitsandbytes','accelerate']}))
        for cell in expected:
            if cell['cell_id'] in seen:continue
            r=dict(cell,scope=SCOPE,plan_hash=plan['plan_hash'],input_modality='text_only',image_input_provided=False,
                   refusal_annotation='unreviewed',recorded_at_utc=stamp())
            stop=False
            try:
                new_calls+=1
                result=adapter.generate(cell['prompt_text'])
                p=parse_response(result['raw_response'],cell['task'])
                r.update(result,run_status='success',valid=p.status=='valid',parsed_prediction=p.prediction,
                         invalid_reason=None if p.status=='valid' else p.reason,error=None)
            except Exception as e:
                r.update(run_status='failed',valid=False,parsed_prediction=None,invalid_reason=None,raw_response='',error=safe_error(e));stop=True
            with output.open('a',encoding='utf-8',newline='\n') as f:
                f.write(json.dumps(r,ensure_ascii=False,allow_nan=False)+'\n');f.flush()
                import os
                os.fsync(f.fileno())
            records.append(r)
            print(json.dumps(dict(model=model,phase=phase,recorded=len(records),expected=len(expected),valid=sum(x['valid'] for x in records))),flush=True)
            if stop:break
    finally:adapter.unload_model()
    checked=checkpoint(output,expected,plan['plan_hash'])
    summary=dict(recorded=len(checked),expected=len(expected),new_model_calls=new_calls,
                 technical_smoke_pass=technical_smoke_pass(checked,expected) if phase=='smoke' else None,
                 failed=sum(r['run_status']=='failed' for r in checked),valid=sum(r['valid'] for r in checked))
    atomic_json(output.with_suffix('.summary.json'),summary)
    return summary


def analyze_saved(plan):
    """Only analyze real saved full-run rows; smoke is never included."""
    root=plan['root'];latest=json.loads((root/'results/analysis/conditions_ab_v1/latest.json').read_text(encoding='utf-8'))
    import csv
    image=list(csv.DictReader((root/latest['directory']/'observed_cells.csv').open(encoding='utf-8-sig')))
    results=[];repeats=[];transitions=[];raw_sources={}
    for model in ('qwen','gemma'):
        records=checkpoint(plan['output']/'full'/(model+'.jsonl'),phase_cells(plan,model,'full'),plan['plan_hash'])
        if not records:raise ValueError('No genuine full-run outputs; no hypothetical results will be generated')
        raw_sources[str((plan['output']/'full'/(model+'.jsonl')).relative_to(root))]=file_sha(plan['output']/'full'/(model+'.jsonl'))
        index={(r['sample_id'],r['language']):r for r in records}
        for dataset in plan['identity']['configuration']['datasets']:
            groups={}
            for lang in ('en','vi'):
                text=[]
                for c in plan['grid']:
                    if c['model']!=model or c['dataset']!=dataset or c['language']!=lang:continue
                    r=index.get((c['sample_id'],lang))
                    text.append(dict(sample_id=c['sample_id'],ground_truth=c['ground_truth'],valid=bool(r and r['valid']),
                        parsed_prediction=r['parsed_prediction'] if r else None,status=r['run_status'] if r else 'missing'))
                im=[dict(sample_id=r['sample_id'],ground_truth=r['ground_truth'],parsed_prediction=r['parsed_prediction'],valid=r['valid']=='True',status=r['status'])
                    for r in image if r['model']==model and r['condition']=='B' and r['language']==lang and r['sample_id'] in {c['sample_id'] for c in text}]
                groups[lang]=(im,text)
                image_index={r['sample_id']:r for r in im}
                for t in text:
                    i=image_index[t['sample_id']]
                    transitions.append(dict(model=model,dataset=dataset,language=lang,sample_id=t['sample_id'],
                        image_valid=i['valid'],text_valid=t['valid'],image_prediction=i['parsed_prediction'],text_prediction=t['parsed_prediction'],
                        image_correct=i['valid'] and i['parsed_prediction']==i['ground_truth'],
                        text_correct=t['valid'] and t['parsed_prediction']==t['ground_truth'],
                        prediction_flip=i['parsed_prediction']!=t['parsed_prediction'] if i['valid'] and t['valid'] else None))
                real=[r for r in records if r['dataset']==dataset and r['language']==lang]
                repeated=prompt_repeat_summary([dict(r,status=r['run_status']) for r in real if r['run_status']=='success'])
                repeats.extend(dict(model=model,dataset=dataset,language=lang,**r) for r in repeated)
                results.append(dict(model=model,dataset=dataset,language=lang,expected_cells=len(text),actual_generation_records=len(real),
                    unique_rendered_prompts=len({c['prompt_hash'] for c in plan['grid'] if c['model']==model and c['dataset']==dataset and c['language']==lang}),
                    image=binary_metrics(im),text=binary_metrics(text),
                    refusal_annotation='unreviewed; no automatic NO mapping; may overlap invalid'))
            results.append(dict(model=model,dataset=dataset,interaction=modality_interaction(groups['en'][0],groups['vi'][0],groups['en'][1],groups['vi'][1]),
                                text_paired=paired_binary(groups['en'][1],groups['vi'][1])))
    output=plan['output']/'analysis'
    if output.exists():raise ValueError('Preserve existing text-only analysis')
    atomic_json(output/'metrics.json',dict(scope=SCOPE,plan_hash=plan['plan_hash'],source_sha256=raw_sources,results=results,new_model_calls=0,smoke_included=False,new_CI=False))
    atomic_json(output/'prompt_repeats.json',repeats)
    atomic_json(output/'transitions.json',transitions)
    return dict(output=str(output),new_model_calls=0)
