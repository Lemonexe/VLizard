from pathlib import Path
from tempfile import TemporaryDirectory

import pytest


def pytest_configure(config):
    # Backend imports initialize both data and config before fixtures can run.
    app_dir = TemporaryDirectory(prefix='vlizard-pytest-')
    monkeypatch = pytest.MonkeyPatch()
    monkeypatch.setenv('VLIZARD_APP_DIR', app_dir.name)
    monkeypatch.setenv('MPLCONFIGDIR', str(Path(app_dir.name) / 'matplotlib'))
    config.add_cleanup(app_dir.cleanup)
    config.add_cleanup(monkeypatch.undo)
