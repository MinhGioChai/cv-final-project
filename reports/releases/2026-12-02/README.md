# Public update — 02 December 2026

This update publishes the saved-output CPU extensions, completed text-only
diagnostic aggregates, paired modality intervals and two English Word
supplements. It adds no model calls or changes to the frozen benchmark.

## Read the results

1. [Subgroups, response bias, person sensitivity and TallyQA117](../../stage1/v39/index.html): seven aggregate CSVs and three figures, each PNG/SVG/PDF.
2. [Real full text-only results](../../stage1/v41/completion.md):2,880 valid actual generation cells;32smoke cells kept separate. The five CSVs in that directory contain aggregates, not per-sample responses.
3. [New confidence intervals](../../stage1/v44/completion.md), [CSV48](../../stage1/v44/ci.csv), [report-ready English text](../../stage1/v44/REPORT_INSERT.md).
4. [Text-only Word supplement,6pages](../../research_summary/EN_VI_VLM_Text_Only_Results_Addendum_v1.docx), [CI Word supplement,4pages](../../research_summary/EN_VI_VLM_Text_Only_CI_Report_v1.docx).
5. [Presentation emphasis and corrected B numbers](../../stage1/v46/completion.md).

Condition B leads performance, bias and failure-case presentation, with an
explicit post-hoc label. A remains the original frozen primary baseline.
B changed both instruction and8→32token budget; improvement cannot be
attributed to prompt alone. Text-only matches image B's text and budget.

The4I_BA contrasts have pointwise95% and Bonferroni98.75% marginal bounds;
the other44 new contrasts are pointwise and unadjusted. The old24 intervals
are unchanged. No p-values, equivalence test, prompt/multiway bootstrap or
causal vision-encoder conclusion. Only Qwen–RePOPE I_BA excludes zero under
both new interval procedures. Repeated prompts remain a limitation.

## CPU-only checks from a public clone

```powershell
python -m venv .venv
.venv/Scripts/python.exe -m pip install -e ".[dev,analysis]" -r requirements-report.txt
.venv/Scripts/python.exe -m pytest -q -p no:cacheprovider
.venv/Scripts/python.exe scripts/check_repository.py
.venv/Scripts/python.exe scripts/render_public_figures.py --output exports/public_figures_replay_v2
```

The optional analysis extra installs NumPy2.2.6 and does not install Torch,
model weights or inference libraries. GPU tests do not run during these
checks. Tests needing genuine private data skip explicitly; they do not
substitute synthetic results. The existing public figure command replays
the five original A/B figures. The three new extension figures are supplied
with their aggregate tables; their original plotting script uses private
saved extension-analysis inputs.

## Full analysis requires the private evidence package

Public aggregate tables can be inspected without private data. Recomputing
the underlying scores/bootstrap requires the exact inputs identified in
the published source-hash receipts, including approved manifest/proofs,
the pinned runtime, saved image B exports, original full text-only JSONLs,
diagnostic plan and smoke/full verification receipts.

The diagnostic plan and GPU approval receipts are different artifacts.
Public configs and commands do not authorize a new GPU run. The original
plan's no-CI language is a historical identity field; a separately approved
CPU script adds the new intervals without editing that plan or its hash.

```powershell
# Requires the correctly restored, hash-bound private inputs. Never overwrite old analyses.
.venv-infer/Scripts/python.exe scripts/analyze_extensions.py --output results/analysis/extensions_replay_v2
.venv-infer/Scripts/python.exe -X utf8 scripts/compute_text_only_ci.py --version replay_v2 --report-dir reports/replays/text_only_ci_v2
```

The full text-only runner is approval-gated. Do not rerun it merely to read
the completed results. [Diagnostic setup and gates](../../../docs/research/TEXT_ONLY_DIAGNOSTIC_V1.md),
[earlier raw-input restoration guide](../../../docs/research/PUBLIC_ANALYSIS_RELEASE_V1.md).
Missing inputs or hash mismatches stop analysis, without inference fallback.

## Public/private boundary

No source photos, review JSON, per-cell predictions, raw-answer casebook,
tokens, weights, full approval messages or private ZIPs are included.
The two new Word supplements are byte-identical to the rendered local
documents and contain no media or embedded files. The full24-page IEEE v3
contains photos/raw excerpts and remains private. The older public Vietnamese
research summary remains available as a historical artifact.

The nine-pair semantic audit was subsequently accepted as reported by the
project user and a teammate; independence and separate signed confirmations
were not documented. This is a bounded retrospective check, not new blind
validation of the entire dataset. [Qualified audit record](../../stage1/v43/completion.md).

M1/M2 remain DONE. The historical M3 Gemma13/16 validity deviation remains;
neither the completed main collection nor this two-task diagnostic rewrites
that history. RQ3/RQ4, training and any full main rerun remain outside scope.

The publication uses a separate worktree, explicit file allowlists and
separate commits for source, statistics and results. Research WIP, frozen
inputs and local handoffs are preserved. Test and integrity receipts are
recorded in this release directory after the actual checks run.
Generated Matplotlib SVG path whitespace is preserved byte-for-byte using a
scoped Git attribute, so the historical figure-provenance hashes remain valid.
