from flask import Blueprint
from src.config import cfg, amend_config
from src.utils.io.local_files import open_user_folder
from .helpers.schema_validation import RequestBody, parse_request_body

config_blueprint = Blueprint('Config', __name__, url_prefix='/config')


class UpdateConfigRequest(RequestBody):
    gamma_abs_tol: float | None = None
    T_bounds_rel_tol: float | None = None
    rk_D_criterion: float | None = None
    rk_D_criterion_isotherm: float | None = None
    herington_DJ_criterion: float | None = None
    rk_quad_rel_tol: float | None = None
    fredenslund_criterion: float | None = None
    default_legendre_order: int | None = None
    van_Ness_marking_interval: float | None = None
    van_Ness_max_mark: float | None = None
    notify_app_update: bool | None = None
    chart_title: bool | None = None
    chart_legend: bool | None = None
    chart_grid: bool | None = None
    chart_tick_marks: bool | None = None
    chart_aspect_ratio: float | None = None
    UI_expandAll: bool | None = None
    UoM_p: str | None = None
    UoM_T: str | None = None


@config_blueprint.get('')
def get_config_api():
    """Return user config."""
    return cfg.__dict__


@config_blueprint.put('')
def amend_config_api():
    """Amend user config."""
    body = parse_request_body(UpdateConfigRequest)
    amend_config(body.model_dump(exclude_none=True))
    return "OK"


@config_blueprint.get('open_data_dir')
def get_open_dir_api():
    open_user_folder()
    return "OK"
