"""Analyze completed/stopped diagnostic evidence only; never load a model or reinterpret answers."""
import argparse
from collections import Counter
import csv
from datetime import datetime, timezone, timedelta
import hashlib
import importlib.util
import json
from pathlib import Path
import re
import zipfile

ROOT=Path(__file__).resolve().parents[1]
STAGE=ROOT/'reports/stage1/v30'


def load(path):return json.loads(path.read_text(encoding='utf-8'))
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def correct(r):
    return bool(r.get('valid') and type(r.get('parsed_prediction')) is type(r['ground_truth'])
                and r.get('parsed_prediction')==r['ground_truth'])


def compare(old, new, expected):
    """Keep missing, invalid recovery, strict correctness, and numeric flips distinct."""
    pairs=[(old[r['baseline_cell_id']],r) for r in new]
    valid_pairs=[(a,b) for a,b in pairs if a['valid'] and b['valid']]
    return dict(expected=expected,recorded=len(new),missing=expected-len(new),
        valid=sum(r['valid'] for r in new),
        invalid=sum(r['run_status']=='success' and not r['valid'] for r in new),
        failed=sum(r['run_status']=='failed' for r in new),
        correct_all_expected=sum(correct(r) for r in new),
        accuracy_all_expected=sum(correct(r) for r in new)/expected,
        paired_valid=len(valid_pairs),
        parsed_flips_both_valid=sum(a['parsed_prediction']!=b['parsed_prediction'] for a,b in valid_pairs),
        old_invalid_new_valid=sum(not a['valid'] and b['valid'] for a,b in pairs),
        old_valid_new_invalid=sum(a['valid'] and b['run_status']=='success' and not b['valid'] for a,b in pairs),
        old_strict_correct_new_not_correct=sum(correct(a) and not correct(b) for a,b in pairs),
        old_strict_not_correct_new_correct=sum(not correct(a) and correct(b) for a,b in pairs))


def percentile(values,q):
    if not values:return None
    a=sorted(values);index=(len(a)-1)*q;i=int(index)
    return a[i]+(a[min(i+1,len(a)-1)]-a[i])*(index-i)


