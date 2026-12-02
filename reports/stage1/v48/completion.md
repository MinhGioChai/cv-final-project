# Stage 1 v48 — Requested private results handoff

Date:02/12/2026 (Asia/Saigon).

The user clarified the required results with a screenshot explicitly retaining
the team's boundary: raw per-sample JSONLs must not be uploaded to public
GitHub. The earlier interrupted turn performed inventory/read-only checks and
fetch only; it published no raw result files or ignore-rule changes.

Created the private ZIP
`exports/result_handoff_2026-12-02/EN_VI_VLM_Results_For_Analysis_v1.zip`.
ZIP SHA256:`9614c9682c896e36fe9b71d72e747288d81d14285419d53f769f450144c8e969`.
Size4,757,249bytes.52original source files plus3handoff files =55archive entries.

## Contents and counts

- Qwen A EN/VI raw JSONLs, metadata and summaries:1,000cells each.
- Qwen B full raw, metadata and summary:2,000cells.
- Gemma B raw, metadata and summary:2,016records, including16baseline_replication
  excluded from B scoring;16format_smoke+1,984format_full_remaining form B2,000.
- Entire text-only full directory:Qwen/Gemma1,440cells each with metadata,
  summaries and GPU receipts.32engineering smoke cells remain excluded.
- Original diagnostic plan/probe, saved point analyses, paired rows, both CI
  sets/bootstrap draws and CPU extensions. No new inference or bootstrap.

The six raw JSONLs contain8,896records, of which8,880are scored cells supplied
and16are separately identified Gemma replication records. The recipient already
has Gemma A2,000cells, source images, final manifest and weights. These were
not recopied. No photos, weights, tokens, reviewer submissions or approval
messages in the ZIP.

## Actual verification

The packaging helper scanned source text for credential patterns, preserved
all52source checksums, verified archive CRCs and every member hash, then the ZIP
was actually extracted into a new ignored folder and its standalone Python
verifier ran successfully. No source was overwritten. Repeated execution must
choose a new ZIP path; no fake/model outputs were generated.

Added `scripts/package_results_handoff.py` and
[handoff instructions](../../../docs/research/RESULTS_HANDOFF_V1.md).
An existing missing public table, Qwen object-level FPR/FNR, has288aggregate
rows. All600question totals per condition/language and FN42/97(A),46/94(B)
reconcile with the saved RePOPE results. It adds no new CI or causal experiment.

The ZIP and all raw JSONLs stay ignored/local. Only the helper, instructions,
aggregate table and count/checksum receipt are intended for public GitHub.
Previous public source/results/Word release remains unchanged. M1/M2 and the
historical M3 deviation remain unchanged; no protocol/GT/review edits or new
GPU approval, and no new full unit-suite run in this packaging task.

Next: send the ZIP privately to the teammate, extract/verify in a new folder,
then merge matching paths into their project without overwriting conflicts.
Use the existing B-focused narrative while retaining Aprimary/Bposthoc.


Additional publication checks:6targeted portable/repository tests passed0.41s;
CLIhelp succeeds; all six requested JSONLs and the ZIP are confirmed ignored.
No .gitignore changes were made. The public worktree contains no supplied raw
JSONLs; only the aggregate CSV/helper/docs/receipts are staged for publication.
