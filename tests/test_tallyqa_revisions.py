"""Synthetic confirmation/source fixtures; no approvals written to project data."""
import json
from pathlib import Path

from PIL import Image
import pytest
import yaml

from vlmbench.baseline_contract import build_plan,PET_LABELS
from vlmbench.baseline_runtime import run_main
from vlmbench.datasets.candidates import Candidate
from vlmbench.io_utils import read_manifest,sha256_file,write_json,write_manifest
from vlmbench.reviews import canonical_hash
from vlmbench.tallyqa_revisions import (Registry,Revision,Decision,IDS,Round,load_registry,review_context,
    revision_hash,materialize,verify_integration,export_confirmation)

REPO=Path(__file__).resolve().parents[1]


@pytest.fixture
def revision_project(tmp_path,row_factory):
    root=tmp_path;rows=[];candidates=[]
    specs=[('repope','object_existence','no','random'),('vsr','spatial','yes','synthetic'),
        ('oxford_pet','fine_grained','A','synthetic'),('tallyqa','counting',4,'complex'),
        ('tallyqa','counting',2,'complex'),('tallyqa','counting',4,'simple')]
    for i,(dataset,task,truth,category) in enumerate(specs):
        path=root/f'image{i}.jpg';Image.new('RGB',(15+i,12),color=(i*30,40,90)).save(path)
        sid=IDS[i-3] if i>=3 else f'synthetic_test_only_{dataset}'
        meta={'synthetic_test_only':True,'image_namespace':dataset,'source_revision':'a'*40,
            'source_record_sha256':canonical_hash({'synthetic':i}),'issimple':category=='simple','data_source':'synthetic_source',
            'main_review':{'scope':'synthetic_original_history_preserved'}}
        if dataset=='oxford_pet':meta['candidate_labels']=PET_LABELS
        row=row_factory(sample_id=sid,source_dataset=dataset,task=task,ground_truth=truth,category=category,
            is_pilot=False,image_id=str(i),image_path=path.name,image_sha256=sha256_file(path),
            question_en=f'synthetic old EN {i}',question_vi=f'synthetic old VI {i}',
            translation_status='requires_review',metadata=meta)
        rows.append(row)
        candidates.append(Candidate(**{k:getattr(row,k) for k in ('sample_id','source_dataset','source_split','source_row_id',
            'image_id','task','category','question_en','ground_truth')},source_revision=meta['source_revision'],
            source_record_sha256=meta['source_record_sha256'],image_namespace=dataset,source_image_ref=path.name,metadata={}))
    base=root/'base.csv';write_manifest(base,rows)
    (root/'selection.jsonl').write_text(''.join(c.model_dump_json()+'\n' for c in candidates),encoding='utf-8')
    write_json(root/'source_evidence.json',{'scope':'synthetic_test_only'})
    records=[Revision(sample_id=sid,original=rows[i+3],question_en=f'synthetic revised EN {i}',
        question_vi=f'synthetic revised VI {i}',ground_truth=[1,4,2][i],reason='synthetic ambiguity correction',
        final_text_confirmed=True,proposed_category=['simple','complex','complex'][i],category_basis='synthetic criterion') for i,sid in enumerate(IDS)]
    registry=Registry(schema_version='tallyqa_manual_revisions_v1',revision_id='synthetic_test_only_revision',
        recorded_at='2026-11-26T10:00:00Z',base_manifest='base.csv',base_manifest_sha256=sha256_file(base),
        source_files_sha256={'source_evidence.json':sha256_file(root/'source_evidence.json')},records=records)
    write_json(root/'registry.json',registry.model_dump())
    cfg=yaml.safe_load((REPO/'configs/baseline_v3_option_b_v1.yaml').read_text(encoding='utf-8'))
    cfg.update(manifests=['staged.csv'],annotation_revisions='registry.json',source_selection='selection.jsonl',
        pilot_manifest='pilot.csv',pilot_exclusions='exclusions.json',prompts='prompts.yaml',
        targets={'repope':1,'vsr':1,'oxford_pet':1,'tallyqa':3})
    pilot=row_factory(sample_id='synthetic_test_only_pilot',image_id='pilot')
    write_manifest(root/'pilot.csv',[pilot]);write_json(root/'exclusions.json',{'images':[]})
    (root/'prompts.yaml').write_bytes((REPO/'configs/prompts_baseline_v1.yaml').read_bytes())
    (root/'run.yaml').write_text(yaml.safe_dump(cfg),encoding='utf-8')
    return root,registry,cfg


