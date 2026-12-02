"""Synthetic fixtures check statistical mechanics, not benchmark evidence."""
import random
from types import SimpleNamespace

import pytest

np = pytest.importorskip('numpy', reason='Optional CI analysis uses NumPy from requirements-inference.lock.txt')

from vlmbench.analysis_extensions import binary_metrics
from vlmbench.text_only_ci import METRICS, bootstrap, cluster_counts, contrasts, interval
from vlmbench.statistics import paired_cluster_bootstrap


def row(sid, image, truth, predictions):
    return dict(sample_id=sid, image_key=['synthetic', image],
                ground_truth=truth, predictions=predictions)


def fixture_rows():
    return [row('a', 'one', 'yes', ['yes','no','no','yes']),
            row('b', 'one', 'no', ['no','yes','no','no']),
            row('c', 'two', 'yes', ['no','yes','yes','no']),
            row('d', 'two', 'no', ['yes','no','yes','yes'])]


def test_all_point_contrasts_against_independent_confusion_evaluator():
    rows = fixture_rows() + [row('e','three','yes',['yes','yes','no','no'])]
    _, counts = cluster_counts(rows)
    observed = dict(zip(METRICS, contrasts(counts.sum(axis=0))[0]))
    m = [binary_metrics([dict(sample_id=r['sample_id'],ground_truth=r['ground_truth'],
                            parsed_prediction=r['predictions'][col],valid=True) for r in rows]) for col in range(4)]
    for key in ('accuracy','BA','FPR','FNR','yes_rate'):
        assert observed['text_delta_'+key] == pytest.approx(100*(m[3][key]-m[2][key]))
    for lang,col in [('en',0),('vi',1)]:
        for key in ('accuracy','BA'):
            assert observed['image_minus_text_'+key+'_'+lang] == pytest.approx(100*(m[col][key]-m[col+2][key]))
    for key in ('accuracy','BA'):
        assert observed['I_'+key] == pytest.approx(100*((m[1][key]-m[3][key])-(m[0][key]-m[2][key])))
    expected = 100*sum((r['predictions'][2]!=r['predictions'][3])-(r['predictions'][0]!=r['predictions'][1]) for r in rows)/len(rows)
    assert observed['text_minus_image_disagreement'] == pytest.approx(expected)


def test_cluster_resampling_matches_explicit_row_expansion_and_preserves_pairing():
    rows=fixture_rows();entries,draws=bootstrap(rows,n_resamples=20,seed=17)
    keys,_=cluster_counts(rows);rng=random.Random(17);manual=[]
    for _ in range(20):
        selected=rng.choices(keys,k=len(keys));expanded=[]
        for n,key in enumerate(selected):
            expanded.extend(dict(r,sample_id=str(n)+'_'+r['sample_id']) for r in rows if tuple(r['image_key'])==key)
        _, counts=cluster_counts(expanded)
        manual.append(contrasts(counts.sum(axis=0))[0])
    np.testing.assert_allclose(draws,manual)
    assert all(r['n_rows']==4 and r['n_image_clusters']==2 for r in entries)


def test_same_image_pools_multiple_questions_and_namespace_disambiguates():
    rows=fixture_rows();rows.append(dict(rows[0],sample_id='e',image_key=['other','one']))
    keys,counts=cluster_counts(rows)
    assert keys==[('other','one'),('synthetic','one'),('synthetic','two')]
    assert list(counts[:,:2].sum(axis=1))==[1,2,2]


def test_reordering_does_not_change_bootstrap():
    a,da=bootstrap(fixture_rows(),n_resamples=80)
    b,db=bootstrap(list(reversed(fixture_rows())),n_resamples=80)
    assert a==b
    np.testing.assert_array_equal(da,db)


def test_language_accuracy_ci_matches_existing_frozen_bootstrap():
    rows=fixture_rows();entries,_=bootstrap(rows,n_resamples=125)
    pairs=[SimpleNamespace(sample_id=r['sample_id'],image_namespace=r['image_key'][0],
                           image_id=r['image_key'][1],ground_truth=r['ground_truth'],
                           en=SimpleNamespace(status='valid',prediction=r['predictions'][2]),
                           vi=SimpleNamespace(status='valid',prediction=r['predictions'][3])) for r in rows]
    old=paired_cluster_bootstrap(pairs,metric='delta_accuracy_pp',n_resamples=125)
    new=next(r for r in entries if r['metric']=='text_delta_accuracy')
    for field in ('estimate_pp','lower_pp','upper_pp'):
        assert new[field]==pytest.approx(old[field])


def test_bonferroni_uses_correct_four_comparison_tail_bounds():
    entries,draws=bootstrap(fixture_rows(),n_resamples=100)
    r=next(r for r in entries if r['metric']=='I_BA');a=r['bonferroni_four_I_BA']
    expected=np.quantile(draws[:,METRICS.index('I_BA')],[.00625,.99375])
    assert [a['lower_pp'],a['upper_pp']]==pytest.approx(expected)
    assert a['lower_pp']<=r['lower_pp']<=r['upper_pp']<=a['upper_pp']
    assert sum('bonferroni_four_I_BA' in r for r in entries)==1


def test_undefined_class_resamples_are_reported_not_dropped():
    rows=[row('a','one','yes',['yes']*4),row('b','two','no',['no']*4)]
    entries,draws=bootstrap(rows,n_resamples=100)
    ba=next(r for r in entries if r['metric']=='I_BA')
    assert ba['undefined_resamples']>0 and ba['lower_pp'] is None
    acc=next(r for r in entries if r['metric']=='I_accuracy')
    assert acc['undefined_resamples']==0 and acc['empirical_distribution_degenerate']


def test_zero_endpoint_is_not_excluded_and_degeneracy_flag_is_retained():
    assert interval([0,0,0],.95)['excludes_zero'] is False
    assert interval([0,0,0],.95)['empirical_distribution_degenerate']
    assert interval([-4,-3,-2],.95)['excludes_zero'] is True


@pytest.mark.parametrize('change',[{'predictions':['yes']*3},{'predictions':['yes','no',None,'yes']},
                                   {'ground_truth':'true'},{'image_key':['','one']}])
def test_incomplete_or_invalid_four_way_support_is_rejected(change):
    rows=fixture_rows();rows[0]=dict(rows[0],**change)
    with pytest.raises(ValueError):bootstrap(rows,n_resamples=10)


def test_duplicate_sample_or_single_cluster_is_rejected():
    rows=fixture_rows()
    with pytest.raises(ValueError):bootstrap(rows+[rows[0]],n_resamples=10)
    with pytest.raises(ValueError):bootstrap(rows[:2],n_resamples=10)


@pytest.mark.parametrize('resamples,seed',[(0,42),(True,42),(10,1.5)])
def test_invalid_bootstrap_settings_are_rejected(resamples,seed):
    with pytest.raises(ValueError):bootstrap(fixture_rows(),n_resamples=resamples,seed=seed)
