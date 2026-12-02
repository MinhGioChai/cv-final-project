# Stage 1 v45 — English Word export of the new CI results

Date: 02/12/2026 (Asia/Saigon).

The user requested the new CI results as a Word document. Created the local
English supplement `exports/EN_VI_VLM_Text_Only_CI_Report_v1.docx`.
It contains four pages and four native tables, covering all48 contrasts from
v44: four I_BA interactions with pointwise95% and Bonferroni98.75% bounds,
twenty text-only language contrasts, sixteen image-minus-text contrasts,
and eight secondary interaction/disagreement contrasts.

The document includes the bootstrap method, interpretation of interval
exclusion/inclusion of zero, conditional/repeated-prompt limitations,
suggested Discussion text, evidence locators and integration instructions.
Only Qwen–RePOPE I_BA excludes zero under both interval procedures. No causal
vision-encoder or equivalence claim is made. The original IEEE v3 and six-page
text-only addendum remain unchanged.

## Verification

Builder, receipts and verifier:
`reports/maintenance/2026-12-02/text_only_ci_word_v1/`.
Word SHA256:
`952fd540ca03e4349dbd6172912ed4587187fd361d6d9b1a43866184eac2223f`.

All48 numeric rows were transferred from the verified source CSV; all four
saved Word tables match the builder receipt. CSV/JSON/verification hashes and
the prior Word hashes match. The final Word was rendered by hidden read-only
Microsoft Word COM, converted to PNGs using Poppler, and all four final pages
were visually inspected. No clipping, missing data, overflow or extra blank
page in the final render. QA PDF/PNGs remain local.

No new model calls, bootstrap, unit suite, human QA, main/config/GT/review/raw
edits, commit or push in this document-only stage. The44 targeted tests and
independent interval verification belong to v44; they were not rerun here.
M1/M2 remain DONE, with the historical M3 Gemma13/16 validity deviation retained.

## Next action

Use this Word together with the six-page results addendum to complete the
final manuscript. Replace older no-CI statements, retain the original
four-task primary findings and CI24, and include the qualified semantic audit
statement from v43. Author/cover details and final team review remain.
