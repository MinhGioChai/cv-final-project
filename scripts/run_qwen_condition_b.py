"""Qwen Condition B: exact existing Gemma prompts, 32 tokens, separate 16-cell smoke +2000 full.

Reuse the frozen adapters/parser and the verified diagnostic checkpoint helpers.
"""
import argparse
from collections import Counter
from contextlib import contextmanager
import ctypes
from datetime import datetime,timezone
import importlib.util
import json
import os
from pathlib import Path
import shutil
import sys
import time

ROOT=Path(__file__).resolve().parents[1]
SCOPE='posthoc_format_diagnostic_not_primary_baseline'
spec=importlib.util.spec_from_file_location('gemma_checkpoint_helpers',ROOT/'scripts/run_gemma_format_check.py')
legacy=importlib.util.module_from_spec(spec);spec.loader.exec_module(legacy)
digest,read_json,atomic_json=legacy.digest,legacy.read_json,legacy.atomic_json


def stamp():return datetime.now(timezone.utc).isoformat()


def technical_smoke_pass(records):
    return (len(records)==16 and len({r['cell_id'] for r in records})==16
            and all(r['run_status']=='success' for r in records)
            and {r['language'] for r in records}=={'en','vi'}
            and {r['task'] for r in records}=={'object_existence','spatial','counting','fine_grained'})


def coverage(records,expected):
    return dict(expected=expected,recorded=len(records),unique_cell_ids=len({r['cell_id'] for r in records}),
        total_attempts=len(records),valid=sum(r['valid'] for r in records),
        invalid=sum(r['run_status']=='success' and not r['valid'] for r in records),
        failed=sum(r['run_status']=='failed' for r in records),missing=expected-len(records),
        per_language={lang:dict(expected=expected//2,recorded=sum(r['language']==lang for r in records),
            valid=sum(r['language']==lang and r['valid'] for r in records),
            invalid=sum(r['language']==lang and r['run_status']=='success' and not r['valid'] for r in records),
            failed=sum(r['language']==lang and r['run_status']=='failed' for r in records)) for lang in ('en','vi')},
        per_task_language={lang+':'+task:dict(expected=2 if expected==16 else {'object_existence':600,'spatial':120,'counting':120,'fine_grained':160}[task],
            recorded=sum(r['language']==lang and r['task']==task for r in records),
            valid=sum(r['language']==lang and r['task']==task and r['valid'] for r in records),
            invalid=sum(r['language']==lang and r['task']==task and r['run_status']=='success' and not r['valid'] for r in records),
            failed=sum(r['language']==lang and r['task']==task and r['run_status']=='failed' for r in records))
            for lang in ('en','vi') for task in ('object_existence','spatial','counting','fine_grained')})


