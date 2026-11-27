"""Synthetic attestations only; no project review decisions are authored by tests."""
import json
from pathlib import Path

from PIL import Image
import pytest

from vlmbench.adjudication_import import Registry,materialize,verify_imported,export_followup,resolution_round
from vlmbench.io_utils import read_manifest,sha256_file,write_json,write_manifest
from vlmbench.main_review_v2 import MainDecision,SLOTS
from vlmbench.review_adjudication import CaseResolution,source_context
from vlmbench.tallyqa_revisions import IDS


@pytest.fixture
def project(tmp_path,row_factory):
    root=tmp_path;original=[];resolutions=[];cases=[]
    for i in range(28):
        sid=f'synthetic_test_only_case_{i}' if i<25 else IDS[i-25]
        image=root/f'{i}.jpg';Image.new('RGB',(9+i,8),(i*7,20,50)).save(image)
        vi=f'synthetic original VI {i}'
        record=CaseResolution(sample_id=sid,question_vi=vi,resolved_ground_truth='no' if i>=12 and i<25 else 'yes',
            status='resolved' if i<25 else 'needs_discussion',adjudicator_id='synthetic_test_only_A',
            recorded_at='2026-11-26T10:00:00Z',translation_checked=True,image_label_checked=True,
            notes='synthetic source label correction' if i>=12 and i<25 else 'synthetic case')
        if i>=25:record.resolved_ground_truth=None
        decision=MainDecision(sample_id=sid,question_vi=vi)
        if i<5:
            prior=record.model_copy(update={'adjudicator_id':'synthetic_test_only_B'})
            decision.reviewer_b=resolution_round(prior)
        row=row_factory(sample_id=sid,source_dataset='repope',task='object_existence',ground_truth='yes',
            question_vi=vi,translation_status='requires_review',qa_status='pending',is_pilot=False,image_id=str(i),
            image_path=image.name,image_sha256=sha256_file(image),metadata={'synthetic_test_only':True,
                'main_review':{'decision':decision.model_dump()}})
        original.append(row);resolutions.append(record.model_dump())
        cases.append({'sample_id':sid,'source_ground_truth':'yes','question_en':row.question_en,'question_vi_final':vi,
            'image_sha256':row.image_sha256,'image_path':row.image_path})
    write_manifest(root/'original.csv',original)
    base=[r.model_copy(deep=True) for r in original]
    for r in base[25:]:r.qa_status=r.translation_status='approved'
    write_manifest(root/'base.csv',base)
    write_json(root/'cases.json',{'cases':cases});write_json(root/'summary.json',{'needs_resolution':28,'inputs_sha256':{}})
    context,_=source_context(root,cases_path='cases.json',summary_path='summary.json',manifest_path='original.csv')
    write_json(root/'received.json',{'context':context,'decisions':resolutions})
    write_json(root/'authorization.json',{'scope':'synthetic_test_only'})
    registry=Registry(schema_version='main_adjudication_import_v1',base_manifest='base.csv',base_manifest_sha256=sha256_file(root/'base.csv'),
        cases='cases.json',summary='summary.json',original_manifest='original.csv',review='received.json',
        review_sha256=sha256_file(root/'received.json'),authorization='authorization.json',authorization_sha256=sha256_file(root/'authorization.json'),
        followup_manifest='data/reviews/final20.csv')
    write_json(root/'registry.json',registry.model_dump())
    return root,registry


def test_real_record_conversion_reuses_only_eligible_approvals_preserves_history(project):
    root,reg=project
    rows,summary=materialize(root,'registry.json')
    assert summary['resolved_imported']==25 and summary['accepted_resolutions']==5 and summary['pending_resolutions']==20
    assert len(summary['label_changes'])==13 and summary['approved_main']==8
    base=read_manifest(root/'base.csv')
    for row,old in zip(rows,base):
        if row.sample_id in IDS:assert row==old;continue
        assert row.image_sha256==old.image_sha256
        assert row.metadata['adjudication_import']['original_row']==old.model_dump()
        assert row.metadata['main_review']['decision']['reviewer_a']['translation']['reviewed_at']=='2026-11-26T10:00:00Z'
    assert len(verify_imported(root,rows,'registry.json')[1])==5


