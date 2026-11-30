"""Read-only scoring exports for both models/conditions. Never load or retry a model."""
import csv
from datetime import datetime,timezone,timedelta
import importlib.util
import json
from pathlib import Path
import re
from types import SimpleNamespace

ROOT=Path(__file__).resolve().parents[1]
STAGE=ROOT/'reports/stage1/v32'
OUT=ROOT/'results/diagnostics/qwen_condition_b_v1'
EXPORT=ROOT/'results/analysis/conditions_ab_v1'


def module(name,path):
    spec=importlib.util.spec_from_file_location(name,path)
    result=importlib.util.module_from_spec(spec);spec.loader.exec_module(result)
    return result


def read(path):return json.loads(path.read_text(encoding='utf-8'))
def write(path,value):path.write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')


def observations_to_pairs(rows,records,Observation,PairedSample):
    lookup={(r['sample_id'],r['language']):r for r in records}
    assert len(lookup)==len(records), 'Duplicate experimental sample/language'
    pairs=[]
    for row in rows:
        obs={}
        for language in ('en','vi'):
            r=lookup.get((row.sample_id,language))
            if r is None:obs[language]=Observation(status='missing',reason='NO_RECORD');continue
            status='failed' if r['run_status']=='failed' else 'valid' if r['valid'] else 'invalid'
            obs[language]=Observation(status=status,prediction=r.get('parsed_prediction') if status=='valid' else None,
                attempts=1,selected_attempt=1,reason=r.get('invalid_reason'))
        pairs.append(PairedSample(sample_id=row.sample_id,dataset=row.source_dataset,task=row.task,category=row.category,
            image_namespace=row.metadata['image_namespace'],image_id=row.image_id,image_sha256=row.image_sha256,
            ground_truth=row.ground_truth,ground_truth_source=row.ground_truth_source,is_pilot=row.is_pilot,
            qa_status=row.qa_status,translation_status=row.translation_status,**obs))
    return pairs


def save_csv(path,rows):
    if not rows:return
    with path.open('w',encoding='utf-8-sig',newline='') as stream:
        writer=csv.DictWriter(stream,fieldnames=list(rows[0]));writer.writeheader();writer.writerows(rows)


