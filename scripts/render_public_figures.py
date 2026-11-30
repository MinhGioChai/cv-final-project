"""Re-render published aggregates without images, raw predictions, models or bootstrap."""
import argparse
import csv
import importlib.util
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
TABLES=ROOT/'reports/stage1/v34/v2/tables'
TASKS={'repope':600,'vsr':120,'tallyqa':120,'oxford_pet':160}


def load_aggregates(tables):
    with (tables/'task_language_metrics.csv').open(encoding='utf-8-sig',newline='') as f:rows=list(csv.DictReader(f))
    with (tables/'paired_ci.csv').open(encoding='utf-8-sig',newline='') as f:intervals=list(csv.DictReader(f))
    seen=set();groups={}
    for r in rows:
        key=(r['model'],r['condition'],r['dataset'],r['language'])
        if key in seen:raise ValueError('Duplicate aggregate row')
        seen.add(key)
        m,c,ds,lang=key
        if m not in ('qwen','gemma') or c not in ('A','B') or lang not in ('en','vi') or ds not in TASKS:
            raise ValueError('Unexpected model/condition/task/language')
        n=int(r['expected']);correct=int(r['correct']);valid=int(r['valid']);invalid=int(r['invalid'])
        if n!=TASKS[ds] or not 0<=correct<=valid<=n or valid+invalid+int(r['failed'])+int(r['missing'])!=n:
            raise ValueError('Invalid denominator or coverage')
        if abs(float(r['accuracy_all_expected'])-correct/n)>1e-12:raise ValueError('Accuracy mismatch')
        value=dict(expected=n,correct=correct,valid=valid,invalid=invalid,accuracy=float(r['accuracy_all_expected']))
        if ds in ('repope','vsr'):
            value['binary_valid_only']={k:float(r[source]) for k,source in (
                ('fpr','FPR_valid'),('fnr','FNR_valid'),('yes_rate_valid','YesRate_valid'))}
        groups.setdefault(m+'_'+c,dict(tasks={} ))['tasks'].setdefault(ds,dict(languages={} ))['languages'][lang]=value
    if len(seen)!=32:raise ValueError('Expected all 32 aggregate task/language rows')
    ci_seen=set()
    for r in intervals:
        key=tuple(r[k] for k in ('model','condition','dataset','metric'))
        if key in ci_seen:raise ValueError('Duplicate CI row')
        ci_seen.add(key)
        for field in ('estimate_pp','lower_pp','upper_pp'):r[field]=float(r[field])
        if not r['lower_pp']<=r['estimate_pp']<=r['upper_pp']:raise ValueError('CI ordering mismatch')
        if r['dataset'] in TASKS and r['metric']=='delta_accuracy_pp':
            g=groups[r['model']+'_'+r['condition']]['tasks'][r['dataset']]['languages']
            if abs(r['estimate_pp']-100*(g['vi']['accuracy']-g['en']['accuracy']))>1e-9:
                raise ValueError('CI point estimate differs from accuracy table')
    if len(ci_seen)!=24:raise ValueError('Expected all 24 published CI entries')
    return dict(results=groups),dict(results=intervals)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--output',type=Path,default=Path('exports/public_figures_replay_v1'))
    args=p.parse_args();out=args.output.resolve()
    if not out.is_relative_to(ROOT) or out.exists():p.error('Choose a new output directory inside this checkout')
    metrics,ci=load_aggregates(TABLES)
    spec=importlib.util.spec_from_file_location('report_assets',ROOT/'scripts/build_report_assets.py')
    helper=importlib.util.module_from_spec(spec);spec.loader.exec_module(helper)
    out.mkdir(parents=True);helper.make_figures(out,metrics,ci)
    print('Rendered 5 figures from 32 aggregate rows and 24 saved CIs; 0 model calls / 0 bootstrap reruns.')


if __name__=='__main__':main()
