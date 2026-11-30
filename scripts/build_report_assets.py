"""Render verified saved metrics/CIs and deterministic qualitative cases; no model calls.

Public aggregate assets: reports/stage1/v34/<version>.
Private image/raw-answer casebook: results/report_assets/<version>.
Existing versions are never overwritten. Requires requirements-report.txt.
"""
import argparse
import base64
import csv
from datetime import datetime, timezone
import hashlib
from html import escape
import io
import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
DATASETS = ('repope', 'vsr', 'tallyqa', 'oxford_pet')
MODELS = ('qwen', 'gemma')
NAMES = dict(repope='RePOPE', vsr='VSR', tallyqa='TallyQA', oxford_pet='Oxford Pet', tallyqa_117='TallyQA 117')
GROUPS = tuple((m, c) for c in ('A', 'B') for m in MODELS)
MANIFEST = 'data/main/adjudicated_confirmed_v1/main_reviewed.csv'
SELECTION_POLICY = (
    '24 ordered diagnostic slots; 16 primary-A within-model/task slots for EN-correct/VI-wrong '
    'and EN-wrong/VI-correct, plus 8 explicitly named diagnostic/control slots. '
    'Choose unused sample IDs in SHA256("42|" + sample_id) order. '
    'Record empty slots rather than substitute a different predicate. '
    'Each selected sample shows all eight model/condition/language cells. '
    'Purposeful qualitative examples, not a random sample or frequency estimator; '
    'computed correctness uses frozen GT and does not constitute new human visual QA.'
)


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read(path):
    return json.loads(path.read_text(encoding='utf-8'))


def write(path, obj):
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def read_csv(path):
    with path.open(encoding='utf-8-sig', newline='') as f:
        return list(csv.DictReader(f))


def save_csv(path, rows):
    with path.open('w', encoding='utf-8-sig', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)


def normalize_cell(r, source, parse_response):
    """Type-check exported labels, then independently reparse the actual raw response."""
    if r['valid'] not in ('True', 'False'):
        raise ValueError('Unrecognized validity flag')
    truth = json.loads(source['ground_truth'])
    serialized_truth = int(r['ground_truth']) if source['task'] == 'counting' else r['ground_truth']
    assert type(truth) is type(serialized_truth) and truth == serialized_truth
    assert r['task'] == source['task'] and r['image_sha256'] == source['image_sha256']
    valid = r['valid'] == 'True'
    pred = None
    if r['status'] == 'success':
        result = parse_response(r['raw_response'], r['task'])
        assert valid == (result.status == 'valid')
        if valid:
            pred = int(r['parsed_prediction']) if r['task'] == 'counting' else r['parsed_prediction']
            assert type(pred) is type(result.prediction) and pred == result.prediction
        else:
            assert r['parsed_prediction'] == '' and result.prediction is None
    else:
        assert r['status'] == 'failed' and not valid and r['parsed_prediction'] == ''
    return {**r, 'valid': valid, 'parsed_prediction': pred, 'ground_truth': truth,
            'correct': valid and type(pred) is type(truth) and pred == truth}


def index_cells(rows):
    lookup = {}
    for row in rows:
        key = (row['model'], row['condition'], row['sample_id'], row['language'])
        if key in lookup:
            raise ValueError(f'Duplicate experimental cell: {key}')
        lookup[key] = row
    return lookup


