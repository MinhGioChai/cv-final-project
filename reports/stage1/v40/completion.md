# Text-only GPU smoke completed and pilot bundle repair verified

02/12/2026 (Asia/Saigon). The user explicitly approved **32 smoke cells only**:
eight final reviewed samples, four RePOPE and four VSR, two models and EN/VI.
No full text-only run is authorized. Existing A/B main outputs and report v3
remain unchanged.

## Real GPU evidence

| Model | Recorded / expected | Valid | Failed / missing / OOM | Latency p50 / p95 | Peak allocated / reserved |
|---|---:|---:|---:|---:|---:|
| Qwen | 16/16 | 16 | 0 / 0 / 0 | 235 / 593 ms | 2357 / 2506 MiB |
| Gemma | 16/16 | 16 | 0 / 0 / 0 | 438 / 876 ms | 3165 / 3218 MiB |

Both loaded and generated on **NVIDIA GeForce RTX 3060 Laptop GPU**, 6144 MiB.
Initial read-only nvidia-smi query reported972MiB used, driver616.87. Model
revisions, NF4 FP16/BF16, Condition B prompts,32tokens,greedy/batch1/eager/seed42
remain fixed. Inputs contain text only, no image tokens/tensors; source image
IDs/hashes are pairing references. No extra warm-up generations: exactly32
measured smoke cells. First-cell effects are included; these small latency
summaries are not a controlled performance comparison or a full-run forecast.

The technical gate passed for both models. It uses successful generation and
input/config/checkpoint/parser integrity, never accuracy, constant labels,
refusal or invalid rate. Refusal annotations remain unreviewed; none are silently
mapped to NO. These eight samples do not establish full RePOPE/VSR accuracy,
language gaps, discrimination or modality interactions.

Qwen's eight RePOPE smoke responses are NO. This is retained as observed output,
not a failure or a reason to change prompts. VSR Qwen outputs contain6TRUE/2FALSE.
Gemma outputs include6YES/2NO and5TRUE/3FALSE, with trailing line breaks retained
in raw data and accepted by the unchanged full-answer parser.

Sources:

- Private raw: `results/diagnostics/text_only_v1/smoke/qwen.jsonl`, `gemma.jsonl`.
  Each has `.meta.json`, `.gpu.json` and `.summary.json` siblings.
- [Authorization](text_only_smoke_authorization.json): exact user answer,
  plan hash, permitted models and `phases: ["smoke"]`; full explicitly false.
- [Metrics/provenance](smoke_metrics.json), [performance CSV](smoke_performance.csv),
  [verification](verification.json).
- Successful process receipts: [Qwen attempt2](qwen_gpu_invocation_attempt2.json)
  and [Gemma](gemma_gpu_invocation.json), with sibling logs.

Plan hash: `723b32e799a8ebac456acc1f8a76080bfa5435b189914a9baea36102bca09142`.
Checkpoint/resume was checked on the actual completed files: both return
`already_complete`, **zero new model calls**, byte-identical JSONLs. The
authorization helper rejects full execution. The `full/` directory does not exist.

## Initial cache-loading failure, preserved

Qwen's first process failed before generation because the default Hub cache did
not resolve the existing project snapshots. The CPU processor probe had loaded
explicit snapshot paths, so it did not detect alias-based cache resolution.
Evidence remains in [first invocation](qwen_gpu_invocation.json),
`qwen_smoke_process.log` and the private `smoke/qwen.load_error.json`.
It is historical failure evidence, not the final loading status.

The launch environment was corrected to match historical image B:
HF_HOME=`<project>/.cache/huggingface`,HF_HUB_OFFLINE=1,TRANSFORMERS_OFFLINE=1,
before importing model libraries. No checkpoint, processor, prompt, precision or
decoding fallback was used. The correction is recorded in each successful
process receipt. The first attempt produced zero inference records; subsequent
successful launches produced exactly16 per model.

Actual commands were launched sequentially by
`reports/maintenance/2026-12-02/pilot_bundle_repair/run_smoke_process.py`:

```powershell
.venv-infer/Scripts/python.exe -u reports/maintenance/2026-12-02/pilot_bundle_repair/run_smoke_process.py qwen 2
.venv-infer/Scripts/python.exe -u reports/maintenance/2026-12-02/pilot_bundle_repair/run_smoke_process.py gemma
```

These are completed invocations, not commands to rerun unchanged: the launcher
refuses overwriting prior receipts. The public workflow and environment setup
are in [the text-only guide](../../../docs/research/TEXT_ONLY_DIAGNOSTIC_V1.md).
The saved-output smoke summary script performs CPU integrity/resume checks only.

## Pilot bundle repair and tests

Fixed only the failing packaging contract in `src/vlmbench/portable.py`:
include HUONG_DAN_NHOM.md, HTML templates and JSON dictionaries; preserve an
existing ZIP if identical and refuse replacement if different. Other pre-existing
local changes remain. No real pilot ZIP was rebuilt or overwritten.
Original source bytes and the minimal patch are retained under
`reports/maintenance/2026-12-02/pilot_bundle_repair/`.

- Targeted pilot tests: **2 passed**,1.57s.
- Fresh full suite: **659 passed**,45.58s; no failures, errors or skips.
  [XML](../../maintenance/2026-12-02/pilot_bundle_repair/full_tests.xml).
- The earlier v39 result656passed/1failed remains historical evidence. This
  stage resolves that failure; it does not rewrite the previous test report.
- Rechecked950protectedidentities unchanged. Wordv3 SHA remains
  `1b799b373fda36ba49a8a6fec10d129b77c0bd9a95a3042ce9f1931fcdc83d09`.
  No frozen configs, labels, human reviews, images, historical raw outputs or
  existing analysis/CI tables were changed. No bootstrap or new human QA.

## Next action and gates

The two-model text-only technical smoke is complete. Full2,880cells still need
explicit user approval with a new receipt including `full`; the smoke receipt
cannot authorize it. The VSR-only alternative remains a separately prepared
option, not an automatic switch. No smoke cells enter full evaluation.

M1/M2 remain DONE. Historical M3 Gemma13/16 format-validity deviation is retained;
this two-task text-only smoke does not waive it. The main benchmark is already
collected. Human semantic inspection of nine prompt pairs and team review of the
unchanged Wordv3 remain pending. Wordv3 is the prior CPU-stage snapshot and does
not yet include this technical smoke. No commit/push/public raw release performed.
