import pytest
from .datasets import get_all_dataset_names, parse_datasets, do_datasets, validate_dataset, get_dataset_VLE_data, upsert_dataset
from .errors import AppException
from .io import local_files

# NOTE: these tests rely on the files in appPy\data\VLE\test1-test2
# so we mock to use testing data instead of real userdata files
compound1 = 'test1'
compound2 = 'test2'
all_datasets = ['atm', 'pres', 'vac']


def test_get_all_dataset_names(mocker):
    mocker.patch('src.utils.io.local_files.data_folder_path', 'data')
    assert get_all_dataset_names(compound1, compound2) == all_datasets


def test_parse_datasets(mocker):
    mocker.patch('src.utils.io.local_files.data_folder_path', 'data')

    dataset_names = parse_datasets(compound1, compound2, None)
    assert dataset_names == all_datasets

    dataset_names = parse_datasets(compound1, compound2, 'pres,vac')
    assert dataset_names == ['pres', 'vac']

    dataset_names = parse_datasets(compound1, compound2, ['pres', 'vac'])
    assert dataset_names == ['pres', 'vac']

    # dataset string that parses to empty list
    with pytest.raises(AppException):
        parse_datasets(compound1, compound2, '   ,,')
    with pytest.raises(AppException):
        parse_datasets(compound1, compound2, [])

    # test that datasets are validated (raise in validate_dataset)
    with pytest.raises(AppException):
        parse_datasets(compound1, compound2, 'atm,nonsense')


def test_do_datasets(mocker):
    mocker.patch('src.utils.io.local_files.data_folder_path', 'data')

    recorded_datasets = []

    def do_for_datasets(_c1, _c2, _d):
        recorded_datasets.append(_d)

    # test that callback is executed for each dataset. Even with swapped order it should work
    do_datasets(compound2, compound1, 'atm', do_for_datasets)
    assert recorded_datasets == ['atm']

    with pytest.raises(AppException):
        do_datasets(compound1, 'nonsense', None, do_for_datasets)


# pure function using supplied array of datasets, no file system side effects
def test_validate_dataset():
    # returns void, just test that it does not raise
    validate_dataset(compound1, compound2, 'atm', all_datasets)

    with pytest.raises(AppException):
        validate_dataset(compound1, compound2, 'nonsense', all_datasets)


def test_get_dataset_VLE_table(mocker):
    mocker.patch('src.utils.io.local_files.data_folder_path', 'data')

    (p, T, x_1, y_1) = get_dataset_VLE_data(compound1, compound2, 'atm')
    assert (p == 101.325).all()
    assert x_1[0] == 0.1
    assert x_1[-1] == 0.9
    assert T[0] == 350
    assert len(p) == len(T) == len(x_1) == len(y_1) == 9


def test_upsert_dataset_sorts_rows_by_liquid_composition(tmp_path, monkeypatch):
    monkeypatch.setattr(local_files, 'data_folder_path', tmp_path)

    upsert_dataset(compound1, compound2, 'vle', [80.0, 80.0, 80.0], [330.0, 350.0, 340.0], [0.8, 0.2, 0.5],
                   [0.9, 0.4, 0.7])

    p, T, x_1, y_1 = get_dataset_VLE_data(compound1, compound2, 'vle')
    assert p == pytest.approx([80.0, 80.0, 80.0])
    assert T == pytest.approx([350.0, 340.0, 330.0])
    assert x_1 == pytest.approx([0.2, 0.5, 0.8])
    assert y_1 == pytest.approx([0.4, 0.7, 0.9])


@pytest.mark.parametrize(('headers', 'row'), [
    ('p/kPa\tT/K\tx1', '100\t350\t0.5'),
    ('p/kPa\tT/K\tx1\ty1\textra', '100\t350\t0.5\t0.6\t0'),
    ('p/kPa\tT/K\tx1\ty1', '100\t350\t0.5'),
])
@pytest.mark.xfail(strict=True, reason='TODO: dataset loader accepts the wrong number of columns')
def test_vle_dataset_rejects_bad_column_count(tmp_path, monkeypatch, headers, row):
    monkeypatch.setattr(local_files, 'data_folder_path', tmp_path)
    system_path = tmp_path / 'VLE' / f'{compound1}-{compound2}'
    system_path.mkdir(parents=True)
    (system_path / 'invalid.tsv').write_text(f'{headers}\n{row}\n', encoding='utf-8')

    with pytest.raises(AppException, match='Unprocessable dataset'):
        get_dataset_VLE_data(compound1, compound2, 'invalid')
