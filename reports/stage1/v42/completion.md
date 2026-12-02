# Stage 1 v42 — English text-only results Word addendum

Date: 02/12/2026 (Asia/Saigon).

The user requested an updated or new Word containing the latest results for a
teammate to integrate into the final report, prioritizing a shorter workflow.
A standalone six-page English addendum was created; the 24-page IEEE v3 was
preserved byte-for-byte.

## Delivered artifact

- Local Word: `exports/EN_VI_VLM_Text_Only_Results_Addendum_v1.docx`.
- SHA256: `7cb6791a3bcaae8947a36197015cc8d0e920b3bdef5c9e4fc3bdbfaa570de29e`.
- Six pages, seven native tables: coverage, image/text accuracy and BA,
  confusion counts, language-by-modality interactions, paired transitions,
  repeated-input distributions, latency and process VRAM.
- Includes fixed revisions, plan fingerprint, interpretation limits,
  copy-ready Discussion and a checklist for merging into IEEE v3.
- No source photos or per-sample raw responses embedded; no new literature
  claims or experiments introduced.

## Evidence and verification

The addendum uses the five aggregate CSVs and completed real GPU evidence
from [v41](../v41/completion.md): 2,880 valid full-run cells, zero invalid,
failed or missing cells. The historical 32-cell smoke is excluded.
The report distinguishes image Condition B from preprocessing Option B,
format compliance from correctness, and descriptive modality interactions
from causal vision-encoder effects. It retains repeated-prompt dependence
and the absence of new confidence intervals or significance tests.

Builder and verification:
`reports/maintenance/2026-12-02/text_only_addendum_v1/build_addendum.py`
and `verify_delivery.py`. Run with the bundled document Python interpreter.
`build_receipt.json` records all table values and CSV hashes;
`verification.json` records the final artifact verification.

Actual checks in this session: seven Word tables match the builder receipt;
five source CSV hashes and twelve full-run source/evidence hashes match;
six rendered pages inspected visually. Final pages 1–3 are byte-identical
to the inspected first render; final pages 4–6 were inspected separately
after the final textual correction. Hidden Word COM exported the QA PDF;
Poppler generated the page images. QA previews stay local.

IEEE v3 SHA remains
`1b799b373fda36ba49a8a6fec10d129b77c0bd9a95a3042ce9f1931fcdc83d09`.
No new model calls, bootstrap, human QA or unit-test suite in this Word-only
session. The 659 passing tests remain historical evidence from v40.
The 950 protected identities were checked in v41; no fresh claim of a new
950-file audit is made here. No main config, labels, reviews, source images,
freeze receipts or saved predictions were edited.

## Gates and next action

M1/M2 remain DONE. The historical M3 Gemma 13/16 validity deviation remains;
the two-task text-only diagnostic does not waive it. No RQ3/RQ4 or training.
No commit, push or upload performed.

Next: the teammate integrates the addendum into the final report, replacing
the pending text-only statements in Related Work, Methodology III-G and
Appendix H, while retaining the primary four-task results and existing CIs.
Human semantic review of the nine prompt pairs, author/cover details and
team review remain pending.
