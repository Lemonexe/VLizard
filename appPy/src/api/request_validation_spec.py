import pytest
from src.default_config import default_config_dict
from .app import app
from .config_api import UpdateConfigRequest


@pytest.mark.parametrize(
    ('method', 'path'),
    [
        ('PUT', '/config'),
        ('POST', '/fit/vapor'),
        ('POST', '/fit/vle'),
        ('DELETE', '/fit/vle'),
        ('POST', '/fit/vle/tabulate'),
        ('POST', '/td_test/fredenslund'),
        ('POST', '/td_test/gamma'),
        ('POST', '/td_test/herington'),
        ('POST', '/td_test/rk'),
        ('POST', '/td_test/slope'),
        ('POST', '/td_test/van_ness'),
        ('PUT', '/vapor'),
        ('DELETE', '/vapor'),
        ('POST', '/vapor/analysis'),
        ('POST', '/vapor/query'),
        ('POST', '/vle'),
        ('DELETE', '/vle'),
        ('POST', '/vle/analysis'),
    ],
)
def test_json_body_must_be_an_object(method, path):
    with app.test_client() as client:
        response = client.open(path, method=method, json=[])

    assert response.status_code == 400
    assert response.json == {'error': 'Request body must be a JSON object.'}


@pytest.mark.parametrize(
    ('body', 'content_type', 'status'),
    [('null', 'application/json', 400), ('{', 'application/json', 400), ('{}', 'text/plain', 415)],
)
def test_json_parsing(body, content_type, status):
    with app.test_client() as client:
        response = client.post('/vapor/analysis', data=body, content_type=content_type)

    assert response.status_code == status
    assert isinstance(response.json['error'], str)


@pytest.mark.parametrize(
    ('body', 'message'),
    [
        ({}, 'compound — Field required'),
        ({
            'compound': None
        }, 'compound — Input should be a valid string'),
        ({
            'compound': 42
        }, 'compound — Input should be a valid string'),
        ({
            'compound': 'H2O',
            'extra': True
        }, 'extra — Extra inputs are not permitted'),
    ],
)
def test_required_and_unknown_fields(body, message):
    with app.test_client() as client:
        response = client.post('/vapor/analysis', json=body)

    assert response.status_code == 400
    assert message in response.json['error']


@pytest.mark.parametrize(
    ('p_data', 'message'),
    [
        ([100, '123'], 'p_data[1] — Input should be a valid number'),
        ([100, True], 'p_data[1] — Input should be a valid number'),
        ([100, float('inf')], 'p_data[1] — Input should be a finite number'),
        ([], 'p_data'),
        ([100], 'The p_data and T_data columns must have the same number of rows'),
    ],
)
def test_vapor_fit_column_errors(p_data, message):
    with app.test_client() as client:
        response = client.post('/fit/vapor',
                               json={
                                   'compound': 'H2O',
                                   'model_name': 'AntoineExt',
                                   'p_data': p_data,
                                   'T_data': [370, 375]
                               })

    assert response.status_code == 400
    assert message in response.json['error']


def test_vle_upsert_validates_before_writing(mocker):
    write = mocker.patch('src.api.vle_api.upsert_dataset')
    with app.test_client() as client:
        response = client.post('/vle',
                               json={
                                   'compound1': 'EtOH',
                                   'compound2': 'H2O',
                                   'dataset': 'Test',
                                   'p': [100],
                                   'T': [350, 375],
                                   'x_1': [0.2],
                                   'y_1': [0.3],
                               })

    assert response.status_code == 400
    assert 'same number of rows' in response.json['error']
    write.assert_not_called()


def test_delete_vle_distinguishes_dataset_from_whole_system(mocker):
    delete_system = mocker.patch('src.api.vle_api.delete_system')
    delete_dataset = mocker.patch('src.api.vle_api.delete_dataset')
    system = {'compound1': 'EtOH', 'compound2': 'H2O'}
    with app.test_client() as client:
        response = client.delete('/vle', json=dict(system, dataset=''))
        assert response.status_code == 400
        delete_system.assert_not_called()
        delete_dataset.assert_not_called()

        assert client.delete('/vle', json=dict(system, dataset='Test')).status_code == 200
        assert client.delete('/vle', json=system).status_code == 200

    delete_dataset.assert_called_once_with('EtOH', 'H2O', 'Test')
    delete_system.assert_called_once_with('EtOH', 'H2O')


def test_vapor_query_accepts_numbers_and_preserves_temperature_priority(mocker):
    vapor = mocker.patch('src.api.vapor_api.Vapor').return_value
    vapor.ps_fun.return_value = 98.5
    vapor.get_T_boil.return_value = 362.5
    with app.test_client() as client:
        response = client.post('/vapor/query', json={'compound': 'H2O', 'T': 370, 'p': 100})
        assert response.status_code == 200
        assert response.json == {'T': 370, 'p': 98.5}

        response = client.post('/vapor/query', json={'compound': 'H2O', 'p': 100})
        assert response.status_code == 200
        assert response.json == {'T': 362.5, 'p': 100}

        response = client.post('/vapor/query', json={'compound': 'H2O', 'T': None, 'p': None})
        assert response.status_code == 400
        assert response.json == {'error': 'Enter a temperature (T) or pressure (p).'}


@pytest.mark.parametrize('specification', [{}, {'p_spec': 100, 'T_spec': 370}])
def test_vle_tabulation_requires_one_specification(specification, mocker):
    load_fit = mocker.patch('src.api.fit_api.get_persisted_fit_with_model')
    body = {'compound1': 'EtOH', 'compound2': 'H2O', 'model_name': 'vanLaar', **specification}
    with app.test_client() as client:
        response = client.post('/fit/vle/tabulate', json=body)

    assert response.status_code == 400
    assert 'Specify either pressure (p_spec) or temperature (T_spec)' in response.json['error']
    load_fit.assert_not_called()


def test_vle_fit_accepts_legacy_parameter_and_dataset_formats(mocker):
    fit_class = mocker.patch('src.api.fit_api.Fit_VLE_plot')
    fit_class.return_value.serialize.return_value = {'tabulated_datasets': []}
    mocker.patch('src.api.fit_api.persist_fit')
    with app.test_client() as client:
        response = client.post('/fit/vle',
                               json={
                                   'compound1': 'EtOH',
                                   'compound2': 'H2O',
                                   'model_name': 'vanLaar',
                                   'datasets': 'First,Second',
                                   'nparams0': [0.4, 0.1],
                                   'skip_optimization': True,
                               })

    assert response.status_code == 200
    fit_class.assert_called_once_with('EtOH', 'H2O', 'vanLaar', 'First,Second', [0.4, 0.1], None)
    fit_class.return_value.optimize.assert_not_called()


def test_config_schema_covers_defaults_and_keeps_patch_semantics(mocker):
    assert UpdateConfigRequest.model_fields.keys() == default_config_dict.keys()
    UpdateConfigRequest.model_validate(default_config_dict)
    amend = mocker.patch('src.api.config_api.amend_config')
    with app.test_client() as client:
        response = client.put('/config', json={'chart_grid': 'false'})
        assert response.status_code == 400
        amend.assert_not_called()

        response = client.put('/config', json={'chart_grid': False, 'chart_aspect_ratio': 1.5, 'UoM_T': None})
        assert response.status_code == 200
        amend.assert_called_once_with({'chart_grid': False, 'chart_aspect_ratio': 1.5})
