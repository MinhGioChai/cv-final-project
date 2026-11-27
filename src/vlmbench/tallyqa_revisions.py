"""Exactly three transparent TallyQA custom revisions, with real two-reviewer confirmations."""
from collections import Counter
import base64
import json
import unicodedata
from pathlib import Path
from typing import Literal

from pydantic import BaseModel,ConfigDict,Field,StrictInt

from .io_utils import atomic_bytes,read_manifest,sha256_file
from .qa import preflight_image
from .reviews import canonical_hash
from .schemas import ManifestRow
from .task_sampling import count_bin
from .translate import require_review_identity

IDS=('tallyqa_18a514b89512e38e','tallyqa_4863b475857fedf2','tallyqa_d585c8d8041875b7')
POLICY='two_reviewers_final_tallyqa_revision_v1'
REVIEW_SCHEMA='tallyqa_revision_review_v1'
TEMPLATE=Path(__file__).with_name('tallyqa_revision_review_template.html')


class Strict(BaseModel):
    model_config=ConfigDict(extra='forbid',strict=True)


class Revision(Strict):
    sample_id: str
    original: ManifestRow
    question_en: str=Field(min_length=1)
    question_vi: str=Field(min_length=1)
    ground_truth: StrictInt=Field(ge=0)
    origin: Literal['custom_reannotated']='custom_reannotated'
    reason: str=Field(min_length=1)
    final_text_confirmed: bool
    proposed_category: Literal['simple','complex','needs_confirmation']='needs_confirmation'
    category_basis: str=Field(min_length=1)


class Registry(Strict):
    schema_version: Literal['tallyqa_manual_revisions_v1']
    revision_id: str=Field(min_length=1)
    recorded_at: str
    base_manifest: str
    base_manifest_sha256: str
    source_files_sha256: dict[str,str]
    records: list[Revision]


class Round(Strict):
    status: Literal['pending','approved','rejected']='pending'
    reviewer_id: str=''
    attested_at: str=''
    review_time_basis: Literal['prior_review_confirmed_now']='prior_review_confirmed_now'
    revision_sha256: str=''
    en_vi_equivalent: bool=False
    image_label_confirmed: bool=False
    observed_count: StrictInt | None=None
    complexity: Literal['simple','complex','needs_confirmation']='needs_confirmation'
    notes: str=''


class ArchivedRound(Strict):
    slot: Literal['reviewer_a','reviewer_b']
    review: Round
    archived_at: str


class Decision(Strict):
    sample_id: str
    reviewer_a: Round=Field(default_factory=Round)
    reviewer_b: Round=Field(default_factory=Round)
    history: list[ArchivedRound]=Field(default_factory=list)


def inside(root,path):
    result=(root/path).resolve()
    if not result.is_relative_to(root.resolve()):raise ValueError('Revision paths must stay inside project')
    return result


def load_registry(root,path):
    registry_path=inside(root,path)
    registry=Registry.model_validate_json(registry_path.read_text(encoding='utf-8'))
    require_review_identity('registry recording',registry.recorded_at,field='annotation revision recording')
    if len(registry.records)!=3 or {r.sample_id for r in registry.records}!=set(IDS):
        raise ValueError('Only the three user-selected TallyQA IDs may be revised')
    base_path=inside(root,registry.base_manifest)
    if sha256_file(base_path)!=registry.base_manifest_sha256:raise ValueError('Original main manifest changed')
    rows=read_manifest(base_path);original={r.sample_id:r for r in rows}
    if len(rows)!=len(original):raise ValueError('Duplicate original sample ID')
    for name,digest in registry.source_files_sha256.items():
        if sha256_file(inside(root,name))!=digest:raise ValueError('Revision source evidence changed')
    for r in registry.records:
        if (r.sample_id not in original or r.original!=original[r.sample_id] or r.original.sample_id!=r.sample_id
                or r.original.source_dataset!='tallyqa' or r.original.task!='counting' or r.original.is_pilot):
            raise ValueError('Revision original/provenance differs from the bound TallyQA row')
        if not r.question_en.strip() or not r.question_vi.strip():raise ValueError('Revised EN/VI cannot be blank')
        info=preflight_image(inside(root,r.original.image_path))
        if info['sha256']!=r.original.image_sha256:raise ValueError('Revised image bytes changed')
    return registry,rows


