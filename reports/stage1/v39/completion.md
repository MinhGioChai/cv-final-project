# Approved CPU improvements, text-only preparation and IEEE report v3

Completed 02/12/2026 (Asia/Saigon). This stage implements the user's pasted
request and checks the third-party feedback in `Downloads/3.txt` against the
final adjudicated data. No GPU execution was authorized or performed.

## Delivered

- English Word: `exports/EN_VI_VLM_Research_Report_IEEE_v3.docx`, 24 pages,
  31 tables, seven figures, 18 references. Title updated to Visual Question
  Answering and Object Hallucination in Compact Vision–Language Models.
  Five IEEE main sections retained; 13 pages paper/references, 11 appendix pages.
  Source v2 and all its 26 tables / 17 literal prompt-related paragraphs preserved.
  Full Word remains private because it contains dataset photos and raw excerpts.
- Aggregate tables / three figures: [index](index.html), `tables/`, `figures/`.
  Figure formats are PNG, SVG and PDF. Seven aggregate CSV files are published
  as local reviewable artifacts; no commit/push was requested in this stage.
- Detailed CPU outputs: `results/analysis/extensions_v1/analysis.json`, eight
  CSV files, `provenance.json`, `translation_review.json/html`, and private
  `index.html` linking the existing 21-case / 168-output offline casebook.
- Text-only default: `results/diagnostics/text_only_v1/plan.json` and
  `cpu_processor_probe.json`. 2,880 full cells plus 32 separate smoke cells.
  Explicit VSR-only alternative: `results/diagnostics/text_only_vsr_v1/plan.json`,
  480 full cells plus 32 separate smoke cells; never an automatic fallback.

## Verified new descriptive results

Qwen B full RePOPE: 600 rows, 294 positive / 306 negative. EN accuracy90.50%,
VI82.00%; FN46/294 versus94/294; FP11/306 versus14/306.
The person group contains104 rows, all using one EN and one VI wording, with84
positive and20 negative rows. FN5/84 EN versus25/84 VI:20/48=41.67% of the net
additional Vietnamese misses. This is object/prompt-specific, not causal evidence
of a vision-encoder recognition failure.

Excluding all104 person questions leaves496 rows,210 positive/286 negative:

| Metric | EN | VI |
|---|---:|---:|
| Correct | 444/496 | 413/496 |
| Accuracy | 89.52% | 83.27% |
| FN / positive | 41/210 | 69/210 |
| FNR | 19.52% | 32.86% |
| FP / negative | 11/286 | 14/286 |
| FPR | 3.85% | 4.90% |
| Yes Rate | 36.29% | 31.25% |
| J | 0.77 | 0.62 |

VI−EN accuracy gap changes−8.50→−6.25pp; FNR gap16.33→13.33pp. The remaining
gap persists. No CI/significance claim is added for this selected-frame exclusion.

RePOPE random/popular/adversarial each have200 rows, with positive/negative
counts97/103,98/102,99/101. Tables include TP/FP/TN/FN, denominators, rates and
paired differences for each model/condition/language. Read low FP counts before
subgroup FPR contrasts. d′/c use the documented log-linear correction; J/BA are
uncorrected operating-point summaries. All are exploratory descriptive analyses.

TallyQA excludes exactly `tallyqa_18a514b89512e38e`,
`tallyqa_4863b475857fedf2`, `tallyqa_d585c8d8041875b7` for complexity analysis.
The retained117 have59 source-simple /58 source-complex rows, checked against
metadata. Five source-label corrections remain included. B exact matches:
Qwen simple48/59 EN,49/59 VI; complex45/58 EN,39/58 VI.
Gemma simple32/59 EN,34/59 VI; complex30/58 both languages. Full coverage in B;
Gemma A VI counting's3valid/120 is a coverage limitation, not a basis for general
ability claims from valid-only MAE.

Constant references confirmed: RePOPE NO306/600=51%; VSR TRUE60/120=50%;
TallyQA1 gives55/120=45.83%; Pet uniform random expectation12.5%.

## Feedback corrections and bounded translation inventory

The feedback's252/600 frequent-group count, person FN5/84 versus25/84,
20/48 contribution,17 variation rows and J values agree with the final data.
The117 complexity split must be59/58, distinct from final local120 split61/59.
The three rewritten original categories are complex/complex/simple; final local
categories are simple/complex/simple. No historical categories are overwritten.
Third-party grading estimates are not verified rubric scores or research evidence.

Nine exact EN/VI prompt pairs cover269 rows: person104,car60,chair45,dining table43,
potted plant10,skis7. Source grammar “Is there a skis” is flagged separately from
VI variation. No new confirmed semantic errors or human approvals are invented.
The bounded human semantic review remains pending; exact sample IDs are in the
private JSON. Frozen text, ground truth and inference outputs are unchanged.

## Text-only readiness

