# Full text-only diagnostic — COMPLETED

02/12/2026 (Asia/Saigon). User-approved 2,880 measured cells completed on the RTX 3060 Laptop GPU.
RePOPE600 + VSR120 samples, two pinned VLMs, EN/VI; 1,440 cells/model.
All2,880 responses valid;0invalid,0failed,0missing,0observedOOM. No extra warm-up generations;32 historical smoke cells excluded.

Total supervisor wall time **23.83 minutes**, including sequential loading and saved-output analysis.

## Descriptive paired comparison with saved image Condition B

| Model | Dataset | Language | n | Image accuracy % | Text accuracy % | Image BA % | Text BA % | Text Yes/True rate % |
|---|---|---|---:|---:|---:|---:|---:|---:|
| qwen | repope | EN | 600 | 90.50 | 51.00 | 90.38 | 50.00 | 0.00 |
| qwen | repope | VI | 600 | 82.00 | 52.50 | 81.73 | 51.58 | 3.83 |
| qwen | vsr | EN | 120 | 76.67 | 49.17 | 76.67 | 49.17 | 77.50 |
| qwen | vsr | VI | 120 | 70.00 | 54.17 | 70.00 | 54.17 | 90.83 |
| gemma | repope | EN | 600 | 88.00 | 36.83 | 88.15 | 37.29 | 73.17 |
| gemma | repope | VI | 600 | 86.50 | 38.33 | 86.65 | 38.74 | 70.33 |
| gemma | vsr | EN | 120 | 58.33 | 51.67 | 58.33 | 51.67 | 95.00 |
| gemma | vsr | VI | 120 | 50.00 | 50.00 | 50.00 | 50.00 | 73.33 |

All image/text/language groups retain the same expected support and have full valid coverage. RePOPE class counts294positive/306negative; VSR60/60.
Qwen EN RePOPE text-only predicts NO on all600 rows: FPR0%,FNR100%,Accuracy51%,BA50%. A low FPR alone is therefore not a visual-quality conclusion.
Gemma VI VSR accuracy is50% with and without the image, but the Yes/TRUE rates differ; equality of aggregate accuracy does not establish identical predictions or that images are ignored.

## Language × modality interaction

I_BA = (BA_VI,image − BA_VI,text) − (BA_EN,image − BA_EN,text).
BA uses the same four-way jointly valid samples. No new CI, p-value, equivalence or causal claim.

| Model | Dataset | Four-way valid pairs | I_BA pp | I_accuracy pp | Text EN–VI disagreements |
|---|---|---:|---:|---:|---:|
| qwen | repope | 600 | -10.23 | -10.00 | 23 |
| qwen | vsr | 120 | -11.67 | -11.67 | 28 |
| gemma | repope | 600 | -2.94 | -3.00 | 61 |
| gemma | vsr | 120 | -6.67 | -6.67 | 26 |

## Repeated inputs and performance

| Model | Dataset | Language | Measured cells / unique inputs | Conflicting prediction groups | All-YES / all-NO prompt groups |
|---|---|---|---:|---:|---:|
| qwen | repope | EN | 600 / 72 | 0 | 0 / 72 |
| qwen | repope | VI | 600 / 75 | 0 | 4 / 71 |
| qwen | vsr | EN | 120 / 118 | 0 | 91 / 27 |
| qwen | vsr | VI | 120 / 118 | 0 | 107 / 11 |
| gemma | repope | EN | 600 / 72 | 0 | 57 / 15 |
| gemma | repope | VI | 600 / 75 | 0 | 56 / 19 |
| gemma | vsr | EN | 120 / 118 | 0 | 112 / 6 |
| gemma | vsr | VI | 120 / 118 | 0 | 86 / 32 |

All repeated exact inputs have consistent parsed predictions and raw responses in this run.
No response reuse/deduplication was performed:2,880 actual full generation events, not766 events expanded into scored rows.
Repeated prompts remain weighted by their sample frequencies and are not independent questions.

| Model | Dataset | Language | Latency p50 / p95 ms | Peak allocated / reserved MiB |
|---|---|---|---:|---:|
| qwen | repope | EN | 328 / 491 | 2355 / 2506 |
| qwen | repope | VI | 328 / 493 | 2356 / 2506 |
| qwen | vsr | EN | 413 / 609 | 2356 / 2506 |
| qwen | vsr | VI | 419 / 632 | 2358 / 2506 |
| gemma | repope | EN | 527 / 781 | 3161 / 3216 |
| gemma | repope | VI | 529 / 786 | 3164 / 3216 |
| gemma | vsr | EN | 512 / 567 | 3164 / 3220 |
| gemma | vsr | VI | 506 / 572 | 3166 / 3220 |

No separate warm-up; first-cell effects are included. Performance is descriptive for this run, not a randomized speed comparison.
All raw responses strip to YES/NO/TRUE/FALSE; the nonlabel inventory is empty. Refusal annotations remain unreviewed; bare NO is not classified as refusal.

## Artifacts and commands

- Private approval, supervisor, commands/timestamps and logs are retained locally. Their sanitized execution summary is published at execution_public.json.
- [Metrics CSV](language_metrics.csv), [interactions](interactions.csv), [performance](performance.csv), [prompt summaries](prompt_summary.csv), [transitions](transitions.csv).
- [Verification and source hashes](verification.json). Private raw/meta/GPU/summary: results/diagnostics/text_only_v1/full/qwen.jsonl and gemma.jsonl.
- Private detailed analysis: results/diagnostics/text_only_v1/analysis/metrics.json, prompt_repeats.json, transitions.json, nonlabel_response_inventory.json.
- Source plan723b32e799a8ebac456acc1f8a76080bfa5435b189914a9baea36102bca09142.

Completed launch: `.venv-infer/Scripts/python.exe -u reports/stage1/v41/run_approved_full.py`.
The launcher sets the same project HF_HOME/offline environment as the successful smoke, runs Qwen then Gemma, and invokes saved-output analysis only after both complete.
It preserves process receipts and must not be rerun to overwrite history. The individual diagnostic CLI resumes compatible checkpoints; actual completed-resume checks returned zero new model calls and byte-identical raw files for both models.
Historical CPU audit used a local summarize_full.py helper. The reusable public runners are scripts/run_text_only_diagnostic.py and scripts/compute_text_only_ci.py; full replay requires the hash-bound private inputs.

## Integrity and remaining work

950protected source identities remain unchanged. Historical A/B8,000cells,32smoke records and Wordv3 are byte-identical.
No prompts, checkpoint revisions, NF4/dtypes, source images, labels, review JSON, freeze receipts or existing CIs changed.
Sleep prevention was temporary and released. No GPU model remains running under the supervisor.
No new unit-test suite was run in this inference-only stage; the659passed suite remains historical evidence fromv40.
M1/M2 remain DONE; historical M3 Gemma13/16 validity deviation is retained and is not waived by this two-task diagnostic.

These are post-hoc descriptive results. Omitting images changes the input condition; image-minus-text performance and language × modality interactions do not isolate a vision-encoder mechanism.
No TallyQA/Pet text-only, gray images, RQ3/RQ4, training, new models or full main rerun.
Wordv3 is preserved; it has not yet incorporated these new full text-only results. The user will decide the next reporting step.
No commit/push or public raw-data release performed.
