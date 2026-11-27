"""Import source-bound human resolutions without turning one reviewer into two."""
import base64
from collections import Counter
import hashlib
import json
from pathlib import Path
import unicodedata

from pydantic import BaseModel, ConfigDict, Field

from .io_utils import atomic_bytes, manifest_bytes, read_manifest, sha256_file
from .main_review import Decision
from .main_review_v2 import MainDecision, ReviewRound, SLOTS, TEMPLATE, context, import_review, _validate_round
from .review_adjudication import CaseResolution, source_context, validate_payload
from .tallyqa_revisions import inside, IDS

POLICY='source_bound_adjudication_import_v1'


class Registry(BaseModel):
    model_config=ConfigDict(extra='forbid',strict=True)
    schema_version: str=Field(pattern='^main_adjudication_import_v1$')
    base_manifest: str
    base_manifest_sha256: str
    cases: str
    summary: str
    original_manifest: str
    review: str
    review_sha256: str
    authorization: str
    authorization_sha256: str
    followup_manifest: str


def load_sources(root,path):
    root=root.resolve();reg_path=inside(root,path)
    reg=Registry.model_validate_json(reg_path.read_text(encoding='utf-8'))
    for name,digest in [(reg.base_manifest,reg.base_manifest_sha256),(reg.review,reg.review_sha256),
                        (reg.authorization,reg.authorization_sha256)]:
        if sha256_file(inside(root,name))!=digest:raise ValueError('Adjudication registry input changed')
    ctx,cards=source_context(root,cases_path=reg.cases,summary_path=reg.summary,manifest_path=reg.original_manifest)
    payload=json.loads(inside(root,reg.review).read_text(encoding='utf-8-sig'))
    validate_payload(payload,ctx,cards)
    resolved={d['sample_id']:CaseResolution.model_validate(d) for d in payload['decisions'] if d['status']=='resolved'}
    if len(cards)!=28 or len(resolved)!=25 or set(ctx['sample_ids'])-set(resolved)!=set(IDS):
        raise ValueError('Only the 25 resolved cases of the original 28-case submission are eligible')
    base=read_manifest(inside(root,reg.base_manifest))
    lookup={r.sample_id:r for r in base}
    originals={r.sample_id:r for r in read_manifest(inside(root,reg.original_manifest))}
    if len(base)!=len(lookup) or not set(resolved)<=set(lookup):raise ValueError('Invalid adjudication base IDs')
    for sid in resolved:
        if lookup[sid]!=originals[sid] or lookup[sid].source_dataset not in {'repope','tallyqa'}:
            raise ValueError('Resolved cases must retain their exact original pending source rows')
        if lookup[sid].qa_status==lookup[sid].translation_status=='approved':
            raise ValueError('Adjudication cannot overwrite an already approved sample')
    inputs=[reg_path,*[inside(root,p) for p in (reg.base_manifest,reg.review,reg.authorization)],
        *[inside(root,p) for p in ctx['source_files_sha256']]]
    return reg,base,resolved,list(dict.fromkeys(inputs))


def resolution_round(decision):
    """Faithful representation of a recorded resolved decision, retaining its actual ID/time."""
    common={'status':'approved','reviewer_id':decision.adjudicator_id,'reviewed_at':decision.recorded_at,
        'reviewed_question_vi':decision.question_vi,'notes':decision.notes}
    return ReviewRound(translation=Decision(**common),image_qa=Decision(**common,observed_answer=str(decision.resolved_ground_truth)))