def select_cases(sources, cells):
    """Fixed categorical coverage + deterministic tie-breaking, without editing data."""
    def cell(sid, model, cond, lang): return cells[model, cond, sid, lang]
    slots = []
    for model in MODELS:
        for ds in DATASETS:
            for direction in ('EN_correct_VI_wrong', 'EN_wrong_VI_correct'):
                def predicate(sid, m=model, d=ds, direction=direction):
                    en, vi = cell(sid, m, 'A', 'en'), cell(sid, m, 'A', 'vi')
                    return (sources[sid]['source_dataset'] == d and en['valid'] and vi['valid'] and
                            ((en['correct'] and not vi['correct']) if direction == 'EN_correct_VI_wrong'
                             else (not en['correct'] and vi['correct'])))
                slots.append((f'A_{model}_{ds}_{direction}', predicate))
    for name, model, target in (
        ('Gemma_VI_format_recovered_correct', 'gemma', True),
        ('Gemma_VI_format_recovered_wrong', 'gemma', False),
        ('Qwen_VI_negative_recovered_correct', 'qwen', True),
        ('Qwen_VI_negative_recovered_wrong', 'qwen', False),
    ):
        def predicate(sid, m=model, target=target):
            a, b = cell(sid, m, 'A', 'vi'), cell(sid, m, 'B', 'vi')
            return (sources[sid]['source_dataset'] == 'tallyqa' and not a['valid'] and b['valid']
                    and b['correct'] == target and (m != 'qwen' or a['raw_response'] in ('-1', '-2')))
        slots.append((name, predicate))
    slots.append(('Gemma_B_VSR_both_TRUE_both_wrong', lambda sid:
        sources[sid]['source_dataset'] == 'vsr' and all(
            cell(sid, 'gemma', 'B', l)['valid'] and not cell(sid, 'gemma', 'B', l)['correct']
            and cell(sid, 'gemma', 'B', l)['parsed_prediction'] == 'yes' for l in ('en', 'vi'))))
    for model, improve in (('qwen', True), ('qwen', False), ('gemma', False)):
        def predicate(sid, m=model, improve=improve):
            a, b = cell(sid, m, 'A', 'vi'), cell(sid, m, 'B', 'vi')
            return (sources[sid]['source_dataset'] == 'repope' and a['valid'] and b['valid']
                    and a['correct'] != b['correct'] and b['correct'] == improve)
        slots.append((f'{model}_RePOPE_VI_A_to_B_' + ('improvement' if improve else 'regression'), predicate))
    ordered = sorted(sources, key=lambda s: hashlib.sha256(('42|' + s).encode()).hexdigest())
    used, selected, audit = set(), [], []
    for label, predicate in slots:
        eligible = [s for s in ordered if predicate(s)]
        available = [s for s in eligible if s not in used]
        chosen = available[0] if available else None
        audit.append(dict(criterion=label, eligible=len(eligible), unused_eligible=len(available), selected=chosen))
        if chosen:
            selected.append(dict(sample_id=chosen, selection_criterion=label))
            used.add(chosen)
    return selected, audit