def build_job(config_path):
    config=read_json(config_path)
    assert config['schema_version']=='qwen_condition_b_config_v1' and config['scope']==SCOPE
    assert config['model_alias']=='qwen' and config['precision']=='nf4_fp16'
    assert config['max_new_tokens']==32 and config['expected_cells']==2000 and config['smoke_per_task']==2
    assert config['smoke_separate_from_full'] is True
    for key in ('require_all_valid_smoke','constrained_decoding','retry_invalid','automatic_precision_or_preprocess_fallback'):
        assert config[key] is False
    _,plan,gphases,_,gprotocol,ghash=legacy.build_job(ROOT/config['gemma_config'])
    from vlmbench.baseline_contract import select_cells,render_prompt,PromptSet,smoke_selection
    from vlmbench.baseline_runtime import Prediction,code_state
    from vlmbench.reviews import canonical_hash
    from vlmbench.parse import parse_response
    import yaml
    assert not plan.issues and plan.protocol_hash==config['baseline_protocol_hash']
    assert plan.root==(ROOT/config['baseline_root']).resolve()
    assert code_state(plan.root)=={'code_commit':'01ccfed75bf71764c6ddd0f727c5f145fdd4946c','code_dirty':False}
    assert plan.config.models['qwen'].precision=='nf4_fp16' and plan.config.generation.max_new_tokens==8
    assert plan.config.preprocess.policy_id=='original_rgb_processor_v1'
    assert digest(ROOT/config['prompts'])==config['prompts_sha256']==gprotocol['prompts_sha256']
    assert ghash==config['gemma_diagnostic_protocol_hash']
    gpath=ROOT/config['gemma_output'];assert digest(gpath)==config['gemma_output_sha256']
    assert read_json(gpath.with_suffix('.meta.json'))['protocol']==gprotocol
    gexpected={(c['phase'],c['baseline_cell_id']):c for group in gphases.values() for c in group}
    grows=legacy.load_checkpoint(gpath,gexpected,ghash,parse_response)
    gb={(r['sample_id'],r['language']):r for r in grows if r['phase']!='baseline_replication'}
    assert len(gb)==2000
    prompts=PromptSet.model_validate(yaml.safe_load((ROOT/config['prompts']).read_text(encoding='utf-8')))
    source={r.sample_id:r for r in plan.rows};smoke_ids=set(smoke_selection(plan,2)['sample_ids'])
    grid={phase:[] for phase in ('smoke','full')}
    for cell in select_cells(plan,model='qwen',language='both'):
        row=source[cell.sample_id];prompt=render_prompt(row,cell.language,prompts)
        assert gb[(row.sample_id,cell.language)]['prompt_text']==prompt
        assert gb[(row.sample_id,cell.language)]['prompt_hash']==canonical_prompt_hash(prompt)
        assert gb[(row.sample_id,cell.language)]['max_new_tokens']==32
        for phase in ('smoke','full'):
            if phase=='smoke' and row.sample_id not in smoke_ids:continue
            payload=dict(phase=phase,baseline_cell_id=cell.cell_id,sample_id=row.sample_id,language=cell.language,
                task=row.task,source_dataset=row.source_dataset,image_sha256=row.image_sha256,
                source_row_sha256=cell.source_row_sha256,ground_truth=row.ground_truth,
                model_alias='qwen',model_id=plan.config.models['qwen'].model_id,
                model_revision=plan.config.models['qwen'].revision,processor_revision=plan.config.models['qwen'].processor_revision,
                tokenizer_revision=plan.config.models['qwen'].tokenizer_revision,precision='nf4_fp16',dtype='float16',
                condition='B',experiment_id=config['experiment_id'],run_id=config['run_id'],attempt=1,
                prompt_variant=prompts.prompt_version,prompt_text=prompt,prompt_hash=canonical_prompt_hash(prompt),
                max_new_tokens=32,generation_config={**plan.config.generation.model_dump(),'max_new_tokens':32},
                image_preprocess={**plan.config.preprocess.model_dump(),'processor':plan.protocol['processor_policy']['qwen']})
            payload['cell_id']=canonical_hash({k:payload[k] for k in ('phase','sample_id','language','model_alias','condition','prompt_hash','max_new_tokens')})
            grid[phase].append(payload)
    assert len(grid['smoke'])==16 and len(grid['full'])==2000
    prior={}
    for language,report in [('en','v28'),('vi','v31')]:
        path=ROOT/f'results/main/local/tv{1 if language=="en" else 2}_qwen_{language}_main_v2/qwen_{language}.jsonl'
        receipt=read_json(ROOT/'reports/stage1'/report/('raw_integrity.json' if language=='en' else 'final_verification.json'))
        assert digest(path)==receipt['main_raw_sha256']
        rows=[Prediction.model_validate_json(s) for s in path.read_text(encoding='utf-8').splitlines() if s]
        assert len(rows)==len({r.cell_id for r in rows})==1000 and all(r.language==language and r.run_status=='success' for r in rows)
        prior['qwen_A_'+language]=dict(recorded=1000,valid=sum(r.valid for r in rows),invalid=sum(not r.valid for r in rows))
    ga=ROOT/'TV3_gemma_en_vi_results_v1/tv3_gemma_main_v1/gemma.jsonl'
    assert digest(ga)==read_json(ROOT/'reports/stage1/v29/gemma_received_audit.json')['source_artifact_sha256'][ga.relative_to(ROOT).as_posix()]
    grows_a=[Prediction.model_validate_json(s) for s in ga.read_text(encoding='utf-8').splitlines() if s]
    assert len(grows_a)==len({r.cell_id for r in grows_a})==2000 and all(r.run_status=='success' for r in grows_a)
    prior['gemma_A']=dict(recorded=2000,valid=sum(r.valid for r in grows_a),invalid=sum(not r.valid for r in grows_a))
    prior['gemma_B']=dict(recorded=2000,valid=sum(r['valid'] for r in gb.values()))
    protocol=dict(schema_version='qwen_condition_b_protocol_v1',scope=SCOPE,condition='B',
        configuration=config,config_sha256=digest(config_path),prompts_sha256=digest(ROOT/config['prompts']),
        baseline_protocol_hash=plan.protocol_hash,baseline_protocol=plan.protocol,
        gemma_condition_b_protocol_hash=ghash,gemma_B_all_2000_prompt_texts_verified=True,
        runner_sha256=digest(Path(__file__)),checkpoint_helpers_sha256=digest(ROOT/'scripts/run_gemma_format_check.py'),
        expected_grid_sha256=canonical_hash(grid),expected_full=2000,expected_smoke=16,
        interpretation='Post-hoc joint instruction/budget diagnostic; preserve Condition A; same per-model baseline settings except instruction and max_new_tokens.')
    return config,plan,grid,protocol,canonical_hash(protocol),prior