def seed_decision(row,resolution):
    decision=MainDecision(sample_id=row.sample_id,question_vi=resolution.question_vi,reviewer_a=resolution_round(resolution))
    # A prior rejection/observation is never upgraded. Reuse only a complete actual
    # approval on unchanged VI/truth, by an identity distinct from the adjudicator.
    if row.question_vi==resolution.question_vi and row.ground_truth==resolution.resolved_ground_truth:
        old=MainDecision.model_validate(row.metadata['main_review']['decision'])
        owner=unicodedata.normalize('NFC',_validate_round(row,decision.reviewer_a,decision.question_vi))
        for slot in SLOTS:
            candidate=getattr(old,slot)
            prior=_validate_round(row,candidate,decision.question_vi)
            if prior and unicodedata.normalize('NFC',prior)!=owner and candidate.translation.status==candidate.image_qa.status=='approved':
                decision.reviewer_b=candidate;break
    return decision


def complete(row,decision):
    owners=[_validate_round(row,getattr(decision,s),decision.question_vi) for s in SLOTS]
    owners=[unicodedata.normalize('NFC',owner) if owner else None for owner in owners]
    if owners[0] and owners[0]==owners[1]:raise ValueError('Adjudication still requires two distinct reviewers')
    return bool(all(owners) and all(getattr(decision,s).translation.status==getattr(decision,s).image_qa.status=='approved' for s in SLOTS))


def materialize(root,path,followup=None):
    root=root.resolve();reg,base,resolutions,inputs=load_sources(root,path)
    result=[];changed_labels=[];changed_vi=[]
    for row in base:
        if row.sample_id not in resolutions:result.append(row);continue
        d=resolutions[row.sample_id];decision=seed_decision(row,d)
        data=row.model_dump()
        label_changed=row.ground_truth!=d.resolved_ground_truth
        if label_changed:changed_labels.append(row.sample_id)
        if row.question_vi!=d.question_vi:changed_vi.append(row.sample_id)
        data.update(question_vi=d.question_vi,ground_truth=d.resolved_ground_truth,qa_status='pending',translation_status='requires_review')
        if label_changed:
            data['ground_truth_source']='human_label_corrected:'+sha256_file(inside(root,reg.review))+':'+row.sample_id
            data['metadata']['annotation_origin']='human_label_corrected'
        data['metadata']['adjudication_import']={'policy':POLICY,'registry':inside(root,path).relative_to(root).as_posix(),
            'registry_sha256':sha256_file(inside(root,path)),'original_row':row.model_dump(),
            'resolution':d.model_dump(),'followup_review':followup,
            'followup_sha256':sha256_file(inside(root,followup)) if followup else None}
        data['metadata']['main_review']={'schema_version':'main_review_v2','policy':'two_reviewers_translation_and_image_v2',
            'decision':decision.model_dump(),'review_sha256':sha256_file(inside(root,reg.review)),
            'operator':'adjudication_import','provenance':'Resolved human attestation plus eligible unchanged prior approval; not newly authored approvals'}
        from .schemas import ManifestRow
        candidate=ManifestRow.model_validate(data)
        if complete(candidate,decision):candidate.qa_status=candidate.translation_status='approved'
        result.append(candidate)
    pending=[r for r in result if r.sample_id in resolutions and r.qa_status!='approved']
    if followup:
        # The existing v2 importer checks context, images, identities, history and final VI.
        # Its packet is derived deterministically from this registry with no followup.
        seed,_=materialize(root,path)
        packet=[r for r in seed if r.sample_id in resolutions and r.qa_status!='approved']
        packet_path=inside(root,reg.followup_manifest)
        if packet_path.read_bytes()!=manifest_bytes(packet):raise ValueError('Followup packet changed')
        raw=json.loads(inside(root,followup).read_text(encoding='utf-8'))
        expected={r.sample_id:MainDecision.model_validate(r.metadata['main_review']['decision']) for r in packet}
        for entry in raw.get('decisions',[]):
            d=MainDecision.model_validate(entry);prior=expected.get(d.sample_id)
            if not prior or d.question_vi!=prior.question_vi or d.reviewer_a!=prior.reviewer_a:
                raise ValueError('Preserve adjudicator attestation and final VI; new edits need another revision')
        imported,_=import_review(packet,manifest_path=packet_path,root=root,review_path=inside(root,followup),operator='adjudication_followup_import')
        replacements={r.sample_id:r for r in imported}
        for r in imported:
            complete(r,MainDecision.model_validate(r.metadata['main_review']['decision']))
            r.metadata['adjudication_import']['followup_review']=followup
            r.metadata['adjudication_import']['followup_sha256']=sha256_file(inside(root,followup))
        result=[replacements.get(r.sample_id,r) for r in result]
    accepted=[r.sample_id for r in result if r.sample_id in resolutions and r.qa_status==r.translation_status=='approved']
    return result,{'resolved_imported':len(resolutions),'accepted_resolutions':len(accepted),'accepted_ids':accepted,
        'pending_resolutions':len(resolutions)-len(accepted),'label_changes':changed_labels,'translation_changes':changed_vi,
        'approved_main':sum(r.qa_status==r.translation_status=='approved' for r in result),
        'new_inferences':0,'main_frozen':False,'human_approval_source':'Existing recorded attestations; no timestamps/statuses overwritten'}


