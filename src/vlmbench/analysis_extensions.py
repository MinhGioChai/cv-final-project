"""Descriptive post-hoc analyses; never change the frozen parser or observations."""
from collections import Counter
from statistics import NormalDist


def ratio(numerator, denominator):
    return numerator / denominator if denominator else None


def binary_metrics(cells):
    """All-expected accuracy, valid-only confusion rates, and explicit class coverage."""
    if any(c['ground_truth'] not in ('yes', 'no') for c in cells):
        raise ValueError('Binary ground truth must be yes/no')
    valid = [c for c in cells if c['valid']]
    if any(c['parsed_prediction'] not in ('yes', 'no') for c in valid):
        raise ValueError('Valid binary predictions must be yes/no')
    tp = sum(c['ground_truth'] == 'yes' and c['parsed_prediction'] == 'yes' for c in valid)
    fn = sum(c['ground_truth'] == 'yes' and c['parsed_prediction'] == 'no' for c in valid)
    fp = sum(c['ground_truth'] == 'no' and c['parsed_prediction'] == 'yes' for c in valid)
    tn = sum(c['ground_truth'] == 'no' and c['parsed_prediction'] == 'no' for c in valid)
    positive = sum(c['ground_truth'] == 'yes' for c in cells)
    hit, far = ratio(tp, tp + fn), ratio(fp, fp + tn)
    j = hit - far if hit is not None and far is not None else None
    if j is None:
        dprime = criterion = None
    else:
        z = NormalDist().inv_cdf
        zh, zf = z((tp + .5) / (tp + fn + 1)), z((fp + .5) / (fp + tn + 1))
        dprime, criterion = zh - zf, -(zh + zf) / 2
    statuses = Counter(c.get('status', 'success') for c in cells)
    return dict(expected=len(cells), positive_expected=positive, negative_expected=len(cells)-positive,
                valid=len(valid), invalid=sum(not c['valid'] and c.get('status', 'success') == 'success' for c in cells),
                failed=statuses['failed'], missing=statuses['missing'],
                positive_valid=tp+fn, negative_valid=fp+tn, TP=tp, FP=fp, TN=tn, FN=fn,
                accuracy=ratio(tp+tn, len(cells)), accuracy_valid=ratio(tp+tn, len(valid)),
                coverage=ratio(len(valid), len(cells)), FPR=far, FNR=ratio(fn, tp+fn),
                yes_rate=ratio(tp+fp, len(valid)), J=j, BA=(1+j)/2 if j is not None else None,
                dprime_loglinear=dprime, criterion_loglinear=criterion)


def paired_binary(en, vi):
    """Paired EN–VI comparison on identical IDs; rates use joint valid support."""
    a, b = {c['sample_id']: c for c in en}, {c['sample_id']: c for c in vi}
    if len(a) != len(en) or len(b) != len(vi) or set(a) != set(b):
        raise ValueError('Require identical unique paired IDs')
    if any(a[k]['ground_truth'] != b[k]['ground_truth'] for k in a):
        raise ValueError('Paired ground truths differ')
    ids = sorted(k for k in a if a[k]['valid'] and b[k]['valid'])
    ma, mb = binary_metrics([a[k] for k in ids]), binary_metrics([b[k] for k in ids])
    all_a, all_b = binary_metrics(en), binary_metrics(vi)
    out = dict(expected_pairs=len(a), jointly_valid=len(ids), excluded_pairs=len(a)-len(ids),
               en_correct_vi_wrong=sum(a[k]['parsed_prediction']==a[k]['ground_truth'] and b[k]['parsed_prediction']!=b[k]['ground_truth'] for k in ids),
               en_wrong_vi_correct=sum(a[k]['parsed_prediction']!=a[k]['ground_truth'] and b[k]['parsed_prediction']==b[k]['ground_truth'] for k in ids),
               disagreements=sum(a[k]['parsed_prediction'] != b[k]['parsed_prediction'] for k in ids))
    out['delta_accuracy_all_expected_pp'] = 100*(all_b['accuracy']-all_a['accuracy']) if a else None
    for key in ('FPR', 'FNR', 'yes_rate', 'J', 'BA'):
        out['delta_'+key+'_joint_valid_pp'] = 100*(mb[key]-ma[key]) if ma[key] is not None and mb[key] is not None else None
    return out


def counting_metrics(cells):
    valid = [c for c in cells if c['valid']]
    if any(type(c['parsed_prediction']) is not int or c['parsed_prediction'] < 0 for c in valid):
        raise ValueError('Counting predictions must be nonnegative integers')
    return dict(expected=len(cells), valid=len(valid), invalid=sum(not c['valid'] and c.get('status','success')=='success' for c in cells),
                failed=sum(c.get('status')=='failed' for c in cells), missing=sum(c.get('status')=='missing' for c in cells),
                correct=sum(c['parsed_prediction']==c['ground_truth'] for c in valid),
                exact_match=ratio(sum(c['parsed_prediction']==c['ground_truth'] for c in valid),len(cells)),
                coverage=ratio(len(valid),len(cells)),
                mae_valid=ratio(sum(abs(c['parsed_prediction']-c['ground_truth']) for c in valid),len(valid)),
                mae_denominator=len(valid), interpretation='descriptive; MAE is conditional on valid responses')


def modality_interaction(image_en, image_vi, text_en, text_vi):
    """Descriptive VI-minus-EN image/text difference, using common four-way valid rows for BA."""
    groups = [image_en, image_vi, text_en, text_vi]
    indexed = [{c['sample_id']:c for c in g} for g in groups]
    ids = set(indexed[0])
    if any(len(i)!=len(g) or set(i)!=ids for i,g in zip(indexed,groups)):
        raise ValueError('Four modalities/languages must share unique paired IDs')
    if any(len({i[k]['ground_truth'] for i in indexed})!=1 for k in ids):
        raise ValueError('Ground truths differ between modalities')
    support = sorted(k for k in ids if all(i[k]['valid'] for i in indexed))
    m = [binary_metrics([i[k] for k in support]) for i in indexed]
    all_m = [binary_metrics(g) for g in groups]
    ba = None if any(x['BA'] is None for x in m) else (m[1]['BA']-m[3]['BA'])-(m[0]['BA']-m[2]['BA'])
    acc = None if not ids else (all_m[1]['accuracy']-all_m[3]['accuracy'])-(all_m[0]['accuracy']-all_m[2]['accuracy'])
    return dict(expected_pairs=len(ids), jointly_valid_four_way=len(support), excluded_pairs=len(ids)-len(support),
                common_positive_valid=m[0]['positive_valid'], common_negative_valid=m[0]['negative_valid'],
                I_BA_pp=None if ba is None else 100*ba, I_accuracy_all_expected_pp=None if acc is None else 100*acc,
                metrics_common_support=m, metrics_per_cell_group=all_m,
                interpretation='Descriptive association with image availability, not a causal vision-encoder contribution; no new CI.')


def prompt_repeat_summary(cells):
    """Count actual repeated generations; never merge conflicting outputs."""
    groups = {}
    for c in cells:
        groups.setdefault(c['input_hash'], []).append(c)
    out = []
    for key, rr in sorted(groups.items()):
        predictions = Counter(str(r['parsed_prediction']) if r['valid'] else 'INVALID' for r in rr)
        raw = Counter(r['raw_response'] for r in rr)
        out.append(dict(input_hash=key, cells=len(rr), valid=sum(r['valid'] for r in rr),
                        predictions=dict(predictions), raw_response_counts=dict(raw),
                        repeated_input=len(rr)>1, prediction_consistent=len(predictions)==1,
                        raw_consistent=len(raw)==1))
    return out