def confirmations(root,registry,*,only_a=False,categories=None):
    decisions=[]
    for i,r in enumerate(registry.records):
        d=Decision(sample_id=r.sample_id)
        for slot,who in [('reviewer_a','synthetic_test_only_A'),('reviewer_b','synthetic_test_only_B')]:
            if only_a and slot=='reviewer_b':continue
            setattr(d,slot,Round(status='approved',reviewer_id=who,attested_at='2026-11-26T12:00:00Z',
                revision_sha256=revision_hash(r),en_vi_equivalent=True,image_label_confirmed=True,
                observed_count=r.ground_truth,complexity=categories[i] if categories else r.proposed_category))
        decisions.append(d.model_dump())
    payload={'context':review_context(root,'registry.json',registry),'decisions':decisions}
    write_json(root/'reviews.json',payload);return payload


def test_pending_revision_retains_all_originals_images_and_other_datasets(revision_project):
    root,registry,_=revision_project;before=(root/'base.csv').read_bytes()
    rows,report=materialize(root,'registry.json')
    old={r.sample_id:r for r in read_manifest(root/'base.csv')}
    assert report['pending_revisions']==3 and report['approved_revisions']==0
    assert report['category_counts']=={'needs_confirmation':3}
    assert (root/'base.csv').read_bytes()==before and len(rows)==6
    for row in rows:
        if row.sample_id not in IDS:assert row==old[row.sample_id];continue
        assert row.metadata['annotation_origin']=='custom_reannotated' and row.qa_status=='pending'
        assert row.metadata['annotation_revision']['original_row']==old[row.sample_id].model_dump()
        assert row.image_path==old[row.sample_id].image_path and row.image_sha256==old[row.sample_id].image_sha256
        assert row.category=='needs_confirmation' and row.metadata['issimple'] is None
    write_manifest(root/'staged.csv',rows)
    plan=build_plan(root,root/'run.yaml')
    assert plan.summary()['blocking_counts']=={'MAIN_QA_NOT_APPROVED':6,'BASELINE_NOT_FROZEN':1,'FREEZE_RECEIPT_REQUIRED':1}
    assert len(plan.cells)==24 and not plan.summary()['execution_ready']
    def forbidden():raise AssertionError('No model/environment access')
    with pytest.raises(ValueError,match='Main execution blocked'):
        run_main(plan,alias='qwen',run_id='synthetic',platform_name='local',output='results/main/synthetic.jsonl',execute=True,environment_provider=forbidden)


def test_actual_two_confirmations_bind_final_revision_and_protect_freeze(revision_project):
    root,registry,_=revision_project;confirmations(root,registry)
    rows,report=materialize(root,'registry.json','reviews.json')
    originals,valid,inputs=verify_integration(root,rows,'registry.json')
    assert valid==set(IDS) and set(originals)==set(IDS) and root/'reviews.json' in inputs
    assert report['category_counts']=={'simple':1,'complex':2}
    write_manifest(root/'staged.csv',rows);plan=build_plan(root,root/'run.yaml')
    assert plan.summary()['blocking_counts']=={'MAIN_QA_NOT_APPROVED':3,'BASELINE_NOT_FROZEN':1,'FREEZE_RECEIPT_REQUIRED':1}
    assert 'reviews.json' in plan.protocol['inputs_sha256'] and not plan.summary()['execution_ready']


def test_a_alone_and_category_disagreement_cannot_approve(revision_project):
    root,registry,_=revision_project
    confirmations(root,registry,only_a=True);_,report=materialize(root,'registry.json','reviews.json')
    assert report['approved_revisions']==0
    p=confirmations(root,registry);p['decisions'][0]['reviewer_b']['complexity']='complex';write_json(root/'reviews.json',p)
    rows,report=materialize(root,'registry.json','reviews.json')
    assert report['approved_revisions']==2 and next(r for r in rows if r.sample_id==IDS[0]).category=='needs_confirmation'


