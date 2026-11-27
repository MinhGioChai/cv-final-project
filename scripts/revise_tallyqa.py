"""Stage/export/validate exactly three versioned TallyQA revisions; no freeze or inference."""
import argparse
import json
from pathlib import Path

from vlmbench.io_utils import atomic_bytes,manifest_bytes,write_json
from vlmbench.tallyqa_revisions import inside,materialize,export_confirmation


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('action',choices=['stage','export','validate'])
    p.add_argument('--registry',required=True);p.add_argument('--review');p.add_argument('--output');p.add_argument('--report')
    p.add_argument('--html',default='exports/tallyqa_three_revision_confirmation_v1.html')
    p.add_argument('--require-approved',action='store_true');p.add_argument('--dry-run',action='store_true')
    a=p.parse_args();root=Path.cwd().resolve();report=inside(root,a.report) if a.report else None
    if report and report.exists():raise ValueError('Preserve report; choose a new path')
    if a.action=='export':
        if report==inside(root,a.html):raise ValueError('HTML/report must be distinct')
        result=export_confirmation(root,a.registry,a.html)
    else:
        if a.action=='validate' and not a.review:p.error('validate requires actual --review JSON')
        output=inside(root,a.output) if a.output else None
        if a.action=='stage' and (not output or not output.is_relative_to(root/'data/main') or output.exists() or output==report):
            p.error('stage requires a distinct new --output under data/main')
        rows,result=materialize(root,a.registry,a.review)
        if a.require_approved and result['pending_revisions']:raise ValueError('Final revision QA/classification evidence is incomplete')
        if a.action=='stage' and not a.dry_run:atomic_bytes(output,manifest_bytes(rows))
    if report and not a.dry_run:write_json(report,result)
    print(json.dumps({k:v for k,v in result.items() if k!='context'},ensure_ascii=False,indent=2))


if __name__=='__main__':main()