def load_inputs():
    sys.path.insert(0, str(ROOT / 'exports/qwen_en_runtime_v2/src'))
    from vlmbench.parse import parse_response
    from vlmbench.reviews import canonical_hash
    metrics_path = ROOT / read(ROOT / 'results/analysis/conditions_ab_v1/latest.json')['directory'] / 'metrics.json'
    folder = metrics_path.parent
    metrics = read(metrics_path)
    ci_path = ROOT / 'results/analysis/condition_ci_v1/ci.json'
    ci = read(ci_path)
    ci_receipt = read(ROOT / 'reports/stage1/v33/verification.json')
    assert sha(ci_path) == ci_receipt['ci_json_sha256']
    protected = dict(ci['input_sha256'])
    protected[ci_path.relative_to(ROOT).as_posix()] = sha(ci_path)
    protected[MANIFEST] = ci['manifest_sha256']
    for name in ('task_language_metrics.csv', 'paired_en_vi.csv', 'condition_changes.csv'):
        p = folder / name; protected[p.relative_to(ROOT).as_posix()] = sha(p)
    for rel, expected in protected.items():
        assert sha(ROOT / rel) == expected, f'Input checksum mismatch: {rel}'
    sources = {s['sample_id']: s for s in read_csv(ROOT / MANIFEST)}
    assert len(sources) == 1000 and all(s['qa_status'] == s['translation_status'] == 'approved' for s in sources.values())
    rows = [normalize_cell(r, sources[r['sample_id']], parse_response) for r in read_csv(folder / 'observed_cells.csv')]
    cells = index_cells(rows)
    assert len(cells) == 8000
    assert all((m, c, sid, lang) in cells for m, c in GROUPS for sid in sources for lang in ('en', 'vi'))
    raw_lookup = {}
    for run in metrics['source_runs']:
        assert sha(ROOT / run['path']) == run['sha256']
        meta = read(ROOT / run['metadata_path'])
        assert canonical_hash(meta.get('identity', {})) == run['identity_sha256']
        protected[run['metadata_path']] = sha(ROOT / run['metadata_path'])
        for line, text in enumerate((ROOT / run['path']).read_text(encoding='utf-8').splitlines(), 1):
            if not text.strip(): continue
            r = json.loads(text)
            if r.get('phase') == 'baseline_replication': continue
            key = (run['model'], run['condition'], r['sample_id'], r['language'])
            assert key not in raw_lookup
            raw_lookup[key] = (r, run['path'], line)
    assert set(cells) == set(raw_lookup)
    for key, row in cells.items():
        raw, path, line = raw_lookup[key]
        assert raw['raw_response'] == row['raw_response'] and raw['valid'] == row['valid']
        assert raw['parsed_prediction'] == row['parsed_prediction'] and raw['ground_truth'] == row['ground_truth']
        assert raw['prompt_hash'] == row['prompt_hash']
        assert hashlib.sha256(raw['prompt_text'].encode('utf-8')).hexdigest() == row['prompt_hash']
        assert (raw.get('cell_id') or raw.get('baseline_cell_id')) == row['source_cell_id']
        assert (raw.get('protocol_hash') or raw.get('diagnostic_protocol_hash')) == row['protocol_hash']
        row.update(source_path=path, source_line=line, prompt_text=raw['prompt_text'],
                   generated_token_count=raw.get('generation_trace', {}).get('generated_token_count'),
                   max_new_tokens=raw.get('max_new_tokens', raw.get('generation_config', {}).get('max_new_tokens')))
    # Validate the aggregate table against observed cells, without new model/evaluator runs.
    for model, cond in GROUPS:
        for ds in DATASETS:
            for lang in ('en', 'vi'):
                subset = [cells[model, cond, sid, lang] for sid, s in sources.items() if s['source_dataset'] == ds]
                score = metrics['results'][model + '_' + cond]['tasks'][ds]['languages'][lang]
                assert len(subset) == score['expected']
                assert sum(r['valid'] for r in subset) == score['valid']
                assert sum(r['correct'] for r in subset) == score['correct']
    for ds in DATASETS:
        for model, cond in GROUPS:
            estimate = 100 * (metrics['results'][model+'_'+cond]['tasks'][ds]['languages']['vi']['accuracy'] -
                              metrics['results'][model+'_'+cond]['tasks'][ds]['languages']['en']['accuracy'])
            interval = next(r for r in ci['results'] if (r['model'],r['condition'],r['dataset'],r['metric']) ==
                            (model,cond,ds,'delta_accuracy_pp'))
            assert abs(estimate - interval['estimate_pp']) < 1e-9
    # Protect all main images, review proofs, receipts, prompts and frozen configs during rendering.
    for s in sources.values():
        assert sha(ROOT / s['image_path']) == s['image_sha256']
        protected[s['image_path']] = s['image_sha256']
    for directory in ('data/main', 'data/reviews', 'data/freezes'):
        for p in (ROOT / directory).rglob('*'):
            if p.is_file(): protected[p.relative_to(ROOT).as_posix()] = sha(p)
    for pattern in ('baseline*.yaml', 'prompts*.yaml'):
        for p in (ROOT / 'configs').glob(pattern): protected[p.relative_to(ROOT).as_posix()] = sha(p)
    return metrics, ci, sources, cells, protected, folder


def make_tables(out, metrics, ci, folder):
    # Preserve machine-readable full precision; presentation rounding happens only in labels.
    for name in ('task_language_metrics.csv', 'paired_en_vi.csv', 'condition_changes.csv'):
        (out / name).write_bytes((folder / name).read_bytes())
    save_csv(out / 'paired_ci.csv', [{k: r[k] for k in ('model','condition','dataset','metric','estimate_pp',
        'lower_pp','upper_pp','n_rows','n_image_clusters','pointwise_interval_excludes_zero')} for r in ci['results']])
    binary, tally = [], []
    for model, cond in GROUPS:
        group = metrics['results'][model + '_' + cond]
        for lang in ('en', 'vi'):
            for ds in ('repope', 'vsr'):
                s = group['tasks'][ds]['languages'][lang]; b = s['binary_valid_only']
                binary.append(dict(model=model, condition=cond, dataset=ds, language=lang,
                    valid=s['valid'], expected=s['expected'], FP=b['fp'], negatives=b['fp']+b['tn'],
                    FPR_pct=100*b['fpr'], FN=b['fn'], positives=b['tp']+b['fn'], FNR_pct=100*b['fnr'],
                    yes_count=b['tp']+b['fp'], yes_rate_pct=100*b['yes_rate_valid']))
            for ds, score in (('tallyqa_120', group['tasks']['tallyqa']), ('tallyqa_117', group['tallyqa_sensitivity_117'])):
                s = score['languages'][lang]
                tally.append(dict(model=model, condition=cond, subset=ds, language=lang, expected=s['expected'],
                    valid=s['valid'], invalid=s['invalid'], coverage_pct=100*s['valid_rate'], correct=s['correct'],
                    accuracy_all_pct=100*s['accuracy'], accuracy_valid_pct=100*s['accuracy_valid_only'],
                    MAE_valid=s['mae_valid_only']))
    save_csv(out / 'binary_response_bias.csv', binary)
    save_csv(out / 'tallyqa_120_117.csv', tally)
    return binary


