from flask import Blueprint
from src.plot.Gamma_plot import Gamma_plot
from src.plot.Slope_plot import Slope_plot
from src.plot.Redlich_Kister_plot import Redlich_Kister_plot
from src.TD.Herington_test import Herington_test
from src.plot.Fredenslund_plot import Fredenslund_plot
from src.plot.Van_Ness_plot import Van_Ness_plot
from .helpers.schema_validation import parse_request_body
from .request_models import DatasetRequest, GammaTestRequest, FredenslundTestRequest, VanNessTestRequest

td_test_blueprint = Blueprint('TD', __name__, url_prefix='/td_test')


@td_test_blueprint.post('/gamma')
def gamma_test_api():
    """Perform gamma test & return analysis result for given system and a single dataset."""
    body = parse_request_body(GammaTestRequest)
    gamma = Gamma_plot(body.compound1, body.compound2, body.dataset, body.const_param_names, body.c_12)
    payload = gamma.serialize()
    payload['plot_gamma'] = gamma.plot_gamma_model(mode='svg')
    if gamma.virial_enabled: payload['plot_phi'] = gamma.plot_phi_model(mode='svg')
    return payload


@td_test_blueprint.post('/slope')
def slope_test_api():
    """Perform slope test & return analysis result for given system and a single dataset."""
    body = parse_request_body(DatasetRequest)
    slope = Slope_plot(body.compound1, body.compound2, body.dataset)
    payload = slope.serialize()
    payload['plot_residuals'] = slope.plot_residuals(mode='svg')
    payload['plot_derivations'] = slope.plot_derivations(mode='svg')
    return payload


@td_test_blueprint.post('/rk')
def rk_test_api():
    """Perform Redlich-Kister test & return analysis result for given system and a single dataset."""
    body = parse_request_body(DatasetRequest)
    rk = Redlich_Kister_plot(body.compound1, body.compound2, body.dataset)
    payload = rk.serialize()
    payload['plot'] = rk.plot(mode='svg')
    return payload


@td_test_blueprint.post('/herington')
def herington_test_api():
    """Perform Herington test & return analysis result for given system and a single dataset."""
    body = parse_request_body(DatasetRequest)
    return Herington_test(body.compound1, body.compound2, body.dataset).serialize()


@td_test_blueprint.post('/fredenslund')
def fredenslund_test_api():
    """Perform Fredenslund test & return analysis result for given system, a single dataset and optionally the order of Legendre polynomials."""
    body = parse_request_body(FredenslundTestRequest)
    fredenslund = Fredenslund_plot(body.compound1, body.compound2, body.dataset, body.legendre_order)
    payload = fredenslund.serialize()
    payload['plot_g_E'] = fredenslund.plot_g_E(mode='svg')
    payload['plot_p_res'] = fredenslund.plot_p_res(mode='svg')
    payload['plot_y_1_res'] = fredenslund.plot_y_1_res(mode='svg')
    return payload


@td_test_blueprint.post('/van_ness')
def van_ness_test_api():
    """Perform van Ness test & return analysis result for given system and a single dataset."""
    body = parse_request_body(VanNessTestRequest)
    vn = Van_Ness_plot(body.compound1, body.compound2, body.dataset, body.model_name)
    payload = vn.serialize()
    payload['plot'] = vn.plot(mode='svg')
    return payload
