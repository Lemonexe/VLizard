import json

import numpy as np
import pytest

from .Result import Result


def test_result_serializes_nested_values_and_merges_warnings():
    child = Result()
    child.warn('extrapolation')
    child.keys_to_serialize = ['values']
    child.values = [np.array([0.1, 0.2]), {'RMS': np.float32(0.01), 'consistent': np.bool_(True)}]

    parent = Result()
    parent.warn('limited data')
    parent.merge_warnings(child)
    parent.keys_to_serialize = ['results']
    parent.results = [child]

    payload = json.loads(json.dumps(parent.serialize()))
    assert payload['warnings'] == ['limited data', 'extrapolation']
    nested, = payload['results']
    assert nested['warnings'] == ['extrapolation']
    values, metrics = nested['values']
    assert values == pytest.approx([0.1, 0.2])
    assert metrics['RMS'] == pytest.approx(0.01)
    assert metrics['consistent'] is True
