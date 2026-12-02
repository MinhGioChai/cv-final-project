"""Package requested genuine results for private transfer, preserving paths and bytes."""
import argparse
from collections import Counter
from datetime import datetime, timezone
import hashlib
import importlib.util
import json
from pathlib import Path
import sys
import zipfile

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))


def sha(data):return hashlib.sha256(data).hexdigest()


def inputs():
    paths=[]
    for stem in [
        'results/main/local/tv1_qwen_en_main_v2/qwen_en',
        'results/main/local/tv2_qwen_vi_main_v2/qwen_vi',
        'results/diagnostics/qwen_condition_b_v1/full/qwen',
        'results/diagnostics/gemma_format_check_v1/gemma',
    ]:
        paths.extend(stem+suffix for suffix in ['.jsonl','.meta.json','.summary.json'])
    paths.extend(f'results/diagnostics/text_only_v1/full/{model}{suffix}' for model in ['qwen','gemma']
                 for suffix in ['.jsonl','.meta.json','.gpu.json','.summary.json'])
    paths.extend('results/diagnostics/text_only_v1/'+name for name in ['plan.json','cpu_processor_probe.json'])
    paths.extend('results/diagnostics/text_only_v1/analysis/'+name for name in
                 ['metrics.json','prompt_repeats.json','transitions.json','nonlabel_response_inventory.json'])
    paths.append('results/analysis/conditions_ab_v1/latest.json')
    paths.extend('results/analysis/conditions_ab_v1/20261129T184726_538679Z/'+name for name in
                 ['observed_cells.csv','metrics.json','task_language_metrics.csv','paired_en_vi.csv','condition_changes.csv'])
    paths.extend('results/analysis/condition_ci_v1/'+name for name in ['ci.json','ci.csv','paired_rows.json'])
    paths.extend('results/analysis/text_only_ci_v1/'+name for name in ['ci.json','paired_rows.json','bootstrap_distributions.npz'])
    paths.extend('results/analysis/extensions_v1/'+name for name in
                 ['analysis.json','provenance.json','translation_review.json','binary.csv','constants.csv',
                  'qwen_object_prompt.csv','qwen_person_sensitivity.csv','repope_paired.csv','repope_subgroups.csv',
                  'tally117_complexity.csv','tally_coverage.csv'])
    paths.extend(['reports/stage1/v41/verification.json','reports/stage1/v44/verification.json',
                  'reports/stage1/v44/targeted_tests.xml'])
    return sorted(set(paths))


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',default='exports/result_handoff_2026-12-02/EN_VI_VLM_Results_For_Analysis_v1.zip')
    args=parser.parse_args(argv)
    output=(ROOT/args.output).resolve()
    if not output.is_relative_to(ROOT/'exports') or output.suffix.lower()!='.zip' or output.exists():
        raise ValueError('Choose a new ZIP path under ignored exports/')
    spec=importlib.util.spec_from_file_location('credential_audit',ROOT/'scripts/check_repository.py')
    checker=importlib.util.module_from_spec(spec);spec.loader.exec_module(checker)
    contents={};files={};findings=[]
    for rel in inputs():
        path=ROOT/rel
        data=path.read_bytes()
        if path.suffix!='.npz':
            findings.extend(dict(path=rel,**finding) for finding in checker.findings(data.decode('utf-8-sig')))
        contents[rel]=data;files[rel]=dict(bytes=len(data),sha256=sha(data))
    if findings:
        raise ValueError('Credential-pattern findings; do not package: '+json.dumps(findings))
    counts=[]
    for rel,data in contents.items():
        if not rel.endswith('.jsonl'):continue
        rows=[json.loads(line) for line in data.decode('utf-8').splitlines() if line.strip()]
        phases=Counter(r.get('phase','main') for r in rows)
        successful=all(r['run_status']=='success' for r in rows)
        if not successful:raise ValueError('Unexpected failed full-run record: '+rel)
        keys=[(r['sample_id'],r['language'],r.get('phase','main')) for r in rows]
        if len(set(keys))!=len(keys):raise ValueError('Duplicate phase/sample/language: '+rel)
        counts.append(dict(path=rel,records=len(rows),valid=sum(r['valid'] for r in rows),
                           invalid=sum(not r['valid'] for r in rows),phases=dict(phases)))
    expected=[1000,1000,2000,2016,1440,1440]
    if sorted(r['records'] for r in counts)!=sorted(expected):raise ValueError('Unexpected raw run counts')
    manifest=dict(schema='private_results_handoff_v1',created_at_utc=datetime.now(timezone.utc).isoformat(),
        purpose='Private transfer of the requested Qwen A/B, Gemma B and full text-only results plus saved analyses.',
        publication_policy='DO NOT upload this ZIP or its per-sample JSONLs to public GitHub.',
        files=files,run_counts=counts,total_raw_records=sum(r['records'] for r in counts),
        scored_cells_supplied=8880,excluded_gemma_baseline_replication=16,
        gemma_A='Not copied: recipient reports already having Gemma A, images and final manifest.',
        new_model_calls=0,new_bootstrap_runs=0,
        excludes=['dataset photos/base64 review HTML','weights','tokens','reviewer submissions','private approval messages','full Word reports'])
    readme='''# Private results handoff — 02/12/2026

This ZIP contains original saved model outputs, including raw per-sample
answers. Send it privately (Drive/Zalo or another internal channel). Do not
upload this archive or its JSONLs to public GitHub. Aggregate tables remain
available in the repository.

## Restore without overwriting local work

1. Pull the project normally after preserving local edits.
2. Extract this ZIP into a NEW temporary folder first. The archive has no
   enclosing project folder: its top-level paths are results/ and reports/.
3. Open a terminal in that temporary folder and run:
   python verify_results_handoff.py
4. Copy the results/ and reports/ contents to the repository root, preserving
   the paths. If a destination file exists, compare SHA256 with
   RESULTS_HANDOFF_MANIFEST.json. Keep identical files; stop on conflicts.
   Do not blindly overwrite different local results.

The six requested raw files contain8,896records, comprising8,880scored cells
plus16Gemma baseline_replication engineering records. Gemma B contains
16format_smoke+1,984format_full_remaining =2,000scored B cells; do not add
baseline_replication to B. Qwen B full contains2,000cells. The separately
run32text-only smoke cells are NOT in this package or the full-run totals.
Do not deduplicate repeated text-only prompts: each full cell was generated.

Recipient already has Gemma A, source images, final manifest and weights,
so these are not copied. Supplied image A/B observed_cells.csv still covers
all8,000scored image outputs. The complete study collections are8,000image
cells plus2,880text-only cells, excluding smoke/replication.

Original metadata/summaries, text-only full directory, original diagnostic
plan, saved point analyses, both CI sets and CPU extension analyses are
included. MANIFEST records every source checksum. No model run, bootstrap,
label correction or review approval was generated by packaging.

## Start analysis

Read results/analysis/conditions_ab_v1/latest.json and its observed_cells.csv
for A/B cell outputs. Text-only outputs are under
results/diagnostics/text_only_v1/full/. Saved CI outputs are under
results/analysis/condition_ci_v1/ and results/analysis/text_only_ci_v1/.
CPU extensions include qwen_object_prompt.csv: descriptive object-level
FNR/FPR counts already exist. They are not a causal wording intervention,
matched-image test or a new subgroup CI analysis.

The old translation inventory is an earlier snapshot. Later acceptance of
nine pairs was reported by the project user and a teammate; consult the
repository's v43summary, retaining its review-independence qualifications.

Before inference or invoking a hash-bound legacy analysis, verify all required
private inputs/QA proofs/pinned runtime exist. This ZIP alone does not waive
those requirements or authorize GPU use. For report synthesis, reading the
saved outputs and aggregates requires no GPU/model loading.

Scientific roles: B leads presentation but remains post-hoc; A is the frozen
primary. B changes instruction and8→32tokens together. Text-only matches B.
No new RQ3/RQ4, mismatched-image experiment or training is included.
'''
    verifier='''"""Verify an extracted private handoff; no dependencies beyond Python."""
import hashlib,json
from pathlib import Path
root=Path(__file__).resolve().parent
manifest=json.loads((root/'RESULTS_HANDOFF_MANIFEST.json').read_text(encoding='utf-8'))
for rel,expected in manifest['files'].items():
    path=(root/rel).resolve()
    assert path.is_relative_to(root), 'Unsafe path'
    data=path.read_bytes()
    assert len(data)==expected['bytes'], rel
    assert hashlib.sha256(data).hexdigest()==expected['sha256'], rel
print('Verified',len(manifest['files']),'files;',manifest['total_raw_records'],'raw records;',manifest['scored_cells_supplied'],'scored cells supplied. No GPU needed.')
'''
    extras={'RESULTS_HANDOFF_MANIFEST.json':(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n').encode('utf-8'),
            'README_PRIVATE_RESULTS.md':readme.encode('utf-8'),'verify_results_handoff.py':verifier.encode('utf-8')}
    output.parent.mkdir(parents=True,exist_ok=True)
    with zipfile.ZipFile(output,'x',compression=zipfile.ZIP_DEFLATED,compresslevel=9) as archive:
        for rel,data in sorted({**contents,**extras}.items()):
            info=zipfile.ZipInfo(rel,date_time=(1980,1,1,0,0,0));info.compress_type=zipfile.ZIP_DEFLATED
            archive.writestr(info,data,compresslevel=9)
    with zipfile.ZipFile(output) as archive:
        assert archive.testzip() is None
        for rel,expected in files.items():assert sha(archive.read(rel))==expected['sha256'],rel
    for rel,expected in files.items():assert sha((ROOT/rel).read_bytes())==expected['sha256'],rel
    receipt=dict(zip=output.relative_to(ROOT).as_posix(),zip_sha256=sha(output.read_bytes()),bytes=output.stat().st_size,
                 original_source_files=len(files),archive_entries=len(files)+3,total_raw_records=manifest['total_raw_records'],
                 scored_cells_supplied=8880,excluded_gemma_baseline_replication=16,
                 all_source_checksums_unchanged=True,credential_pattern_findings=0,
                 no_images_weights_or_review_submissions=True,run_counts=counts,new_model_calls=0,new_bootstrap_runs=0)
    (output.parent/'package_receipt.json').write_text(json.dumps(receipt,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    (output.parent/'README_PRIVATE_RESULTS.md').write_bytes(extras['README_PRIVATE_RESULTS.md'])
    print(json.dumps(receipt))


if __name__=='__main__':main()
