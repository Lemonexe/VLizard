import numpy as np
import pytest

from src.config import cst
from src.fit.Fit_VLE import Fit_VLE
from src.fit.persist_fit import persist_fit
from src.TD.Fredenslund_test import Fredenslund_test
from src.TD.Gamma_test import Gamma_test, phi_virial
from src.TD.Herington_test import Herington_test
from src.TD.Redlich_Kister_test import Redlich_Kister_test
from src.TD.Slope_test import Slope_test
from src.TD.Van_Ness_test import Van_Ness_test


@pytest.mark.usefixtures('scientific_data')
@pytest.mark.parametrize(('dataset', 'offsets', 'is_consistent'), [
    ('Kurihara1993', (-0.00569, -0.00466), True),
    ('Bredig1927', (-0.06315, -0.06679), False),
])
def test_gamma_offset(dataset, offsets, is_consistent):
    fixed_names = ['c_12', 'virB_1', 'virB_12', 'virB_2']
    result = Gamma_test('MeOH', 'H2O', dataset, fixed_names, c_12=None)

    assert (result.delta_gamma_1, result.delta_gamma_2) == pytest.approx(offsets, abs=1e-4)
    assert (result.K_tab_1[-1], result.K_tab_2[0]) == pytest.approx(1 + np.array(offsets), abs=1e-4)
    assert bool(result.is_consistent) == is_consistent


@pytest.mark.usefixtures('scientific_data')
def test_slope():
    result = Slope_test('MeOH', 'H2O', 'Kurihara1993')

    assert result.P2P_res.shape == result.x_1.shape
    assert result.P2P_res_avg == pytest.approx(0.0508143, abs=1e-6)


@pytest.mark.usefixtures('scientific_data')
@pytest.mark.parametrize(('dataset', 'D', 'is_consistent'), [
    ('Kurihara1993', 5.7432, True),
    ('Bredig1927', 16.0469, False),
])
def test_redlich_kister(dataset, D, is_consistent):
    result = Redlich_Kister_test('MeOH', 'H2O', dataset)

    assert result.is_isobaric
    assert result.D_criterion == pytest.approx(10)
    assert result.D == pytest.approx(D, abs=0.01)
    assert bool(result.is_consistent) == is_consistent


@pytest.mark.usefixtures('scientific_data')
def test_herington():
    result = Herington_test('MeOH', 'H2O', 'Kurihara1993')

    assert result.J == pytest.approx(13.7830, abs=1e-4)
    assert result.DJ == pytest.approx(8.0398, abs=0.01)
    assert result.is_consistent
    assert not result.isothermal_error


@pytest.mark.usefixtures('scientific_data')
@pytest.mark.parametrize(('dataset', 'residuals', 'is_consistent'), [
    ('Kurihara1993', (0.7692, 0.9585, 0.2048), True),
    ('Bredig1927', (3.5453, 4.6691, 1.3165), False),
])
def test_fredenslund(dataset, residuals, is_consistent):
    result = Fredenslund_test('MeOH', 'H2O', dataset, legendre_order=4)

    assert (result.p_res_avg, result.y_1_res_avg, result.y_2_res_avg) == pytest.approx(residuals, abs=0.005)
    assert bool(result.is_consistent) == is_consistent


@pytest.mark.usefixtures('scientific_data')
def test_van_ness_with_persisted_fit():
    fit = Fit_VLE('MeOH', 'H2O', 'NRTL', ['Kurihara1993'], params0=None, const_param_names=['c_12'])
    fit.optimize()
    persist_fit(fit)

    result = Van_Ness_test('MeOH', 'H2O', 'Kurihara1993', 'NRTL')

    assert result.RMS == pytest.approx(0.01772, abs=0.001)
    assert result.consistency_index == 1
    assert result.is_consistent
    assert not result.is_warning


@pytest.mark.usefixtures('scientific_data')
@pytest.mark.xfail(strict=True, reason='TODO: Gamma offset uses p*T/R in the virial exponent instead of p/(R*T)')
def test_gamma_virial_pressure_temperature_factor(mocker):

    def fixed_virial_params(_self, params, fixed_names):
        if 'virB_1' not in fixed_names:
            params = params.copy()
            params[5:8] = -0.01  # equal B values make B_mix independent of composition
        return params

    mocker.patch.object(Gamma_test, '_Gamma_test__optimize', fixed_virial_params)
    result = Gamma_test('MeOH', 'H2O', 'Kurihara1993', ['c_12'], c_12=None)

    # At x_1 = 0.42, Kurihara reports p = 101.3 kPa and T = 348.07 K.
    expected_phi = np.exp(-0.01 * 101.3 / (cst.R * 348.07))
    assert result.phi_tab[42] == pytest.approx(expected_phi, abs=1e-6)


@pytest.mark.usefixtures('scientific_data')
@pytest.mark.xfail(strict=True,
                   raises=AssertionError,
                   reason='TODO: Gamma offset uses liquid composition for vapor-phase virial mixing')
def test_gamma_virial_mixes_using_vapor_composition(mocker):
    virial = mocker.patch('src.TD.Gamma_test.phi_virial', wraps=phi_virial)

    result = Gamma_test('MeOH', 'H2O', 'Kurihara1993', ['c_12'], c_12=None)

    mixture_composition = next(call.args[1] for call in virial.call_args_list
                               if np.shape(call.args[1]) == result.y_1.shape and any(call.args[2:]))
    np.testing.assert_allclose(mixture_composition, result.y_1, atol=1e-12, rtol=0)