def main():
    invocation=read(STAGE/'gpu_invocation.json')
    if invocation.get('exit_code') is None:raise ValueError('Producer still active; do not open live checkpoint')
    status=read(OUT/'status.json')
    protected=read(STAGE/'protected_after.json')
    if not protected['all_unchanged']:raise ValueError('Historical artifacts changed; preserve outputs, investigate before scoring')
    qwen=module('qwen_condition_b',ROOT/'scripts/run_qwen_condition_b.py')
    config,plan,grid,protocol,fingerprint,prior=qwen.build_job(ROOT/'configs/diagnostics/qwen_condition_b_v1.json')
    from vlmbench.baseline_runtime import Prediction
    from vlmbench.parse import parse_response
    from vlmbench.evaluate import Observation,PairedSample,task_summary
    from vlmbench.reviews import canonical_hash
    from vlmbench.tallyqa_revisions import IDS
    comparator=module('condition_change_scores',ROOT/'scripts/analyze_gemma_format_check.py')
    raw={('qwen','A'):[],('gemma','A'):[],('gemma','B'):[],('qwen','B'):[]}
    provenance=[]
    def source(path,model,condition,metadata):
        meta=read(metadata) if metadata.exists() else {}
        provenance.append(dict(model=model,condition=condition,path=path.relative_to(ROOT).as_posix(),
            sha256=qwen.digest(path) if path.exists() else None,metadata_path=metadata.relative_to(ROOT).as_posix(),
            declared_run_config_hash=meta.get('run_config_hash'),identity_sha256=canonical_hash(meta.get('identity',{})),
            metadata_protocol_hash=meta.get('identity',{}).get('diagnostic_protocol_hash') or meta.get('identity',{}).get('protocol_hash')))
    for language in ('en','vi'):
        path=ROOT/f'results/main/local/tv{1 if language=="en" else 2}_qwen_{language}_main_v2/qwen_{language}.jsonl'
        raw[('qwen','A')]+=[Prediction.model_validate_json(s).model_dump() for s in path.read_text(encoding='utf-8').splitlines() if s]
        source(path,'qwen','A',path.with_suffix('.meta.json'))
    path=ROOT/'TV3_gemma_en_vi_results_v1/tv3_gemma_main_v1/gemma.jsonl'
    raw[('gemma','A')]=[Prediction.model_validate_json(s).model_dump() for s in path.read_text(encoding='utf-8').splitlines() if s]
    source(path,'gemma','A',path.with_suffix('.meta.json'))
    path=ROOT/config['gemma_output']
    raw[('gemma','B')]=[json.loads(s) for s in path.read_text(encoding='utf-8').splitlines()
                         if s and json.loads(s)['phase']!='baseline_replication']
    source(path,'gemma','B',path.with_suffix('.meta.json'))
    meta_path=OUT/'full/qwen.meta.json';path=OUT/'full/qwen.jsonl'
    if meta_path.exists():
        meta=read(meta_path)
        assert meta['protocol']==protocol and canonical_hash(meta['identity'])==meta['run_config_hash']
        expected={('full',r['baseline_cell_id']):{**r,'run_config_hash':meta['run_config_hash']} for r in grid['full']}
        raw[('qwen','B')]=qwen.legacy.load_checkpoint(path,expected,fingerprint,parse_response)
    source(path,'qwen','B',meta_path)
    all_rows={r.sample_id:r for r in plan.rows}
    for key,records in raw.items():
        assert len({(r['sample_id'],r['language']) for r in records})==len(records)
        for r in records:
            row=all_rows[r['sample_id']]
            assert type(r['ground_truth']) is type(row.ground_truth) and r['ground_truth']==row.ground_truth
            assert r['image_sha256']==row.image_sha256
            if r['run_status']=='success':
                parsed=parse_response(r['raw_response'],row.task)
                assert r['valid']==(parsed.status=='valid')
                assert type(r['parsed_prediction']) is type(parsed.prediction) and r['parsed_prediction']==parsed.prediction
                if key[1]=='B':assert r['correct']==(r['valid'] and r['parsed_prediction']==row.ground_truth)
    datasets=('repope','vsr','tallyqa','oxford_pet')
    results={};summary_rows=[];paired_rows=[];change_rows=[];cells=[]
    for (model,condition),records in raw.items():
        pairs=observations_to_pairs(plan.rows,records,Observation,PairedSample)
        tasks={dataset:task_summary([p for p in pairs if p.dataset==dataset]) for dataset in datasets}
        sensitivity=task_summary([p for p in pairs if p.dataset=='tallyqa' and p.sample_id not in IDS])
        results[model+'_'+condition]=dict(observed_cells=len(records),expected_cells=2000,tasks=tasks,tallyqa_sensitivity_117=sensitivity)
        for dataset,scores in tasks.items():
            for lang in ('en','vi'):
                m=scores['languages'][lang];b=m.get('binary_valid_only',{})
                if b:b['yes_count']=b['tp']+b['fp'];b['yes_rate_valid']=b['yes_count']/m['valid'] if m['valid'] else None
                summary_rows.append(dict(model=model,condition=condition,dataset=dataset,language=lang,
                    expected=m['expected'],recorded=m['expected']-m['missing'],valid=m['valid'],invalid=m['invalid'],
                    failed=m['failed'],missing=m['missing'],correct=m['correct'],accuracy_all_expected=m['accuracy'],
                    accuracy_valid_only=m['accuracy_valid_only'],FPR_valid=b.get('fpr'),FNR_valid=b.get('fnr'),
                    YesRate_valid=b.get('yes_rate_valid'),ExactMatch=m.get('exact_match'),MAE_valid=m.get('mae_valid_only')))
            paired_rows.append(dict(model=model,condition=condition,dataset=dataset,
                **{k:scores['paired'][k] for k in ('expected_pairs','jointly_valid','excluded_pairs','disagreements',
                    'disagreement_rate','en_correct_vi_wrong','en_wrong_vi_correct','delta_accuracy_pp')}))
        for r in records:
            cells.append(dict(model=model,condition=condition,sample_id=r['sample_id'],language=r['language'],task=r['task'],
                ground_truth=r['ground_truth'],raw_response=r.get('raw_response'),parsed_prediction=r.get('parsed_prediction'),
                status=r['run_status'],valid=r['valid'],invalid_reason=r.get('invalid_reason'),
                prompt_hash=r['prompt_hash'],image_sha256=r['image_sha256'],elapsed_ms=r.get('elapsed_ms'),
                peak_allocated_mib=r.get('peak_allocated_mib'),source_cell_id=r.get('cell_id') or r.get('baseline_cell_id'),
                protocol_hash=r.get('protocol_hash') or r.get('diagnostic_protocol_hash')))
    for model in ('qwen','gemma'):
        old={r['cell_id']:r for r in raw[(model,'A')]}
        for dataset in datasets:
            for lang in ('en','vi'):
                new=[r for r in raw[(model,'B')] if r['source_dataset']==dataset and r['language']==lang]
                n=sum(r.source_dataset==dataset for r in plan.rows)
                change_rows.append(dict(model=model,dataset=dataset,language=lang,**comparator.compare(old,new,n)))
    complete=len(raw[('qwen','B')])==2000 and all(r['run_status']=='success' for r in raw[('qwen','B')])
    EXPORT.mkdir(parents=True,exist_ok=True)
    # Preserve prior partial exports on resume; each analysis writes a distinct version.
    version=EXPORT/datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S_%fZ');version.mkdir()
    metrics=dict(scope='A_primary_B_posthoc_joint_instruction_budget',at_utc=datetime.now(timezone.utc).isoformat(),
        qwen_B_complete=complete,collection_expected_cells=8000,observed_cells=sum(map(len,raw.values())),
        smoke_excluded_from_collection=True,prior_baseline_unchanged=True,condition_B_is_not_replacement_baseline=True,
        Qwen_B_protocol_hash=fingerprint,prompts_sha256=protocol['prompts_sha256'],source_runs=provenance,
        results=results,condition_changes=change_rows,bootstrap_CI_computed=False,new_model_calls=0,
        interpretation='Instruction and token budget change jointly. No causal isolation, no significance claim. Compare coverage alongside accuracy/MAE; cross-model GPU timing is not controlled.')
    write(version/'metrics.json',metrics)
    save_csv(version/'task_language_metrics.csv',summary_rows);save_csv(version/'paired_en_vi.csv',paired_rows)
    save_csv(version/'condition_changes.csv',change_rows);save_csv(version/'observed_cells.csv',cells)
    write(EXPORT/'latest.json',dict(directory=version.relative_to(ROOT).as_posix(),Qwen_B_complete=complete,
                                  recorded_Qwen_B=len(raw[('qwen','B')]),analysis_model_calls=0))
    audit=dict(Qwen_B_complete=complete,full=qwen.coverage(raw[('qwen','B')],2000),smoke=status['smoke'],
        unique_full_sample_language_cells=len({(r['sample_id'],r['language']) for r in raw[('qwen','B')]}),
        full_1000_EN_1000_VI=(sum(r['language']=='en' for r in raw[('qwen','B')])==1000
                            and sum(r['language']=='vi' for r in raw[('qwen','B')])==1000),
        protected_files_unchanged=protected['count'],protocol_hash=fingerprint,config_sha256=protocol['config_sha256'],
        prompt_sha256=protocol['prompts_sha256'],GPU=read(OUT/'preflight.json')['GPU'],
        producer_exit_code=invocation['exit_code'],export_directory=version.relative_to(ROOT).as_posix(),
        invalid_cases_preserved=True,strict_parser_unchanged=True,model_calls_for_analysis=0)
    write(STAGE/'validation.json',audit)
    lines=[f"# Qwen Condition B — {'COMPLETED' if complete else 'STOPPED / PARTIAL'}",'',
        f"{audit['full']['recorded']}/2.000fullcells; {audit['full']['valid']}valid/{audit['full']['invalid']}invalid/"
        f"{audit['full']['failed']}failed/{audit['full']['missing']}missing. Separate smoke{status['smoke']['recorded']}/16.",
        'Source QA/freeze/model/precision/processor unchanged; exact Gemma B templates and32tokens. Condition A remains primary.',
        '', '| Dataset | Qwen A EN | Qwen A VI | Qwen B EN | Qwen B VI |', '|---|---:|---:|---:|---:|']
    for dataset in datasets:
        numbers=[results['qwen_'+c]['tasks'][dataset]['languages'][lang]['accuracy'] for c in ('A','B') for lang in ('en','vi')]
        lines.append('| '+dataset+' | '+' | '.join(f'{100*n:.2f}%' for n in numbers)+' |')
    lines+=['','Raw checkpoints unchanged; full and smoke are separate. Resume only with matching fingerprints; no automatic invalid/failed retry.',
        f"Exports: `{version.relative_to(ROOT).as_posix()}`; metrics/coverage, all/valid accuracy, ENVIpaired, A/Bflips, FPR/FNR/YES, MAE and120/117sensitivity.",
        'Observed-cells CSV includes actual records only, not fabricated missing model outputs. Missing observations are explicit in expected-grid scores.',
        'Primary baseline CI/image-clusterbootstrap remains independent and pending. B is post-hoc; prompt and token-budget effects are not isolated.',
        f"Historical protected files unchanged:{protected['count']}. Producer exit:{invocation['exit_code']}. Analysis uses0GPUcalls.",
        'See authorization, preflight, GPU invocation/log, tests and protocol/config hashes for evidence. No source labels, main freeze or old Gemma data modified.','']
    completion=STAGE/'completion.md'
    if completion.exists():(STAGE/'completion_running.md').write_bytes(completion.read_bytes())
    completion.write_text('\n'.join(lines),encoding='utf-8')
    update_context(audit)
    print(json.dumps(audit,ensure_ascii=False,indent=2))


