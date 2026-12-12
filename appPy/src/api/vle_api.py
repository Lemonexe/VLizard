from flask import Blueprint
from werkzeug.exceptions import NotFound
from src.plot.VLE_plot import VLE_plot
from src.utils.systems import get_all_system_dir_names, parse_system_dir_name, delete_system
from src.utils.datasets import get_all_dataset_names, get_dataset_VLE_data, upsert_dataset, delete_dataset
from src.TD.VLE_models.supported_models import supported_models
from src.utils.Result import cast_to_jsonable_recursive
from .helpers.schema_validation import parse_request_body
from .request_models import DatasetRequest, DeleteVLERequest, UpsertVLERequest

vle_blueprint = Blueprint('VLE', __name__, url_prefix='/vle')


@vle_blueprint.get('')
def get_vle_api():
    """Return all VLE systems and their dataset tables."""
    system_dir_names = get_all_system_dir_names()

    def get_VLE_data_object(compound1, compound2, dataset_name):
        table = cast_to_jsonable_recursive(get_dataset_VLE_data(compound1, compound2, dataset_name))
        VLE_data_object = dict(zip(['p', 'T', 'x_1', 'y_1'], table))
        VLE_data_object['name'] = dataset_name
        return VLE_data_object

    def load_all_tables(dir_name):
        compound1, compound2 = parse_system_dir_name(dir_name)
        dataset_names = get_all_dataset_names(compound1, compound2)
        datasets = [get_VLE_data_object(compound1, compound2, dataset_name) for dataset_name in dataset_names]
        return {'system_name': dir_name, 'datasets': datasets}

    return [load_all_tables(dir_name) for dir_name in system_dir_names]


@vle_blueprint.get('/definitions')
def get_VLE_model_definitions_api():
    """Return all supported VLE_Model definitions."""
    payload = [model.serialize() for model in supported_models]
    return payload


@vle_blueprint.post('/analysis')
def vle_analysis_api():
    """Create or update a dataset of a VLE system, create system if not exists."""
    body = parse_request_body(DatasetRequest)
    vle = VLE_plot(body.compound1, body.compound2, body.dataset)
    payload = vle.serialize()
    payload['plot_xy'] = vle.plot_xy(mode='svg')
    if vle.is_isobaric:
        payload['plot_Txy'] = vle.plot_Txy(mode='svg')
    else:
        payload['plot_pxy'] = vle.plot_pxy(mode='svg')
    payload['plot_gamma'] = vle.plot_gamma(mode='svg')
    return payload


@vle_blueprint.post('')
def upsert_vle_api():
    """Create or update a dataset of a VLE system, create system if not exists."""
    body = parse_request_body(UpsertVLERequest)
    upsert_dataset(body.compound1, body.compound2, body.dataset, body.p, body.T, body.x_1, body.y_1)
    return "OK"


@vle_blueprint.delete('')
def delete_vle_api():
    """Delete specified datasets of a VLE system, or the whole system if not specified."""
    body = parse_request_body(DeleteVLERequest)
    try:
        if body.dataset is None:
            delete_system(body.compound1, body.compound2)
        else:
            delete_dataset(body.compound1, body.compound2, body.dataset)
    except FileNotFoundError as exc:
        raise NotFound from exc
    return "OK"
