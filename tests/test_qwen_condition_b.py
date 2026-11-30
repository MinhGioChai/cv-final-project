import importlib.util
from pathlib import Path
import pytest
import json
import re

SPEC=importlib.util.spec_from_file_location('qwen_b',Path(__file__).parents[1]/'scripts/run_qwen_condition_b.py')
MODULE=importlib.util.module_from_spec(SPEC);SPEC.loader.exec_module(MODULE)


def smoke():
    return [dict(cell_id=f'{task}-{lang}-{n}',language=lang,task=task,run_status='success',valid=True)
        for task in ('object_existence','spatial','counting','fine_grained') for lang in ('en','vi') for n in range(2)]


def test_invalid_is_legitimate_smoke_observation():
    rows=smoke();rows[0]['valid']=False
    assert MODULE.technical_smoke_pass(rows)


def test_technical_failure_blocks_smoke():
    rows=smoke();rows[0].update(run_status='failed',valid=False)
    assert not MODULE.technical_smoke_pass(rows)


def test_duplicate_cell_blocks_smoke():
    rows=smoke();rows[-1]['cell_id']=rows[0]['cell_id']
    assert not MODULE.technical_smoke_pass(rows)


def test_incomplete_task_or_language_coverage_blocks_smoke():
    rows=smoke()
    for r in rows:r['language']='en'
    assert not MODULE.technical_smoke_pass(rows)


def test_coverage_keeps_invalid_failed_missing_distinct():
    rows=smoke();rows[0]['valid']=False;rows[1].update(run_status='failed',valid=False)
    report=MODULE.coverage(rows,2000)
    assert report['recorded']==16 and report['valid']==14 and report['invalid']==report['failed']==1
    assert report['missing']==1984 and report['per_language']['en']['expected']==1000
    assert report['per_task_language']['en:object_existence']['invalid']==1


def test_existing_partial_jsonl_is_preserved():
    assert MODULE.legacy.SCOPE==MODULE.SCOPE
    assert MODULE.canonical_prompt_hash('abc')=='ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad'


def test_config_hash_pins_are_complete_and_match_existing_policy():
    config=json.loads((MODULE.ROOT/'configs/diagnostics/qwen_condition_b_v1.json').read_text(encoding='utf-8'))
    gemma=json.loads((MODULE.ROOT/config['gemma_config']).read_text(encoding='utf-8'))
    for key in ('baseline_protocol_hash','prompts_sha256','gemma_output_sha256','gemma_diagnostic_protocol_hash'):
        assert re.fullmatch('[0-9a-f]{64}',config[key])
    assert config['baseline_protocol_hash']==gemma['baseline_protocol_hash']
