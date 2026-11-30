"""Separate post-hoc GPU check: replicate 16 old cells, test new format, then 2,000 new cells.

Reuse the frozen adapters, source QA and strict parser. Never relabel this as main baseline.
"""
import argparse
from collections import Counter
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
SCOPE = 'posthoc_format_diagnostic_not_primary_baseline'


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read_json(path):
    return json.loads(path.read_text(encoding='utf-8'))


def stamp():
    return datetime.now(timezone.utc).isoformat()


def atomic_json(path, value):
    """Bounded retry of identical metadata bytes, never retry model generation."""
    data = (json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False)+'\n').encode('utf-8')
    temp = path.with_suffix(path.suffix+'.tmp')
    temp.write_bytes(data)
    for attempt in range(12):
        try:
            os.replace(temp, path)
            return
        except PermissionError:
            if attempt == 11:
                raise
            time.sleep(.2)


def load_checkpoint(path, expected, fingerprint, parser):
    if not path.exists():
        return []
    records = []
    seen = set()
    for number, line in enumerate(path.read_text(encoding='utf-8').splitlines(), 1):
        try:
            r = json.loads(line)
            assert r['scope'] == SCOPE and r['diagnostic_protocol_hash'] == fingerprint
            key = (r['phase'], r['baseline_cell_id'])
            assert key in expected and key not in seen
            for field, value in expected[key].items():
                assert r[field] == value, field
            if r['run_status'] == 'success':
                parsed = parser(r['raw_response'], r['task'])
                assert r['parsed_prediction'] == parsed.prediction
                assert type(r['parsed_prediction']) is type(parsed.prediction)
                assert r['valid'] == (parsed.status == 'valid')
                assert r['invalid_reason'] == (None if r['valid'] else parsed.reason)
            else:
                assert r['run_status'] == 'failed' and not r['valid'] and r['error']
            records.append(r)
            seen.add(key)
        except (ValueError, AssertionError, KeyError):
            raise ValueError(f'Corrupt/incompatible checkpoint at line {number}; preserve it, no automatic repair') from None
    return records


def append_record(path, record):
    # One durable line per cell. Do not rewrite 2,000-line checkpoints on Windows.
    data = (json.dumps(record, ensure_ascii=False, allow_nan=False)+'\n').encode('utf-8')
    with path.open('ab') as stream:
        stream.write(data)
        stream.flush()
        os.fsync(stream.fileno())