def expected_task_counts(plan):
    # Cell intentionally carries sample ID/language, while task belongs to its manifest row.
    tasks={row.sample_id:row.task for row in plan.rows}
    return Counter((cell.language,tasks[cell.sample_id]) for cell in plan.cells if cell.model=='gemma')


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--update-context',action='store_true')
    args=parser.parse_args(argv)
    invocation=load(STAGE/'gpu_invocation.json')
    if invocation.get('exit_code') is None:
        raise ValueError('GPU producer is still running; do not read its checkpoint')
    assert load(STAGE/'protected_artifacts_after.json')['all_unchanged']
    assert not (STAGE/'final_analysis.json').exists(), 'Preserve prior analysis version.'
    spec=importlib.util.spec_from_file_location('format_check',ROOT/'scripts/run_gemma_format_check.py')
    runner=importlib.util.module_from_spec(spec);spec.loader.exec_module(runner)
    config,plan,phases,old,protocol,fingerprint=runner.build_job(ROOT/'configs/diagnostics/gemma_format_check_v1.json')
    from vlmbench.parse import parse_response
    folder=ROOT/'results/diagnostics/gemma_format_check_v1'
    meta=load(folder/'gemma.meta.json')
    assert meta['protocol']==protocol and meta['identity']['diagnostic_protocol_hash']==fingerprint
    expected={(r['phase'],r['baseline_cell_id']):r for part in phases.values() for r in part}
    records=runner.load_checkpoint(folder/'gemma.jsonl',expected,fingerprint,parse_response)
    summary=load(folder/'gemma.summary.json')
    replication=[r for r in records if r['phase']=='baseline_replication']
    new=[r for r in records if r['phase']!='baseline_replication']
    for r in records:
        assert r['correct']==correct(r)
        if r['run_status']=='success':
            assert r['generation_trace']['all_raw_logits_finite'] is True
            assert r['processor_input_size_wh']==r['original_image_size_wh']
        if r['phase']=='baseline_replication' and r['run_status']=='success':
            assert r['received_baseline_raw_equal']==(r['raw_response']==old[r['baseline_cell_id']]['raw_response'])
    task_counts=expected_task_counts(plan)
    comparisons={lang+':'+task:compare(old,[r for r in new if (r['language'],r['task'])==(lang,task)],n)
                 for (lang,task),n in sorted(task_counts.items())}
    latency=[r['elapsed_ms'] for r in new if r.get('elapsed_ms') is not None]
    peaks=[r['peak_allocated_mib'] for r in new if r.get('peak_allocated_mib') is not None]
    result=dict(scope=runner.SCOPE,analyzed_at_utc=datetime.now(timezone.utc).isoformat(),
        inference_exit_code=invocation['exit_code'],diagnostic_protocol_hash=fingerprint,
        baseline_replaced=False,new_gpu_calls_in_analysis=0,diagnostic_complete=summary['diagnostic_complete'],
        stop_reason=summary['stop_reason'],recorded=len(new),expected=2000,
        valid=sum(r['valid'] for r in new),invalid=sum(r['run_status']=='success' and not r['valid'] for r in new),
        failed=sum(r['run_status']=='failed' for r in new),missing=2000-len(new),
        replication=dict(recorded=len(replication),expected=16,valid=sum(r['valid'] for r in replication),
            invalid=sum(r['run_status']=='success' and not r['valid'] for r in replication),
            raw_identical_to_received=sum(r.get('received_baseline_raw_equal') is True for r in replication),
            parsed_identical_to_received=sum(r.get('received_baseline_parsed_equal') is True for r in replication)),
        comparisons=comparisons,latency_ms=dict(n=len(latency),p50=percentile(latency,.5),p95=percentile(latency,.95)),
        peak_allocated_mib=max(peaks) if peaks else None,
        protected_artifacts_unchanged=True,
        inference_runner_sha256=sha(ROOT/'scripts/run_gemma_format_check.py'),
        analysis_runner_sha256=sha(Path(__file__)),
        limitation='Post-hoc joint prompt and token-budget change; hardware differs from received run. Not a replacement primary protocol or causal isolation.')
    csv_path=folder/'comparison_cells.csv'
    with csv_path.open('w',encoding='utf-8-sig',newline='') as stream:
        fields=['sample_id','language','task','ground_truth','old_raw','old_prediction','old_valid',
                'new_raw','new_prediction','new_valid','new_status','elapsed_ms','peak_allocated_mib']
        writer=csv.DictWriter(stream,fieldnames=fields);writer.writeheader()
        for r in new:
            a=old[r['baseline_cell_id']]
            writer.writerow(dict(sample_id=r['sample_id'],language=r['language'],task=r['task'],
                ground_truth=r['ground_truth'],old_raw=a['raw_response'],old_prediction=a['parsed_prediction'],old_valid=a['valid'],
                new_raw=r['raw_response'],new_prediction=r['parsed_prediction'],new_valid=r['valid'],
                new_status=r['run_status'],elapsed_ms=r.get('elapsed_ms'),peak_allocated_mib=r.get('peak_allocated_mib')))
    (STAGE/'final_analysis.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    heading='COMPLETED' if result['diagnostic_complete'] else 'STOPPED / PARTIAL'
    lines=[f'# Gemma format diagnostic — {heading}','',
        f"Analysis UTC {result['analyzed_at_utc']}. Scope hậu nghiệm riêng, không thay main baseline.",
        f"Newformat: {len(new)}/2.000 recorded, {result['valid']} valid, {result['invalid']} invalid, "
        f"{result['failed']} failed, {result['missing']} missing. Stop reason: {result['stop_reason']}.",
        '',f"Oldbaseline replication: {len(replication)}/16 recorded; {result['replication']['raw_identical_to_received']} raw "
        f"identical với received; {result['replication']['invalid']} invalid. Đây là đối chứng nhỏ, không phải kiểm chứng toàn2.000oldcells.",
        '', '| Language/task | Recorded/expected | New valid | New invalid | Missing | Old invalid→new valid | Both-valid flips |',
        '|---|---:|---:|---:|---:|---:|---:|']
    for key,m in comparisons.items():
        lines.append(f"| {key} | {m['recorded']}/{m['expected']} | {m['valid']} | {m['invalid']} | {m['missing']} | "
                     f"{m['old_invalid_new_valid']} | {m['parsed_flips_both_valid']} |")
    lines += ['',f"Newformat latency p50/p95(ms): {result['latency_ms']['p50']} / {result['latency_ms']['p95']}; "
              f"peak allocated(MiB): {result['peak_allocated_mib']}. Observational, không hardware-controlled comparison.",
        '', '## Diễn giải và gates','',
        'Giữ riêng invalid/failed/missing và khác biệt đáp án. Các transition strict-not-correct bao gồm invalid, không đồng nghĩa đếm sai nội dung.',
        'Cùng source images/GT/revisions/NF4BF16/B/processor/greedy/parser; prompt instruction và budget8→32 cùng đổi. Không quy mọi khác biệt cho một yếu tố hoặc thao tác thành viên.',
        'Baseline/prior receipts/review/GT/received evidence giữ nguyên theo protected hashes. M1/M2 không thay; diagnostic không tự hoàn thành global M3 hoặc thay frozen main.',
        '20targeted tests runner+analyzer đãpass sau sửa task lookup, cóJUnit riêng. Lần autoanalysis đầu lỗi lấy task từ Cell, giữ nguyên log/receipt và sửa riêng analyzer; không chạy lại model. Phiên analysis0GPUcalls. Không đếm old16 trong2.000newformatcells.',
        '', '## Artifacts','',
        '- Raw/meta/summary/comparison CSV private: `results/diagnostics/gemma_format_check_v1/`.',
        '- Metrics/provenance: `reports/stage1/v30/final_analysis.json`.',
        '- GPU command/exit/stdout: `gpu_invocation.json`, `gpu_console.log`.',
        '- Protected hashes before/after: `protected_artifacts_before.json`, `protected_artifacts_after.json`.',
        '- Config/prompts/runner/tests: xem `docs/research/GEMMA_FORMAT_CHECK_V1.md`.',
        '- Tái lập analysis trên output version mới: `.venv-infer/Scripts/python.exe -X utf8 scripts/analyze_gemma_format_check.py`.',
        '- Đừng rerun inference để sửa các invalid đã đo. QwenVI/pairedP0/report vẫn cần hoàn tất.', '']
    completion=STAGE/'completion.md'
    (STAGE/'completion_running.md').write_bytes(completion.read_bytes())
    completion.write_text('\n'.join(lines),encoding='utf-8')
    package=ROOT/'exports/Gemma_Format_Check_v1_results.zip'
    assert not package.exists()
    paths=[p for p in folder.rglob('*') if p.is_file()]
    paths += [STAGE/name for name in ('completion.md','final_analysis.json','authorization.json','gpu_invocation.json',
        'gpu_console.log','protected_artifacts_before.json','protected_artifacts_after.json','format_check_tests_final.xml',
        'format_workflow_tests.xml','format_workflow_tests_final.xml','analysis_invocation.json','analysis_console.log')]
    paths += [ROOT/name for name in ('scripts/run_gemma_format_check.py','scripts/analyze_gemma_format_check.py',
        'configs/diagnostics/gemma_format_check_v1.json','configs/prompts_gemma_format_check_v1.yaml',
        'docs/research/GEMMA_FORMAT_CHECK_V1.md')]
    manifest={p.relative_to(ROOT).as_posix():sha(p) for p in paths}
    with zipfile.ZipFile(package,'x',compression=zipfile.ZIP_DEFLATED) as archive:
        for p in paths:archive.write(p,p.relative_to(ROOT).as_posix())
        archive.writestr('PACKAGE_MANIFEST.json',json.dumps(manifest,indent=2)+'\n')
    with zipfile.ZipFile(package) as archive:
        assert all(hashlib.sha256(archive.read(name)).hexdigest()==h for name,h in manifest.items())
    (STAGE/'results_package.json').write_text(json.dumps(dict(path=str(package.relative_to(ROOT)),sha256=sha(package),
        bytes=package.stat().st_size,private_only=True,diagnostic_complete=result['diagnostic_complete']),indent=2)+'\n',encoding='utf-8')
    if args.update_context:
        update_context(result)
    print(json.dumps({k:result[k] for k in ('diagnostic_complete','recorded','valid','invalid','failed','missing','stop_reason')},indent=2))


def update_context(result):
    p=ROOT/'reports/completion.md';raw=p.read_bytes();marker='## Nhật ký phiên bản mới'.encode('utf-8')
    head,journal=raw.split(marker,1)
    versions=[int(n) for n in re.findall(rb'^### v(\d+)',journal,re.M)]
    version=max(versions)+1
    date=datetime.now(timezone(timedelta(hours=7))).strftime('%d/%m/%Y')
    text=re.sub(r'\*\*v\d+ ·[^*]+\*\*',f'**v{version} · {date} (Asia/Saigon).**',head.decode('utf-8'),count=1)
    text=text.replace('Latest diagnostic đang chạy:','Latest diagnostic đã kết thúc:',1)
    text=re.sub(r'mọi byte nhật ký v22–v\d+',f'mọi byte nhật ký v22–v{max(versions)}',text,count=1)
    status='COMPLETED' if result['diagnostic_complete'] else 'STOPPED / PARTIAL'
    section=f'''## Diagnostic mới theo yêu cầu người dùng

Gemma format diagnostic **{status}**: {result['recorded']}/2.000newcells,
{result['valid']}valid/{result['invalid']}invalid/{result['failed']}failed/{result['missing']}missing.
Stop reason: {result['stop_reason']}. [Evidence stagev30](stage1/v30/completion.md).
Oldbaseline replication: {result['replication']['recorded']}/16, rawsame
{result['replication']['raw_identical_to_received']}, invalid{result['replication']['invalid']}.
Modelrevision/NF4BF16/B/parser giữ nguyên; prompt mới+budget32tách khỏiprimary.
Không fakefreeze/mainreplacement hoặc retryinvalid. Protected artifacts nguyênSHA.
Raw private `results/diagnostics/gemma_format_check_v1/`; ZIP private
`exports/Gemma_Format_Check_v1_results.zip`. QwenVI/pairedP0/report còn tiếp tục.
Worker inference đã kết thúc, không launch/rerun khi resume context.

'''
    start=text.index('## Diagnostic mới theo yêu cầu người dùng')
    end=text.index('## Trạng thái đã kiểm chứng trước diagnostic mới',start)
    text=text[:start]+section+text[end:]
    entry=f'''\n\n### v{version} — {date}: Gemma format diagnostic {status}

GPU worker kết thúc; auditstrict/sourcehash và packageverify đã thực hiện trên
output thật. {result['recorded']}/2.000newcells,{result['valid']}valid,{result['invalid']}invalid,
{result['failed']}failed,{result['missing']}missing. Old16replicationrawsame
{result['replication']['raw_identical_to_received']}. Không thay primary;
20runner/analyzertests córeceipt sau sửa tasklookup trong analyzer; giữ autoanalysis
failurelog ban đầu, analysis0GPUcalls. Stagev30report/metrics/ZIP
riêng; protectedSHA nguyên. Stop reason:{result['stop_reason']}.
'''
    p.write_bytes(text.encode('utf-8')+marker+journal+entry.encode('utf-8'))
    assert p.read_bytes().split(marker,1)[1].startswith(journal)
    (STAGE/'context_preservation_final.json').write_text(json.dumps(dict(version=version,
        prior_journal_sha256=hashlib.sha256(journal).hexdigest(),prior_journal_preserved_byte_for_byte=True),indent=2)+'\n',encoding='utf-8')


if __name__=='__main__':main()
