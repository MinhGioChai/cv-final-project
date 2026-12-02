# Text-only confidence intervals — text for the final report

## Methods

Following completion of the image-omission diagnostic, we performed an
additional post-hoc uncertainty analysis on the saved predictions. We used
5,000 paired source-image-cluster bootstrap resamples (seed 42), retaining
all questions associated with each sampled image and jointly resampling
image EN, image VI, text EN and text VI outcomes. Class denominators were
recomputed in each resample. All 600 RePOPE and 120 VSR samples per model had
complete four-way validity; the separate engineering smoke was excluded.
We calculated two-sided percentile intervals with linear quantile
interpolation. In addition to pointwise 95% intervals, we report marginal
98.75% bounds using Bonferroni adjustment for the four model–task balanced
accuracy interactions. This adjustment applies only to those four
interactions; the other contrasts remain exploratory and unadjusted.

The interaction is
I_BA = (BA_VI,image − BA_VI,text) − (BA_EN,image − BA_EN,text).
Negative values mean the observed image-minus-text BA difference is smaller
in Vietnamese than in English. Units below are percentage points.

## Results

| Model | Task | I_BA | Pointwise 95% CI | Bonferroni 98.75% bounds |
|---|---|---:|---|---|
| Qwen2.5-VL-3B | RePOPE | −10.23 | [−12.97, −7.55] | [−13.77, −6.92] |
| Qwen2.5-VL-3B | VSR | −11.67 | [−25.00, 1.47] | [−29.00, 4.82] |
| Gemma 3 4B | RePOPE | −2.94 | [−6.47, 0.72] | [−7.50, 1.61] |
| Gemma 3 4B | VSR | −6.67 | [−16.49, 2.51] | [−18.91, 4.68] |

Only Qwen–RePOPE excluded zero under both the pointwise and adjusted interval
procedures. For the other three interactions, the intervals included zero;
these results do not establish equivalence or absence of an interaction.

Text-only VI−EN accuracy differences were +1.50 pp for Qwen–RePOPE
(pointwise95% CI [0.16, 3.02]), +5.00 pp for Qwen–VSR ([−3.33, 14.17]),
+1.50 pp for Gemma–RePOPE ([−1.00, 4.01]), and −1.67 pp for Gemma–VSR
([−10.00, 6.67]). These are separate, unadjusted exploratory contrasts.

## Discussion and limitations

The Qwen–RePOPE result supports a negative language-by-modality association
within the selected sample frame under the conditional bootstrap analysis.
It does not isolate a causal effect of language on the vision encoder.
The intervals condition on the fixed models and observed wording, and do
not estimate uncertainty over new prompt families, translation or label
errors, training or run-to-run generation. In particular, the RePOPE
text-only condition contains repeated prompts rather than 600 independent
text questions. Bonferroni adjustment is approximate when applied to
bootstrap percentile bounds and does not guarantee exact finite-sample
coverage. No p-values or equivalence tests were computed.

## Integration

Replace the earlier statement that the text-only analysis has no confidence
intervals with the qualified method and results above. Retain the original
four-task A/B findings and historical CI24; do not replace primary findings
with this post-hoc two-task analysis. The original Word v3 and the six-page
addendum remain preserved snapshots and have not been rewritten here.

Exact values, all48 contrasts, source hashes and checks:
[CSV](ci.csv), [JSON](ci.json), [verification](verification.json).
Method documentation: [SciPy paired percentile bootstrap](https://docs.scipy.org/doc/scipy/reference/generated/scipy.stats.bootstrap.html),
[statsmodels Bonferroni/FWER](https://www.statsmodels.org/stable/generated/statsmodels.stats.multitest.multipletests.html).
