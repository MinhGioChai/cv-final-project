"""Analytically specified synthetic predictions; not main benchmark evidence."""
import copy
import pytest

from vlmbench.tallyqa_revisions import IDS
from vlmbench.tallyqa_sensitivity import subset_plan,evaluate_sensitivity
from vlmbench.evaluate import evaluate_run


@pytest.fixture
def tally(row_factory):
    rows=[];records=[]
    for i in range(120):
        row=row_factory(sample_id=IDS[i] if i<3 else f'synthetic_original_{i}',source_dataset='tallyqa',task='counting',
            ground_truth=2,category='simple',is_pilot=False,image_id=str(i),question_en=f'synthetic EN {i}',
            question_vi=f'synthetic VI {i}',translation_status='approved',qa_status='approved',
            metadata={'synthetic_test_only':True,'annotation_origin':'custom_reannotated' if i<3 else 'original'})
        rows.append(row)
        for language in ['en','vi']:
            prediction=2
            if i==0 and language=='en':prediction=3
            if i==1 and language=='vi':prediction=3
            if i==2:prediction=3 if language=='en' else 4
            records.append({'sample_id':row.sample_id,'language':language,'model_id':'synthetic_test_only',
                'model_revision':'a'*40,'processor_revision':'a'*40,'protocol_hash':'b'*64,'run_config_hash':'c'*64,
                'source_dataset':row.source_dataset,'task':row.task,'image_id':row.image_id,'image_sha256':row.image_sha256,
                'ground_truth':row.ground_truth,'prompt_text':getattr(row,'question_'+language),'attempt':1,
                'run_status':'success','raw_response':str(prediction),'parsed_prediction':prediction,'parse_status':'valid'})
    return rows,records


def test_same_validated_raw_run_full120_original117_and_hand_metrics(tally):
    rows,records=tally;before=copy.deepcopy(records)
    result=evaluate_sensitivity(rows,records)
    assert result['same_raw_predictions'] and result['new_inferences']==0 and records==before
    full,original=result['metrics']['full'],result['metrics']['original_only']
    assert full['n_rows']==120 and original['n_rows']==117
    assert full['languages']['en']['accuracy']==118/120 and original['languages']['en']['accuracy']==1
    assert full['languages']['en']['mae_valid_only']==2/120 and full['languages']['vi']['mae_valid_only']==3/120
    assert full['paired']['disagreement_rate']==3/120 and original['paired']['disagreement_rate']==0
    assert full['paired_correctness']=={'jointly_valid_pairs':120,'excluded_pairs':0,'both_correct':117,
        'en_correct_vi_wrong':1,'en_wrong_vi_correct':1,'both_wrong':1}
    assert evaluate_run(rows,records)['groups'][0]['languages']==full['languages']


def test_invalid_coverage_and_no_valid_denominators_are_not_hidden(tally):
    rows,records=tally
    r=records[-2];r.update(raw_response='many',parsed_prediction=None,parse_status='invalid')
    result=evaluate_sensitivity(rows,records)
    assert result['metrics']['original_only']['languages']['en']['valid_rate']==116/117
    assert result['metrics']['original_only']['languages']['en']['accuracy']==116/117
    for r in records:
        if r['language']=='en':r.update(run_status='failed',raw_response=None,parsed_prediction=None,parse_status='not_attempted')
    result=evaluate_sensitivity(rows,records)
    assert result['metrics']['full']['languages']['en']['mae_valid_only'] is None
    assert result['metrics']['original_only']['paired']['disagreement_rate'] is None


def test_excluded_custom_predictions_still_undergo_full_validation(tally):
    rows,records=tally;records[0]['ground_truth']=999
    with pytest.raises(ValueError,match='differs from the manifest'):evaluate_sensitivity(rows,records)


def test_no_raw_means_not_run_and_exactly_three_exclusions_required(tally):
    rows,records=tally;plan=subset_plan(rows)
    assert plan['status']=='NOT_RUN' and plan['metrics'] is None and len(plan['original_only_ids'])==117
    with pytest.raises(ValueError,match='No saved predictions'):evaluate_sensitivity(rows,[])
    rows[4].metadata['annotation_origin']='custom_reannotated'
    with pytest.raises(ValueError):subset_plan(rows)