CPU tokenization with cached pinned processors confirms absence of image tokens
and pixel tensors for both models. RePOPE unique complete inputs72EN/75VI;
VSR118/118. No model weights loaded or generation performed in these probes.
GPU load/generate, actual format/refusal rates, latency and VRAM remain unknown.

The runner keeps NF4/FP16 Qwen, NF4/BF16 Gemma, pinned revisions, B text and32
tokens. Approval receipts bind exact plan/model/phase. Both technical smokes must
complete before full execution; invalids, all-NO/TRUE and refusals do not fail
the gate. Separate smoke/full IDs and JSONLs; no dedup/reuse, no automatic retry
after failure, no precision/hardware fallback. Hardware is restricted to the
historical RTX3060LaptopGPU. Source image references are pairing provenance only.
Refusal annotations begin unreviewed and can overlap invalid format.

Prospective I_BA uses common four-way valid support and class denominators;
missing required classes produce null, never invented zeros. All-expected accuracy
interaction is separate. Repeated inputs retain every measured response and
conflict; no new CI/multiway bootstrap. There are no text-only results in Word.
Default plan hash is recorded in verification.json and the private plan receipt.

## Tests and checks actually performed

- Final targeted suite: **27 passed**,0.37s; [XML](targeted_tests.xml).
  Denominator/null handling, SDT/J arithmetic, signed BA interaction, repeated
  responses, approval/phase bounds, partial checkpoint/duplicate rejection,
  failure evidence/no fallback, technical-only smoke, text marker checks and
  real saved-data reconciliations are covered. Synthetic unit fixtures are not
  GPU inference evidence.
- Full suite earlier in this stage: **656 passed /1 failed**,61.43s;
  [XML](full_tests.xml). The failure is the existing pilot-bundle test in
  `tests/test_portable.py`: pre-existing local changes to `portable.py` omit
  HUONG_DAN_NHOM.md. That unrelated WIP was observed before this stage's edits
  and preserved; no frozen loader/parser was changed. Later targeted tests cover
  the final new code; the full suite was not relabeled as entirely passing.
- Analyzer reparses all8,000 exported responses and checks source hashes.
  Verification rechecks all950 protected identities and prior Word checksums.
  No inference, bootstrap, annotation acquisition or human QA is represented as new.
- Word final rendered through hidden read-only Word COM and bundled Poppler.
  All24 pages inspected. Twenty pages are byte-identical PNGs to the previously
  inspected render; changed pages12,13,23,24 inspected again. Short table splits,
  figure text scale and duplicate reference numbering corrected before delivery.
  All original tables and literal prompts retained; no internal agent voice used
  as scientific evidence. Builder/receipt in maintenance directory below.

## Source changes and reproduction

New modules: `src/vlmbench/analysis_extensions.py`, `text_only_diagnostic.py`.
New scripts: `scripts/analyze_extensions.py`, `render_extension_figures.py`,
`run_text_only_diagnostic.py`, `build_research_report_v3.py`.
New configs: `configs/diagnostics/text_only_v1.json`, `text_only_vsr_v1.json`.
New tests: `tests/test_analysis_extensions.py`, `test_text_only_diagnostic.py`,
`test_extensions_saved_data.py`.
Guides: `docs/research/ANALYSIS_EXTENSIONS_V1.md`, `TEXT_ONLY_DIAGNOSTIC_V1.md`;
README and scripts index updated. Completion updated with journal bytes preserved.
Detailed builder/QA evidence: `reports/maintenance/2026-12-02/report_v3/`.

```powershell
.venv-infer/Scripts/python.exe scripts/analyze_extensions.py
.venv-infer/Scripts/python.exe scripts/render_extension_figures.py
.venv-infer/Scripts/python.exe scripts/run_text_only_diagnostic.py plan
.venv-infer/Scripts/python.exe scripts/run_text_only_diagnostic.py processor-probe
.venv-infer/Scripts/python.exe -m pytest tests/test_analysis_extensions.py tests/test_text_only_diagnostic.py tests/test_extensions_saved_data.py -q
```

Analyzer preserves prior results and requires a new output directory for a
deliberate rerun. Word builder uses the bundled python-docx runtime. Actual render:

```powershell
& reports/maintenance/2026-12-01/ieee_report_v2/render_word.ps1 -InputDocx exports/EN_VI_VLM_Research_Report_IEEE_v3.docx -RenderDirectory reports/maintenance/2026-12-02/report_v3/render_verified
```

The PDF/PNG render is internal QA evidence. Final structure/checksum verification
is in `reports/maintenance/2026-12-02/report_v3/verify_delivery.py`.

## Remaining work and gates

M1/M2 remain DONE. Historical M3 Gemma13/16 validity deviation remains; this stage
does not waive or mark it all-valid. Both pilots and A/B main collection are
already complete. Pending: bounded human semantic inspection, authors/cover
(user will provide), team scientific review/slides/rehearsal, and any explicit
decision to run the separately prepared text-only smoke. No new main inference,
freeze approval, RQ3/RQ4, training or public raw release is performed.
