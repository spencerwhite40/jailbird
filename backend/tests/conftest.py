import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))


@pytest.fixture
def settings(tmp_path):
    from jailbird_server.config import Settings
    return Settings(data_dir=tmp_path / "data")
