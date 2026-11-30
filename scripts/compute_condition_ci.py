"""Planned 95% paired image-cluster percentile CIs, 5000 resamples/seed42; zero model calls."""
import argparse
import csv
from datetime import datetime,timezone,timedelta
import hashlib
import importlib.util
import json
from pathlib import Path
import re
import sys
import zipfile

ROOT=Path(__file__).resolve().parents[1]
PIN=ROOT/'exports/qwen_en_runtime_v2'


def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def read(path):return json.loads(path.read_text(encoding='utf-8'))
def write(path,value):path.write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')


def decode_observation(record,source,parser):
    """Reparse genuine exported raw text; keep invalid/failed distinct from numerical zero."""
    if record['valid'] not in ('True','False'):raise ValueError('Invalid serialized validity flag')
    assert record['task']==source.task and record['image_sha256']==source.image_sha256
    truth=int(record['ground_truth']) if source.task=='counting' else record['ground_truth']
    assert type(truth) is type(source.ground_truth) and truth==source.ground_truth
    valid=record['valid']=='True'
    if record['status']=='success':
        parsed=parser(record['raw_response'],source.task)
        assert valid==(parsed.status=='valid'), 'Export validity differs from parser'
        text=record['parsed_prediction']
        if valid:
            saved=int(text) if source.task=='counting' else text
            assert type(saved) is type(parsed.prediction) and saved==parsed.prediction
        else:assert text=='' and parsed.prediction is None
        prediction=parsed.prediction
    else:
        assert record['status']=='failed' and not valid and record['parsed_prediction']==''
        prediction=None
    return dict(sample_id=record['sample_id'],language=record['language'],run_status=record['status'],
        raw_response=record['raw_response'],valid=valid,parsed_prediction=prediction,
        invalid_reason=record['invalid_reason'] or None)


