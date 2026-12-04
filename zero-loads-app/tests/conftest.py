import contextlib
import os
import pathlib
from collections.abc import Callable, Generator
from contextlib import AbstractContextManager

import pytest

from loads.api import app
from loads.config import Settings


def pytest_addoption(parser: pytest.Parser):
    parser.addoption("--run", help="run unit or integration tests", default="unit")


@pytest.hookimpl(tryfirst=True)
def pytest_runtest_setup(item: pytest.Item):
    rootdir = pathlib.Path(item.config.rootpath)
    run = item.config.getoption("run")
    rel_path = pathlib.Path(item.fspath)
    if rel_path.is_relative_to(rootdir / "tests" / "integration") and run not in {
        "integration",
        "all",
    }:
        pytest.skip(f"skipping {item} because --run=integration was not specified")
    if rel_path.is_relative_to(rootdir / "tests" / "unit") and run not in {
        "unit",
        "all",
    }:
        pytest.skip(f"skipping {item} because --run=unit was not specified")


@pytest.fixture()
def settings() -> Settings:

    os.environ.setdefault("PG_HOST", "localhost")
    os.environ.setdefault("MQTT_HOST", "localhost")

    return Settings()


@pytest.fixture()
def override_dependency() -> Callable[
    [Callable[..., object], Callable[..., object]], AbstractContextManager[None]
]:
    @contextlib.contextmanager
    def _override_dependency(
        dependency: Callable[..., object], fake_dependency: Callable[..., object]
    ) -> Generator[None]:
        app.dependency_overrides[dependency] = fake_dependency
        try:
            yield
        finally:
            del app.dependency_overrides[dependency]

    return _override_dependency