def revision_hash(record):return canonical_hash(record.model_dump())


def review_context(root,path,registry):
    return {'schema_version':REVIEW_SCHEMA,'policy':POLICY,'revision_id':registry.revision_id,
        'registry':inside(root,path).relative_to(root).as_posix(),'registry_sha256':sha256_file(inside(root,path)),
        'template_sha256':sha256_file(TEMPLATE),'sample_ids':[r.sample_id for r in registry.records],
        'revision_sha256':{r.sample_id:revision_hash(r) for r in registry.records}}


def _validate_round(review,record):
    if review==Round():return None
    require_review_identity(review.reviewer_id,review.attested_at,field='revision confirmation')
    if review.revision_sha256!=revision_hash(record):raise ValueError('Confirmation belongs to a different annotation revision')
    if review.observed_count is not None and review.observed_count<0:raise ValueError('Observed count must be nonnegative')
    if review.status=='rejected' and not review.notes.strip():raise ValueError('Rejected confirmation needs notes')
    if review.status=='approved':
        if not record.final_text_confirmed:raise ValueError('Final EN/VI text is still awaiting user confirmation')
        if not review.en_vi_equivalent or not review.image_label_confirmed or review.observed_count!=record.ground_truth:
            raise ValueError('Approve requires final EN-VI equivalence and the revised image/count check')
        if review.complexity=='needs_confirmation':raise ValueError('Approve requires a simple/complex classification')
    return unicodedata.normalize('NFC',review.reviewer_id.strip()).casefold()


def validate_reviews(root,path,registry,payload):
    if not isinstance(payload,dict) or set(payload)!= {'context','decisions'} or payload['context']!=review_context(root,path,registry) or not isinstance(payload['decisions'],list):
        raise ValueError('Revision review context does not match final registry')
    decisions=[Decision.model_validate(d) for d in payload['decisions']]
    if len(decisions)!=3 or {d.sample_id for d in decisions}!=set(IDS):raise ValueError('Revision review IDs incomplete/duplicate')
    records={r.sample_id:r for r in registry.records};result={}
    for d in decisions:
        record=records[d.sample_id]
        owners=[_validate_round(getattr(d,s),record) for s in ('reviewer_a','reviewer_b')]
        if owners[0] and owners[0]==owners[1]:raise ValueError('Two distinct reviewer IDs required for revised QA')
        for h in d.history:
            require_review_identity('history',h.archived_at,field='revision history')
            if _validate_round(h.review,record) is None:raise ValueError('History must contain a real confirmation')
        approved=all(owners) and all(getattr(d,s).status=='approved' for s in ('reviewer_a','reviewer_b'))
        approved=bool(approved and d.reviewer_a.complexity==d.reviewer_b.complexity)
        result[d.sample_id]=(d,approved,d.reviewer_a.complexity if approved else 'needs_confirmation')
    return result


