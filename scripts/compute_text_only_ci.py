"""Compute separately versioned paired image-cluster CIs from genuine saved outputs."""
import argparse
import csv
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import platform
import re
import sys

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))
from vlmbench.parse import parse_response
from vlmbench.io_utils import read_manifest
from vlmbench.text_only_ci import METRICS, bootstrap


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read(path):
    return json.loads(path.read_text(encoding='utf-8'))


def write(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False)+'\n', encoding='utf-8')


def csv_read(path):
    with path.open(encoding='utf-8-sig', newline='') as stream:
        return list(csv.DictReader(stream))


def close(a, b):
    if abs(float(a)-float(b)) > 1e-9:
        raise ValueError(f'Point estimate mismatch: {a} versus {b}')


def load_saved(root):
    """Fail closed on pairing, provenance, parser or historical source mismatch."""
    source_sha = {}
    plan_path = root / 'results/diagnostics/text_only_v1/plan.json'
    plan = read(plan_path)
    source_sha[str(plan_path.relative_to(root))] = sha(plan_path)
    evidence_path = root / 'reports/stage1/v41/verification.json'
    evidence = read(evidence_path)
    source_sha[str(evidence_path.relative_to(root))] = sha(evidence_path)
    for rel, expected in {**plan['identity']['source_sha256'], **evidence['source_sha256']}.items():
        if sha(root / rel) != expected:
            raise ValueError('Historical input changed: '+rel)
        source_sha[rel] = expected
    for rel in ['results/analysis/conditions_ab_v1/latest.json',
                'reports/stage1/v41/language_metrics.csv', 'reports/stage1/v41/interactions.csv',
                'exports/EN_VI_VLM_Research_Report_IEEE_v3.docx',
                'exports/EN_VI_VLM_Text_Only_Results_Addendum_v1.docx',
                'src/vlmbench/statistics.py']:
        source_sha[rel] = sha(root / rel)
    manifest_path = root / 'data/main/adjudicated_confirmed_v1/main_reviewed.csv'
    manifest = {r.sample_id: r.model_dump() for r in read_manifest(manifest_path)}
    if sha(manifest_path) != plan['identity']['configuration']['manifest_sha256'] or len(manifest) != 1000:
        raise ValueError('Final reviewed manifest changed')
    latest = read(root / 'results/analysis/conditions_ab_v1/latest.json')
    image_path = root / latest['directory'] / 'observed_cells.csv'
    source_sha[str(image_path.relative_to(root))] = sha(image_path)
    images = {}
    for r in csv_read(image_path):
        if r['condition'] != 'B' or manifest[r['sample_id']]['source_dataset'] not in ('repope', 'vsr'):
            continue
        key = r['model'], r['sample_id'], r['language']
        if key in images:
            raise ValueError('Duplicate image B cell')
        images[key] = r
    if len(images) != 2880:
        raise ValueError('Expected complete 2880 image B cells')
    groups, provenance_rows = {}, {}
    for model in ('qwen', 'gemma'):
        text_path = root / f'results/diagnostics/text_only_v1/full/{model}.jsonl'
        with text_path.open(encoding='utf-8') as stream:
            records = [json.loads(line) for line in stream if line.strip()]
        if len(records) != 1440:
            raise ValueError('Expected 1440 full cells per model')
        index = {}
        for r in records:
            key = r['sample_id'], r['language']
            if key in index or r['language'] not in ('en', 'vi') or r['model'] != model:
                raise ValueError('Duplicate or mismatched text cell')
            if r['phase'] != 'full' or r['plan_hash'] != plan['plan_hash'] or r['image_input_provided'] is not False:
                raise ValueError('Smoke, plan mismatch or image supplied')
            index[key] = r
        for dataset, expected in [('repope', 600), ('vsr', 120)]:
            sources = sorted((r for r in manifest.values() if r['source_dataset'] == dataset), key=lambda r:r['sample_id'])
            if len(sources) != expected:
                raise ValueError('Expected complete selected task frame')
            rows = []
            for source in sources:
                sid = source['sample_id']
                metadata = source['metadata']
                image_key = [metadata['image_namespace'], source['image_id']]
                predictions, text_hashes = [], []
                for lang in ('en', 'vi'):
                    i, t = images[model, sid, lang], index[sid, lang]
                    for cell, modality in [(i, 'image'), (t, 'text')]:
                        valid = cell['valid'] == 'True' if modality == 'image' else cell['valid'] is True
                        status = cell['status'] if modality == 'image' else cell['run_status']
                        if not valid or status != 'success':
                            raise ValueError('Full joint validity required; do not silently exclude rows')
                        parsed = parse_response(cell['raw_response'], source['task'])
                        if parsed.status != 'valid' or parsed.prediction != cell['parsed_prediction']:
                            raise ValueError('Raw response/parser mismatch')
                        if cell['ground_truth'] != source['ground_truth'] or cell['task'] != source['task']:
                            raise ValueError('Task/ground truth mismatch')
                    if i['image_sha256'] != source['image_sha256'] or t['source_image_sha256'] != source['image_sha256']:
                        raise ValueError('Source image hash mismatch')
                    if [t['source_image_namespace'], t['source_image_id']] != image_key:
                        raise ValueError('Source image identity mismatch')
                    if t['dataset'] != dataset or i['prompt_hash'] != t['prompt_hash']:
                        raise ValueError('Dataset or image/text prompt mismatch')
                    predictions.append((i['parsed_prediction'], t['parsed_prediction']))
                    text_hashes.append(t['input_hash'])
                rows.append(dict(sample_id=sid, image_key=image_key, ground_truth=source['ground_truth'],
                                 predictions=[predictions[0][0], predictions[1][0], predictions[0][1], predictions[1][1]],
                                 text_input_hashes=text_hashes))
            groups[model, dataset] = rows
            provenance_rows[model+'/'+dataset] = rows
    return groups, provenance_rows, source_sha, plan['plan_hash']


