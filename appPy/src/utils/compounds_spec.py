import pytest
import numpy as np
from src.TD.vapor_models.Vapor_Model import Vapor_Model
from .compounds import amend_model_table, get_compound_names, get_preferred_vapor_model, get_vapor_model_params
from .errors import AppException
from .io import local_files
from .io.tsv import open_tsv

# NOTE: this test relies on the file appPy\data\ps\Test.tsv
compound_good = 'good'
compound_invalid = 'invalid'
compound_duplicate = 'duplicate'

test_model = Vapor_Model(
    name='Test',
    n_params=3,
    param_names=['A', 'B', 'C'],
    fun=None,
    params0=[1, 2, 3],
)


def test_get_vapor_model_params(mocker):
    # use testing data instead of real userdata files
    mocker.patch('src.utils.io.local_files.data_folder_path', 'data')

    # no such compound in the test file (compound does not exist)
    assert get_vapor_model_params('nonexistent', test_model) is None

    # compound has valid data
    T_min, T_max, params = get_vapor_model_params(compound_good, test_model)
    assert T_min == 100
    assert T_max == 200
    assert np.allclose(params, [1, 2, 3])

    # compound has corrupted data
    with pytest.raises(AppException):
        get_vapor_model_params(compound_invalid, test_model)

    with pytest.raises(AppException):
        get_vapor_model_params(compound_duplicate, test_model)


def test_preferred_vapor_model(scientific_data):
    (scientific_data / 'ps' / 'Antoine.tsv').write_text(
        'compound\tT_min/K\tT_max/K\tA\tB\tC\nMeOH\t300\t400\t14.5\t-3500\t-100\n', encoding='utf-8')

    model, T_min, T_max, params = get_preferred_vapor_model('meoh')

    assert model.name == 'AntoineExt'
    assert (T_min, T_max) == pytest.approx((175.47, 512.5))
    assert params == pytest.approx([75.81024472, -6904.5, 0, 0, -8.8622, 7.47e-6, 2])


@pytest.mark.xfail(strict=True, reason='TODO: saving the first vapor correlation drops the table header')
def test_first_compound_in_new_vapor_table(tmp_path, monkeypatch):
    monkeypatch.setattr(local_files, 'data_folder_path', tmp_path)
    ps_dir = tmp_path / 'ps'
    ps_dir.mkdir()

    amend_model_table('Antoine', 'example', 300.0, 400.0, {'A': 14.5, 'B': -3500.0, 'C': -100.0})

    assert get_compound_names() == ['example']
    assert open_tsv(ps_dir / 'Antoine.tsv')[0][:3] == ['compound', 'T_min/K', 'T_max/K']


@pytest.mark.xfail(strict=True, reason='TODO: compound listing skips the first row of legacy headerless tables')
def test_first_compound_in_existing_headerless_table(tmp_path, monkeypatch):
    monkeypatch.setattr(local_files, 'data_folder_path', tmp_path)
    ps_dir = tmp_path / 'ps'
    ps_dir.mkdir()
    (ps_dir / 'Antoine.tsv').write_text('example\t300\t400\t14.5\t-3500\t-100\n', encoding='utf-8')

    assert get_compound_names() == ['example']
    assert get_preferred_vapor_model('example')[0].name == 'Antoine'