def materialize(root,path,review_path=None):
    root=root.resolve();registry,base=load_registry(root,path)
    payload=json.loads(inside(root,review_path).read_text(encoding='utf-8-sig')) if review_path else {
        'context':review_context(root,path,registry),'decisions':[Decision(sample_id=r.sample_id).model_dump() for r in registry.records]}
    decisions=validate_reviews(root,path,registry,payload)
    records={r.sample_id:r for r in registry.records};result=[]
    for row in base:
        if row.sample_id not in records:result.append(row);continue
        record=records[row.sample_id];decision,approved,category=decisions[row.sample_id]
        data=row.model_dump()
        data.update(question_en=record.question_en,question_vi=record.question_vi,ground_truth=record.ground_truth,
            category=category,ground_truth_source='custom_reannotated:'+registry.revision_id+':'+revision_hash(record),
            qa_status='approved' if approved else 'pending',translation_status='approved' if approved else 'requires_review')
        data['metadata'].pop('main_review',None)
        data['metadata'].update(annotation_origin='custom_reannotated',annotation_version=registry.revision_id,
            data_source='custom_reannotated',issimple=(category=='simple') if approved else None)
        data['metadata']['annotation_revision']={'schema_version':registry.schema_version,'registry':inside(root,path).relative_to(root).as_posix(),
            'registry_sha256':sha256_file(inside(root,path)),'revision_sha256':revision_hash(record),
            'revision_id':registry.revision_id,'original_row':row.model_dump(),'reason':record.reason,
            'original_count_bin':count_bin(row.ground_truth),'revised_count_bin':count_bin(record.ground_truth),
            'proposed_category':record.proposed_category,'category_basis':record.category_basis}
        data['metadata']['main_review']={'schema_version':REVIEW_SCHEMA,'policy':POLICY,
            'review_path':inside(root,review_path).relative_to(root).as_posix() if review_path else None,
            'review_sha256':sha256_file(inside(root,review_path)) if review_path else None,'decision':decision.model_dump()}
        result.append(ManifestRow.model_validate(data))
    category_counts=Counter(r.category for r in result if r.source_dataset=='tallyqa')
    return result,{'revision_id':registry.revision_id,'revised_ids':list(IDS),'source_original_tallyqa':sum(category_counts.values())-3,
        'custom_reannotated':3,'category_counts':dict(category_counts),
        'category_proportions':{k:v/sum(category_counts.values()) for k,v in category_counts.items()},
        'approved_revisions':sum(decisions[s][1] for s in IDS),'pending_revisions':sum(not decisions[s][1] for s in IDS),
        'source_labels_of_other_samples_changed':0,'source_images_changed':0,'main_frozen':False,'new_inferences':0}


def verify_integration(root,rows,path):
    """Return original rows/valid proofs for the exact approved overlay; no generic source override."""
    registry,base=load_registry(root,path)
    revised=[r for r in rows if r.metadata.get('annotation_origin')=='custom_reannotated']
    if len(revised)!=3 or {r.sample_id for r in revised}!=set(IDS):raise ValueError('Exactly three pinned custom revisions required')
    review_paths={r.metadata.get('main_review',{}).get('review_path') for r in revised}
    if len(review_paths)!=1:raise ValueError('Revised rows disagree on review evidence')
    review_path=next(iter(review_paths));expected,_=materialize(root,path,review_path)
    lookup={r.sample_id:r for r in expected}
    for row in revised:
        if row!=lookup[row.sample_id]:raise ValueError('Revised row differs from registry/current confirmation proof')
    inputs=[inside(root,path),inside(root,registry.base_manifest),*[inside(root,p) for p in registry.source_files_sha256]]
    if review_path:inputs.append(inside(root,review_path))
    return {r.sample_id:r.original for r in registry.records},{r.sample_id for r in revised
        if r.qa_status==r.translation_status=='approved'},inputs


def export_confirmation(root,path,html_path):
    registry,_=load_registry(root,path)
    target=inside(root,html_path)
    if target.exists() or not target.is_relative_to(root/'exports'):raise ValueError('Use a new HTML path under exports')
    payload={'review':{'context':review_context(root,path,registry),
        'decisions':[Decision(sample_id=r.sample_id).model_dump() for r in registry.records]},'cards':[]}
    for r in registry.records:
        payload['cards'].append({**r.model_dump(),'revision_sha256':revision_hash(r),
            'image':'data:image/jpeg;base64,'+base64.b64encode(inside(root,r.original.image_path).read_bytes()).decode('ascii')})
    encoded=json.dumps(payload,ensure_ascii=False).replace('<',chr(92)+'u003c')
    atomic_bytes(target,TEMPLATE.read_text(encoding='utf-8').replace('__REVISION_REVIEW_PAYLOAD__',encoded).encode('utf-8'))
    return {'html':target.relative_to(root).as_posix(),'sha256':sha256_file(target),'rows':3,
        'initial_approvals':0,'final_text_awaiting_confirmation':[r.sample_id for r in registry.records if not r.final_text_confirmed],
        'context':payload['review']['context']}
