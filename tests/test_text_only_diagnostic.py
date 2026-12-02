from types import SimpleNamespace
import json
import pytest
from vlmbench.text_only_diagnostic import require_authorization, run_phase, checkpoint, technical_smoke_pass, SCOPE, phase_cells, select_smoke, prepare_text_inputs


def test_no_execute_or_approval_cannot_construct_adapter(tmp_path):
    def forbidden(*a):raise AssertionError('Adapter must not be constructed')
    plan={'plan_hash':'h'}
    with pytest.raises(PermissionError):run_phase(plan,'qwen','smoke',adapter_factory=forbidden)
    with pytest.raises(PermissionError):run_phase(plan,'qwen','smoke',execute=True,adapter_factory=forbidden)


def test_authorization_binds_exact_plan_phase_and_model(tmp_path):
    p=tmp_path/'auth.json';a=dict(approved=True,approved_by='user',request_evidence='Explicit test fixture authorization',plan_hash='h',models=['qwen'],phases=['smoke'])
    p.write_text(json.dumps(a));assert require_authorization(p,{'plan_hash':'h'},'qwen','smoke')==a
    for plan,model,phase in [({'plan_hash':'changed'},'qwen','smoke'),({'plan_hash':'h'},'gemma','smoke'),({'plan_hash':'h'},'qwen','full')]:
        with pytest.raises(PermissionError):require_authorization(p,plan,model,phase)


@pytest.mark.parametrize('raw,prediction,valid,reason',[('NO','no',True,None),('TRUE','yes',True,None),('I cannot see the image.',None,False,'INVALID_FORMAT')])
def test_technical_smoke_never_gates_on_answers_or_validity(tmp_path,raw,prediction,valid,reason):
    expected=[dict(cell_id='c',task='object_existence',sample_id='s')]
    record=dict(expected[0],plan_hash='h',scope=SCOPE,run_status='success',raw_response=raw,parsed_prediction=prediction,valid=valid,invalid_reason=reason,
                image_input_provided=False,input_has_image_tokens=False,input_hash='tokenhash',input_shape=[1,20])
    p=tmp_path/'smoke.jsonl';p.write_text(json.dumps(record)+'\n')
    rows=checkpoint(p,expected,'h')
    assert technical_smoke_pass(rows,expected)
    p.write_text(json.dumps(record)+'\n'+json.dumps(record)+'\n')
    with pytest.raises(ValueError):checkpoint(p,expected,'h')


def test_failed_runtime_cannot_pass_technical_smoke():
    expected=[{'cell_id':'c'}]
    assert not technical_smoke_pass([dict(cell_id='c',run_status='failed',input_has_image_tokens=False,image_input_provided=False)],expected)


def test_smoke_and_full_cell_ids_are_disjoint_and_no_dedup():
    grid=[dict(model='qwen',sample_id='s'+str(i),language='en',smoke_selected=i==0,prompt_hash='same') for i in range(2)]
    plan=dict(grid=grid,plan_hash='h')
    smoke,full=phase_cells(plan,'qwen','smoke'),phase_cells(plan,'qwen','full')
    assert len(full)==2 and len(smoke)==1
    assert not {r['cell_id'] for r in smoke}&{r['cell_id'] for r in full}


def test_smoke_selection_balanced_and_has_repeated_input():
    rows=[]
    for ds in ['repope','vsr']:
        for i,label in enumerate(['yes','no','yes','no']):
            rows.append(SimpleNamespace(sample_id=ds+str(i),source_dataset=ds,ground_truth=label,question_en='same' if ds=='repope' else str(i),question_vi='same' if ds=='repope' else str(i)))
    selected=select_smoke(rows)
    assert len(selected)==8


def test_explicit_vsr_only_selection_keeps_eight_samples():
    rows=[SimpleNamespace(sample_id='s'+str(i),source_dataset='vsr',ground_truth='yes' if i%2 else 'no',question_en=str(i),question_vi=str(i)) for i in range(10)]
    selected=select_smoke(rows)
    assert len(selected)==8
    assert sum(r.ground_truth=='yes' for r in rows if r.sample_id in selected)==4


def test_partial_checkpoint_is_resumable_without_rewriting_prefix(tmp_path):
    expected=[dict(cell_id='c'+str(i),task='object_existence',sample_id='s'+str(i)) for i in range(2)]
    r=dict(expected[0],plan_hash='h',scope=SCOPE,run_status='success',raw_response='NO',parsed_prediction='no',valid=True,invalid_reason=None,
           image_input_provided=False,input_has_image_tokens=False,input_hash='hash',input_shape=[1,20])
    p=tmp_path/'partial.jsonl';p.write_text(json.dumps(r)+'\n');before=p.read_bytes()
    rr=checkpoint(p,expected,'h')
    assert len(rr)==1 and p.read_bytes()==before and not technical_smoke_pass(rr,expected)


def test_load_failure_is_preserved_and_never_falls_back(tmp_path):
    events=[]
    class FailLoad:
        def __init__(self,*args):pass
        def load_model(self):events.append('load');raise RuntimeError('synthetic test-only OOM; hf_SecretNotToRetain')
        def unload_model(self):events.append('unload')
        def generate(self,*args):raise AssertionError('Never generate after failed load')
    plan=dict(plan_hash='h',grid=[dict(model='qwen',sample_id='s',language='en',smoke_selected=True)],output=tmp_path/'diagnostic',identity={},root=tmp_path,frozen=SimpleNamespace(root=tmp_path))
    auth=tmp_path/'auth.json';auth.write_text(json.dumps(dict(approved=True,approved_by='user',request_evidence='Synthetic test fixture, not execution authorization',plan_hash='h',models=['qwen'],phases=['smoke'])))
    with pytest.raises(RuntimeError,match='Model loading failed'):
        run_phase(plan,'qwen','smoke',execute=True,authorization=auth,adapter_factory=FailLoad)
    report=tmp_path/'diagnostic/smoke/qwen.load_error.json'
    assert events==['load','unload'] and report.exists()
    assert 'hf_SecretNotToRetain' not in report.read_text()
    assert not (tmp_path/'diagnostic/smoke/qwen.jsonl').exists()


def test_text_input_checks_markers_without_rebuilding_full_vocabulary_each_cell():
    class Array:
        shape=[1,2]
        def __init__(self,data):self.data=data
        def __getitem__(self,i):return Array(self.data[i])
        def tolist(self):return self.data
    class Processor:
        def __init__(self):self.tokenizer=self;self.lookups=0;self.with_image=False
        def get_vocab(self):self.lookups+=1;return {'word':1,'<|image_pad|>':99}
        def apply_chat_template(self,*a,**kw):return 'text chat'
        def __call__(self,*a,**kw):return {'input_ids':Array([[1,99 if self.with_image else 2]]),'attention_mask':Array([[1,1]])}
    processor=Processor()
    _,first=prepare_text_inputs(processor,'same')
    _,second=prepare_text_inputs(processor,'same')
    assert first['input_hash']==second['input_hash'] and processor.lookups==1
    processor.with_image=True
    with pytest.raises(ValueError,match='Unexpected image'):prepare_text_inputs(processor,'same')
