from pathlib import Path
from shutil import copy, copytree

import pytest

from src.default_config import default_config_dict


@pytest.fixture
def scientific_data(tmp_path, monkeypatch):
    """Use measured datasets and default criteria in an isolated data directory."""
    # Import after pytest has isolated the storage paths used at startup.
    from src.config import cfg  # pylint: disable=import-outside-toplevel
    from src.utils.io import local_files  # pylint: disable=import-outside-toplevel

    app_dir = Path(__file__).resolve().parents[1]
    test_data = app_dir / 'data'
    seed_data = app_dir / 'seed_data'

    copytree(test_data / 'VLE' / 'MeOH-H2O', tmp_path / 'VLE' / 'MeOH-H2O')
    ethanol_data = tmp_path / 'VLE' / 'EtOH-H2O'
    ethanol_data.mkdir()
    for filename in ('Kamihama2012.tsv', 'Voutsas2011.tsv'):
        copy(seed_data / filename, ethanol_data)

    vapor_data = tmp_path / 'ps'
    vapor_data.mkdir()
    seed_params = (seed_data / 'AntoineExt.tsv').read_text(encoding='utf-8').splitlines()
    _, *methanol_params = (test_data / 'ps' / 'AntoineExt.tsv').read_text(encoding='utf-8').splitlines()
    (vapor_data / 'AntoineExt.tsv').write_text('\n'.join(seed_params + methanol_params) + '\n', encoding='utf-8')

    monkeypatch.setattr(local_files, 'data_folder_path', tmp_path)
    for name, value in default_config_dict.items():
        monkeypatch.setattr(cfg, name, value)

    return tmp_path
