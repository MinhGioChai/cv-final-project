"""Restore this run's already-approved bound inputs from the private master into its pinned clone."""
import argparse
import hashlib
import io
import json
from pathlib import Path
import subprocess
import sys
import zipfile

PIN='01ccfed75bf71764c6ddd0f727c5f145fdd4946c'
PROTOCOL='37227b8862f04b3ec050e47472de679bf38ec7a6751c61edc81ed08c0e01d546'
MASTER_SHA='29f7b3326df239df1f2bea8286ea38c4cd12ed11f0438cae861b3b998d0689f5'


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root',required=True)
    parser.add_argument('--master',required=True)
    parser.add_argument('--metadata',required=True)
    args=parser.parse_args()
    root=Path(args.root).resolve();master=Path(args.master).resolve()
    assert (root/'.git').is_dir(), 'Use the standalone clone from the supplied Git bundle'
    assert subprocess.check_output(['git','rev-parse','HEAD'],cwd=root).decode().strip()==PIN
    meta=json.loads(Path(args.metadata).read_text(encoding='utf-8'))
    assert meta['identity']['protocol_hash']==PROTOCOL and meta['identity']['model']=='qwen'
    assert meta['identity']['language_selection']['languages']==['en']
    assert hashlib.sha256(master.read_bytes()).hexdigest()==MASTER_SHA
    sys.path.insert(0,str(root/'src'))
    from vlmbench.io_utils import atomic_bytes,sha256_file
    from vlmbench.team_handoff import verify_bundle,restore_assets
    from vlmbench.baseline_contract import build_plan
    verify_bundle(master)
    tracked={s for s in subprocess.check_output(['git','ls-files','-z'],cwd=root).decode().split('\0') if s}
    pending=[];exclude=[]
    with zipfile.ZipFile(master) as archive:
        prefix='VLM_ENVI_Main_Inference_Team_v1/'
        for name,digest in meta['protocol']['inputs_sha256'].items():
            assert name.startswith(('data/','configs/','reports/','reviewed_final/')),name
            target=(root/name).resolve();assert target.is_relative_to(root)
            if name.startswith('data/raw/'):continue  # The existing asset restorer validates these below.
            if target.exists():
                assert sha256_file(target)==digest, 'Existing input differs; no overwrite: '+name
            else:
                raw=archive.read(prefix+'project/'+name)
                assert hashlib.sha256(raw).hexdigest()==digest,name
                pending.append((target,raw))
            if name not in tracked:
                assert not any(c in name for c in '*?[]!#\\'),name
                exclude.append('/'+name)
        for target,raw in pending:atomic_bytes(target,raw)
        assets=restore_assets(root,io.BytesIO(archive.read(prefix+'main_assets/main_assets_v1.zip')))
    with (root/'.git/info/exclude').open('ab') as handle:
        handle.write(('\n# Exact protocol-bound private inputs restored from approved master\n'
                      +'\n'.join(sorted(exclude))+'\n').encode('utf-8'))
    plan=build_plan(root,root/'configs/baseline_v3_team_final_v2.yaml')
    assert not plan.issues and plan.protocol_hash==PROTOCOL
    assert not subprocess.check_output(['git','status','--porcelain'],cwd=root)
    print(json.dumps({'restored_metadata_files':len(pending),'assets':assets,
                      'protocol_hash':plan.protocol_hash,'code_dirty':False,
                      'new_human_approvals':0,'model_loads':0,'inferences':0}))


if __name__=='__main__':main()
