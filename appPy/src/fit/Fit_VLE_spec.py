import numpy as np
import pytest

from src.fit.Fit_VLE import Fit_VLE
from src.fit.persist_fit import get_all_persisted_fits, get_persisted_fit, persist_fit
from src.utils.io.yaml import save_yaml


@pytest.mark.usefixtures('scientific_data')
def test_fit_nrtl_across_two_pressures():
    fit = Fit_VLE('EtOH', 'H2O', 'nrtl', ['Voutsas2011', 'Kamihama2012'], params0=None, const_param_names=['c_12'])
    fit.optimize()
    fit.tabulate()

    assert fit.is_optimized
    assert fit.nparams['c_12'] == pytest.approx(0.3, abs=1e-12)
    assert fit.RMS_final < fit.RMS0
    assert fit.AAD_final < fit.AAD0
    assert fit.RMS_final == pytest.approx(0.03290, abs=0.001)
    assert fit.AAD_final == pytest.approx(0.02025, abs=0.001)
    assert fit.get_residual(fit.params).shape == (70, )

    for tabulation, p, T, y_1 in zip(fit.tabulated_datasets, [101.3, 32.86], [352.81, 326.90], [0.65672, 0.67289],
                                     strict=True):
        assert tabulation.is_isobaric
        assert tabulation.p_spec == pytest.approx(p)
        midpoint = len(tabulation.x_1) // 2
        assert tabulation.x_1[midpoint] == pytest.approx(0.5)
        assert tabulation.T[midpoint] == pytest.approx(T, abs=0.1)
        assert tabulation.y_1[midpoint] == pytest.approx(y_1, abs=0.002)
        np.testing.assert_allclose(tabulation.y_1 + tabulation.y_2, 1, atol=1e-12, rtol=0)


@pytest.mark.usefixtures('scientific_data')
@pytest.mark.xfail(strict=True, reason='TODO: UNIQUAC duplicates mandatory fixed parameter names in saved fits')
def test_persist_uniquac_with_unique_fixed_names():
    names = ['q_1', 'q_2', 'r_1', 'r_2', 'b_12']
    fit = Fit_VLE('EtOH', 'H2O', 'UNIQUAC', ['Kamihama2012'], params0=None, const_param_names=names)
    persist_fit(fit)

    saved = get_persisted_fit('EtOH', 'H2O', 'UNIQUAC')
    assert saved['input']['const_param_names'] == names


@pytest.mark.xfail(strict=True, reason='TODO: legacy UNIQUAC fits can load duplicate fixed parameter names')
def test_load_legacy_uniquac_fit_with_unique_fixed_names(scientific_data):
    analysis_dir = scientific_data / 'VLE' / 'EtOH-H2O' / 'analysis'
    analysis_dir.mkdir()
    names = ['q_1', 'q_2', 'r_1', 'r_2']
    payload = {'model_name': 'UNIQUAC', 'input': {'const_param_names': names + names + ['b_12']}}
    save_yaml(payload, analysis_dir / 'UNIQUAC.yaml', save_format='yaml')

    saved = get_persisted_fit('EtOH', 'H2O', 'UNIQUAC')
    listed = next(system['fits'][0] for system in get_all_persisted_fits() if system['system_name'] == 'EtOH-H2O')
    assert saved['input']['const_param_names'] == names + ['b_12']
    assert listed == saved
