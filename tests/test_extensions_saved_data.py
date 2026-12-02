"""Integration checks against genuine saved outputs, skipped for clean clones lacking private data."""
from pathlib import Path
import importlib.util
import json
import pytest

ROOT=Path(__file__).resolve().parents[1]
SOURCE=ROOT/'results/analysis/extensions_v1/analysis.json'
pytestmark=pytest.mark.skipif(not SOURCE.exists(),reason='Private saved-output analysis not present')


def test_person_sensitivity_uses_all_104_questions_and_final_labels():
    a=json.loads(SOURCE.read_text(encoding='utf-8'))
    rows=[r for r in a['qwen_person_sensitivity'] if r['condition']=='B']
    index={(r['scope'],r['language']):r for r in rows}
    en,vi=index['excluding_person496','en'],index['excluding_person496','vi']
    assert en['expected']==vi['expected']==496 and en['positive_expected']==210 and en['negative_expected']==286
    assert (en['FN'],vi['FN'])==(41,69)
    assert vi['delta_accuracy_all_expected_pp']==pytest.approx(-6.25)
    full_en,full_vi=index['full600','en'],index['full600','vi']
    assert (full_en['FN']-en['FN'],full_vi['FN']-vi['FN'])==(5,25)
    assert a['high_frequency_prompt_rows']==252


def test_tally_source_complexity_after_excluding_three_rewrites():
    a=json.loads(SOURCE.read_text(encoding='utf-8'))
    assert set(a['rewritten_ids'])=={'tallyqa_18a514b89512e38e','tallyqa_4863b475857fedf2','tallyqa_d585c8d8041875b7'}
    rr=[r for r in a['tally117_complexity'] if r['condition']=='B']
    assert len(rr)==8 and {r['expected'] for r in rr if r['category']=='simple'}=={59}
    assert {r['expected'] for r in rr if r['category']=='complex'}=={58}
    assert all(r['valid']==r['expected'] for r in rr)


def test_cpu_sensitivity_reconciles_with_full_tally_counts():
    a=json.loads(SOURCE.read_text(encoding='utf-8'))
    for model in ['qwen','gemma']:
        for condition in ['A','B']:
            for lang in ['en','vi']:
                rr=[r for r in a['tally117_complexity'] if (r['model'],r['condition'],r['language'])==(model,condition,lang)]
                total=next(r for r in a['tally_coverage'] if (r['model'],r['condition'],r['language'],r['scope'])==(model,condition,lang,'unrewritten117'))
                assert sum(r['expected'] for r in rr)==117
                assert sum(r['correct'] for r in rr)==total['correct']
                assert sum(r['valid'] for r in rr)==total['valid']


def test_every_subgroup_confusion_matrix_reconciles_with_binary_totals():
    a=json.loads(SOURCE.read_text(encoding='utf-8'))
    for row in a['binary']:
        if row['dataset']!='repope':continue
        rr=[r for r in a['repope_subgroups'] if (r['model'],r['condition'],r['language'])==(row['model'],row['condition'],row['language'])]
        for field in ['TP','FP','TN','FN','expected','positive_expected','negative_expected']:
            assert sum(r[field] for r in rr)==row[field]


def test_translation_audit_is_bounded_and_does_not_invent_semantic_approval():
    a=json.loads(SOURCE.read_text(encoding='utf-8'))
    rr=a['translation_review'];assert len(rr)==9 and sum(r['samples'] for r in rr)==269
    assert sum(r['samples'] for r in rr if r['translation_variation'])==17
    assert all(r['semantic_error_status'].startswith('NOT_CONFIRMED') for r in rr)
