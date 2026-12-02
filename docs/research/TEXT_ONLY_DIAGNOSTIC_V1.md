# Text-only diagnostic preparation

Status 02/12/2026: separately approved full execution completed, **2,880/2,880
valid** on the RTX 3060 Laptop GPU, with no failed/missing/OOM cells.
[Full results and provenance](../../reports/stage1/v41/completion.md).
The earlier [32-cell technical smoke](../../reports/stage1/v40/completion.md)
remains separate. This diagnostic does not change any main freeze gate.

## Scope and controls

600 final RePOPE samples and 120 VSR samples × two models × EN/VI = 2,880 full
generation cells. There is no deduplication or response reuse. An eight-sample
smoke has four rows per dataset, two per ground-truth class, and includes
duplicated text input. Its 32 cells have separate IDs and files and never enter
full-run scoring. Each model runs sequentially; both technical smoke runs must
complete before full execution.

Use the same checkpoint, processor/tokenizer revisions, Condition B rendered
prompt, 32-token cap, greedy decoding, seed 42, batch one, eager attention and
NF4 compute settings: FP16 Qwen, BF16 Gemma. The adapter reuses the frozen loader,
removes image content and arguments, and retains the text and EOS handling.
Qwen uses its checkpoint-default processor setting and pixel budgets; Gemma
retains use_fast=False and pan-and-scan=False. No blank/gray image is substituted.
The exact expected GPU is `NVIDIA GeForce RTX 3060 Laptop GPU`, matching the
recorded image Condition B hardware. No automatic precision/hardware fallback.

## Preparation commands

```powershell
$env:HF_HOME = Join-Path $PWD.Path '.cache/huggingface'
$env:HF_HUB_OFFLINE = '1'
$env:TRANSFORMERS_OFFLINE = '1'
.venv-infer/Scripts/python.exe scripts/run_text_only_diagnostic.py plan
.venv-infer/Scripts/python.exe scripts/run_text_only_diagnostic.py processor-probe
```

Set these cache variables before starting Python, as in the historical image B
launchers. Processors probed through explicit snapshot paths can succeed even
when alias-based model loading points to a different default cache. The first
Qwen smoke launch exposed this mismatch and stopped before generation; its
error evidence is retained. The corrected launch used this existing project
cache without downloading or changing model revision/precision.

`plan` validates the existing source QA/freeze receipt in the pinned runtime,
final manifest hashes, source code identities and B prompts. It creates a plan
fingerprint and exact smoke IDs. `processor-probe` loads only cached processors
on CPU, verifies absence of image markers/tensors, and counts full tokenized
inputs. Neither command loads model weights or calls generation.

## Execution after approval

An explicit smaller alternative is prepared at
`configs/diagnostics/text_only_vsr_v1.json`: 120 VSR samples / 480 full cells,
with a separate 32-cell, eight-VSR-sample smoke. Prepare it using `plan --config`
and `processor-probe --config` with that path. It has its own output folder and
fingerprint and requires its own approval; it is never selected automatically
after observing model answers or a runtime failure.

The runner requires both `--execute` and a receipt with:
`approved: true`, `approved_by: "user"`, the exact current `plan_hash`, a nonempty
`request_evidence` recording the real user request, and authorized `models` /
`phases`. A real smoke-only receipt is now recorded at
`reports/stage1/v40/text_only_smoke_authorization.json`, bound to plan
`723b32e799a8ebac456acc1f8a76080bfa5435b189914a9baea36102bca09142`.
That historical receipt authorizes smoke only and rejects `full`. A separate
explicit full-run approval was subsequently recorded at
`reports/stage1/v41/full_authorization.json`, authorizing the completed2,880cells.
The original CPU
plan's `GPU_execution_approved: false` is a planning snapshot; the separate
explicit receipt is the execution authority. Do not manufacture approval by
copying this description. Code/config edits change the fingerprint.

After actual user approval has been recorded, the command shape is:

```powershell
.venv-infer/Scripts/python.exe scripts/run_text_only_diagnostic.py run --model qwen --phase smoke --execute --authorization <real-approval-receipt.json>
.venv-infer/Scripts/python.exe scripts/run_text_only_diagnostic.py run --model gemma --phase smoke --execute --authorization <real-approval-receipt.json>
```

Full execution needs authorization explicitly including `full`, plus complete
compatible smoke checkpoints for both models. It uses `--phase full` with a
separate output directory. Load/OOM/runtime failures save sanitized evidence and
stop; there is no automatic failure retry or configuration change. Repeating an
authorized command resumes missing cells and preserves completed lines. A prior
failure blocks continuation until it is investigated; choose a separately
versioned approved run if a new attempt is warranted.

The technical smoke gate checks generation completion, correct input/config
identity, saved records and parser consistency. It never uses accuracy, label
distribution, refusal rate or format-validity rate to decide whether to proceed.
All-NO, all-TRUE and refusals are legitimate observed outcomes when runtime
execution succeeds. Refusal annotation starts as `unreviewed` and may overlap
invalid format. Bare NO must not be labeled a refusal automatically.

## Analysis after genuine full outputs exist

```powershell
.venv-infer/Scripts/python.exe scripts/run_text_only_diagnostic.py analyze
```

This command refuses missing full outputs. It compares saved image B against
text-only on identical source rows, records missing cells explicitly, retains
sample transitions and all conflicting repeated responses, and excludes smoke.
Expected counts and unique rendered/tokenized prompt counts are distinguished.
RePOPE has 72 EN / 75 VI unique inputs; VSR has 118 / 118 under the checked B
templates and pinned tokenizers. Count prompt-level Yes/No patterns and repeated
input consistency separately from sample-weighted metrics. Failed rows have no
invented input hash or prediction.

The full analysis has now been saved in `results/diagnostics/text_only_v1/analysis/`.
Do not rerun `analyze` over that existing directory; its preservation guard will
reject overwriting it. The completed-run CPU audit/aggregate exporter is
`reports/stage1/v41/summarize_full.py`. Both completed full checkpoints were
checked through resume: zero additional model calls, identical raw file hashes.

I_BA = (BA_VI,image − BA_VI,text) − (BA_EN,image − BA_EN,text).
For this comparison, BA in all four groups uses the same four-way jointly valid
rows; report the retained class counts and exclusions. It is undefined when a
ground-truth class has no valid support. All-expected accuracy interaction is
reported separately. Do not substitute invalid/refusal with NO. If text-only
BA is 0.5 in both languages, I_BA reduces algebraically to the image BA language
gap; it does not newly identify the reason for that gap.

The original analyzer and saved v41 snapshot add no CI. Following a separate
user request on 02/12/2026, `scripts/compute_text_only_ci.py` adds separately
versioned paired image-cluster percentile intervals: 5,000 resamples/seed42,
48 contrasts, with additional Bonferroni98.75% marginal bounds only for the
four I_BA interactions. See [results, methods and checks](../../reports/stage1/v44/completion.md).
The runner refuses overwriting existing artifacts; for replay choose both a
new `--version` and `--report-dir`. It neither edits the diagnostic plan nor
authorizes new GPU calls. Question-cluster and multiway bootstrap remain
unimplemented. Intervals are conditional on the selected frame, models and
observed wording; repeated prompts are not independent new questions.
The CPU CI script uses the already pinned NumPy2.2.6 in the inference
environment; it does not load Torch, processors or model weights.
All per-cell raw outputs, source image references and detailed
annotations stay private. Source image references indicate pairing, not an image
provided to the model. TallyQA text-only is deferred; Pet is outside scope.
