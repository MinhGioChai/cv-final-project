"""Reporting integrity: never turn format failures into valid predictions or hide regressions."""
import importlib.util
from pathlib import Path

import pytest
from vlmbench.parse import parse_response

SPEC = importlib.util.spec_from_file_location('report_assets', Path(__file__).parents[1]/'scripts/build_report_assets.py')
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


def test_invalid_negative_count_stays_invalid():
    source = dict(task='counting',ground_truth='0',image_sha256='hash')
    row = dict(valid='False',ground_truth='0',task='counting',image_sha256='hash',status='success',
               raw_response='-1',parsed_prediction='')
    normalized = MODULE.normalize_cell(row,source,parse_response)
    assert normalized['parsed_prediction'] is None and not normalized['correct']
    assert normalized['raw_response'] == '-1'


def test_sentence_with_correct_number_is_not_silently_extracted():
    source = dict(task='counting',ground_truth='3',image_sha256='hash')
    row = dict(valid='False',ground_truth='3',task='counting',image_sha256='hash',status='success',
               raw_response='Có 3 con chó trong ảnh.',parsed_prediction='')
    normalized = MODULE.normalize_cell(row,source,parse_response)
    assert not normalized['valid'] and not normalized['correct']


def test_duplicate_observation_rejected():
    row = dict(model='gemma',condition='B',sample_id='s',language='vi')
    with pytest.raises(ValueError,match='Duplicate'):
        MODULE.index_cells([row,row.copy()])


def test_selection_keeps_regressions_and_empty_slots_and_is_order_independent():
    sources = {'s_gain':dict(source_dataset='repope'),'s_loss':dict(source_dataset='repope')}
    cells = {}
    for sid in sources:
        for model,cond in MODULE.GROUPS:
            for lang in ('en','vi'):
                correct = (sid=='s_gain') == (cond=='B')
                cells[model,cond,sid,lang] = dict(valid=True,correct=correct,
                    parsed_prediction='yes' if correct else 'no',raw_response='yes' if correct else 'no')
    selected,audit = MODULE.select_cases(sources,cells)
    assert set(r['sample_id'] for r in selected) == {'s_gain','s_loss'}
    assert any('regression' in r['selection_criterion'] for r in selected)
    assert any('improvement' in r['selection_criterion'] for r in selected)
    assert any(r['eligible']==0 and r['selected'] is None for r in audit)
    assert len(audit)==24
    assert MODULE.select_cases(dict(reversed(list(sources.items()))),cells)==(selected,audit)
