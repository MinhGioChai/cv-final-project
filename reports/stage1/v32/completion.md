# Qwen Condition B — COMPLETED

2000/2.000fullcells; 2000valid/0invalid/0failed/0missing. Separate smoke16/16.
Source QA/freeze/model/precision/processor unchanged; exact Gemma B templates and32tokens. Condition A remains primary.

| Dataset | Qwen A EN | Qwen A VI | Qwen B EN | Qwen B VI |
|---|---:|---:|---:|---:|
| repope | 91.33% | 81.67% | 90.50% | 82.00% |
| vsr | 78.33% | 69.17% | 76.67% | 70.00% |
| tallyqa | 80.83% | 71.67% | 79.17% | 75.00% |
| oxford_pet | 84.38% | 83.12% | 86.25% | 83.75% |

Raw checkpoints unchanged; full and smoke are separate. Resume only with matching fingerprints; no automatic invalid/failed retry.
Exports: `results/analysis/conditions_ab_v1/20261129T184726_538679Z`; metrics/coverage, all/valid accuracy, ENVIpaired, A/Bflips, FPR/FNR/YES, MAE and120/117sensitivity.
Observed-cells CSV includes actual records only, not fabricated missing model outputs. Missing observations are explicit in expected-grid scores.
Primary baseline CI/image-clusterbootstrap remains independent and pending. B is post-hoc; prompt and token-budget effects are not isolated.
Historical protected files unchanged:1681. Producer exit:0. Analysis uses0GPUcalls.
See authorization, preflight, GPU invocation/log, tests and protocol/config hashes for evidence. No source labels, main freeze or old Gemma data modified.


## Final handoff verification

- 2.000fullunique cells:1.000EN/1.000VI,2.000valid,0invalid/failed/missing/OOM.
- Separate16smoke; total2.016modelcalls, no hiddenretry. Full+smoke were not merged.
- Existing A4.000/BGemma2.000 verified; combined analyticcollection8.000actual cells,
  7.854valid/146invalid. BothConditionB models4.000/4.000valid. A remains primary.
- `delivery_verification.json`: full/config/prompt/run/source/environment/checksum evidence.
- `changed_files.json`: task-specific files; unrelatedWIP and historical artifacts preserved.
- 22runner/sharedcheckpoint tests passed beforeGPU;4export/context tests passed after
  correcting optionalcompletionanchor. The first21test run predates the hash-pin test.
- Initialpreflight hash typo blocked execution; corrected from original receipt before
  any modelcall. Autoanalysis exported metrics successfully, then failed atcontextanchor;
  initial source/log/receipt preserved, onlycontext recovered,0GPUcalls/nometricsrerun.
- Detachedsupervisor/modelworker both exited. Sleepguard was thread-scoped; no permanent
  powerplan changes. No restart or resume is needed for this completed run.
- No newQA/mainfreeze, no parser/tokenmasking orsource-label change, no newRQ/training.
