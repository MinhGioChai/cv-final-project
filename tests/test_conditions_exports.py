import importlib.util
from pathlib import Path
from types import SimpleNamespace

import pytest
from vlmbench.evaluate import Observation,PairedSample,paired_metrics

SPEC=importlib.util.spec_from_file_location('conditions_exports',Path(__file__).parents[1]/'scripts/analyze_conditions.py')
MODULE=importlib.util.module_from_spec(SPEC);SPEC.loader.exec_module(MODULE)


def row():
    return SimpleNamespace(sample_id='s',source_dataset='tallyqa',task='counting',category='simple',
        metadata={'image_namespace':'source'},image_id='i',image_sha256='hash',ground_truth=3,
        ground_truth_source='approved',is_pilot=False,qa_status='approved',translation_status='approved')


def test_missing_observation_is_not_fabricated_prediction():
    records=[dict(sample_id='s',language='en',run_status='success',valid=True,parsed_prediction=3)]
    pairs=MODULE.observations_to_pairs([row()],records,Observation,PairedSample)
    assert pairs[0].vi.status=='missing' and pairs[0].vi.prediction is None
    assert paired_metrics(pairs)['jointly_valid']==0


def test_invalid_observation_stays_excluded_from_numeric_disagreement():
    records=[dict(sample_id='s',language=lang,run_status='success',valid=False,parsed_prediction=None,
                  invalid_reason='INVALID_FORMAT') for lang in ('en','vi')]
    pairs=MODULE.observations_to_pairs([row()],records,Observation,PairedSample)
    result=paired_metrics(pairs)
    assert result['jointly_valid']==0 and result['disagreement_rate'] is None


def test_duplicate_sample_language_is_rejected():
    r=dict(sample_id='s',language='en',run_status='success',valid=True,parsed_prediction=3)
    with pytest.raises(AssertionError):
        MODULE.observations_to_pairs([row()],[r,r],Observation,PairedSample)


def test_final_context_can_be_inserted_without_running_anchor(tmp_path,monkeypatch):
    reports=tmp_path/'reports';reports.mkdir();stage=reports/'stage';stage.mkdir()
    marker='## Nhật ký phiên bản mới'.encode('utf-8')
    journal='\r\n### v58 — old\r\nGiữ nguyên lịch sử.\r\n'.encode('utf-8')
    head='# Completion\n**v58 · 30/11/2026 (Asia/Saigon).**\n## Qwen VI theo yêu cầu mới\nExisting text\n'
    path=reports/'completion.md';path.write_bytes(head.encode('utf-8')+marker+journal)
    monkeypatch.setattr(MODULE,'ROOT',tmp_path);monkeypatch.setattr(MODULE,'STAGE',stage)
    audit=dict(Qwen_B_complete=True,full=dict(recorded=2000,valid=2000,invalid=0,failed=0,missing=0),
        smoke=dict(recorded=16),protocol_hash='pin',export_directory='results/export',protected_files_unchanged=10)
    MODULE.update_context(audit)
    result=path.read_bytes()
    assert '## Qwen Condition B theo yêu cầu mới'.encode('utf-8') in result
    assert result.split(marker,1)[1].startswith(journal)
    assert b'### v59' in result and b'Existing text' in result
