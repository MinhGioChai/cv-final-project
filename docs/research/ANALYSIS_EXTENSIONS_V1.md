# Descriptive analyses from the final adjudicated data

The approved extension uses `data/main/adjudicated_confirmed_v1/main_reviewed.csv`
(SHA-256 `15a4e887599a43c22e5417a45fca0fd214b7af5c466c06f77d5e3cd9dd8a8400`)
and the 8,000 genuine saved A/B cells selected by
`results/analysis/conditions_ab_v1/latest.json`.
It does not alter frozen prompts, labels, reviews, raw outputs or existing CIs.

## Reproduction

Use the existing inference/report environment with the private data available:

```powershell
.venv-infer/Scripts/python.exe scripts/analyze_extensions.py
.venv-infer/Scripts/python.exe scripts/render_extension_figures.py
```

The analyzer refuses an existing output directory. For a deliberate rerun, choose
a new `--output results/analysis/extensions_<version>` and point the plotting
script at the intended version before use. The delivered figure script reproduces
the fixed `extensions_v1` receipt. It never invokes a model or bootstrap.

Tables and figures for presentation are in `reports/stage1/v39/`.
Detailed object/prompt inventories and translation samples stay in the local
`results/analysis/extensions_v1/`. The internal index links the existing casebook
of 21 selected cases / 168 saved outputs; it is not a live inference demo.

## Metrics and interpretation

Accuracy uses all expected cells. Binary confusion rates, Yes Rate, J and BA
use valid predictions with explicit positive/negative denominators. Undefined
class-conditional rates remain null. J = TPR − FPR; BA = (1 + J)/2.
For d′ and c only, add 0.5 to each confusion cell:
H = (TP + 0.5)/(TP + FN + 1), F = (FP + 0.5)/(FP + TN + 1),
d′ = Φ⁻¹(H) − Φ⁻¹(F), c = −[Φ⁻¹(H) + Φ⁻¹(F)]/2.
These are descriptive operating-point summaries, not measures isolating an
internal vision-encoder mechanism. No new CIs or hypothesis tests are added.

The Qwen sensitivity excludes all 104 person questions, including 84 positives
and 20 negatives, leaving 496 rows with 210 positives / 286 negatives. In B,
the VI−EN accuracy gap changes from −8.50 to −6.25 pp. Person contributes 20/48
of the net additional VI false negatives. This is object/prompt-specific:
all person rows share the same wording in each language. The sensitivity changes
the selected frame; it is not a paraphrase experiment or causal intervention.

The counting complexity comparison excludes exactly:

- `tallyqa_18a514b89512e38e`
- `tallyqa_4863b475857fedf2`
- `tallyqa_d585c8d8041875b7`

The retained 117 questions contain 59 source-simple and 58 source-complex rows.
They retain five approved source-label corrections. The full 120 reviewed set
has 61/59 using the final local classifications. Gemma A VI has only three valid
counting outputs; its valid-only MAE must not be interpreted as general counting
ability. The report prioritizes complexity results for B, where coverage is full.

## Bounded translation inspection

Four repeated object/prompt groups account for 252/600 rows: person 104, car 60,
chair 45, dining table 43. Two additional groups, potted plant and skis, have
multiple Vietnamese renderings across 17 rows. The private review inventory
contains nine exact EN/VI prompt pairs affecting 269 distinct rows.
The inherited English article/plural issue in “Is there a skis” affects seven
rows. Variation and grammar flags do not constitute confirmed semantic errors.
The analyzer creates no human approvals. At the original CPU snapshot, semantic inspection was pending. On02/12 the project user subsequently reported that they and a teammate accepted all nine pairs; see reports/stage1/v43/completion.md. Separate signed reviewer records and independence were not documented. The original inventory and frozen text remain unchanged.

The score estimates in third-party feedback are opinions, not a verified grading
rubric or predicted outcome. Do not include them as research results.