def build_job(config_path):
    config = read_json(config_path)
    assert config['schema_version'] == 'gemma_format_check_config_v1' and config['scope'] == SCOPE
    assert config['baseline_max_new_tokens'] == 8 and config['diagnostic_max_new_tokens'] == 32
    assert config['smoke_per_task'] == 2 and config['expected_diagnostic_cells'] == 2000
    assert config['require_all_valid_format_smoke_before_full'] is True
    for key in ('constrained_decoding','retry_invalid','automatic_precision_or_preprocess_fallback'):
        assert config[key] is False
    baseline_root = (ROOT/config['baseline_root']).resolve()
    assert baseline_root.is_relative_to(ROOT) and baseline_root != ROOT
    sys.path.insert(0, str(baseline_root/'src'))
    import yaml
    from vlmbench.baseline_contract import build_plan, render_prompt, smoke_selection, PromptSet
    from vlmbench.reviews import canonical_hash
    plan = build_plan(baseline_root, config['baseline_config'])
    if plan.issues or plan.protocol_hash != config['baseline_protocol_hash']:
        raise ValueError('Frozen baseline QA/protocol gates not satisfied')
    assert plan.config.models['gemma'].precision == 'nf4_bf16'
    assert plan.config.generation.max_new_tokens == 8
    assert plan.config.preprocess.policy_id == 'original_rgb_processor_v1'
    received_path = ROOT/config['received_main']
    assert digest(received_path) == config['received_main_sha256']
    received = [json.loads(line) for line in received_path.read_text(encoding='utf-8').splitlines() if line]
    assert len(received) == len({r['cell_id'] for r in received}) == 2000
    prompts = PromptSet.model_validate(yaml.safe_load((ROOT/config['prompts']).read_text(encoding='utf-8')))
    selection = smoke_selection(plan, 2)
    smoke_ids = set(selection['sample_ids'])
    rows = {r.sample_id:r for r in plan.rows}
    cells = [c for c in plan.cells if c.model == 'gemma']
    old_by_id = {r['cell_id']:r for r in received}
    assert set(old_by_id) == {c.cell_id for c in cells}
    phases = {'baseline_replication':[], 'format_smoke':[], 'format_full_remaining':[]}
    for cell in cells:
        row = rows[cell.sample_id]
        assert old_by_id[cell.cell_id]['prompt_hash'] == cell.prompt_hash
        shared = dict(baseline_cell_id=cell.cell_id, sample_id=cell.sample_id, language=cell.language,
                      task=row.task, source_dataset=row.source_dataset, image_sha256=row.image_sha256,
                      source_row_sha256=cell.source_row_sha256, ground_truth=row.ground_truth)
        prompt = render_prompt(row, cell.language, prompts)
        new = dict(shared, phase='format_smoke' if row.sample_id in smoke_ids else 'format_full_remaining',
                   prompt_text=prompt, prompt_hash=hashlib.sha256(prompt.encode('utf-8')).hexdigest(),
                   max_new_tokens=32, prompt_variant=prompts.prompt_version)
        phases[new['phase']].append(new)
        if row.sample_id in smoke_ids:
            phases['baseline_replication'].append(dict(shared,phase='baseline_replication',
                prompt_text=cell.prompt_text,prompt_hash=cell.prompt_hash,max_new_tokens=8,
                prompt_variant='frozen_baseline_replication'))
    protocol = dict(schema_version='gemma_format_check_protocol_v1',scope=SCOPE,
        baseline_protocol_hash=plan.protocol_hash, baseline_protocol=plan.protocol,
        configuration=config,config_sha256=digest(config_path),
        prompts_sha256=digest(ROOT/config['prompts']),runner_sha256=digest(Path(__file__)),
        phases=phases, baseline_replication_cells=16, diagnostic_cells=2000,
        selection_policy='First two sample IDs of each task, both languages; no selection by outputs',
        joint_intervention='New format instruction and max_new_tokens 8->32; not a single-factor causal study',
        authorization='reports/stage1/v30/authorization.json')
    assert len(phases['baseline_replication']) == len(phases['format_smoke']) == 16
    assert len(phases['format_full_remaining']) == 1984
    return config, plan, phases, old_by_id, protocol, canonical_hash(protocol)


