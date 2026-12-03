# Stage 1 v51 — Illustrated report changes, A/B prompts and agent-file removal

Date:03/12/2026 (Asia/Saigon).

The user requested adding A/B prompt comparisons and changes likely to be
asked about by the instructor to the17-image Word, then publishing it with
the exact commit subject `thêm phần report đã thay đổi`. They also requested
removal of the agent instructions file from the repository.

## Delivered Word v2

Local:`exports/Danh_sach_17_anh_va_QA_thay_doi_v2.docx`.
Public copy:`reports/research_summary/Danh_sach_17_anh_va_QA_thay_doi_v2.docx`.
SHA256:`f657e2921c3caec82b87c87e6a57f65bf2470169c8a22acf5bac61918e5c93af`.

26pages,17original embedded JPEGs and27native tables. Preserves all18tables
from v1, including the17case before/after records. Adds a chronological
change matrix,16exact A/B templates for four tasks×two languages, distinctions
between preprocessing OptionB and output ConditionB, scoring/parser details,
text-only/CI caveats and10instructor Q&As. V1 remains byte-identical locally.

The latest explicit instruction to push this illustrated Word is treated as
a narrow publication exception for this DOCX with17photos. Earlier Word/photo
boundaries remain historical; no rawJSONL, private results ZIP or standalone
source-image directory is published. The guide states that A remains frozen
primary and B post-hoc, even when B leads presentation. Three QA rewrites,
13GT changes and1VI change happened before main, not between A and B.

## Actual checks

- Rendered by hidden read-only Word COM;26pages, all visually inspected from
  the final render. No overflow, clipped images or missing prompt lines.
- All17original image hashes and the original18tables preserved; no crop.
-16template strings exactly match the YAML values in Word tables. Every
  rendered prompt in the10,880saved image/text experimental cells matches
  the corresponding template, excluding Gemma baseline_replication.
- V1, original images, frozen manifests, parser/configs and all sampled raw
  sources retain their hashes. No model call, bootstrap or data reannotation.
-6portable/repository tests passed0.42s; no fresh full-suite claim.

Builder, inputs, receipts, source checks and local renders are retained at
`reports/maintenance/2026-12-03/report_changes_v2/`. A first intermediate
comparison found font-rendering pixel differences in old pages; no claim of
byte-identical page renders is made. All26final pages were actually inspected.

## AGENTS.md

The actual tracked file is `AGENTS.md`; singular `AGENT.md` was not tracked.
Remove AGENTS.md from the current public Git tree with `git rm --cached`,
retaining the physical file and exact local backups for research/public
versions under `exports/local_context/agent_instructions/`. Ignore both
spellings to prevent accidental recommit. Do not rewrite Git history or
change the frozen runtime commit. Public docs point to protocol/completion.

## Boundaries and next action

Only documentation/Word/ignore rules and the agent-file deletion enter this
commit. Existing research WIP and frozen protocol/GT/review/raw remain intact.
M1/M2 and historical M3 deviation remain unchanged. No new experiment.

Use Word v2 for report integration and instructor preparation. The complete
IEEE manuscript and raw handoff ZIP retain their existing separate scope;
the three main research Word files are not merged by this task.
