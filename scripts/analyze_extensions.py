"""Reproduce the approved CPU improvements from final reviewed data and saved A/B outputs."""
import argparse
import csv
import hashlib
import html
import json
from collections import Counter, defaultdict
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
from vlmbench.analysis_extensions import binary_metrics, counting_metrics, paired_binary
from vlmbench.parse import parse_response

MANIFEST = 'data/main/adjudicated_confirmed_v1/main_reviewed.csv'
MANIFEST_SHA = '15a4e887599a43c22e5417a45fca0fd214b7af5c466c06f77d5e3cd9dd8a8400'


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read(path):
    return json.loads(path.read_text(encoding='utf-8'))


def write(path, data):
    path.write_text(json.dumps(data,ensure_ascii=False,indent=2,allow_nan=False)+'\n',encoding='utf-8')


def csv_write(path, rows):
    if not rows:
        return
    with path.open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)


def load_inputs(root):
    protected=read(root/'reports/stage1/v34/v2/provenance.json')['source_sha256']
    for path, digest in protected.items():
        if sha(root/path)!=digest:
            raise ValueError('Protected input changed: '+path)
    if sha(root/MANIFEST)!=MANIFEST_SHA:
        raise ValueError('Final manifest differs')
    rows=list(csv.DictReader((root/MANIFEST).open(encoding='utf-8-sig')))
    for r in rows:
        r['metadata']=json.loads(r['metadata']);r['ground_truth']=json.loads(r['ground_truth'])
        if r['qa_status']!='approved' or r['translation_status']!='approved':
            raise ValueError('Unapproved final row')
    latest=read(root/'results/analysis/conditions_ab_v1/latest.json')
    path=root/latest['directory']/'observed_cells.csv'
    cells=list(csv.DictReader(path.open(encoding='utf-8-sig')))
    if len(cells)!=8000 or len({(c['model'],c['condition'],c['sample_id'],c['language']) for c in cells})!=8000:
        raise ValueError('Expected unique 8000-cell grid')
    byid={r['sample_id']:r for r in rows}
    for c in cells:
        r=byid[c['sample_id']]
        if c['image_sha256']!=r['image_sha256'] or c['task']!=r['task'] or c['ground_truth']!=str(r['ground_truth']):
            raise ValueError('Export/manifest mismatch')
        p=parse_response(c['raw_response'],c['task'])
        if (c['valid']=='True')!=(p.status=='valid') or c['parsed_prediction']!=('' if p.prediction is None else str(p.prediction)):
            raise ValueError('Saved parser mismatch')
        c.update(valid=p.status=='valid',parsed_prediction=p.prediction,ground_truth=r['ground_truth'],
                 dataset=r['source_dataset'],category=r['category'])
    return rows,cells,{**protected,MANIFEST:MANIFEST_SHA,path.relative_to(root).as_posix():sha(path)}


