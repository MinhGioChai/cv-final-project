# Text-only CI analysis plan — 02/12/2026

Recorded before computing the new interval endpoints, following explicit user
authorization to calculate CIs for the new saved results. Post-hoc analysis;
not preregistered. No model calls or changes to the frozen experiment.

- Match image Condition B and full text-only, EN and VI, by sample ID, model,
  ground truth, prompt hash and source-image hash/identity. Exclude smoke.
- Require all 2,880 text cells and corresponding 2,880 image B cells valid;
  refuse rather than silently choosing a smaller complete-case set.
- RePOPE 600 and VSR 120 rows per model; retain all questions in each image.
- Resample namespace+source-image-ID clusters with replacement, 5,000 draws,
  Python random.Random seed 42, pooled question weighting. Preserve all four
  predictions jointly on each row. Recompute class denominators per draw.
- 95% two-sided percentile intervals with linear quantile interpolation.
- Twelve contrasts per model/task (48 total): text VI−EN accuracy, BA, FPR,
  FNR, Yes Rate; image−text accuracy and BA in each language; language-by-
  modality accuracy and BA interactions; text−image EN–VI disagreement rate.
- Focus on the four I_BA interactions. Add marginal 98.75% percentile bounds
  (Bonferroni alpha .05/4) for this family only. These are approximate adjusted
  bootstrap bounds, not a finite-sample coverage guarantee. The remaining
  intervals are exploratory, pointwise and unadjusted. No p-values fabricated
  from bootstrap tail fractions; no equivalence test.
- Undefined class support in any resample is explicitly flagged; no resampling
  until a favorable or defined result appears. Preserve degenerate flags.
- Conditioning: fixed trained/quantized models, observed wording and selected
  sampling frame. This is image-cluster uncertainty, not uncertainty over new
  prompt families, training, translation/label errors or the whole population.
  Repeated text prompts are not independent questions. No multiway/prompt
  cluster intervals or causal vision-encoder claims.
- Preserve historical CI24, original full analysis, raw outputs, manifests,
  protocols, freezes, reviews and Word snapshots. Export separate JSON/CSV,
  reproducible bootstrap distributions and an English report-ready paragraph.

References for the implemented conventions:
[SciPy paired percentile bootstrap documentation](https://docs.scipy.org/doc/scipy/reference/generated/scipy.stats.bootstrap.html),
[statsmodels Bonferroni/FWER documentation](https://www.statsmodels.org/stable/generated/statsmodels.stats.multitest.multipletests.html).
