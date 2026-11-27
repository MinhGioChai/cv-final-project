"""Synthetic execution tests; these fixtures never approve real data or generate GPU evidence."""
import json
import subprocess
import sys

import pytest

from vlmbench.baseline_contract import build_plan, select_cells, smoke_selection
from vlmbench.baseline_runtime import run_main
from test_baseline import (REPO, adapter, fake_environment, freeze_synthetic,
                           options, project)


def test_four_shards_partition_the_unchanged_paired_grid(project):
    root, path, _ = project
    plan = build_plan(root, path)
    original = [c.model_dump() for c in plan.cells]
    shards = [select_cells(plan, model=m, language=l)
              for m in ('qwen', 'gemma') for l in ('en', 'vi')]
    ids = [{c.cell_id for c in shard} for shard in shards]
    assert all(len(s) == len(plan.rows) for s in ids)
    assert len(set.union(*ids)) == len(plan.cells) == 20
    assert all(not a & b for i, a in enumerate(ids) for b in ids[i + 1:])
    assert [c.model_dump() for c in plan.cells] == original
    assert select_cells(plan) == plan.cells
    assert len(select_cells(plan, model='qwen')) == 10


@pytest.mark.parametrize('language', ['en', 'vi'])
@pytest.mark.parametrize('model', ['qwen', 'gemma'])
def test_single_language_executes_only_the_assigned_cells(project, adapter, model, language):
    plan = freeze_synthetic(project)
    args = options(plan, adapter)
    args.update(alias=model, language=language)
    summary = run_main(**args)
    assert summary['expected_inferences'] == summary['valid'] == 5
    assert summary['missing'] == summary['failed'] == 0
    rows = [json.loads(s) for s in (plan.root / args['output']).read_text(encoding='utf-8').splitlines()]
    assert {r['language'] for r in rows} == {language}
    assert {r['model_alias'] for r in rows} == {model}
    meta = json.loads((plan.root / args['output']).with_suffix('.meta.json').read_text(encoding='utf-8'))
    assert meta['identity']['language_selection']['languages'] == [language]
    assert meta['identity']['language_selection']['expected_inferences'] == 5
    assert run_main(**args, resume=True)['generation_calls_this_invocation'] == 0


def test_default_both_and_explicit_both_preserve_the_same_identity(project, adapter):
    plan = freeze_synthetic(project)
    args = options(plan, adapter)
    first = run_main(**args)
    again = run_main(**args, language='both', resume=True)
    assert first['run_config_hash'] == again['run_config_hash']
    assert first['expected_inferences'] == 10 and first['valid'] == 10
    assert again['generation_calls_this_invocation'] == 0
    meta = json.loads((plan.root / args['output']).with_suffix('.meta.json').read_text(encoding='utf-8'))
    assert 'language_selection' not in meta['identity']


@pytest.mark.parametrize('changed', ['vi', 'both'])
def test_language_cannot_change_when_resuming_the_same_output(project, adapter, changed):
    plan = freeze_synthetic(project)
    args = options(plan, adapter, language='en')
    run_main(**args, max_cells=1)
    loads = adapter.loads
    with pytest.raises(ValueError, match='Resume metadata differs'):
        run_main(**{**args, 'language': changed}, resume=True)
    assert adapter.loads == loads


def test_shard_resume_runs_only_missing_cells(project, adapter):
    plan = freeze_synthetic(project)
    args = options(plan, adapter, language='en')
    partial = run_main(**args, max_cells=2)
    assert partial['expected_inferences'] == 5 and partial['missing'] == 3
    completed = run_main(**args, resume=True)
    assert completed['generation_calls_this_invocation'] == 3
    assert completed['total_attempts_in_file'] == completed['valid'] == 5
    assert completed['missing'] == 0