def analyze(rows,cells,revisions):
    byid={r['sample_id']:r for r in rows}
    rewritten={r['sample_id'] for r in revisions['records']}
    if len(rewritten)!=3 or not rewritten<=set(byid):
        raise ValueError('Expected three known rewritten QA IDs')
    repo=[r for r in rows if r['source_dataset']=='repope']
    for r in repo:
        obj=r['metadata']['translation_draft']['object_en']
        m=re.fullmatch(r'Is there (?:a|an) (.+) in the image\?',r['question_en'])
        if not m or m.group(1)!=obj:
            raise ValueError('Unverified object mapping')
    def obj(r):return r['metadata']['translation_draft']['object_en']
    constants=[]
    for dataset,label,policy in [('repope','no','always NO'),('vsr','yes','always TRUE'),('tallyqa',1,'always 1'),('oxford_pet',None,'uniform random expected, eight classes')]:
        rr=[r for r in rows if r['source_dataset']==dataset]
        n=sum(r['ground_truth']==label for r in rr) if label is not None else None
        constants.append(dict(dataset=dataset,reference=policy,expected=len(rr),correct=n,accuracy=n/len(rr) if n is not None else 1/8,
                              interpretation='Descriptive selected-frame reference; random accuracy is an expectation, not measured generations.'))
    binary=[];subgroups=[];paired=[];sensitivity=[];objects=[];tally=[];coverage=[]
    for model in ['qwen','gemma']:
        for condition in ['A','B']:
            cc=[c for c in cells if c['model']==model and c['condition']==condition]
            for dataset in ['repope','vsr']:
                for lang in ['en','vi']:
                    binary.append(dict(model=model,condition=condition,dataset=dataset,language=lang,
                                       **binary_metrics([c for c in cc if c['dataset']==dataset and c['language']==lang])))
            for category in ['random','popular','adversarial']:
                selected={lang:[c for c in cc if c['dataset']=='repope' and c['category']==category and c['language']==lang] for lang in ['en','vi']}
                for lang in ['en','vi']:
                    subgroups.append(dict(model=model,condition=condition,category=category,language=lang,**binary_metrics(selected[lang])))
                paired.append(dict(model=model,condition=condition,category=category,**paired_binary(selected['en'],selected['vi'])))
            for scope in ['full120','unrewritten117']:
                for lang in ['en','vi']:
                    selected=[c for c in cc if c['dataset']=='tallyqa' and c['language']==lang and (scope=='full120' or c['sample_id'] not in rewritten)]
                    coverage.append(dict(model=model,condition=condition,scope=scope,language=lang,**counting_metrics(selected)))
            for category in ['simple','complex']:
                for lang in ['en','vi']:
                    selected=[c for c in cc if c['dataset']=='tallyqa' and c['language']==lang and c['sample_id'] not in rewritten and c['category']==category]
                    if any(('simple' if byid[c['sample_id']]['metadata']['issimple'] else 'complex')!=category for c in selected):
                        raise ValueError('Unrewritten category does not match source complexity')
                    tally.append(dict(model=model,condition=condition,scope='unrewritten117',category=category,language=lang,**counting_metrics(selected)))
            if model=='qwen':
                for scope in ['full600','excluding_person496']:
                    selected={lang:[c for c in cc if c['dataset']=='repope' and c['language']==lang and (scope=='full600' or obj(byid[c['sample_id']])!='person')] for lang in ['en','vi']}
                    pm=paired_binary(selected['en'],selected['vi'])
                    for lang in ['en','vi']:
                        sensitivity.append(dict(condition=condition,scope=scope,language=lang,**binary_metrics(selected[lang]),**pm))
                for name in sorted({obj(r) for r in repo}):
                    selected={lang:[c for c in cc if c['dataset']=='repope' and c['language']==lang and obj(byid[c['sample_id']])==name] for lang in ['en','vi']}
                    for lang in ['en','vi']:
                        objects.append(dict(condition=condition,object_prompt=name,language=lang,**binary_metrics(selected[lang]),**paired_binary(selected['en'],selected['vi'])))
    review=[]
    for name in ['person','car','chair','dining table','potted plant','skis']:
        groups=defaultdict(list)
        for r in repo:
            if obj(r)==name:groups[(r['question_en'],r['question_vi'])].append(r)
        for (en,vi),rr in sorted(groups.items()):
            review.append(dict(object_prompt=name,question_en=en,question_vi=vi,samples=len(rr),
                               sample_ids=[r['sample_id'] for r in rr],translation_variation=name in ['potted plant','skis'],
                               inherited_english_grammar_issue=name=='skis',
                               semantic_error_status='NOT_CONFIRMED; bounded human review pending',
                               audit_note='Potential scope difference: container versus plant.' if name=='potted plant' else 'Awkward noun phrase; source article/plural disagreement.' if name=='skis' else 'High-frequency prompt: inspect wording and scope; no error asserted.'))
    return dict(constants=constants,binary=binary,repope_subgroups=subgroups,repope_paired=paired,
                qwen_person_sensitivity=sensitivity,qwen_object_prompt=objects,tally117_complexity=tally,tally_coverage=coverage,
                rewritten_ids=sorted(rewritten),translation_review=review,
                high_frequency_prompt_rows=sum(obj(r) in ['person','car','chair','dining table'] for r in repo),
                rewritten=[dict(sample_id=r['sample_id'],source_category=r['original']['category'],final_category=byid[r['sample_id']]['category']) for r in revisions['records']])


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',default='results/analysis/extensions_v1')
    args=parser.parse_args(argv)
    output=(ROOT/args.output).resolve()
    if not output.is_relative_to(ROOT/'results/analysis') or output.exists():
        raise ValueError('Choose a new output under results/analysis; preserve earlier results')
    rows,cells,protected=load_inputs(ROOT)
    revisions=read(ROOT/'data/reviews/tallyqa_revisions_v1/revisions_v2.json')
    data=analyze(rows,cells,revisions)
    output.mkdir(parents=True)
    for key in ['constants','binary','repope_subgroups','repope_paired','qwen_person_sensitivity','qwen_object_prompt','tally117_complexity','tally_coverage']:
        csv_write(output/(key+'.csv'),data[key])
    write(output/'analysis.json',data)
    write(output/'translation_review.json',data['translation_review'])
    review=['<!doctype html><meta charset="utf-8"><title>Bounded translation audit</title><style>body{font:17px Georgia;max-width:1100px;margin:40px auto}td,th{padding:10px;border:1px solid #bbb}table{border-collapse:collapse}</style>',
            '<h1>Bounded translation consistency audit</h1><p>Nine prompt pairs affect 269 samples. This page records wording variation and source grammar; it creates no human approvals, confirmed semantic errors, or changes to frozen inputs.</p><table><tr><th>Object / n</th><th>EN</th><th>VI</th><th>Audit status</th></tr>']
    for r in data['translation_review']:
        review.append('<tr>'+''.join('<td>'+html.escape(str(v))+'</td>' for v in [r['object_prompt']+' / '+str(r['samples']),r['question_en'],r['question_vi'],r['audit_note']])+'</tr>')
    review.append('</table><p>Exact sample IDs: <a href="translation_review.json">JSON inventory</a>. Semantic review remains pending; do not edit frozen questions.</p>')
    (output/'translation_review.html').write_text('\n'.join(review),encoding='utf-8')
    protected.update({p:sha(ROOT/p) for p in ['scripts/analyze_extensions.py','src/vlmbench/analysis_extensions.py','data/reviews/tallyqa_revisions_v1/revisions_v2.json']})
    write(output/'provenance.json',dict(schema_version='approved_cpu_extensions_v1',source_sha256=protected,
          analytic_cells=8000,new_model_calls=0,new_bootstrap_runs=0,source_manifest=MANIFEST,
          interpretation='Exploratory descriptive analyses; A primary, B post-hoc; object/prompt-specific, not causal.',
          SDT='H=(TP+.5)/(TP+FN+1); F=(FP+.5)/(FP+TN+1); dprime=z(H)-z(F); c=-(z(H)+z(F))/2; J and BA use uncorrected rates.',
          tally_policy='117 excludes only three rewritten QA; retains five source-label corrections. Source complexity checked for every retained question.'))
    for p,digest in protected.items():
        assert sha(ROOT/p)==digest,p
    print(json.dumps(dict(output=str(output),cells=8000,protected_files=len(protected),rewritten_ids=data['rewritten_ids'],high_frequency_rows=data['high_frequency_prompt_rows'],model_calls=0)))


if __name__=='__main__':
    main()
