from flask import Blueprint
from src.plot.Fit_VLE_plot import Fit_VLE_plot
from src.plot.Fit_Vapor_plot import Fit_Vapor_plot
from src.plot.VLE_Tabulation_plot import VLE_Tabulation_plot
from src.fit.persist_fit import get_all_persisted_fits, persist_fit, delete_persisted_fit, get_persisted_fit_with_model
from .helpers.schema_validation import parse_request_body
from .request_models import VLEFitRequest, VaporFitRequest, VLEModelRequest, TabulateVLEFitRequest

fit_blueprint = Blueprint('Fit', __name__, url_prefix='/fit')


@fit_blueprint.get('/vle')
def get_VLE_fits_api():
    """Get all persisted fits of thermodynamic VLE models."""
    return get_all_persisted_fits()


@fit_blueprint.post('/vle')
def fit_VLE_api():
    """Fit VLE data with a thermodynamic model, and return the regression analysis."""
    body = parse_request_body(VLEFitRequest)

    # perform fit, persist, enumerate
    fit = Fit_VLE_plot(body.compound1, body.compound2, body.model_name, body.datasets, body.nparams0,
                       body.const_param_names)
    if not body.skip_optimization: fit.optimize()
    persist_fit(fit)
    fit.tabulate()
    payload = fit.serialize()

    # populate payload with SVG plots
    xy_plots = fit.plot_xy_model(mode='svg')
    Txy_plots = fit.plot_Txy_model(mode='svg')
    pxy_plots = fit.plot_pxy_model(mode='svg')
    gamma_plots = fit.plot_gamma_model(mode='svg')
    for (ds, xy, Txy, pxy, gamma) in zip(payload['tabulated_datasets'], xy_plots, Txy_plots, pxy_plots, gamma_plots):
        ds['xy_plot'] = xy
        ds['Txy_plot'] = Txy
        ds['pxy_plot'] = pxy
        ds['gamma_plot'] = gamma

    return payload


@fit_blueprint.post('/vapor')
def fit_Vapor_api():
    body = parse_request_body(VaporFitRequest)

    fit = Fit_Vapor_plot(body.compound, body.model_name, body.p_data, body.T_data, body.nparams0)
    fit.optimize_p()
    fit.optimize_T_p()
    payload = fit.serialize()
    fit.tabulate()
    payload['plot_p'] = fit.plot_p(mode='svg')
    payload['plot_T_p'] = fit.plot_T_p(mode='svg')
    return payload


@fit_blueprint.delete('/vle')
def delete_VLE_fit_api():
    """Delete a specific persisted fit."""
    body = parse_request_body(VLEModelRequest)
    delete_persisted_fit(body.compound1, body.compound2, body.model_name)
    return "OK"


@fit_blueprint.post('/vle/tabulate')
def fit_VLE_tabulate_api():
    """Tabulate existing VLE fitting at given pressure."""
    body = parse_request_body(TabulateVLEFitRequest)

    pfit, model = get_persisted_fit_with_model(body.compound1, body.compound2, body.model_name)
    nparams = pfit['results']['nparams']
    model_params = [nparams[key] for key in model.param_names]

    tab = VLE_Tabulation_plot(model, model_params, body.compound1, body.compound2, body.p_spec, body.T_spec, None)
    tab.keys_to_serialize.extend(['p', 'T', 'x_1', 'y_1', 'gamma_1', 'gamma_2'])
    payload = tab.serialize()
    payload['xy_plot'] = tab.plot_xy(mode='svg')

    if tab.is_isobaric:
        payload['Txy_plot'] = tab.plot_Txy(mode='svg')
    else:
        payload['pxy_plot'] = tab.plot_pxy(mode='svg')

    payload['gamma_plot'] = tab.plot_gamma(mode='svg')
    return payload
