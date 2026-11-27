"""Plan or score original-only TallyQA sensitivity without running inference."""
import argparse
from pathlib import Path

from vlmbench.io_utils import read_manifest,write_json,sha256_file
from vlmbench.baseline_contract import inside
from vlmbench.evaluate import read_predictions
from vlmbench.tallyqa_sensitivity import subset_plan,evaluate_sensitivity


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--manifest',required=True)
    p.add_argument('--predictions');p.add_argument('--output',required=True);a=p.parse_args();root=Path.cwd().resolve()
    manifest=inside(root,a.manifest);output=inside(root,a.output)
    if output.exists():raise ValueError('Preserve previous sensitivity output')
    rows=read_manifest(manifest)
    result=evaluate_sensitivity(rows,read_predictions(inside(root,a.predictions))) if a.predictions else subset_plan(rows)
    result['manifest_sha256']=sha256_file(manifest)
    if a.predictions:result['raw_predictions_sha256']=sha256_file(inside(root,a.predictions))
    write_json(output,result)
    print(result['status'])


if __name__=='__main__':main()