def check_point_estimates(root, model, dataset, entries):
    """Independently compare every contrast with existing saved point summaries."""
    by_lang = {r['language']: r for r in csv_read(root/'reports/stage1/v41/language_metrics.csv')
               if r['model'] == model and r['dataset'] == dataset}
    expected = {}
    for metric in ('accuracy', 'BA', 'FPR', 'FNR', 'yes_rate'):
        expected['text_delta_'+metric] = 100*(float(by_lang['vi']['text_'+metric])-float(by_lang['en']['text_'+metric]))
    for lang in ('en', 'vi'):
        for metric in ('accuracy', 'BA'):
            expected['image_minus_text_'+metric+'_'+lang] = 100*(float(by_lang[lang]['image_'+metric])-float(by_lang[lang]['text_'+metric]))
    inter = next(r for r in csv_read(root/'reports/stage1/v41/interactions.csv') if r['model']==model and r['dataset']==dataset)
    expected.update(I_BA=float(inter['I_BA_pp']), I_accuracy=float(inter['I_accuracy_all_expected_pp']))
    for r in entries:
        if r['metric'] in expected:
            close(r['estimate_pp'], expected[r['metric']])


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--version', default='v1')
    parser.add_argument('--report-dir', default='reports/stage1/v44')
    args = parser.parse_args(argv)
    if not re.fullmatch(r'[A-Za-z0-9_-]{1,40}', args.version):
        parser.error('Use a simple version name')
    output = ROOT / ('results/analysis/text_only_ci_'+args.version)
    stage = (ROOT / args.report_dir).resolve()
    if not stage.is_relative_to(ROOT/'reports') or output.exists() or (stage/'completion.md').exists():
        raise ValueError('Preserve prior artifacts; choose new output/report versions')
    groups, paired, sources, plan_hash = load_saved(ROOT)
    stage.mkdir(parents=True, exist_ok=True)
    output.mkdir(parents=True)
    all_entries, distributions = [], {}
    for (model, dataset), rows in groups.items():
        entries, draws = bootstrap(rows)
        check_point_estimates(ROOT, model, dataset, entries)
        for entry in entries:
            entry.update(model=model, dataset=dataset, posthoc=True, unit='percentage_points')
        all_entries.extend(entries)
        distributions[model+'_'+dataset] = draws
        print(json.dumps(next(r for r in entries if r['metric']=='I_BA')), flush=True)
    for rel, expected in sources.items():
        if sha(ROOT/rel) != expected:
            raise ValueError('Source changed during CI computation: '+rel)
    methods = dict(method='paired image-cluster percentile with linear quantile interpolation',
                   resamples=5000, seed=42, cluster_key=['image_namespace','image_id'],
                   pooling='All question rows retained within each resampled source image; four-way pairing preserved',
                   confidence_level=.95, adjusted_family='Four I_BA: Bonferroni marginal confidence .9875; approximate bootstrap bounds',
                   conditional_on='Fixed models, wording and selected frame; not new prompt families or label/translation error',
                   no_p_values=True, no_equivalence_test=True, smoke_included=False, new_model_calls=0,
                   source_plan_hash=plan_hash, python=platform.python_version(), numpy=np.__version__)
    report = dict(created_at_utc=datetime.now(timezone.utc).isoformat(), methods=methods,
                  source_sha256=sources, implementation_sha256={str(p.relative_to(ROOT)):sha(p) for p in [Path(__file__), ROOT/'src/vlmbench/text_only_ci.py']}, results=all_entries)
    write(output/'ci.json', report)
    write(output/'paired_rows.json', paired)
    np.savez_compressed(output/'bootstrap_distributions.npz', **distributions, metric_names=np.array(METRICS))
    fields = ['model','dataset','metric','estimate_pp','lower_pp','upper_pp','excludes_zero','n_rows','n_image_clusters',
              'n_resamples_requested','n_resamples_finite','undefined_resamples','empirical_distribution_degenerate','status',
              'bonferroni_lower_pp','bonferroni_upper_pp','bonferroni_excludes_zero']
    with (stage/'ci.csv').open('w', encoding='utf-8-sig', newline='') as stream:
        writer=csv.DictWriter(stream,fieldnames=fields);writer.writeheader()
        for r in all_entries:
            adjusted = r.get('bonferroni_four_I_BA', {})
            writer.writerow({**{k:r.get(k) for k in fields if not k.startswith('bonferroni_')},
                             **{'bonferroni_'+k:adjusted.get(k) for k in ('lower_pp','upper_pp','excludes_zero')}})
    write(stage/'ci.json', report)
    focus = [r for r in all_entries if r['metric']=='I_BA']
    lines = ['# Post-hoc text-only paired confidence intervals','',
             'Completed 02/12/2026 (Asia/Saigon). Saved predictions only; zero model calls. See analysis_plan.md.',
             '', '## Language × modality Balanced Accuracy interaction','',
             'I_BA = (BA_VI,image − BA_VI,text) − (BA_EN,image − BA_EN,text), in percentage points.',
             '', '| Model | Task | I_BA | Pointwise 95% CI | Bonferroni 98.75% bounds | Images |',
             '|---|---|---:|---|---|---:|']
    for r in focus:
        a = r['bonferroni_four_I_BA']
        lines.append(f"| {r['model']} | {r['dataset']} | {r['estimate_pp']:.2f} | [{r['lower_pp']:.2f}, {r['upper_pp']:.2f}] | [{a['lower_pp']:.2f}, {a['upper_pp']:.2f}] | {r['n_image_clusters']} |")
    lines += ['', '## Text-only language differences','',
              'Direction VI − EN; all intervals below are exploratory pointwise 95%, not adjusted.',
              '', '| Model | Task | Metric | Difference pp | 95% CI pp |', '|---|---|---|---:|---|']
    for r in all_entries:
        if r['metric'].startswith('text_delta_'):
            lines.append(f"| {r['model']} | {r['dataset']} | {r['metric']} | {r['estimate_pp']:.2f} | [{r['lower_pp']:.2f}, {r['upper_pp']:.2f}] |")
    lines += ['', '## Methods, interpretation and limitations','',
              'All 2,880 genuine full text-only cells match 2,880 saved image Condition B cells, with no missing or invalid cells. Ground truth, source identity/hash, prompt hash and reparsed responses agree. The 32 smoke cells are excluded.',
              'Paired percentile bootstrap: 5,000 resamples/seed42 of namespace+image-ID clusters, retaining all questions per image and four predictions per question. Recompute positive/negative denominators in each draw. Every interval is conditional on fixed models, observed wording and the selected frame.',
              'The four I_BA contrasts form the only Bonferroni-adjusted family: marginal98.75% intervals aim for approximate95% family coverage under bootstrap assumptions. This does not adjust the other44 pointwise intervals or all earlier research comparisons. No p-values or equivalence tests were computed.',
              'Excluding zero indicates a directional contrast under this approximate conditional interval procedure; it does not establish a causal language effect or vision-encoder mechanism. Including zero does not establish equivalence. Prompt families are not resampled: repeated text inputs are not independent new questions and uncertainty over new wording is not covered.',
              'Empirical degeneracy and undefined-class resamples are explicitly logged. A degenerate interval is not proof of no population uncertainty. No training/run-to-run, human translation/label uncertainty or broad dataset-population inference is estimated.',
              'Image/text, language and interaction contrasts are computed directly from paired outcomes; never infer a difference from overlap of separate group intervals.',
              '', '## Reproducibility and preservation','',
              'Command: `.venv-infer/Scripts/python.exe -X utf8 scripts/compute_text_only_ci.py`.',
              'CSV/JSON are alongside this report. Private paired rows and bootstrap distributions: `'+output.relative_to(ROOT).as_posix()+'`. Source and implementation hashes are in ci.json. Reruns refuse overwriting existing artifacts; choose new --version and --report-dir.',
              'Frozen main/pilot code, manifests, source images, labels, review JSON, protocol receipts, historical CI24, Word snapshots and saved analyses remain unchanged. M1/M2 remain DONE; the historical M3 Gemma13/16 deviation remains. No GPU, new human QA or publication.',
              '', 'Method references: [SciPy paired percentile bootstrap](https://docs.scipy.org/doc/scipy/reference/generated/scipy.stats.bootstrap.html); [statsmodels Bonferroni/FWER](https://www.statsmodels.org/stable/generated/statsmodels.stats.multitest.multipletests.html).','']
    (stage/'completion.md').write_text('\n'.join(lines), encoding='utf-8')
    write(stage/'verification.json', dict(new_model_calls=0, comparisons=48, adjusted_I_BA_comparisons=4,
          all_preexisting_44_point_estimates_match=True, all_source_hashes_unchanged=True,
          source_hashes_verified=len(sources), paired_rows=1440, four_way_observations=5760,
          all_resamples_defined=all(r['undefined_resamples']==0 for r in all_entries),
          output=output.relative_to(ROOT).as_posix(), ci_json_sha256=sha(output/'ci.json'),
          ci_csv_sha256=sha(stage/'ci.csv')))
    print(json.dumps(dict(state='completed', comparisons=48, new_model_calls=0, output=str(output))))


if __name__ == '__main__':
    main()
