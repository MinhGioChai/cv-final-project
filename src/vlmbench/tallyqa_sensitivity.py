"""120 versus 117 TallyQA sensitivity from the same validated saved predictions."""
from .evaluate import evaluate_run,seal_report,task_summary,PairedSample,is_correct
from .tallyqa_revisions import IDS


def subset_plan(rows):
    tally=[r for r in rows if r.source_dataset=='tallyqa' and r.task=='counting']
    custom={r.sample_id for r in tally if r.metadata.get('annotation_origin')=='custom_reannotated'}
    corrected=sum(r.metadata.get('annotation_origin')=='human_label_corrected' for r in tally)
    if len(tally)!=120 or custom!=set(IDS) or len({r.sample_id for r in tally})!=120:
        raise ValueError('Sensitivity requires exactly120 TallyQA rows with the three registered custom revisions')
    return {'schema_version':'tallyqa_original_only_sensitivity_v1','status':'NOT_RUN',
        'full_ids':sorted(r.sample_id for r in tally),'original_only_ids':sorted(r.sample_id for r in tally if r.sample_id not in custom),
        'custom_ids':sorted(custom),'full_samples':120,'original_only_samples':117,
        'expected_cells_per_model':{'full':240,'original_only':234},
        'interpretation':'Same raw run; 117 retained original questions (including any explicitly corrected labels), excluding the three rewritten questions. Not another benchmark or inference run.',
        'annotation_composition':{'original_qa':117-corrected,'original_questions_corrected_labels':corrected,'rewritten_qa':3},
        'metrics':None,'new_inferences':0}


def _summary(pairs):
    summary=task_summary(pairs)
    joint=[p for p in pairs if p.en.status==p.vi.status=='valid']
    summary['paired_correctness']={'jointly_valid_pairs':len(joint),'excluded_pairs':len(pairs)-len(joint),
        'both_correct':sum(is_correct(p,'en') and is_correct(p,'vi') for p in joint),
        'en_correct_vi_wrong':sum(is_correct(p,'en') and not is_correct(p,'vi') for p in joint),
        'en_wrong_vi_correct':sum(not is_correct(p,'en') and is_correct(p,'vi') for p in joint),
        'both_wrong':sum(not is_correct(p,'en') and not is_correct(p,'vi') for p in joint)}
    return summary


def evaluate_sensitivity(rows,records):
    plan=subset_plan(rows)
    if not records:raise ValueError('No saved predictions: sensitivity remains NOT_RUN')
    # Validate the complete supplied run first; never hide bad records by filtering raw rows.
    evaluation=seal_report(evaluate_run(rows,records))
    pairs=[PairedSample.model_validate(p) for p in evaluation['paired_rows'] if p['dataset']=='tallyqa' and p['task']=='counting']
    originals=[p for p in pairs if p.sample_id not in set(plan['custom_ids'])]
    return {**plan,'status':'evaluated_saved_predictions','run':evaluation['run'],'scope':evaluation['scope'],
        'source_evaluation_hash':evaluation['report_hash'],'same_raw_predictions':True,
        'metrics':{'full':_summary(pairs),'original_only':_summary(originals)},
        'policies':evaluation['policies'],'new_inferences':0}
