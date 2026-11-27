"""Apply the 25 recorded resolutions, preserving the two-reviewer and freeze gates."""
import argparse
import json
from pathlib import Path

from vlmbench.adjudication_import import materialize,export_followup
from vlmbench.io_utils import atomic_bytes,manifest_bytes,write_json
from vlmbench.tallyqa_revisions import inside


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action',choices=['stage','export'])
    parser.add_argument('--registry',required=True);parser.add_argument('--review')
    parser.add_argument('--output');parser.add_argument('--html');parser.add_argument('--report',required=True)
    args=parser.parse_args();root=Path.cwd().resolve()
    report=inside(root,args.report)
    if report.exists():raise ValueError('Preserve existing report')
    if args.action=='export':
        if not args.html or args.review:parser.error('export requires --html and no --review')
        if inside(root,args.html)==report:raise ValueError('HTML/report must differ')
        result=export_followup(root,args.registry,args.html)
    else:
        if not args.output:parser.error('stage requires --output')
        output=inside(root,args.output)
        if output.exists() or output==report or not output.is_relative_to(root/'data/main'):
            raise ValueError('Use a new manifest under data/main, distinct from report')
        rows,result=materialize(root,args.registry,args.review)
        atomic_bytes(output,manifest_bytes(rows))
    write_json(report,result)
    print(json.dumps({k:v for k,v in result.items() if k!='context'},ensure_ascii=False,indent=2))


if __name__=='__main__':main()