def make_figures(out, metrics, ci):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    import numpy as np
    matplotlib.rcParams.update({'font.family':'DejaVu Sans','font.size':10,'axes.spines.top':False,
        'axes.spines.right':False,'svg.fonttype':'none','pdf.fonttype':42,'savefig.dpi':200})
    colors = dict(en='#0072B2', vi='#D55E00', qwen='#0072B2', gemma='#009E73')
    captions = {}
    def save(fig, name, caption, bottom=.14):
        fig.tight_layout(rect=(0,bottom,1,.94))
        fig.text(.03,.025,caption,fontsize=9,va='bottom',ha='left')
        for ext in ('png','svg','pdf'): fig.savefig(out / (name+'.'+ext),facecolor='white')
        plt.close(fig); captions[name] = caption
    x = np.arange(4)
    fig, axes = plt.subplots(2,2,figsize=(12,8),sharey=True)
    fig.suptitle('Accuracy by task and language | A primary, B post-hoc',fontsize=15)
    for ax,(model,cond) in zip(axes.flat,GROUPS):
        for offset,lang in ((-.18,'en'),(.18,'vi')):
            vals=[100*metrics['results'][model+'_'+cond]['tasks'][ds]['languages'][lang]['accuracy'] for ds in DATASETS]
            bars=ax.bar(x+offset,vals,.34,color=colors[lang],label=lang.upper())
            ax.bar_label(bars,fmt='%.1f',fontsize=8,padding=2)
        ax.set(xticks=x,xticklabels=[NAMES[d] for d in DATASETS],ylim=(0,107),ylabel='Correct / expected (%)',
               title=f'{model.title()} | Condition {cond} '+('(primary)' if cond=='A' else '(post-hoc)'))
        ax.legend(frameon=False,ncol=2,loc='lower right'); ax.grid(axis='y',alpha=.18); ax.set_axisbelow(True)
    save(fig,'01_accuracy', 'n = 600 / 120 / 120 / 160 per language. Invalid outputs score 0; bars have no individual-accuracy CIs.\n'
         'Gemma A TallyQA VI: 117/120 invalid. B changes instructions AND token budget (8 to 32); it does not replace A.')
    fig,axes=plt.subplots(1,2,figsize=(13,7.5),sharex=True)
    fig.suptitle('Paired language gaps | VI minus EN',fontsize=15)
    for ax,cond in zip(axes,('A','B')):
        for j,ds in enumerate(DATASETS):
            for model,offset,marker in (('qwen',-.13,'o'),('gemma',.13,'s')):
                r=next(r for r in ci['results'] if (r['condition'],r['model'],r['dataset'],r['metric']) ==
                       (cond,model,ds,'delta_accuracy_pp'))
                ax.errorbar(r['estimate_pp'],j+offset,xerr=[[r['estimate_pp']-r['lower_pp']],
                    [r['upper_pp']-r['estimate_pp']]],fmt=marker,color=colors[model],capsize=4,
                    label=model.title() if j==0 else None)
                ax.text(19,j+offset,f"{r['estimate_pp']:+.2f}",va='center',ha='right',fontsize=9,color=colors[model])
        ax.set(yticks=range(4),yticklabels=[NAMES[d] for d in DATASETS],xlim=(-59,21),ylim=(3.6,-.6),
               xlabel='Accuracy difference (percentage points)',title='A: primary baseline' if cond=='A' else 'B: post-hoc diagnostic')
        ax.axvline(0,color='#555',lw=1,ls='--'); ax.grid(axis='x',alpha=.15); ax.legend(frameon=False,loc='upper left')
    save(fig,'02_paired_accuracy_ci', 'Pointwise 95% percentile image-cluster bootstrap: 5,000 resamples, seed 42; all expected pairs, invalid = incorrect.\n'
         'No multiplicity adjustment or equivalence test. These are EN-VI gap CIs, NOT B-A or model-effect CIs.\n'
         'Gemma A TallyQA gap includes the effect of format failures (VI 117 invalid).',bottom=.17)
    fig,axes=plt.subplots(1,3,figsize=(13,5.5))
    fig.suptitle('RePOPE | hallucination, misses and answer tendency',fontsize=14)
    labels=[f'{m.title()} {c}' for m,c in GROUPS]
    for ax,(key,title,denom) in zip(axes,(('fpr','False-positive rate','306 negatives'),('fnr','False-negative rate','294 positives'),
                                          ('yes_rate_valid','Yes answer rate','600 valid'))):
        for offset,lang in ((-.18,'en'),(.18,'vi')):
            vals=[100*metrics['results'][m+'_'+c]['tasks']['repope']['languages'][lang]['binary_valid_only'][key] for m,c in GROUPS]
            bars=ax.bar(x+offset,vals,.34,label=lang.upper(),color=colors[lang]);ax.bar_label(bars,fmt='%.1f',fontsize=8,padding=2)
        ax.set(xticks=x,xticklabels=labels,ylim=(0,65),ylabel='Percent',title=f'{title}\n({denom} / language)')
        ax.tick_params(axis='x',rotation=20);ax.legend(frameon=False,ncol=2);ax.grid(axis='y',alpha=.15);ax.set_axisbelow(True)
    save(fig,'03_repope_response_bias', 'All RePOPE cells valid. A is primary; B is post-hoc. FPR alone does not describe the full answer tendency.\n'
         'All four paired VI-EN FPR CIs include 0; this does not establish equivalence. No cross-model significance claim.')
    fig,axes=plt.subplots(1,2,figsize=(12,5.8),gridspec_kw={'width_ratios':[1,1.6]})
    fig.suptitle('Format compliance and answer bias are distinct',fontsize=14)
    ax=axes[0]
    for offset,lang in ((-.18,'en'),(.18,'vi')):
        vals=[100*metrics['results'][m+'_'+c]['tasks']['tallyqa']['languages'][lang]['invalid']/120 for m,c in GROUPS]
        bars=ax.bar(x+offset,vals,.34,label=lang.upper(),color=colors[lang]);ax.bar_label(bars,fmt='%.1f',fontsize=8,padding=2)
    ax.set(xticks=x,xticklabels=labels,ylim=(0,112),ylabel='Invalid / 120 (%)',title='TallyQA invalid rate')
    ax.tick_params(axis='x',rotation=20);ax.legend(frameon=False,ncol=2)
    ax=axes[1]
    for offset,lang in ((-.18,'en'),(.18,'vi')):
        vals=[100*metrics['results']['gemma_'+c]['tasks']['vsr']['languages'][lang]['binary_valid_only']['yes_rate_valid'] for c in ('A','B')]
        bars=ax.bar(np.arange(2)+offset,vals,.34,label=lang.upper(),color=colors[lang]);ax.bar_label(bars,fmt='%.1f',fontsize=9,padding=2)
    ax.axhline(50,color='#555',ls='--',lw=1,label='GT TRUE: 60/120')
    ax.set(xticks=[0,1],xticklabels=['Gemma A (primary)','Gemma B (post-hoc)'],ylim=(0,112),
           ylabel='TRUE / valid (%)',title='Gemma VSR answer distribution');ax.legend(frameon=False,loc='lower left')
    save(fig,'04_format_and_bias', 'Gemma B VSR VI: 114/120 TRUE answers (95%), accuracy 60/120 (50%). All VSR responses are valid.\n'
         'Better format compliance or language agreement does not by itself imply better visual correctness.')
    fig,ax=plt.subplots(figsize=(10,5))
    selected=[r for r in ci['results'] if r['metric']=='delta_fpr_pp']
    for j,r in enumerate(selected):
        ax.errorbar(r['estimate_pp'],j,xerr=[[r['estimate_pp']-r['lower_pp']],[r['upper_pp']-r['estimate_pp']]],
                    fmt='o' if r['model']=='qwen' else 's',color=colors[r['model']],capsize=5)
        ax.text(6.8,j-.23,f"{r['estimate_pp']:+.2f} [{r['lower_pp']:.2f}, {r['upper_pp']:.2f}]",va='center',ha='right',fontsize=9)
    ax.set(yticks=range(4),yticklabels=[f"{r['model'].title()} {r['condition']}" for r in selected],
           xlim=(-6.5,7.2),ylim=(3.6,-.6),xlabel='FPR difference: VI minus EN (percentage points)')
    ax.axvline(0,color='#555',ls='--');ax.grid(axis='x',alpha=.15);fig.suptitle('RQ1 | paired RePOPE FPR gaps',fontsize=14)
    save(fig,'05_repope_fpr_ci','Pointwise 95% percentile image-cluster bootstrap, 5,000 resamples, seed 42; 306 negative rows / 257 images.\n'
         'All intervals include 0. No equivalence conclusion. A primary; B post-hoc; no B-A or cross-model effect CI.',bottom=.2)
    write(out / 'captions.json', captions)


