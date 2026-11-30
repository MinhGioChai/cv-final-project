import importlib.util
from pathlib import Path
from types import SimpleNamespace

SPEC=importlib.util.spec_from_file_location('format_analysis',Path(__file__).parents[1]/'scripts/analyze_gemma_format_check.py')
CHECK=importlib.util.module_from_spec(SPEC);SPEC.loader.exec_module(CHECK)


def test_invalid_recovery_is_not_a_both_valid_flip():
    old={'id':dict(valid=False,parsed_prediction=None,ground_truth=3)}
    new=[dict(baseline_cell_id='id',valid=True,parsed_prediction=3,ground_truth=3,run_status='success')]
    m=CHECK.compare(old,new,120)
    assert m['old_invalid_new_valid']==1 and m['paired_valid']==0 and m['parsed_flips_both_valid']==0
    assert m['missing']==119 and m['accuracy_all_expected']==1/120


def test_failed_response_is_not_format_invalid():
    old={'id':dict(valid=True,parsed_prediction=3,ground_truth=3)}
    new=[dict(baseline_cell_id='id',valid=False,parsed_prediction=None,ground_truth=3,run_status='failed')]
    m=CHECK.compare(old,new,120)
    assert m['failed']==1 and m['invalid']==0 and m['old_valid_new_invalid']==0


def test_prediction_flip_is_distinct_from_strict_correctness_transition():
    old={'id':dict(valid=True,parsed_prediction=2,ground_truth=3)}
    new=[dict(baseline_cell_id='id',valid=True,parsed_prediction=4,ground_truth=3,run_status='success')]
    m=CHECK.compare(old,new,1)
    assert m['parsed_flips_both_valid']==1 and m['old_strict_not_correct_new_correct']==0


def test_string_integer_mismatch_cannot_be_counted_correct():
    assert not CHECK.correct(dict(valid=True,parsed_prediction='3',ground_truth=3))
    assert CHECK.percentile([], .95) is None


def test_task_counts_join_manifest_rows_without_task_field_on_cells():
    plan=SimpleNamespace(rows=[SimpleNamespace(sample_id='s',task='counting')],cells=[
        SimpleNamespace(sample_id='s',language='en',model='gemma'),
        SimpleNamespace(sample_id='s',language='vi',model='gemma'),
        SimpleNamespace(sample_id='s',language='en',model='qwen')])
    assert CHECK.expected_task_counts(plan)=={('en','counting'):1,('vi','counting'):1}