@pytest.mark.parametrize('change',['proof','authorization','base','wrong_ids','metadata_tamper','GT_tamper','fake_approved','missing_row'])
def test_tampering_cannot_authorize_labels_or_create_second_reviewer(project,change):
    root,reg=project
    rows,_=materialize(root,'registry.json')
    if change in {'proof','authorization','base'}:
        target={'proof':'received.json','authorization':'authorization.json','base':'base.csv'}[change]
        (root/target).write_bytes(b'changed')
    elif change=='wrong_ids':
        payload=json.loads((root/'received.json').read_text());payload['decisions'][0]['status']='needs_discussion'
        write_json(root/'received.json',payload);reg.review_sha256=sha256_file(root/'received.json');write_json(root/'registry.json',reg.model_dump())
    elif change=='metadata_tamper':rows[0].metadata['adjudication_import']['resolution']['adjudicator_id']='forged'
    elif change=='GT_tamper':rows[12].ground_truth='yes'
    elif change=='fake_approved':rows[8].qa_status=rows[8].translation_status='approved'
    elif change=='missing_row':rows.pop(0)
    with pytest.raises((ValueError,OSError)):verify_imported(root,rows,'registry.json')


def followup(root):
    receipt=export_followup(root,'registry.json','exports/followup.html')
    packet=read_manifest(root/'data/reviews/final20.csv')
    payload={'context':receipt['context'],'decisions':[]}
    for row in packet:
        d=MainDecision.model_validate(row.metadata['main_review']['decision'])
        resolution=CaseResolution(sample_id=row.sample_id,question_vi=row.question_vi,resolved_ground_truth=row.ground_truth,
            status='resolved',adjudicator_id='synthetic_test_only_C',recorded_at='2026-11-26T12:00:00Z',
            translation_checked=True,image_label_checked=True)
        d.reviewer_b=resolution_round(resolution);payload['decisions'].append(d.model_dump())
    write_json(root/'followup.json',payload)
    return payload


def test_actual_v2_backend_for_second_person_keeps_closed_gate_until_their_record(project):
    root,reg=project;followup(root)
    rows,summary=materialize(root,'registry.json','followup.json')
    assert summary['accepted_resolutions']==25 and summary['pending_resolutions']==0
    assert len(verify_imported(root,rows,'registry.json')[1])==25
    assert summary['new_inferences']==0 and not summary['main_frozen']


def test_composed_and_decomposed_vietnamese_id_are_not_two_people(project):
    import unicodedata
    root,reg=project
    raw=json.loads((root/'received.json').read_text())
    raw['decisions'][5]['adjudicator_id']='synthetic_test_only_é'
    write_json(root/'received.json',raw)
    reg.review_sha256=sha256_file(root/'received.json');write_json(root/'registry.json',reg.model_dump())
    payload=followup(root)
    item=next(d for d in payload['decisions'] if d['sample_id']=='synthetic_test_only_case_5')
    for part in ('translation','image_qa'):
        item['reviewer_b'][part]['reviewer_id']=unicodedata.normalize('NFD','synthetic_test_only_é')
    write_json(root/'followup.json',payload)
    with pytest.raises(ValueError,match='distinct reviewers'):materialize(root,'registry.json','followup.json')


@pytest.mark.parametrize('change',['same_person','change_A','change_VI','wrong_count','wrong_context','packet'])
def test_followup_cannot_replace_adjudicator_or_final_text(project,change):
    root,reg=project;payload=followup(root)
    if change=='same_person':
        for part in ['translation','image_qa']:payload['decisions'][0]['reviewer_b'][part]['reviewer_id']='synthetic_test_only_A'
    elif change=='change_A':payload['decisions'][0]['reviewer_a']['translation']['notes']='forged change'
    elif change=='change_VI':payload['decisions'][0]['question_vi']='another question'
    elif change=='wrong_count':payload['decisions'][0]['reviewer_b']['image_qa']['observed_answer']='no'
    elif change=='wrong_context':payload['context']['manifest_sha256']='0'*64
    else:(root/'data/reviews/final20.csv').write_bytes(b'changed')
    write_json(root/'followup.json',payload)
    with pytest.raises(ValueError):materialize(root,'registry.json','followup.json')