STYLE = '''body{font:16px/1.55 system-ui,sans-serif;max-width:1280px;margin:32px auto;padding:0 20px;color:#172b3a;background:#fafbfd}
h1,h2,h3{line-height:1.2}a{color:#005b91}section{background:white;padding:22px;margin:24px 0;border:1px solid #d8e0e8;border-radius:8px}
table{border-collapse:collapse;width:100%;font-size:14px}th,td{border:1px solid #ccd4dc;padding:8px;text-align:left;vertical-align:top}
th{background:#edf2f6}pre{white-space:pre-wrap;overflow-wrap:anywhere;font:14px/1.5 monospace;margin:0}.ok{color:#096b4e}.bad{color:#a83323}
.image{max-width:100%;max-height:560px;object-fit:contain}.cols{display:grid;grid-template-columns:1fr 1.4fr;gap:24px}
.notice{background:#fff4da;padding:16px;border-left:5px solid #ba7b00}.small{font-size:13px;overflow-wrap:anywhere}figure img{width:100%}
@media(max-width:800px){.cols{display:block}table{display:block;overflow:auto}}'''


def make_casebook(out, selected, audit, sources, cells):
    from PIL import Image, ImageOps, ImageDraw
    cards, exported, tiles = [], [], []
    def esc(v): return escape(str(v))
    for number, entry in enumerate(selected, 1):
        sid=entry['sample_id']; source=sources[sid]; metadata=json.loads(source['metadata'])
        image_path=ROOT/source['image_path']
        with Image.open(image_path) as img:
            original=img.size; preview=img.convert('RGB'); preview.thumbnail((720,560), Image.Resampling.LANCZOS)
            buf=io.BytesIO();preview.save(buf,format='JPEG',quality=88)
            tile=Image.new('RGB',(320,275),'white')
            small=ImageOps.contain(img.convert('RGB'),(310,225));tile.paste(small,((320-small.width)//2,0))
            draw=ImageDraw.Draw(tile);draw.text((5,230),f'{number:02d} {source["source_dataset"]}',fill='black')
            draw.text((5,248),sid[-16:],fill='black');tiles.append(tile)
        answers=[cells[m,c,sid,l] for m,c in GROUPS for l in ('en','vi')]
        exported.append(dict(**entry, source=source, original_size_wh=list(original),
            preview_size_wh=list(preview.size), observations=answers, visual_cause='NOT_HUMAN_ADJUDICATED'))
        rows=[]
        for r in answers:
            status='correct' if r['correct'] else 'wrong' if r['valid'] else 'invalid/failed'
            detail=esc(r['invalid_reason'] or 'OK')
            rows.append(f'<tr><td>{esc(r["model"])} {r["condition"]}<br>{r["language"].upper()}</td>'
                f'<td><pre>{esc(r["raw_response"])}</pre></td><td>{esc(r["parsed_prediction"])}<br>'
                f'<b class="{"ok" if r["correct"] else "bad"}">{status}</b><br>{detail}</td>'
                f'<td>{esc(r["generated_token_count"])} / {esc(r["max_new_tokens"])} tokens</td>'
                f'<td class="small">{esc(r["source_path"])}:{r["source_line"]}<br>cell {esc(r["source_cell_id"])}'
                f'<details><summary>Prompt / provenance</summary><pre>{esc(r["prompt_text"])}</pre>'
                f'<p>prompt SHA: {esc(r["prompt_hash"])}<br>protocol: {esc(r["protocol_hash"])}</p></details></td></tr>')
        label=json.loads(source['ground_truth'])
        if source['source_dataset']=='oxford_pet': label=f'{label}: {metadata["candidate_labels"][label]}'
        note=('Pet: dịch/chất lượng ảnh đã được kiểm; nhãn giống kế thừa official source, không phải human breed identification.'
              if source['source_dataset']=='oxford_pet' else 'GT là nhãn bản cuối đã được nhóm duyệt; không sửa nhãn từ đầu ra mô hình.')
        cards.append(f'<section id="{sid}"><h2>{number:02d}. {esc(NAMES[source["source_dataset"]])} — {esc(sid)}</h2>'
            f'<p><b>Tiêu chí chọn:</b> {esc(entry["selection_criterion"])}</p><div class="cols"><div>'
            f'<a href="{esc(image_path.as_uri())}"><img class="image" alt="{esc(sid)}" src="data:image/jpeg;base64,{base64.b64encode(buf.getvalue()).decode()}"></a>'
            f'<p class="small">Nguồn {original[0]}×{original[1]}; preview {preview.width}×{preview.height}. Click mở ảnh gốc trên máy này. '
            f'Preview chỉ phục vụ đọc case, không phải ảnh đã đưa vào VLM.</p></div><div>'
            f'<p><b>EN:</b> {esc(source["question_en"])}</p><p><b>VI:</b> {esc(source["question_vi"])}</p>'
            f'<p><b>GT:</b> {esc(label)}</p><p>{note}</p><p class="small">{esc(source["image_path"])}<br>'
            f'SHA256: {esc(source["image_sha256"])}<br>GT source: {esc(source["ground_truth_source"])}</p>'
            '<p class="notice">Mẫu phân tích định tính được chọn tự động. Người viết report cần kiểm ảnh và ngữ cảnh trước khi '
            'gán nguyên nhân; các con số/đúng sai dưới đây đối chiếu frozen GT. Không có thao tác sửa hoặc duyệt dữ liệu.</p>'
            '</div></div><table><thead><tr><th>Model / language</th><th>Raw response</th><th>Parsed / score</th>'
            '<th>Generated / budget</th><th>Source (line 1-based)</th></tr></thead><tbody>'+''.join(rows)+'</tbody></table></section>')
    intro=f'''<!doctype html><html lang="vi"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
    <title>EN–VI failure casebook — private</title><style>{STYLE}</style><body><h1>Failure casebook — nội bộ</h1>
    <p>{len(selected)} mẫu / {len(selected)*8} outputs thật; toàn bộ tám câu trả lời A/B × Qwen/Gemma × EN/VI cho mỗi mẫu.</p>
    <p class="notice">Ảnh và raw responses trong file này thuộc bộ dữ liệu nội bộ; không đưa file lên public GitHub.
    Condition A = primary / 8 tokens. Condition B = post-hoc / prompt mới + 32 tokens.
    Cả hai đều dùng preprocessing Option B đã frozen; hai chữ B này chỉ hai khái niệm khác nhau.</p>
    <p>{escape(SELECTION_POLICY)}</p><p><a href="cases.json">JSON có provenance</a> · <a href="selection_audit.json">Tiêu chí và các slot không có mẫu</a></p>
    <nav>{' · '.join(f'<a href="#{r["sample_id"]}">{i:02d} {sources[r["sample_id"]]["source_dataset"]}</a>' for i,r in enumerate(selected,1))}</nav>'''
    (out/'index.html').write_text(intro+''.join(cards)+'</body></html>',encoding='utf-8')
    write(out/'cases.json',exported);write(out/'selection_audit.json',dict(policy=SELECTION_POLICY,slots=audit))
    sheet=Image.new('RGB',(320*4,275*((len(tiles)+3)//4)), '#e4e9ee')
    for i,tile in enumerate(tiles):sheet.paste(tile,((i%4)*320,(i//4)*275))
    sheet.save(out/'contact_sheet.jpg',quality=90)


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--version',default='v1');args=parser.parse_args(argv)
    if not re.fullmatch(r'[A-Za-z0-9_-]{1,40}',args.version):parser.error('Use a simple version name')
    public=ROOT/'reports/stage1/v34'/args.version;private=ROOT/'results/report_assets'/args.version
    if public.exists() or private.exists():raise FileExistsError('Keep historical outputs; choose a new --version')
    metrics,ci,sources,cells,protected,folder=load_inputs()
    selected,audit=select_cases(sources,cells)
    for path in (public/'tables',public/'figures',private):path.mkdir(parents=True)
    make_tables(public/'tables',metrics,ci,folder);make_figures(public/'figures',metrics,ci)
    make_casebook(private,selected,audit,sources,cells)
    captions=read(public/'figures/captions.json')
    figures=''.join(f'<section><h2>{escape(name)}</h2><figure><img src="figures/{name}.svg" alt="{escape(name)}">'
        f'<figcaption>{escape(caption)}</figcaption></figure><p><a href="figures/{name}.png">PNG</a> · '
        f'<a href="figures/{name}.pdf">PDF</a> · <a href="figures/{name}.svg">SVG</a></p></section>' for name,caption in captions.items())
    links=''.join(f'<li><a href="tables/{p.name}">{p.name}</a></li>' for p in sorted((public/'tables').glob('*.csv')))
    (public/'index.html').write_text(f'<!doctype html><html lang="vi"><meta charset="utf-8"><title>Report assets</title>'
        f'<style>{STYLE}</style><body><h1>EN–VI VLM — bảng và biểu đồ</h1><p>8.000 outputs đã lưu; 0 model calls mới. '
        'A: baseline chính. B: diagnostic hậu nghiệm, đổi cả prompt và token budget. Không có CI cho B−A hoặc Qwen−Gemma.</p>'
        '<p>Accuracy tính trên toàn expected, invalid = sai. MAE và disagreement cần đọc cùng coverage. '
        'CI95% pointwise: image-cluster bootstrap, 5.000 resamples, seed42; chưa điều chỉnh multiple comparisons.</p>'
        f'<h2>Bảng số liệu — full precision</h2><ul>{links}</ul>'+figures+'</body></html>',encoding='utf-8')
    assert all(sha(ROOT/p)==expected for p,expected in protected.items()),'Protected inputs changed'
    import matplotlib, PIL, numpy
    write(public/'provenance.json',dict(at_utc=datetime.now(timezone.utc).isoformat(),new_model_calls=0,
        analytic_cells=len(cells),primary_A_cells=4000,posthoc_B_cells=4000,selected_cases=len(selected),
        selected_case_cells=8*len(selected),requested_case_slots=len(audit),unfilled_slots=[s for s in audit if not s['selected']],
        source_sha256=protected,all_protected_unchanged=True,selection_policy=SELECTION_POLICY,
        private_casebook=private.relative_to(ROOT).as_posix()+'/index.html',runner_sha256=sha(Path(__file__)),
        rendering_environment=dict(python=sys.version,matplotlib=matplotlib.__version__,Pillow=PIL.__version__,numpy=numpy.__version__),
        gates=dict(M1='DONE',M2='DONE',M3='Not retroactively passed: historical Gemma smoke 13/16 valid'),
        limitations=['Purposeful cases are not representative frequency estimates','Visual causes need human interpretation',
            'B is a joint instruction/budget diagnostic','No B-A or model-effect CI','No inference, relabel, freeze or QA updates']))
    outputs={p.relative_to(ROOT).as_posix():sha(p) for root in (public,private) for p in root.rglob('*') if p.is_file()}
    write(public/'artifact_checksums.json',outputs)
    print(json.dumps(dict(status='BUILT',public=str(public),private=str(private),selected=len(selected),
        slots=len(audit),unfilled=[s['criterion'] for s in audit if not s['selected']],protected=len(protected),new_model_calls=0)))


if __name__=='__main__':main()