def test_smoke_uses_all_four_tasks_in_the_requested_language(project, adapter):
    plan = freeze_synthetic(project)
    args = options(plan, adapter, language='en')
    smoke = smoke_selection(plan, 1, 'en')
    assert smoke['expected_cells_per_model'] == 4
    assert smoke['expected_cells_both_models'] == 8
    assert smoke['languages'] == ['en'] and len(smoke['tasks']) == 4
    result = run_main(**args, smoke_per_task=1)
    assert result['generation_calls_this_invocation'] == result['valid'] == 4
    assert result['expected_inferences'] == 5 and result['missing'] == 1
    assert result['bounded_smoke']['missing_smoke_cells'] == 0
    assert run_main(**args, smoke_per_task=1, resume=True)['generation_calls_this_invocation'] == 0
    with pytest.raises(ValueError, match='Resume metadata differs'):
        run_main(**args, resume=True)


@pytest.mark.parametrize('language', ['en', 'vi', 'both'])
def test_sharding_does_not_weaken_QA_or_freeze_gates(project, adapter, language):
    root, path, _ = project
    plan = build_plan(root, path)
    def forbidden():
        raise AssertionError('Closed gates must block before environment or model access')
    args = options(plan, adapter, language=language)
    args['environment_provider'] = forbidden
    with pytest.raises(ValueError, match='blocked'):
        run_main(**args)
    assert adapter.loads == adapter.calls == 0 and not (root / 'results').exists()


@pytest.mark.parametrize('language', ['EN', 'en,vi', '', None])
def test_invalid_language_is_rejected_before_execution(project, adapter, language):
    root, path, _ = project
    plan = build_plan(root, path)
    with pytest.raises(ValueError, match='language must'):
        run_main(**{**options(plan, adapter, language=language), 'execute': False})


@pytest.mark.parametrize('mutation', ['missing', 'duplicate'])
def test_incomplete_or_duplicate_selection_fails_closed(project, mutation):
    root, path, _ = project
    plan = build_plan(root, path)
    selected = select_cells(plan, model='qwen', language='en')
    if mutation == 'missing':
        plan.cells.remove(selected[0])
    else:
        plan.cells.append(selected[0])
    with pytest.raises(ValueError, match='complete unique'):
        select_cells(plan, model='qwen', language='en')


def test_checkpoint_language_tampering_is_rejected(project, adapter):
    plan = freeze_synthetic(project)
    args = options(plan, adapter, language='en')
    run_main(**args, max_cells=1)
    path = plan.root / args['output']
    row = json.loads(path.read_text(encoding='utf-8')); row['language'] = 'vi'
    path.write_text(json.dumps(row) + '\n', encoding='utf-8')
    loads = adapter.loads
    with pytest.raises(ValueError, match='Checkpoint identity/content differs: language'):
        run_main(**args, resume=True)
    assert adapter.loads == loads


def test_invalid_success_is_not_regenerated_on_resume(project, adapter):
    class Invalid(adapter):
        def generate(self, image, prompt):
            return {'raw_response': 'uncertain answer', 'elapsed_ms': 1.0}
    plan = freeze_synthetic(project)
    args = options(plan, Invalid, language='en')
    assert run_main(**args)['invalid'] == 5
    assert run_main(**args, resume=True)['generation_calls_this_invocation'] == 0


def test_cli_plans_shard_and_exports_the_full_protocol_grid(project):
    root, path, _ = project
    result = subprocess.run([sys.executable, str(REPO/'scripts/run_main.py'), 'plan',
        '--config', str(path), '--model', 'qwen', '--language', 'en',
        '--smoke-per-task', '1', '--grid-output', 'results/full_grid.jsonl'],
        cwd=root, capture_output=True, text=True)
    assert result.returncode == 0, result.stderr
    data = json.loads(result.stdout)
    assert data['expected_inferences'] == data['execution_selection']['full_protocol_grid'] == 20
    assert data['execution_selection']['expected_inferences'] == 5
    assert data['execution_selection']['language'] == 'en'
    assert data['bounded_smoke']['expected_cells_per_model'] == 4
    assert len((root/'results/full_grid.jsonl').read_text(encoding='utf-8').splitlines()) == 20
    dry = subprocess.run([sys.executable, str(REPO/'scripts/run_main.py'), 'run',
        '--config', str(path), '--model', 'qwen', '--language', 'en', '--dry-run'],
        cwd=root, capture_output=True, text=True)
    assert dry.returncode == 0, dry.stderr
    assert json.loads(dry.stdout)['expected_inferences'] == 5