def canonical_prompt_hash(prompt):
    import hashlib
    return hashlib.sha256(prompt.encode('utf-8')).hexdigest()


@contextmanager
def keep_awake(folder):
    native=None
    if os.name=='nt':
        native=ctypes.WinDLL('kernel32',use_last_error=True).SetThreadExecutionState
        native.argtypes=[ctypes.c_uint32];native.restype=ctypes.c_uint32
        active=bool(native(0x80000001))
        atomic_json(folder/'sleep_guard.json',dict(active=active,system_sleep_prevented_while_process_alive=active,
            permanent_power_settings_changed=False,display_may_turn_off=True,at_utc=stamp()))
        if not active:print('Sleep guard unavailable: manually set plugged-in Sleep to Never.',flush=True)
    try:yield
    finally:
        if native:native(0x80000000)


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--config',default='configs/diagnostics/qwen_condition_b_v1.json')
    parser.add_argument('--execute',action='store_true')
    parser.add_argument('--resume',action='store_true')
    args=parser.parse_args(argv)
    os.environ.update(HF_HOME=str(ROOT/'.cache/huggingface'),HF_HUB_OFFLINE='1',TRANSFORMERS_OFFLINE='1')
    config_path=(ROOT/args.config).resolve();assert config_path.is_relative_to(ROOT)
    config,plan,grid,protocol,fingerprint,prior=build_job(config_path)
    from vlmbench.baseline_runtime import MainAdapter,GenerationResult,prepare_main_image,code_state
    from vlmbench.environment import inspect_environment
    from vlmbench.image_ab import ObservedProcessor
    from vlmbench.parse import parse_response
    from vlmbench.reviews import canonical_hash
    from vlmbench.pilot_runtime import safe_error
    folder=(ROOT/config['output']).resolve();assert folder.is_relative_to(ROOT/'results/diagnostics')
    folder.mkdir(parents=True,exist_ok=True)
    env=inspect_environment()
    reference=read_json(ROOT/'results/main/local/tv2_qwen_vi_main_v2/qwen_vi.meta.json')
    assert env['packages']==reference['identity']['environment']['packages'], 'Dependency drift from Qwen A'
    import torch
    assert torch.cuda.is_available() and torch.cuda.get_device_name(0)=='NVIDIA GeForce RTX 3060 Laptop GPU'
    free,total=torch.cuda.mem_get_info(0)
    cache=ROOT/'.cache/huggingface/hub/models--Qwen--Qwen2.5-VL-3B-Instruct/snapshots'/plan.config.models['qwen'].revision
    assert cache.is_dir() and (cache/'model.safetensors.index.json').is_file()
    assert all((cache/name).is_file() for name in set(read_json(cache/'model.safetensors.index.json')['weight_map'].values()))
    assert shutil.disk_usage(ROOT).free>1024**3
    preflight=dict(at_utc=stamp(),scope=SCOPE,protocol_hash=fingerprint,config_sha256=protocol['config_sha256'],
        prompt_sha256=protocol['prompts_sha256'],prior_counts=prior,main_QA_approved=len(plan.rows),
        expected_full=2000,expected_smoke=16,all_Gemma_B_prompts_match=True,model=plan.config.models['qwen'].model_dump(),
        CUDA=True,GPU=torch.cuda.get_device_name(0),free_VRAM_mib=free/1024**2,total_VRAM_mib=total/1024**2,
        disk_free_bytes=shutil.disk_usage(ROOT).free,cached_revision=True,environment=env,
        baseline_source=code_state(plan.root),new_model_calls=0)
    atomic_json(folder/'preflight.json',preflight)
    records={phase:[] for phase in grid}
    approval=read_json(ROOT/config['authorization']) if args.execute else {}
    if args.execute:
        assert approval['user_authorized_full_Qwen_B'] is True and approval['max_full_cells']==2000
    identities={}
    for phase,items in grid.items():
        target=folder/phase;meta_path=target/'qwen.meta.json';raw=target/'qwen.jsonl'
        identity=dict(diagnostic_protocol_hash=fingerprint,model_alias='qwen',phase=phase,run_id=config['run_id'],
            environment={k:env[k] for k in ('python','os','packages','gpus')},source_code_state=code_state(plan.root))
        if args.execute:identity['authorization_sha256']=digest(ROOT/config['authorization'])
        identities[phase]=identity
        if meta_path.exists():
            saved=read_json(meta_path)
            if args.execute and not args.resume:raise ValueError('Existing run: use --resume; preserve completed cells')
            if saved['protocol']!=protocol or (args.execute and saved['identity']!=identity):
                raise ValueError('Incompatible resume: code/config/model/environment identity differs; preserve files')
            expected={(phase,p['baseline_cell_id']):{**p,'run_config_hash':saved['run_config_hash']} for p in items}
            records[phase]=legacy.load_checkpoint(raw,expected,fingerprint,parse_response)
        elif raw.exists():raise ValueError('Checkpoint metadata missing; do not edit or overwrite raw')
    if not args.execute:
        print(json.dumps(dict(preflight=preflight,existing_coverage={p:coverage(r,len(grid[p])) for p,r in records.items()}),ensure_ascii=False,indent=2));return 0
    if any(r['run_status']=='failed' for group in records.values() for r in group):
        raise ValueError('Prior failed attempt retained; technical retry needs explicit project decision')
    if (folder/'load_error.json').exists():raise ValueError('Prior model load failure retained; no automatic retry')
    adapter=None;stop_reason=None;load_status='not_started';calls=0
    def status(state):
        value=dict(status=state,at_utc=stamp(),pid=os.getpid(),scope=SCOPE,condition='B',
            diagnostic_protocol_hash=fingerprint,baseline_protocol_hash=plan.protocol_hash,model_load_status=load_status,
            stop_reason=stop_reason,generation_calls_this_invocation=calls,
            smoke=coverage(records['smoke'],16),full=coverage(records['full'],2000),
            complete=len(records['full'])==2000 and all(r['run_status']=='success' for r in records['full']))
        atomic_json(folder/'status.json',value)
        return value
    try:
        with keep_awake(folder):
            status('RUNNING')
            for phase,items in grid.items():
                target=folder/phase;target.mkdir(exist_ok=True)
                if phase=='full' and not technical_smoke_pass(records['smoke']):
                    stop_reason='technical_smoke_not_passed';break
                identity=identities[phase];run_hash=canonical_hash(identity)
                meta_path=target/'qwen.meta.json'
                if not meta_path.exists():atomic_json(meta_path,dict(identity=identity,run_config_hash=run_hash,protocol=protocol,
                    environment=env,source_code_state=code_state(plan.root),diagnostic_code_state=code_state(ROOT),created_at_utc=stamp()))
                completed={r['cell_id'] for r in records[phase]}
                pending=[p for p in items if p['cell_id'] not in completed]
                if pending and adapter is None:
                    adapter=MainAdapter(plan,'qwen',True);adapter.adapter.config.max_new_tokens=32
                    try:
                        adapter.load_model();load_status='loaded'
                        adapter.adapter.processor=ObservedProcessor(adapter.adapter.processor)
                    except Exception as exc:
                        load_status='failed';stop_reason='model_load_failed_no_fallback'
                        atomic_json(folder/'load_error.json',dict(error=safe_error(exc),at_utc=stamp()));break
                by_sample={r.sample_id:r for r in plan.rows}
                for item in pending:
                    row=by_sample[item['sample_id']]
                    r=dict(item,schema_version='qwen_condition_b_prediction_v1',scope=SCOPE,
                        diagnostic_protocol_hash=fingerprint,baseline_protocol_hash=plan.protocol_hash,run_config_hash=run_hash,
                        recorded_at_utc=stamp(),run_status='failed',raw_response=None,parsed_prediction=None,
                        parse_status='not_attempted',valid=False,invalid_reason=None,error=None,correct=False,oom=False)
                    try:
                        path=plan.root/row.image_path
                        if digest(path)!=row.image_sha256:raise ValueError('Source image bytes changed')
                        image,size=prepare_main_image(path,plan.config.preprocess)
                        r.update(original_image_size_wh=size,processor_input_size_wh=list(image.size))
                        calls+=1
                        result=GenerationResult.model_validate(adapter.generate(image,item['prompt_text']))
                        r.update(result.model_dump(exclude_none=True))
                        parsed=parse_response(r['raw_response'],row.task)
                        r.update(run_status='success',parsed_prediction=parsed.prediction,parse_status=parsed.status,
                            valid=parsed.status=='valid',invalid_reason=None if parsed.status=='valid' else parsed.reason,
                            correct=parsed.status=='valid' and type(parsed.prediction) is type(row.ground_truth) and parsed.prediction==row.ground_truth,
                            processor_observation=adapter.adapter.processor.last,
                            peak_reserved_mib=torch.cuda.max_memory_reserved(0)/1024**2)
                        image.close()
                    except Exception as exc:
                        r.update(error=safe_error(exc),invalid_reason='GENERATION_FAILED',
                            oom='out of memory' in str(exc).lower() or 'outofmemory' in type(exc).__name__.lower())
                        stop_reason='generation_failed_no_automatic_retry_or_fallback'
                    legacy.append_record(target/'qwen.jsonl',r);records[phase].append(r)
                    print(json.dumps(dict(phase=phase,recorded=len(records[phase]),expected=len(items),language=r['language'],
                        task=r['task'],run_status=r['run_status'],valid=r['valid']),ensure_ascii=False),flush=True)
                    if len(records[phase])%10==0 or stop_reason:status('RUNNING' if not stop_reason else 'STOPPED')
                    if stop_reason:break
                # Validate the persisted closed file before opening the full phase.
                expected={(phase,p['baseline_cell_id']):{**p,'run_config_hash':run_hash} for p in items}
                persisted=legacy.load_checkpoint(target/'qwen.jsonl',expected,fingerprint,parse_response)
                assert len(persisted)==len(records[phase])
                atomic_json(target/'qwen.summary.json',coverage(persisted,len(items)))
                status('RUNNING' if not stop_reason else 'STOPPED')
                if stop_reason:break
    except BaseException as exc:
        stop_reason=stop_reason or ('interrupted' if isinstance(exc,KeyboardInterrupt) else 'technical_or_storage_error')
        atomic_json(folder/'execution_error.json',dict(error=safe_error(exc),at_utc=stamp(),raw_preserved=True))
        raise
    finally:
        if adapter:adapter.unload_model()
        final=status('COMPLETED' if not stop_reason and len(records['full'])==2000 else 'STOPPED')
        print(json.dumps(final,ensure_ascii=False),flush=True)
    return 0 if final['status']=='COMPLETED' else 2


if __name__=='__main__':raise SystemExit(main())
