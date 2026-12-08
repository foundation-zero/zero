from collections.abc import AsyncIterator, Iterator
from unittest.mock import MagicMock

import pytest
from aiomqtt import Client as MqttClient
from aiomqtt import MqttError
from fastapi.testclient import TestClient

from domestic_control.app import (
    app,
    data_collection,
    hass_client,
    log_data_loader,
    mqtt_client,
)


def _mock() -> MagicMock:
    return MagicMock()


@pytest.fixture
def client() -> Iterator[TestClient]:
    async def broker_down() -> AsyncIterator[MqttClient]:
        raise MqttError("[Errno 111] Connection refused")
        yield MagicMock()

    app.dependency_overrides[mqtt_client] = broker_down
    app.dependency_overrides[data_collection] = _mock
    app.dependency_overrides[hass_client] = _mock
    app.dependency_overrides[log_data_loader] = _mock
    yield TestClient(app)
    app.dependency_overrides.clear()


def test_health_does_not_need_mqtt(client: TestClient):
    assert client.get("/health").status_code == 204


def test_a_request_that_needs_mqtt_gets_503_while_the_broker_is_down(
    client: TestClient,
):
    response = client.post("/graphql", json={"query": "query { version }"})

    assert response.status_code == 503