def verify_imported(root,rows,path):
    reg,_,resolutions,inputs=load_sources(root,path)
    actual=[r for r in rows if 'adjudication_import' in r.metadata]
    if len(actual)!=25 or {r.sample_id for r in actual}!=set(resolutions):raise ValueError('Exactly 25 bound adjudications required')
    followups={r.metadata['adjudication_import'].get('followup_review') for r in actual}
    if len(followups)!=1:raise ValueError('Adjudication followup proof paths differ')
    followup=next(iter(followups));expected,_=materialize(root,path,followup)
    lookup={r.sample_id:r for r in expected}
    if any(r!=lookup[r.sample_id] for r in actual):raise ValueError('Adjudication differs from its exact proof replay')
    if followup:inputs.extend([inside(root,reg.followup_manifest),inside(root,followup)])
    originals={r.sample_id:type(r).model_validate(r.metadata['adjudication_import']['original_row']) for r in actual}
    return originals,{r.sample_id for r in actual if r.qa_status==r.translation_status=='approved'},inputs


def export_followup(root,path,html_path):
    reg,_,resolutions,_=load_sources(root,path)
    rows,_=materialize(root,path)
    rows=[r for r in rows if r.sample_id in resolutions and r.qa_status!='approved']
    packet=inside(root,reg.followup_manifest);html=inside(root,html_path)
    if packet.exists() or html.exists() or not html.is_relative_to(root/'exports'):
        raise ValueError('Use new packet/HTML paths and preserve prior review files')
    raw=manifest_bytes(rows)
    # Build all content before the two reversible new-file writes.
    from .main_review_v2 import _context
    review={'context':_context(rows,hashlib.sha256(raw).hexdigest()),
        'decisions':[r.metadata['main_review']['decision'] for r in rows]}
    cards=[{'sample_id':r.sample_id,'image_id':r.image_id,'task':r.task,'question_en':r.question_en,
        'ground_truth':r.ground_truth,'labels':{},'review_note':'Adjudicator A is recorded from the actual resolution. A distinct reviewer completes B. '+r.metadata['adjudication_import']['resolution']['notes'],
        'image':'data:image/jpeg;base64,'+base64.b64encode(inside(root,r.image_path).read_bytes()).decode('ascii')} for r in rows]
    payload=json.dumps({'review':review,'cards':cards,'packet':'adjudication_final_20'},ensure_ascii=False).replace('<',r'\u003c')
    html_bytes=TEMPLATE.read_text(encoding='utf-8').replace('__MAIN_REVIEW_PAYLOAD__',payload).encode('utf-8')
    atomic_bytes(packet,raw);atomic_bytes(html,html_bytes)
    return {'pending_cases':len(rows),'html':html.relative_to(root).as_posix(),'html_sha256':sha256_file(html),
        'seeded_A_source':'Actual adjudicator resolution, retaining ID/time; B remains blank',
        'packet':packet.relative_to(root).as_posix(),'context':review['context'],'new_human_attestations_created':0}
