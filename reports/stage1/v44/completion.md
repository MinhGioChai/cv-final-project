# Post-hoc text-only paired confidence intervals

Completed 02/12/2026 (Asia/Saigon). Saved predictions only; zero model calls. See analysis_plan.md.

## Language × modality Balanced Accuracy interaction

I_BA = (BA_VI,image − BA_VI,text) − (BA_EN,image − BA_EN,text), in percentage points.

| Model | Task | I_BA | Pointwise 95% CI | Bonferroni 98.75% bounds | Images |
|---|---|---:|---|---|---:|
| qwen | repope | -10.23 | [-12.97, -7.55] | [-13.77, -6.92] | 383 |
| qwen | vsr | -11.67 | [-25.00, 1.47] | [-29.00, 4.82] | 120 |
| gemma | repope | -2.94 | [-6.47, 0.72] | [-7.50, 1.61] | 383 |
| gemma | vsr | -6.67 | [-16.49, 2.51] | [-18.91, 4.68] | 120 |

## Text-only language differences

Direction VI − EN; all intervals below are exploratory pointwise 95%, not adjusted.

| Model | Task | Metric | Difference pp | 95% CI pp |
|---|---|---|---:|---|
| qwen | repope | text_delta_accuracy | 1.50 | [0.16, 3.02] |
| qwen | repope | text_delta_BA | 1.58 | [0.16, 3.07] |
| qwen | repope | text_delta_FPR | 2.29 | [0.68, 4.11] |
| qwen | repope | text_delta_FNR | -5.44 | [-8.14, -3.07] |
| qwen | repope | text_delta_yes_rate | 3.83 | [2.35, 5.50] |
| qwen | vsr | text_delta_accuracy | 5.00 | [-3.33, 14.17] |
| qwen | vsr | text_delta_BA | 5.00 | [-3.22, 13.63] |
| qwen | vsr | text_delta_FPR | 8.33 | [-4.55, 20.97] |
| qwen | vsr | text_delta_FNR | -18.33 | [-29.09, -7.81] |
| qwen | vsr | text_delta_yes_rate | 13.33 | [5.00, 21.67] |
| gemma | repope | text_delta_accuracy | 1.50 | [-1.00, 4.01] |
| gemma | repope | text_delta_BA | 1.44 | [-1.05, 4.01] |
| gemma | repope | text_delta_FPR | -4.25 | [-7.69, -0.95] |
| gemma | repope | text_delta_FNR | 1.36 | [-2.24, 5.13] |
| gemma | repope | text_delta_yes_rate | -2.83 | [-5.30, -0.34] |
| gemma | vsr | text_delta_accuracy | -1.67 | [-10.00, 6.67] |
| gemma | vsr | text_delta_BA | -1.67 | [-8.93, 5.83] |
| gemma | vsr | text_delta_FPR | -20.00 | [-30.51, -10.34] |
| gemma | vsr | text_delta_FNR | 23.33 | [12.96, 33.90] |
| gemma | vsr | text_delta_yes_rate | -21.67 | [-29.17, -14.17] |

## Methods, interpretation and limitations

All 2,880 genuine full text-only cells match 2,880 saved image Condition B cells, with no missing or invalid cells. Ground truth, source identity/hash, prompt hash and reparsed responses agree. The 32 smoke cells are excluded.
Paired percentile bootstrap: 5,000 resamples/seed42 of namespace+image-ID clusters, retaining all questions per image and four predictions per question. Recompute positive/negative denominators in each draw. Every interval is conditional on fixed models, observed wording and the selected frame.
The four I_BA contrasts form the only Bonferroni-adjusted family: marginal98.75% intervals aim for approximate95% family coverage under bootstrap assumptions. This does not adjust the other44 pointwise intervals or all earlier research comparisons. No p-values or equivalence tests were computed.
Excluding zero indicates a directional contrast under this approximate conditional interval procedure; it does not establish a causal language effect or vision-encoder mechanism. Including zero does not establish equivalence. Prompt families are not resampled: repeated text inputs are not independent new questions and uncertainty over new wording is not covered.
Empirical degeneracy and undefined-class resamples are explicitly logged. A degenerate interval is not proof of no population uncertainty. No training/run-to-run, human translation/label uncertainty or broad dataset-population inference is estimated.
Image/text, language and interaction contrasts are computed directly from paired outcomes; never infer a difference from overlap of separate group intervals.

## Reproducibility and preservation

Command: `.venv-infer/Scripts/python.exe -X utf8 scripts/compute_text_only_ci.py`.
CSV/JSON are alongside this report. Private paired rows and bootstrap distributions: `results/analysis/text_only_ci_v1`. Source and implementation hashes are in ci.json. Reruns refuse overwriting existing artifacts; choose new --version and --report-dir.
Frozen main/pilot code, manifests, source images, labels, review JSON, protocol receipts, historical CI24, Word snapshots and saved analyses remain unchanged. M1/M2 remain DONE; the historical M3 Gemma13/16 deviation remains. No GPU, new human QA or publication.

Method references: [SciPy paired percentile bootstrap](https://docs.scipy.org/doc/scipy/reference/generated/scipy.stats.bootstrap.html); [statsmodels Bonferroni/FWER](https://www.statsmodels.org/stable/generated/statsmodels.stats.multitest.multipletests.html).

## Actual verification and changed files

Targeted checks:44 passed in0.49s, zero skips/failures/errors. Command:
`.venv-infer/Scripts/python.exe -m pytest tests/test_text_only_ci.py tests/test_condition_ci.py tests/test_analysis_extensions.py tests/test_text_only_diagnostic.py -q --junitxml=reports/stage1/v44/targeted_tests.xml`.
Synthetic fixtures are used only to test arithmetic and failure guards; every
reported empirical estimate and interval uses the genuine saved runs.

Independent verifier:
`.venv-infer/Scripts/python.exe -X utf8 reports/stage1/v44/verify_intervals.py`.
It checks all48 saved quantile pairs, replays all four language-accuracy CIs
against the unchanged scalar bootstrap, and checks80 I_BA draws by expanding
sampled images and directly evaluating confusion metrics. All agree. All34
input hashes and original CI24 JSON/CSV hashes match. An actual repeated CLI
invocation rejected overwriting and left all protected CI artifacts unchanged.
The659-test full suite remains historical v40 evidence, not a new full suite.

The initial data-loading attempt stopped before output creation because the
CSV ground-truth field is JSON-encoded. The runner was corrected to use the
existing read_manifest loader; no source content was changed or excluded.

Added:src/vlmbench/text_only_ci.py, scripts/compute_text_only_ci.py,
tests/test_text_only_ci.py, this stage's analysis_plan/report/CSV/JSON,
REPORT_INSERT.md, verification script/receipt and targeted-test XML.
Updated:README.md, scripts/README.md, docs/research/TEXT_ONLY_DIAGNOSTIC_V1.md,
reports/completion.md. Existing uncommitted work remains untouched.
Private new artifacts:results/analysis/text_only_ci_v1/ci.json,
paired_rows.json and bootstrap_distributions.npz. No existing Word rewritten.

Next:use [English report insertion text](REPORT_INSERT.md) to replace the
older no-CI statement when merging the final report. Retain the qualified
semantic-audit statement fromv43, authors/cover work and final team review.
No additional experiment is required by this CI task.
