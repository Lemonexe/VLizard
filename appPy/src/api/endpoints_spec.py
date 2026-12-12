import pytest

from src import config
from src.utils.io.yaml import open_yaml
from .app import app

METHANOL_WATER = {'compound1': 'MeOH', 'compound2': 'H2O'}
KURIHARA = {**METHANOL_WATER, 'dataset': 'Kurihara1993'}
NRTL_FIT = {**METHANOL_WATER, 'model_name': 'NRTL'}
KURIHARA_ROWS = 20
VLE_COLUMNS = ('p', 'T', 'x_1', 'y_1')


@pytest.fixture(name='client')
def flask_client(scientific_data, monkeypatch):
    monkeypatch.setattr(config, 'config_path', scientific_data / 'config.yaml')
    with app.test_client() as test_client:
        yield test_client


def assert_json_ok(response):
    assert response.status_code == 200, response.get_data(as_text=True)
    assert response.is_json
    return response.json


def assert_ok(response):
    assert response.status_code == 200, response.get_data(as_text=True)
    assert response.get_data(as_text=True) == 'OK'


def test_health(client):
    assert_ok(client.get('/is_it_up'))


def test_config_round_trip(client):
    before = assert_json_ok(client.get('/config'))
    chart_grid = not before['chart_grid']

    assert_ok(client.put('/config', json={'chart_grid': chart_grid}))

    after = assert_json_ok(client.get('/config'))
    assert after == {**before, 'chart_grid': chart_grid}
    assert open_yaml(config.config_path)['chart_grid'] is chart_grid


@pytest.mark.parametrize(('path', 'name'), [('/vapor/definitions', 'Antoine'), ('/vle/definitions', 'NRTL')])
def test_model_definitions(client, path, name):
    definitions = assert_json_ok(client.get(path))
    definition = next(model for model in definitions if model['name'] == name)
    assert definition['nparams0']
    assert definition['nparams0'].keys() == definition['param_labels'].keys()


def test_vapor_model_round_trip(client):
    models = assert_json_ok(client.get('/vapor'))
    methanol = next(model for model in models if model['compound'] == 'MeOH')
    assert methanol['model_name'] == 'AntoineExt'
    example = {**methanol, 'compound': 'HttpExample'}

    assert_ok(client.put('/vapor', json=example))
    added = assert_json_ok(client.get('/vapor'))
    assert any(model['compound'] == 'HttpExample' and model['model_name'] == 'AntoineExt' for model in added)

    assert_ok(client.delete('/vapor', json={'compound': 'HttpExample', 'model_name': 'AntoineExt'}))
    remaining = assert_json_ok(client.get('/vapor'))
    assert all(model['compound'] != 'HttpExample' for model in remaining)


def test_vapor_analysis(client):
    result = assert_json_ok(client.post('/vapor/analysis', json={'compound': 'MeOH'}))

    assert result['compound'] == 'MeOH'
    assert result['model_name'] == 'AntoineExt'
    assert isinstance(result['plot'], str)


@pytest.mark.parametrize(('key', 'value', 'calculated'), [('T', 350, 'p'), ('p', 101.3, 'T')])
def test_vapor_query(client, key, value, calculated):
    result = assert_json_ok(client.post('/vapor/query', json={'compound': 'MeOH', key: value}))

    assert result[key] == pytest.approx(value)
    assert isinstance(result[calculated], (int, float))


def test_vle_dataset_round_trip(client):

    def list_datasets():
        systems = assert_json_ok(client.get('/vle'))
        system = next(system for system in systems if system['system_name'] == 'MeOH-H2O')
        return {dataset['name']: dataset for dataset in system['datasets']}

    kurihara = list_datasets()['Kurihara1993']
    assert {len(kurihara[column]) for column in VLE_COLUMNS} == {KURIHARA_ROWS}
    example = {**METHANOL_WATER, 'dataset': 'HttpExample'}
    columns = {column: kurihara[column][:3] for column in VLE_COLUMNS}

    assert_ok(client.post('/vle', json={**example, **columns}))
    stored = list_datasets()['HttpExample']
    assert {len(stored[column]) for column in VLE_COLUMNS} == {3}

    assert_ok(client.delete('/vle', json=example))
    assert 'HttpExample' not in list_datasets()
    missing = client.delete('/vle', json=example)
    assert missing.status_code == 404
    assert isinstance(missing.json['error'], str)


