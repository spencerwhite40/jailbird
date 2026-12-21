import os
import sys
from pathlib import Path

import pytest

# Never touch the real OS keychain from tests (on a CI Mac a locked login keychain blocks forever).
os.environ.setdefault("PYTHON_KEYRING_BACKEND", "keyring.backends.fail.Keyring")
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))


@pytest.fixture
def settings(tmp_path):
    from jailbird_server.config import Settings
    return Settings(data_dir=tmp_path / "data")
