import pytest
from vlmbench.analysis_extensions import binary_metrics, paired_binary, counting_metrics, modality_interaction, prompt_repeat_summary


def cell(s,truth,pred,valid=True,status='success'):
    return dict(sample_id=s,ground_truth=truth,parsed_prediction=pred,valid=valid,status=status)


def test_unknown_predictions_preserve_expected_class_denominators():
    m=binary_metrics([cell('a','yes',None,False),cell('b','no','no')])
    assert m['accuracy']==.5 and m['positive_expected']==1 and m['positive_valid']==0
    assert m['FNR'] is None and m['BA'] is None and m['dprime_loglinear'] is None
    assert m['FPR']==0 and m['invalid']==1


def test_constant_predictions_are_defined_when_both_truth_classes_exist():
    m=binary_metrics([cell('a','yes','no'),cell('b','no','no')])
    assert m['J']==0 and m['BA']==.5 and m['yes_rate']==0 and m['FNR']==1
    assert m['dprime_loglinear']==0


def test_sdt_balanced_accuracy_and_j_arithmetic():
    cc=[cell(str(i),'yes','yes' if i<3 else 'no') for i in range(4)]
    cc += [cell(str(i+4),'no','yes' if i<1 else 'no') for i in range(4)]
    m=binary_metrics(cc)
    assert (m['TP'],m['FP'],m['TN'],m['FN'])==(3,1,3,1)
    assert m['J']==.5 and m['BA']==.75 and m['criterion_loglinear']==pytest.approx(0)


def test_pairing_rejects_duplicate_or_different_ids():
    c=cell('s','yes','yes')
    with pytest.raises(ValueError):paired_binary([c,c],[c])
    with pytest.raises(ValueError):paired_binary([c],[cell('other','yes','yes')])


def test_paired_rate_comparison_uses_joint_valid_support():
    en=[cell('a','yes','yes'),cell('b','no','yes')]
    vi=[cell('a','yes','no'),cell('b','no',None,False)]
    m=paired_binary(en,vi)
    assert m['jointly_valid']==1 and m['en_correct_vi_wrong']==1
    assert m['delta_FPR_joint_valid_pp'] is None
    assert m['delta_accuracy_all_expected_pp']==-50


def test_counting_invalid_does_not_become_numerical_zero():
    m=counting_metrics([cell('a',2,1),cell('b',0,None,False)])
    assert m['expected']==2 and m['mae_denominator']==1 and m['mae_valid']==1 and m['exact_match']==0


def test_interaction_has_common_support_and_correct_sign():
    perfect=[cell('p','yes','yes'),cell('n','no','no')]
    always_no=[cell('p','yes','no'),cell('n','no','no')]
    m=modality_interaction(perfect,always_no,always_no,always_no)
    assert m['I_BA_pp']==-50 and m['common_positive_valid']==1 and m['common_negative_valid']==1


def test_interaction_is_undefined_if_joint_support_loses_a_class():
    perfect=[cell('p','yes','yes'),cell('n','no','no')]
    invalid=[cell('p','yes',None,False),cell('n','no','no')]
    m=modality_interaction(perfect,perfect,perfect,invalid)
    assert m['I_BA_pp'] is None and m['jointly_valid_four_way']==1
    assert m['I_accuracy_all_expected_pp']==50


def test_repeated_prompt_keeps_conflicting_generations():
    rr=[dict(cell('a','yes','yes'),input_hash='h',raw_response='YES'),dict(cell('b','no','no'),input_hash='h',raw_response='NO')]
    m=prompt_repeat_summary(rr)[0]
    assert m['cells']==2 and not m['prediction_consistent'] and m['predictions']=={'yes':1,'no':1}


def test_empty_metrics_are_undefined():
    m=binary_metrics([])
    assert m['accuracy'] is None and m['J'] is None and m['BA'] is None
