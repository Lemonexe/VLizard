"""Exercise the scientific and plotting dependencies together on known vapor data."""
from types import SimpleNamespace

import numpy as np
import pytest
from src.fit.Fit_Vapor import Fit_Vapor
from src.plot.Fit_Vapor_plot import Fit_Vapor_plot
from src.TD.vapor_models.antoine import antoine_fun


@pytest.mark.parametrize('fixed_names', [[], ['C']])
def test_vapor_fitting_and_svg(fixed_names):
    temperatures = np.linspace(300, 370, 25)
    pressures = antoine_fun(temperatures, 14.5, -3500, -100)
    initial_params = [14.4, -3450, -100]
    fit = Fit_Vapor_plot('synthetic', 'Antoine', pressures, temperatures, initial_params)
    fit.const_param_names = fixed_names

    fit.optimize_p()
    fit.optimize_T_p()
    fit.tabulate()

    assert fit.is_p_optimized
    assert fit.is_T_p_optimized
    assert fit.RMS_p == pytest.approx(0, abs=1e-5)
    assert fit.RMS_T_p == pytest.approx(0, abs=1e-5)
    expected_pressures = antoine_fun(fit.T_tab, 14.5, -3500, -100)
    np.testing.assert_allclose(fit.p_tab_p, expected_pressures, rtol=1e-5, atol=1e-6)
    np.testing.assert_allclose(fit.p_tab_T_p, expected_pressures, rtol=1e-5, atol=1e-6)
    if fixed_names:
        assert fit.nparams_p['C'] == pytest.approx(initial_params[2], abs=1e-12)
        assert fit.nparams_T_p['C'] == pytest.approx(initial_params[2], abs=1e-12)
    assert '<svg' in fit.plot_p(mode='svg')
    assert '<svg' in fit.plot_T_p(mode='svg')


def test_vapor_odr_iteration_limit(mocker):
    temperatures = np.linspace(300, 370, 25)
    initial_params = [14.5, -3500, -100]
    pressures = antoine_fun(temperatures, *initial_params)
    fit = Fit_Vapor('synthetic', 'Antoine', pressures, temperatures, initial_params)
    stopreason = ['Iteration limit reached']
    output = SimpleNamespace(beta=initial_params, info=4, stopreason=stopreason)
    mocker.patch('src.fit.Fit_Vapor.ODR.run', return_value=output)

    fit.optimize_T_p()

    assert not fit.is_T_p_optimized
    assert fit.nparams_T_p is None
    assert fit.odr_messages == stopreason
    assert fit.warnings


def test_vapor_pressure_fit_checks_observations_against_free_parameters():
    temperatures = np.array([325.0, 360.0])
    pressures = antoine_fun(temperatures, 14.5, -3500, -100)
    fit = Fit_Vapor('synthetic', 'Antoine', pressures, temperatures, [14.4, -3450, -100])

    fit.optimize_p()

    assert not fit.is_p_optimized
    assert fit.nparams_p is None
    assert any('at least 3 observations' in warning for warning in fit.warnings)

    fit.const_param_names = ['C']
    fit.optimize_p()

    assert fit.is_p_optimized
    assert fit.RMS_p == pytest.approx(0, abs=1e-5)


@pytest.mark.parametrize(('p_failed', 'odr_failed'), [(False, True), (True, False), (True, True)])
def test_vapor_report_when_an_optimizer_failed(mocker, capsys, p_failed, odr_failed):
    temperatures = np.linspace(300, 370, 25)
    pressures = antoine_fun(temperatures, 14.5, -3500, -100)
    fit = Fit_Vapor('synthetic', 'Antoine', pressures, temperatures, params0=None)
    if p_failed:
        output = SimpleNamespace(status=-1, message='Least squares did not run')
        mocker.patch('src.fit.Fit_Vapor.least_squares', return_value=output)
    if odr_failed:
        mocker.patch('src.fit.Fit_Vapor.ODR.run', side_effect=RuntimeError('ODR did not run'))
    fit.optimize_p()
    fit.optimize_T_p()

    fit.report()

    report = capsys.readouterr().out
    assert 'Initial RMS' in report
    assert ('Least squares did not run' in report) == p_failed
    assert ('ODR did not run' in report) == odr_failed
    assert ('Pressure-only fit' in report) == (not p_failed)
    assert ('Orthogonal distance fit' in report) == (not odr_failed)