def update_context(audit):
    path=ROOT/'reports/completion.md';raw=path.read_bytes();marker='## Nhật ký phiên bản mới'.encode('utf-8')
    head,journal=raw.split(marker,1);versions=[int(n) for n in re.findall(rb'^### v(\d+)',journal,re.M)]
    version=max(versions)+1;date=datetime.now(timezone(timedelta(hours=7))).strftime('%d/%m/%Y')
    text=re.sub(r'\*\*v\d+ ·[^*]+\*\*',f'**v{version} · {date} (Asia/Saigon).**',head.decode('utf-8'),count=1)
    text=re.sub(r'mọi byte nhật ký v22–v\d+',f'mọi byte nhật ký v22–v{max(versions)}',text,count=1)
    status='COMPLETED' if audit['Qwen_B_complete'] else 'STOPPED / PARTIAL'
    f=audit['full']
    section=f'''## Qwen Condition B theo yêu cầu mới

**{status}:**{f['recorded']}/2.000fullcells,{f['valid']}valid/{f['invalid']}invalid/{f['failed']}failed/{f['missing']}missing.
Smoke riêng{audit['smoke']['recorded']}/16. ExactGemmaBprompts/32tokens, QwenNF4FP16/Bprocessor
giữ baseline; không thay primaryA hoặc sửa mainfreeze. [Stagev32](stage1/v32/completion.md).
Sourceprotocol `{audit['protocol_hash']}`; sourceoutputs private
`results/diagnostics/qwen_condition_b_v1/`; compareexports `{audit['export_directory']}`.
Historicalfiles nguyênSHA:{audit['protected_files_unchanged']}. Analysis0modelcalls.
PrimarypairedCI/failureanalysis/report/slides còn tiếp tục; không thêmRQ3/RQ4.

'''
    anchor='## Qwen VI theo yêu cầu mới'
    if '## Qwen Condition B theo yêu cầu mới' in text:
        start=text.index('## Qwen Condition B theo yêu cầu mới');end=text.index(anchor,start)
        text=text[:start]+section+text[end:]
    else:
        # Analysis may finish before the optional in-progress context entry is written.
        # Insert the final evidence directly; never invent a historical running entry.
        if anchor not in text:raise ValueError('Current completion structure changed; preserve the file for review')
        text=text.replace(anchor,section+anchor,1)
    text=text.replace('Latest main run đã hoàn tất:',
        'Latest Condition B: [Qwen v32](stage1/v32/completion.md).\nLatest main run đã hoàn tất:',1)
    entry=f'''\n\n### v{version} — {date}: Qwen Condition B {status}

Full{f['recorded']}/2.000,{f['valid']}valid/{f['invalid']}invalid/{f['failed']}failed/{f['missing']}missing,
smoke riêng{audit['smoke']['recorded']}/16; khôngmixsmoke/full. Source/precision/parser/QA giữ nguyên,
exactGemmaBtemplates +32tokens. A vẫnprimary/Bposthoc, khôngcausalclaim riêngprompt/token.
Scoringexports4conditions/2models dùngscorerhiệncó, sensitiv120/117,0newmodelcalls.
Protectedfiles nguyênSHA, protocol/source/environment fingerprints córeceipt.
Chưa tínhCI; khôngoverwritehistoricalraw/freeze hoặc retryinvalid.
'''
    path.write_bytes(text.encode('utf-8')+marker+journal+entry.encode('utf-8'))
    assert path.read_bytes().split(marker,1)[1].startswith(journal)
    write(STAGE/'context_preservation_final.json',dict(version=version,
        prior_journal_preserved_byte_for_byte=True,prior_journal_sha256=canonical_digest(journal)))


def canonical_digest(data):
    import hashlib
    return hashlib.sha256(data).hexdigest()


if __name__=='__main__':
    try:main()
    except Exception as exc:
        write(STAGE/'analysis_error.json',dict(type=type(exc).__name__,message=str(exc)[:1000],new_model_calls=0,
            raw_preserved=True,instruction='Inspect error; do not rerun GPU merely to fix analysis.'))
        raise
