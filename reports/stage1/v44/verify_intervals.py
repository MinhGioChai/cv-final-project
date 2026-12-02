"""Independent saved-data checks; no model inference or new interval family."""
from collections import defaultdict
import hashlib
import json
from pathlib import Path
import random
import sys
import subprocess
from types import SimpleNamespace
import xml.etree.ElementTree as ET

import numpy as np

ROOT=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT/'src'))
from vlmbench.analysis_extensions import binary_metrics
from vlmbench.statistics import paired_cluster_bootstrap
from vlmbench.text_only_ci import METRICS


def read(path):return json.loads(path.read_text(encoding='utf-8'))
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    here=Path(__file__).resolve().parent
    report=read(here/'ci.json');verification=read(here/'verification.json')
    output=ROOT/verification['output'];paired=read(output/'paired_rows.json')
    archive=np.load(output/'bootstrap_distributions.npz')
    assert len(report['results'])==48 and list(archive['metric_names'])==list(METRICS)
    for rel,expected in {**report['source_sha256'],**report['implementation_sha256']}.items():
        assert sha(ROOT/rel)==expected,rel
    for entry in report['results']:
        draws=archive[entry['model']+'_'+entry['dataset']][:,METRICS.index(entry['metric'])]
        assert len(draws)==5000 and np.all(np.isfinite(draws))
        np.testing.assert_allclose([entry['lower_pp'],entry['upper_pp']],np.quantile(draws,[.025,.975]),atol=1e-12)
        if 'bonferroni_four_I_BA' in entry:
            a=entry['bonferroni_four_I_BA']
            np.testing.assert_allclose([a['lower_pp'],a['upper_pp']],np.quantile(draws,[.00625,.99375]),atol=1e-12)
    for name,rows in paired.items():
        model,dataset=name.split('/')
        # Check the whole 5000-draw language-accuracy CI against the frozen
        # historical standard-library bootstrap (independent implementation).
        pairs=[SimpleNamespace(sample_id=r['sample_id'],image_namespace=r['image_key'][0],
                               image_id=r['image_key'][1],ground_truth=r['ground_truth'],
                               en=SimpleNamespace(status='valid',prediction=r['predictions'][2]),
                               vi=SimpleNamespace(status='valid',prediction=r['predictions'][3])) for r in rows]
        old=paired_cluster_bootstrap(pairs,metric='delta_accuracy_pp')
        new=next(e for e in report['results'] if (e['model'],e['dataset'],e['metric'])==(model,dataset,'text_delta_accuracy'))
        for field in ('estimate_pp','lower_pp','upper_pp'):
            assert abs(old[field]-new[field])<1e-10,(name,field)
        # For the first twenty shared draws, expand actual rows and compute
        # confusion metrics directly, checking joint four-way resampling.
        clusters=defaultdict(list)
        for r in rows:clusters[tuple(r['image_key'])].append(r)
        keys=sorted(clusters);rng=random.Random(42)
        for n in range(20):
            expanded=[r for key in rng.choices(keys,k=len(keys)) for r in clusters[key]]
            m=[binary_metrics([dict(sample_id=r['sample_id'],ground_truth=r['ground_truth'],
                                   parsed_prediction=r['predictions'][col],valid=True) for r in expanded]) for col in range(4)]
            direct=100*((m[1]['BA']-m[3]['BA'])-(m[0]['BA']-m[2]['BA']))
            assert abs(direct-archive[model+'_'+dataset][n,METRICS.index('I_BA')])<1e-10
    historical=read(ROOT/'reports/stage1/v33/verification.json')
    for name in ('json','csv'):
        assert sha(ROOT/historical['output']/('ci.'+name))==historical['ci_'+name+'_sha256']
    suites=ET.parse(here/'targeted_tests.xml').getroot()
    counts={k:sum(int(s.get(k,'0')) for s in suites.iter('testsuite')) for k in ('tests','failures','errors','skipped')}
    assert counts==dict(tests=44,failures=0,errors=0,skipped=0)
    protected=[output/'ci.json', output/'paired_rows.json', output/'bootstrap_distributions.npz',here/'ci.csv']
    before={str(p):sha(p) for p in protected}
    guard=subprocess.run([sys.executable,'-X','utf8',str(ROOT/'scripts/compute_text_only_ci.py')],
                         cwd=ROOT,capture_output=True,text=True,encoding='utf-8')
    assert guard.returncode != 0 and 'Preserve prior artifacts' in guard.stderr
    assert all(sha(Path(p))==h for p,h in before.items())
    verification.update(independent_frozen_accuracy_CI_matches_all_four_groups=True,
                        direct_confusion_I_BA_draw_checks=80,
                        all_48_CI_quantiles_recomputed_from_saved_draws=True,
                        original_24_CI_json_csv_hashes_match=True,tests=counts,
                        overwrite_guard_refused_without_artifact_changes=True,
                        independent_verifier_note='Replays the existing scalar accuracy method for validation only; adds no new interval family or GPU calls.',
                        verifier_sha256=sha(Path(__file__)))
    (here/'verification.json').write_text(json.dumps(verification,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(verification))


if __name__=='__main__':main()
