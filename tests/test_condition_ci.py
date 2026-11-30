import importlib.util
from pathlib import Path
from types import SimpleNamespace

import pytest
from vlmbench.parse import parse_response

SPEC=importlib.util.spec_from_file_location('condition_ci',Path(__file__).parents[1]/'scripts/compute_condition_ci.py')
MODULE=importlib.util.module_from_spec(SPEC);SPEC.loader.exec_module(MODULE)


def record():
    return dict(sample_id='s',language='vi',task='counting',image_sha256='hash',ground_truth='3',valid='True',
                status='success',raw_response='3',parsed_prediction='3',invalid_reason='')


def source():return SimpleNamespace(task='counting',image_sha256='hash',ground_truth=3)


def test_counting_export_is_typed_and_reparsed():
    result=MODULE.decode_observation(record(),source(),parse_response)
    assert result['parsed_prediction']==3 and type(result['parsed_prediction']) is int


def test_negative_invalid_is_not_clamped_to_zero():
    r=record();r.update(valid='False',raw_response='-1',parsed_prediction='',invalid_reason='INVALID_FORMAT')
    result=MODULE.decode_observation(r,source(),parse_response)
    assert result['parsed_prediction'] is None and result['raw_response']=='-1' and not result['valid']


@pytest.mark.parametrize('change',[{'valid':'True','raw_response':'-1'}, {'parsed_prediction':'4'}, {'ground_truth':'4'}])
def test_inconsistent_export_is_rejected(change):
    r=record();r.update(change)
    with pytest.raises((AssertionError,ValueError)):MODULE.decode_observation(r,source(),parse_response)


def test_zero_on_interval_boundary_is_not_excluded():
    assert MODULE.excludes_zero(dict(lower_pp=-2,upper_pp=0)) is False
    assert MODULE.excludes_zero(dict(lower_pp=0,upper_pp=2)) is False
    assert MODULE.excludes_zero(dict(lower_pp=-2,upper_pp=-.1)) is True
    assert MODULE.excludes_zero(dict(lower_pp=None,upper_pp=None)) is None
