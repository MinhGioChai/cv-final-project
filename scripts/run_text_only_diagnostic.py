"""Prepare/inspect a separately approved text-only diagnostic; never auto-execute GPU."""
import argparse
import json
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
from vlmbench.text_only_diagnostic import build_diagnostic_plan, phase_cells, atomic_json, run_phase, analyze_saved, prepare_text_inputs


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('command',choices=['plan','processor-probe','run','analyze'])
    parser.add_argument('--config',default='configs/diagnostics/text_only_v1.json')
    parser.add_argument('--model',choices=['qwen','gemma'])
    parser.add_argument('--phase',choices=['smoke','full'],default='smoke')
    parser.add_argument('--execute',action='store_true')
    parser.add_argument('--authorization',type=Path)
    args=parser.parse_args(argv)
    plan=build_diagnostic_plan(ROOT,args.config)
    if args.command=='plan':
        summary=dict(scope=plan['identity']['scope'],plan_hash=plan['plan_hash'],identity=plan['identity'],
                     full_cells=len(plan['grid']),smoke_cells=sum(len(phase_cells(plan,m,'smoke')) for m in ['qwen','gemma']),
                     smoke_ids=sorted({c['sample_id'] for c in plan['grid'] if c['smoke_selected']}),
                     GPU_execution_approved=False,new_model_calls=0)
        atomic_json(plan['output']/'plan.json',summary)
        print(json.dumps({k:v for k,v in summary.items() if k!='identity'},indent=2))
    elif args.command=='processor-probe':
        import os
        os.environ['CUDA_VISIBLE_DEVICES']='-1';os.environ['HF_HUB_OFFLINE']='1'
        from transformers import AutoProcessor
        results=[]
        for model in ['qwen','gemma']:
            spec=plan['frozen'].config.models[model]
            cache=ROOT/'.cache/huggingface/hub'/('models--'+spec.model_id.replace('/','--'))/'snapshots'/spec.revision
            kwargs=dict(local_files_only=True,trust_remote_code=False)
            kwargs.update(dict(min_pixels=200704,max_pixels=401408) if model=='qwen' else dict(use_fast=False,do_pan_and_scan=False))
            processor=AutoProcessor.from_pretrained(str(cache),**kwargs)
            unique={};counts={}
            for c in plan['grid']:
                if c['model']!=model:continue
                _,p=prepare_text_inputs(processor,c['prompt_text'])
                unique.setdefault(c['dataset']+':'+c['language'],set()).add(p['input_hash'])
                counts[c['dataset']+':'+c['language']]=counts.get(c['dataset']+':'+c['language'],0)+1
            results.append(dict(model=model,revision=spec.revision,cells=counts,unique_inputs={k:len(v) for k,v in unique.items()},
                                input_has_image_tokens=False,model_loaded=False,new_model_calls=0))
        atomic_json(plan['output']/'cpu_processor_probe.json',dict(plan_hash=plan['plan_hash'],results=results))
        print(json.dumps(results,indent=2))
    elif args.command=='run':
        if not args.model:parser.error('--model is required')
        print(json.dumps(run_phase(plan,args.model,args.phase,execute=args.execute,authorization=args.authorization)))
    else:print(json.dumps(analyze_saved(plan)))


if __name__=='__main__':main()
