from unittest.mock import MagicMock

import pytest
from fastapi import FastAPI

from domestic_control.app import LogDataLoader, app, data_collection, log_data_loader
from domestic_control.mqtt import DataCollection


@pytest.fixture
def test_app() -> FastAPI:
    app.dependency_overrides[data_collection] = lambda: MagicMock(spec=DataCollection)
    app.dependency_overrides[log_data_loader] = lambda: MagicMock(spec=LogDataLoader)
    return app
