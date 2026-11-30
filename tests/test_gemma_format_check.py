"""Post-hoc checkpoints must never silently repair raw data or change the primary parser."""
import importlib.util
import json
from pathlib import Path

import pytest
import yaml

from vlmbench.baseline_contract import PromptSet
from vlmbench.parse import parse_response

SPEC = importlib.util.spec_from_file_location('format_check', Path(__file__).parents[1]/'scripts/run_gemma_format_check.py')
CHECK = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(CHECK)


def record():
    return dict(phase='format_smoke',baseline_cell_id='sample-cell',scope=CHECK.SCOPE,
                diagnostic_protocol_hash='fingerprint',language='vi',task='counting',run_status='success',
                raw_response='3',parsed_prediction=3,valid=True,invalid_reason=None,error=None)


def test_new_prompt_set_retains_tasks_languages_and_question_placeholder():
    path=Path(__file__).parents[1]/'configs/prompts_gemma_format_check_v1.yaml'
    prompts=PromptSet.model_validate(yaml.safe_load(path.read_text(encoding='utf-8')))
    assert set(prompts.tasks)=={'object_existence','spatial','counting','fine_grained'}
    for languages in prompts.tasks.values():
        for template in languages.values():
            assert template.count('{question}')==1
            assert 'ground_truth' not in template and 'correct_answer' not in template
    assert prompts.prompt_version!='baseline_v1_draft'


def test_valid_checkpoint_roundtrip_has_distinct_scope(tmp_path):
    path=tmp_path/'raw.jsonl'
    r=record()
    CHECK.append_record(path,r)
    expected={('format_smoke','sample-cell'):{'phase':'format_smoke','task':'counting'}}
    assert CHECK.load_checkpoint(path,expected,'fingerprint',parse_response)==[r]


@pytest.mark.parametrize('change',[
    {'scope':'main_baseline'}, {'diagnostic_protocol_hash':'other'},
    {'parsed_prediction':4}, {'parsed_prediction':'3'}, {'valid':False},
    {'phase':'unexpected_phase'}, {'raw_response':'There are 3 dogs.'},
])
def test_reject_mixed_or_reinterpreted_checkpoint(tmp_path,change):
    path=tmp_path/'raw.jsonl'
    r=record();r.update(change)
    CHECK.append_record(path,r)
    expected={('format_smoke','sample-cell'):{'phase':'format_smoke','task':'counting'}}
    with pytest.raises(ValueError,match='Corrupt/incompatible'):
        CHECK.load_checkpoint(path,expected,'fingerprint',parse_response)


def test_duplicate_success_not_accepted_as_retry(tmp_path):
    path=tmp_path/'raw.jsonl'
    CHECK.append_record(path,record());CHECK.append_record(path,record())
    with pytest.raises(ValueError,match='line 2'):
        CHECK.load_checkpoint(path,{('format_smoke','sample-cell'):{}},'fingerprint',parse_response)


def test_invalid_sentence_stays_invalid_without_digit_extraction(tmp_path):
    path=tmp_path/'raw.jsonl'
    r=record();r.update(raw_response='Có 3 con chó trong ảnh.',parsed_prediction=None,
                       valid=False,invalid_reason='INVALID_FORMAT')
    CHECK.append_record(path,r)
    assert CHECK.load_checkpoint(path,{('format_smoke','sample-cell'):{}},'fingerprint',parse_response)==[r]


def test_partial_line_preserved_and_rejected(tmp_path):
    path=tmp_path/'raw.jsonl';path.write_bytes(b'{"scope":')
    before=path.read_bytes()
    with pytest.raises(ValueError):
        CHECK.load_checkpoint(path,{},'fingerprint',parse_response)
    assert path.read_bytes()==before


def test_summary_does_not_count_baseline_replication_as_new_format():
    r=record();r['phase']='baseline_replication'
    result=CHECK.summarize([r],'fingerprint',None,'loaded')
    assert result['diagnostic_recorded']==0 and not result['diagnostic_complete']
    assert result['primary_baseline_replaced'] is False
    assert result['phases']['format_full_remaining']['missing']==1984


def test_failure_and_missing_are_not_format_invalid():
    r=record();r.update(run_status='failed',valid=False,error={'type':'OutOfMemoryError'})
    result=CHECK.summarize([r],'fingerprint','failure','loaded')
    part=result['phases']['format_smoke']
    assert part['failed']==1 and part['invalid']==0 and part['missing']==15


def test_posthoc_config_cannot_request_retry_or_silent_fallback():
    config=json.loads((Path(__file__).parents[1]/'configs/diagnostics/gemma_format_check_v1.json').read_text())
    assert not config['retry_invalid'] and not config['automatic_precision_or_preprocess_fallback']
    assert config['scope']==CHECK.SCOPE and config['diagnostic_max_new_tokens']==32