def test_vle_analysis(client):
    result = assert_json_ok(client.post('/vle/analysis', json=KURIHARA))

    assert result['is_isobaric'] is True
    assert {len(result[column]) for column in (*VLE_COLUMNS, 'gamma_1', 'gamma_2')} == {KURIHARA_ROWS}
    for key in ('plot_xy', 'plot_Txy', 'plot_gamma'):
        assert isinstance(result[key], str)


@pytest.mark.parametrize(('method', 'params', 'plots', 'column'), [
    ('gamma', {
        'const_param_names': ['c_12']
    }, ('plot_gamma', 'plot_phi'), None),
    ('slope', {}, ('plot_residuals', 'plot_derivations'), 'P2P_res'),
    ('rk', {}, ('plot', ), 'curve'),
    ('herington', {}, (), None),
    ('fredenslund', {
        'legendre_order': 4
    }, ('plot_g_E', 'plot_p_res', 'plot_y_1_res'), 'p_res'),
])
def test_consistency_endpoint(client, method, params, plots, column):
    result = assert_json_ok(client.post(f'/td_test/{method}', json={**KURIHARA, **params}))

    assert isinstance(result['warnings'], list)
    if method != 'slope':
        assert isinstance(result['is_consistent'], bool)
    if column:
        assert len(result[column]) == KURIHARA_ROWS
    for key in plots:
        assert isinstance(result[key], str)


def test_vle_fit_round_trip_and_analysis(client):
    fit_request = {**NRTL_FIT, 'datasets': ['Kurihara1993'], 'const_param_names': ['c_12']}
    fit = assert_json_ok(client.post('/fit/vle', json=fit_request))
    assert fit['is_optimized'] is True
    tabulated, = fit['tabulated_datasets']
    for key in ('xy_plot', 'Txy_plot', 'gamma_plot'):
        assert isinstance(tabulated[key], str)

    fits = assert_json_ok(client.get('/fit/vle'))
    saved, = next(system['fits'] for system in fits if system['system_name'] == 'MeOH-H2O')
    assert saved['model_name'] == 'NRTL'
    assert saved['input']['datasets'] == ['Kurihara1993']

    for specification, value, plot in [('p_spec', 101.3, 'Txy_plot'), ('T_spec', 365, 'pxy_plot')]:
        table = assert_json_ok(client.post('/fit/vle/tabulate', json={**NRTL_FIT, specification: value}))
        assert table['is_isobaric'] == (specification == 'p_spec')
        assert table[specification] == pytest.approx(value)
        assert {len(table[column]) for column in (*VLE_COLUMNS, 'gamma_1', 'gamma_2')} == {101}
        for key in ('xy_plot', plot, 'gamma_plot'):
            assert isinstance(table[key], str)

    van_ness = assert_json_ok(client.post('/td_test/van_ness', json={**KURIHARA, 'model_name': 'NRTL'}))
    assert len(van_ness['residuals']) == KURIHARA_ROWS
    assert isinstance(van_ness['plot'], str)

    assert_ok(client.delete('/fit/vle', json=NRTL_FIT))
    assert {'system_name': 'MeOH-H2O', 'fits': []} in assert_json_ok(client.get('/fit/vle'))
    missing = client.post('/fit/vle/tabulate', json={**NRTL_FIT, 'p_spec': 101.3})
    assert missing.status_code == 422
    assert 'Persisted NRTL fit for MeOH-H2O not found' in missing.json['error']


def test_vapor_fit(client):
    # Sample the committed MeOH extended Antoine correlation and fit simple Antoine to it.
    fit_request = {
        'compound': 'NewCompound',
        'model_name': 'Antoine',
        'p_data': [48.35627, 60.17353, 74.31267, 91.1157, 110.95691, 134.24395, 161.41871, 192.95817],
        'T_data': [320, 325, 330, 335, 340, 345, 350, 355]
    }
    result = assert_json_ok(client.post('/fit/vapor', json=fit_request))

    assert result['is_p_optimized'] is True
    assert result['is_T_p_optimized'] is True
    assert isinstance(result['plot_p'], str)
    assert isinstance(result['plot_T_p'], str)