@pytest.mark.parametrize('change',['same_id','wrong_count','missing_equivalence','stale_hash','unconfirmed_text','modified_proof',
    'wrong_registry_ids','changed_image','edited_source','changed_revised_row','other_dataset_gt','no_registry'])
def test_bad_evidence_or_unauthorized_changes_block(revision_project,change):
    root,registry,cfg=revision_project
    p=confirmations(root,registry)
    if change=='same_id':p['decisions'][0]['reviewer_b']['reviewer_id']='SYNTHETIC_TEST_ONLY_a'
    elif change=='wrong_count':p['decisions'][0]['reviewer_a']['observed_count']=9
    elif change=='missing_equivalence':p['decisions'][0]['reviewer_a']['en_vi_equivalent']=False
    elif change=='stale_hash':p['decisions'][0]['reviewer_a']['revision_sha256']='0'*64
    elif change=='unconfirmed_text':
        registry.records[0].final_text_confirmed=False;write_json(root/'registry.json',registry.model_dump())
        p=confirmations(root,registry)
    elif change=='modified_proof':p['context']['registry_sha256']='0'*64
    elif change=='wrong_registry_ids':
        registry.records[0].sample_id='not_selected';write_json(root/'registry.json',registry.model_dump())
    elif change=='changed_image':(root/registry.records[0].original.image_path).write_bytes(b'changed')
    elif change=='edited_source':
        (root/'source_evidence.json').write_text('{}')
    write_json(root/'reviews.json',p)
    if change in {'changed_revised_row','other_dataset_gt','no_registry'}:
        rows,_=materialize(root,'registry.json','reviews.json')
        if change=='changed_revised_row':next(r for r in rows if r.sample_id==IDS[0]).question_vi='changed after confirmation'
        elif change=='other_dataset_gt':rows[0].ground_truth='yes'
        else:cfg['annotation_revisions']=None;(root/'run.yaml').write_text(yaml.safe_dump(cfg))
        write_manifest(root/'staged.csv',rows)
        with pytest.raises(ValueError):build_plan(root,root/'run.yaml')
    else:
        with pytest.raises(ValueError):materialize(root,'registry.json','reviews.json')


def test_classification_is_not_forced_to_original_quota(revision_project,row_factory):
    root,registry,_=revision_project
    base=read_manifest(root/'base.csv')
    for i in range(117):
        base.append(row_factory(sample_id=f'synthetic_original_tally_{i}',source_dataset='tallyqa',task='counting',ground_truth=1,
            category='simple' if i<59 else 'complex',is_pilot=False,question_vi='synthetic VI',translation_status='requires_review'))
    write_manifest(root/'base.csv',base);registry.base_manifest_sha256=sha256_file(root/'base.csv');write_json(root/'registry.json',registry.model_dump())
    confirmations(root,registry,categories=['simple']*3)
    rows,report=materialize(root,'registry.json','reviews.json')
    assert report['source_original_tallyqa']==117 and report['custom_reannotated']==3
    assert report['category_counts']=={'simple':62,'complex':58}
    assert report['category_proportions']['simple']==62/120
    assert len([r for r in rows if r.source_dataset=='tallyqa'])==120


def test_actual_confirmation_handlers_roundtrip_to_strict_backend(revision_project):
    import shutil
    import subprocess
    if not shutil.which('node'):
        pytest.skip('Node unavailable for actual inline handler test')
    root,registry,_=revision_project
    export_confirmation(root,'registry.json','exports/editor.html')
    result=subprocess.run(['node',str(REPO/'tests/tallyqa_revision_ui.cjs'),str(root/'exports/editor.html'),str(root/'reviews.json')],
        capture_output=True,text=True,encoding='utf-8')
    assert result.returncode==0,result.stderr
    rows,report=materialize(root,'registry.json','reviews.json')
    assert report['approved_revisions']==3
    assert verify_integration(root,rows,'registry.json')[1]==set(IDS)
