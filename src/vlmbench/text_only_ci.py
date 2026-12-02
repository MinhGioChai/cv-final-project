"""Post-hoc paired image-cluster intervals for saved four-way binary outcomes.

Column order is image EN, image VI, text EN, text VI. The fixed models and
observed prompt frame are conditioned on; this is not a prompt-population CI.
"""
import random

import numpy as np


METRICS = (
    'text_delta_accuracy', 'text_delta_BA', 'text_delta_FPR',
    'text_delta_FNR', 'text_delta_yes_rate',
    'image_minus_text_accuracy_en', 'image_minus_text_BA_en',
    'image_minus_text_accuracy_vi', 'image_minus_text_BA_vi',
    'I_accuracy', 'I_BA', 'text_minus_image_disagreement',
)


def cluster_counts(rows):
    """Pool sufficient counts, retaining every question within its source image."""
    if not rows or len({r['sample_id'] for r in rows}) != len(rows):
        raise ValueError('Require nonempty unique sample IDs')
    grouped = {}
    for row in sorted(rows, key=lambda r: r['sample_id']):
        if row['ground_truth'] not in ('yes', 'no'):
            raise ValueError('Require binary ground truth')
        predictions = row['predictions']
        if len(predictions) != 4 or any(p not in ('yes', 'no') for p in predictions):
            raise ValueError('Require four jointly valid binary predictions')
        key = tuple(row['image_key'])
        if len(key) != 2 or any(not isinstance(x, str) or not x for x in key):
            raise ValueError('Require namespace plus source image ID')
        counts = grouped.setdefault(key, np.zeros(12, dtype=np.int64))
        positive = row['ground_truth'] == 'yes'
        counts[0 if positive else 1] += 1
        for col, prediction in enumerate(predictions):
            if prediction == 'yes':
                counts[(2 if positive else 6) + col] += 1
        counts[10] += predictions[0] != predictions[1]
        counts[11] += predictions[2] != predictions[3]
    keys = sorted(grouped)
    return keys, np.stack([grouped[k] for k in keys])


def contrasts(counts):
    """Compute percentage-point contrasts after re-estimating class denominators."""
    a = np.atleast_2d(np.asarray(counts, dtype=float))
    pos, neg = a[:, 0:1], a[:, 1:2]
    total = pos + neg
    tp, fp = a[:, 2:6], a[:, 6:10]
    with np.errstate(divide='ignore', invalid='ignore'):
        accuracy = (tp + neg - fp) / total
        fpr, fnr = fp / neg, (pos - tp) / pos
        ba, yes = (tp / pos + (neg - fp) / neg) / 2, (tp + fp) / total
        output = [m[:, 3] - m[:, 2] for m in (accuracy, ba, fpr, fnr, yes)]
        for lang in (0, 1):
            output.extend(m[:, lang] - m[:, lang + 2] for m in (accuracy, ba))
        output.extend((m[:, 1] - m[:, 3]) - (m[:, 0] - m[:, 2]) for m in (accuracy, ba))
        output.append((a[:, 11] - a[:, 10]) / total[:, 0])
    return 100 * np.stack(output, axis=1)


def interval(distribution, confidence):
    if not 0 < confidence < 1:
        raise ValueError('Confidence must be between zero and one')
    distribution = np.asarray(distribution)
    finite = distribution[np.isfinite(distribution)]
    # Do not silently drop undefined resamples or draw replacements.
    if len(finite) != len(distribution) or not len(finite):
        return dict(lower_pp=None, upper_pp=None, excludes_zero=None,
                    undefined_resamples=int(len(distribution)-len(finite)),
                    status='undefined_class_support_in_resamples')
    lo, hi = np.quantile(finite, [(1-confidence)/2, 1-(1-confidence)/2], method='linear')
    return dict(lower_pp=float(lo), upper_pp=float(hi),
                excludes_zero=bool(lo > 0 or hi < 0), undefined_resamples=0,
                empirical_distribution_degenerate=bool(np.min(finite) == np.max(finite)), status='ok')


def bootstrap(rows, *, n_resamples=5000, seed=42):
    if type(n_resamples) is not int or n_resamples < 1 or type(seed) is not int:
        raise ValueError('Require positive integer resamples and integer seed')
    keys, counts = cluster_counts(rows)
    if len(keys) < 2:
        raise ValueError('At least two source image clusters are required')
    estimates = contrasts(counts.sum(axis=0))[0]
    if not np.all(np.isfinite(estimates)):
        raise ValueError('Original four-way support must contain both classes')
    rng = random.Random(seed)
    draws = np.empty((n_resamples, len(METRICS)), dtype=float)
    for start in range(0, n_resamples, 100):
        size = min(100, n_resamples-start)
        selected = np.array([rng.choices(range(len(keys)), k=len(keys)) for _ in range(size)])
        draws[start:start+size] = contrasts(counts[selected].sum(axis=1))
    entries = []
    for col, metric in enumerate(METRICS):
        entry = dict(metric=metric, estimate_pp=float(estimates[col]),
                     confidence_level=.95, n_resamples_requested=n_resamples,
                     n_resamples_finite=int(np.isfinite(draws[:, col]).sum()),
                     n_rows=len(rows), n_image_clusters=len(keys), seed=seed,
                     **interval(draws[:, col], .95))
        # Four model/task I_BA comparisons form the only adjusted family.
        if metric == 'I_BA':
            entry['bonferroni_four_I_BA'] = dict(
                family_size=4, family_alpha=.05, marginal_confidence_level=.9875,
                **interval(draws[:, col], .9875))
        entries.append(entry)
    return entries, draws