def summarize(records, fingerprint, stop_reason, load_status):
    result = dict(schema_version='gemma_format_check_summary_v1',scope=SCOPE,
                  diagnostic_protocol_hash=fingerprint,updated_at_utc=stamp(),
                  stop_reason=stop_reason,model_load_status=load_status,expected_new_format_cells=2000,
                  primary_baseline_replaced=False,phases={})
    for phase, expected in [('baseline_replication',16),('format_smoke',16),('format_full_remaining',1984)]:
        part = [r for r in records if r['phase']==phase]
        result['phases'][phase] = dict(expected=expected,recorded=len(part),missing=expected-len(part),
            valid=sum(r['valid'] for r in part),invalid=sum(r['run_status']=='success' and not r['valid'] for r in part),
            failed=sum(r['run_status']=='failed' for r in part))
    new = [r for r in records if r['phase']!='baseline_replication']
    result['diagnostic_recorded'] = len(new)
    result['diagnostic_complete'] = len(new)==2000 and not any(r['run_status']=='failed' for r in new)
    result['by_language_task'] = {}
    for lang,task in sorted({(r['language'],r['task']) for r in new}):
        part = [r for r in new if r['language']==lang and r['task']==task]
        result['by_language_task'][lang+':'+task] = dict(recorded=len(part),valid=sum(r['valid'] for r in part),
            invalid=sum(r['run_status']=='success' and not r['valid'] for r in part),
            failed=sum(r['run_status']=='failed' for r in part),correct=sum(r.get('correct') is True for r in part))
    return result


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--config',default='configs/diagnostics/gemma_format_check_v1.json')
    parser.add_argument('--run-id',default='gemma_format_check_v1')
    parser.add_argument('--execute',action='store_true')
    parser.add_argument('--resume',action='store_true')
    args = parser.parse_args(argv)
    if not re.fullmatch(r'[A-Za-z0-9_-]{1,80}',args.run_id):
        parser.error('Use a simple versioned run ID')
    config_path = (ROOT/args.config).resolve()
    assert config_path.is_relative_to(ROOT)
    config,plan,phases,original,protocol,fingerprint = build_job(config_path)
    target = ROOT/'results/diagnostics'/args.run_id
    if not args.execute:
        print(json.dumps(dict(scope=SCOPE,diagnostic_protocol_hash=fingerprint,new_gpu_calls=0,
            phase_cells={k:len(v) for k,v in phases.items()},output=str(target),protocol_gates='passed'),indent=2))
        return 0
    authorization = read_json(ROOT/protocol['authorization'])
    assert authorization['scope'] == SCOPE and authorization['approved_by'] == 'user_in_current_conversation'
    assert authorization['max_baseline_replication_cells'] == 16 and authorization['max_new_format_cells'] == 2000
    os.environ['HF_HOME'] = str(ROOT/'.cache/huggingface')
    os.environ['HF_HUB_OFFLINE'] = os.environ['TRANSFORMERS_OFFLINE'] = '1'
    from vlmbench.baseline_runtime import MainAdapter, GenerationResult, prepare_main_image, code_state
    from vlmbench.image_ab import ObservedProcessor
    from vlmbench.parse import parse_response
    from vlmbench.pilot_runtime import safe_error
    from vlmbench.environment import inspect_environment
    environment = inspect_environment()
    # Bind runtime packages/GPU, not the environment inspector's timestamp.
    identity = dict(diagnostic_protocol_hash=fingerprint,run_id=args.run_id,
        packages=environment['packages'],gpus=environment['gpus'],python=environment['python'],
        authorization_sha256=digest(ROOT/protocol['authorization']))
    target.mkdir(parents=True,exist_ok=True)
    raw_path,meta_path = target/'gemma.jsonl',target/'gemma.meta.json'
    if meta_path.exists():
        if not args.resume or read_json(meta_path)['identity'] != identity:
            raise ValueError('Run exists or runtime identity differs; no overwrites or incompatible resume')
    else:
        if raw_path.exists():
            raise ValueError('Checkpoint has no identity metadata')
        atomic_json(meta_path,dict(identity=identity,protocol=protocol,environment=environment,
            source_code_state=code_state(plan.root),diagnostic_code_state=code_state(ROOT),created_at_utc=stamp()))
    expected = {(p['phase'],p['baseline_cell_id']):p for group in phases.values() for p in group}
    records = load_checkpoint(raw_path,expected,fingerprint,parse_response)
    if any(r['run_status']=='failed' for r in records):
        raise ValueError('Prior failure retained; no automatic retry or fallback')
    completed = {(r['phase'],r['baseline_cell_id']) for r in records}
    if len(records)==2016:
        print('Already completed; no model loaded.')
        return 0
    adapter,observer = MainAdapter(plan,'gemma',True),None
    stop_reason,load_status = None,'not_started'
    try:
        print('Loading pinned Gemma NF4/BF16, offline; no precision/offload fallback.',flush=True)
        try:
            adapter.load_model()
            load_status='loaded'
            observer=ObservedProcessor(adapter.adapter.processor)
            adapter.adapter.processor=observer
            import torch
            free,total=torch.cuda.mem_get_info(0)
            atomic_json(target/'model_load.json',dict(status='loaded',at_utc=stamp(),free_mib=free/1024**2,
                total_mib=total/1024**2,allocated_mib=torch.cuda.memory_allocated()/1024**2,
                native_bf16=torch.cuda.is_bf16_supported(including_emulation=False)))
        except Exception as exc:
            load_status='failed'
            stop_reason='model_load_failed_no_fallback'
            atomic_json(target/'load_error.json',dict(at_utc=stamp(),error=safe_error(exc),
                diagnostic_protocol_hash=fingerprint,precision='nf4_bf16'))
            return 2
        by_sample={r.sample_id:r for r in plan.rows}
        for phase,queue in phases.items():
            if phase=='format_full_remaining':
                smoke=[r for r in records if r['phase']=='format_smoke']
                if len(smoke)!=16 or not all(r['valid'] for r in smoke):
                    stop_reason='format_smoke_not_all_valid_no_full_run'
                    break
            for item in queue:
                key=(phase,item['baseline_cell_id'])
                if key in completed:
                    continue
                # Only the declared prompt and token budget change between phases.
                adapter.adapter.config.max_new_tokens=item['max_new_tokens']
                row=by_sample[item['sample_id']]
                record=dict(item,schema_version='gemma_format_check_prediction_v1',scope=SCOPE,
                    diagnostic_protocol_hash=fingerprint,baseline_protocol_hash=plan.protocol_hash,
                    recorded_at_utc=stamp(),run_status='failed',valid=False,error=None,raw_response=None,
                    parsed_prediction=None,invalid_reason=None,correct=False)
                try:
                    image_path=plan.root/row.image_path
                    if digest(image_path)!=row.image_sha256:
                        raise ValueError('Source image hash changed')
                    image,size=prepare_main_image(image_path,plan.config.preprocess)
                    record.update(original_image_size_wh=size,processor_input_size_wh=list(image.size))
                    observer.last={}
                    result=GenerationResult.model_validate(adapter.generate(image,item['prompt_text']))
                    record.update(result.model_dump(exclude_none=True))
                    if record['generation_trace']['all_raw_logits_finite'] is not True:
                        raise RuntimeError('Non-finite logits; no retry or dtype fallback')
                    parsed=parse_response(record['raw_response'],item['task'])
                    record.update(run_status='success',valid=parsed.status=='valid',parsed_prediction=parsed.prediction,
                        invalid_reason=None if parsed.status=='valid' else parsed.reason,
                        correct=parsed.status=='valid' and type(parsed.prediction) is type(row.ground_truth)
                                and parsed.prediction==row.ground_truth,
                        processor_observation=observer.last,
                        peak_reserved_mib=adapter.adapter.torch.cuda.max_memory_reserved()/1024**2)
                    if phase=='baseline_replication':
                        old=original[item['baseline_cell_id']]
                        record['received_baseline_raw_equal']=record['raw_response']==old['raw_response']
                        record['received_baseline_parsed_equal']=record['parsed_prediction']==old['parsed_prediction']
                except Exception as exc:
                    record.update(run_status='failed',valid=False,error=safe_error(exc),invalid_reason='GENERATION_FAILED')
                    cuda=adapter.adapter.torch.cuda
                    free,total=cuda.mem_get_info(0)
                    record['error_memory']=dict(free_mib=free/1024**2,total_mib=total/1024**2,
                        allocated_mib=cuda.memory_allocated()/1024**2,reserved_mib=cuda.memory_reserved()/1024**2,
                        peak_allocated_mib=cuda.max_memory_allocated()/1024**2)
                    stop_reason='generation_failed_no_automatic_retry_or_config_change'
                append_record(raw_path,record)
                records.append(record)
                completed.add(key)
                print(json.dumps(dict(phase=phase,recorded=len(records),language=item['language'],
                    task=item['task'],status=record['run_status'],valid=record['valid']),ensure_ascii=False),flush=True)
                if stop_reason:
                    break
            atomic_json(target/'gemma.summary.json',summarize(records,fingerprint,stop_reason,load_status))
            if stop_reason:
                break
    finally:
        atomic_json(target/'gemma.summary.json',summarize(records,fingerprint,stop_reason,load_status))
        adapter.unload_model()
    return 0 if len(records)==2016 and not stop_reason else 2


if __name__=='__main__':
    raise SystemExit(main())