def excludes_zero(result):
    lower,upper=result.get('lower_pp'),result.get('upper_pp')
    return None if lower is None or upper is None else lower>0 or upper<0


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--version',default='v1')
    args=parser.parse_args(argv)
    if not re.fullmatch(r'[A-Za-z0-9_-]{1,40}',args.version):parser.error('Use a simple output version')
    stage=ROOT/'reports/stage1/v33';stage.mkdir(parents=True,exist_ok=True)
    output=ROOT/'results/analysis'/('condition_ci_'+args.version)
    assert not output.exists(), 'Preserve old CI artifacts; choose a new --version for a repeat.'
    latest=read(ROOT/'results/analysis/conditions_ab_v1/latest.json')
    source_folder=ROOT/latest['directory'];metrics_path=source_folder/'metrics.json';cells_path=source_folder/'observed_cells.csv'
    metrics=read(metrics_path)
    assert metrics['observed_cells']==8000 and metrics['qwen_B_complete']
    package=read(ROOT/'reports/stage1/v32/results_package.json');archive=ROOT/package['path']
    assert sha(archive)==package['sha256']
    with zipfile.ZipFile(archive) as z:
        manifest=json.loads(z.read('PACKAGE_MANIFEST.json'))
        assert all(sha(path)==manifest[path.relative_to(ROOT).as_posix()] for path in (cells_path,metrics_path))
    protected={cells_path.relative_to(ROOT).as_posix():sha(cells_path),metrics_path.relative_to(ROOT).as_posix():sha(metrics_path)}
    for run in metrics['source_runs']:
        path=ROOT/run['path'];assert sha(path)==run['sha256'];protected[run['path']]=sha(path)
    sys.path.insert(0,str(PIN/'src'))
    from vlmbench.baseline_contract import build_plan
    from vlmbench.parse import parse_response
    from vlmbench.evaluate import Observation,PairedSample,task_summary
    from vlmbench.reviews import canonical_hash
    from vlmbench.statistics import paired_cluster_bootstrap
    import vlmbench.statistics as statistics_module
    from vlmbench.tallyqa_revisions import IDS
    plan=build_plan(PIN,'configs/baseline_v3_team_final_v2.yaml');assert not plan.issues
    source={r.sample_id:r for r in plan.rows}
    helper_spec=importlib.util.spec_from_file_location('score_bridge',ROOT/'scripts/analyze_conditions.py')
    bridge=importlib.util.module_from_spec(helper_spec);helper_spec.loader.exec_module(bridge)
    groups={key:[] for key in ('qwen_A','qwen_B','gemma_A','gemma_B')};seen=set()
    with cells_path.open(encoding='utf-8-sig',newline='') as stream:
        for r in csv.DictReader(stream):
            key=r['model']+'_'+r['condition'];identity=(key,r['sample_id'],r['language'])
            assert key in groups and r['language'] in ('en','vi') and identity not in seen
            seen.add(identity);groups[key].append(decode_observation(r,source[r['sample_id']],parse_response))
    assert len(seen)==8000 and all(len(r)==2000 for r in groups.values())
    for run in metrics['source_runs']:
        meta=read(ROOT/run['metadata_path'])
        assert canonical_hash(meta.get('identity',{}))==run['identity_sha256']
    entries=[];paired_export={}
    for key in ('qwen_A','gemma_A','qwen_B','gemma_B'):
        model,condition=key.split('_')
        pairs=bridge.observations_to_pairs(plan.rows,groups[key],Observation,PairedSample)
        paired_export[key]=[r.model_dump() for r in pairs]
        definitions=[('repope','delta_fpr_pp',[r for r in pairs if r.dataset=='repope'])]
        definitions += [(dataset,'delta_accuracy_pp',[r for r in pairs if r.dataset==dataset])
                        for dataset in ('repope','vsr','tallyqa','oxford_pet')]
        definitions += [('tallyqa_117','delta_accuracy_pp',[r for r in pairs if r.dataset=='tallyqa' and r.sample_id not in IDS])]
        for dataset,metric,subset in definitions:
            result=paired_cluster_bootstrap(subset,metric=metric,n_resamples=5000,seed=42,confidence_level=.95)
            score=task_summary(subset)
            expected=(score['primary_repope']['delta_fpr_pp'] if metric=='delta_fpr_pp' else score['paired']['delta_accuracy_pp'])
            assert abs(result['estimate_pp']-expected)<1e-10
            if dataset!='tallyqa_117':
                previous=metrics['results'][key]['tasks'][dataset]
                recorded=(previous['primary_repope']['delta_fpr_pp'] if metric=='delta_fpr_pp' else previous['paired']['delta_accuracy_pp'])
                assert abs(recorded-result['estimate_pp'])<1e-10
            result.update(model=model,condition=condition,dataset=dataset,
                scope='primary_baseline' if condition=='A' else 'posthoc_diagnostic',
                direction='VI minus EN',pointwise_interval_excludes_zero=excludes_zero(result),
                expected_pairs=len(subset),jointly_valid_pairs=score['paired']['jointly_valid'],
                excluded_pairs=score['paired']['excluded_pairs'],
                score_policy='All-expected accuracy: invalid/failed/missing score0; FPR uses shared jointly-valid negative frame.')
            entries.append(result)
            print(json.dumps({k:result[k] for k in ('model','condition','dataset','metric','estimate_pp','lower_pp','upper_pp','n_rows','n_image_clusters')},ensure_ascii=False),flush=True)
    assert all(sha(ROOT/name)==value for name,value in protected.items())
    output.mkdir()
    report=dict(analysis_version='condition_paired_image_CI_'+args.version,
        at_utc=datetime.now(timezone.utc).isoformat(),new_model_calls=0,source_cells=8000,
        direction='VI minus EN',units='percentage points',confidence_level=.95,n_resamples=5000,seed=42,
        cluster_key=['image_namespace','image_id'],weighting='Pooled question rows within resampled image clusters',
        accuracy_policy='All expected pairs, invalid/failed/missing count as incorrect',
        FPR_policy='Complete-case jointly-valid negative rows; conditional on eligible image frame',
        interval_family='Pointwise percentile 95%, no multiplicity adjustment; no p-values or equivalence tests',
        scopes={'A':'Primary frozen baseline','B':'Post-hoc joint prompt/budget diagnostic'},
        not_estimated=['B minus A condition-effect CIs','Qwen minus Gemma model-effect CIs','Separate prompt versus budget effects'],
        source_metrics=metrics_path.relative_to(ROOT).as_posix(),input_sha256=protected,
        source_archive_sha256=package['sha256'],manifest_sha256=sha(plan.config_path.parent.parent/'data/main/adjudicated_confirmed_v1/main_reviewed.csv'),
        implementation_sha256={'runner':sha(Path(__file__)),'bootstrap':sha(Path(statistics_module.__file__)),
                               'pair_bridge':sha(ROOT/'scripts/analyze_conditions.py')},results=entries)
    write(output/'ci.json',report);write(output/'paired_rows.json',paired_export)
    fields=['model','condition','scope','dataset','metric','estimate_pp','lower_pp','upper_pp',
            'n_rows','n_image_clusters','expected_pairs','jointly_valid_pairs','excluded_pairs',
            'pointwise_interval_excludes_zero','n_resamples_used','seed','status']
    with (output/'ci.csv').open('w',encoding='utf-8-sig',newline='') as stream:
        writer=csv.DictWriter(stream,fieldnames=fields);writer.writeheader()
        for r in entries:writer.writerow({k:r[k] for k in fields})
    write(stage/('ci_'+args.version+'.json'),report)
    lines=['# Paired EN–VI image-cluster CI95%','',
        'Đã tính trên8.000outputs đã lưu,0modelcalls. A làprimary; B posthoc. Đơn vịpp, hướngVI−EN.',
        'Percentile95%,5.000resamples/seed42; cluster namespace+imageID, pooled-row weighting.',
        'Pointwise intervals, khôngmultiple-comparison correction/p-value/equivalence test.',
        '', '| Condition | Model | Dataset | Metric | Δpp | CI95% pp | Rows/images | Excludes0 |',
        '|---|---|---|---|---:|---|---:|---|']
    for r in entries:
        lines.append(f"| {r['condition']} | {r['model']} | {r['dataset']} | {r['metric']} | {r['estimate_pp']:.2f} | "
                     f"[{r['lower_pp']:.2f}, {r['upper_pp']:.2f}] | {r['n_rows']}/{r['n_image_clusters']} | {r['pointwise_interval_excludes_zero']} |")
    lines += ['', '## Diễn giải và giới hạn','',
        'ΔAccuracy âm nghĩa là VI thấp hơnEN theo scoring toànexpected. ΔFPR dương nghĩa VI cóFPR cao hơnEN trên cùngnegativepairs.',
        'CI chứa0 không chứng minh hai ngôn ngữ tương đương. CI không chứa0 là bằng chứng ở mức interval pointwise theo phương pháp đã chốt, không tự suy thành kết luận đồng thời cho tất cả comparisons.',
        'GemmaA TallyQA VI117invalid: CIAccuracy đo hiệu quả theo giao thức, không chỉ năng lực đếm. MAE/valid-only cầncoverage; không diễn giải3valid như120mẫu.',
        'Đây là CI conditional trên tập đã chọn vàcomplete-caseframe củaFPR; không phản ánh đầy đủ lỗi dịch/label/model-training uncertainty hoặc toàn bộ population.',
        'Chưa tính CI hiệu ứngB−A hoặc modelQwen−Gemma; không suy chúng từ overlap/non-overlap haiCI. Prompt vàbudget cùngđổi, khôngcausalclaim riêng.',
        '', f"Artifacts: `{output.relative_to(ROOT).as_posix()}/ci.json`, `ci.csv`, `paired_rows.json`.",
        'Command: `.venv-infer/Scripts/python.exe -X utf8 scripts/compute_condition_ci.py`.',
        'Source raw/exports/manifest/protocol/parser được giữ nguyên; checksum trước/sau đã kiểm. Frozenstatistics.py không sửa.', '']
    (stage/'completion.md').write_text('\n'.join(lines),encoding='utf-8')
    write(stage/'verification.json',dict(new_model_calls=0,source_records=8000,paired_groups=4,paired_rows=4000,
        CI_rows=len(entries),all_point_estimates_match_scored_metrics=True,all_source_checksums_unchanged=True,
        source_export_matches_verified_archive=True,bootstrap_source_unchanged=True,
        output=output.relative_to(ROOT).as_posix(),ci_json_sha256=sha(output/'ci.json'),ci_csv_sha256=sha(output/'ci.csv')))
    print(json.dumps(dict(status='COMPLETED',CI_rows=len(entries),output=str(output),new_model_calls=0)))


if __name__=='__main__':main()
