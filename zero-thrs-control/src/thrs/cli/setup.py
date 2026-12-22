from collections.abc import Callable
from datetime import UTC, datetime, timedelta
from typing import Any

import structlog
from pydantic import ValidationError
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from thrs.control.state import AutomationMode, ControlModes
from thrs.input_output.base import CombinedValues, ThrsValues
from thrs.orchestration.comms import (
    ControlChannels,
    MqttConnector,
    SimulationChannels,
)
from thrs.orchestration.config import Config
from thrs.orchestration.module import Module, ModuleDescription
from thrs.orchestration.simulation import (
    Simulation,
    SimulationDescription,
    SimulationUnit,
)
from thrs.persistence.database import PostgresDatabase
from thrs.persistence.engine import (
    NoopPersistentEngine,
    PersistentEngine,
    PostgresPersistentEngine,
)
from thrs.persistence.manager import PersistManager
from thrs.persistence.module_snapshot import ModulePersistenceSnapshot

logger = structlog.stdlib.get_logger(__name__)


def initial_control_values(
    control_modules: dict[str, ModuleDescription[Any, Any, Any, Any, Any]],
    timestamp: datetime,
) -> CombinedValues:
    """Every module's control values at their initial values, stamped at `timestamp`."""
    return CombinedValues(
        values={
            module: description.control_values_cls.initial(timestamp)
            for module, description in control_modules.items()
        }
    )


def setup_simulation_module(
    connector: MqttConnector,
    config: Config,
    control_modules: dict[str, ModuleDescription[Any, Any, Any, Any, Any]],
    simulation_description: SimulationDescription,
    subscribe_device_values: bool = True,
) -> SimulationUnit[CombinedValues, ThrsValues, ThrsValues]:
    sensor_values_cls = {
        module: desc.sensor_values_cls for module, desc in control_modules.items()
    }
    start_time = datetime.now(UTC)

    simulation = Simulation(
        sensor_values_cls,
        simulation_description.simulation_outputs_cls,
        simulation_description.fmu_getter(),
        simulation_description.simulation_inputs,
        start_time,
        timedelta(seconds=1),
    )

    return SimulationUnit(
        simulation,
        SimulationChannels(
            connector,
            config,
            sensor_values_cls,
            {
                module: desc.control_values_cls
                for module, desc in control_modules.items()
            },
            type(simulation_description.simulation_inputs),
            simulation_description.simulation_outputs_cls,
            initial_control_values(control_modules, start_time),
            subscribe_device_values,
        ),
    )


def setup_database(
    config: Config,
    module_persistence_enabled: bool,
) -> PostgresDatabase | None:
    """Single engine shared by every consumer that needs Postgres.

    Only built when persistence actually needs one; `None` otherwise, so the
    runtime can run against MQTT only.
    """
    if not module_persistence_enabled:
        return None

    return PostgresDatabase(config)


async def setup_persistence_manager(
    database: PostgresDatabase | None,
    module_persistence_enabled: bool,
    allow_boot_without_persistence_having_active_postgres: bool = False,
) -> PersistManager:
    """Build the persist manager.

    Without persistence enabled it silently no-ops, so the runtime can run
    against MQTT only.
    """
    engine: PersistentEngine = NoopPersistentEngine()

    if module_persistence_enabled and database is not None:
        if await _is_postgres_reachable(database):
            engine = PostgresPersistentEngine(database)
        elif allow_boot_without_persistence_having_active_postgres:
            logger.warning("Postgres is not reachable - module persistence disabled")
        else:
            raise RuntimeError(
                "Postgres is not reachable and allow_boot_without_persistence_having_active_postgres "
                "is False - refusing to boot without persistence having active postgres"
            )

    return PersistManager(engine)


async def _is_postgres_reachable(database: PostgresDatabase) -> bool:
    """Check if Postgres is reachable."""
    try:
        async with database.session_factory() as session:
            await session.execute(text("SELECT 1"))
    except SQLAlchemyError:
        return False

    return True


def _stored_configuration(
    module_name: str,
    description: ModuleDescription[Any, Any, Any, Any, Any],
    stored: ModulePersistenceSnapshot | None,
) -> tuple[ThrsValues | None, ControlModes]:
    """The stored parameters and mode, or no parameters in manual if there are none or they don't validate."""
    if stored is None:
        return None, "manual"
    try:
        automation_mode = AutomationMode(mode=stored.control_mode).mode
        parameters = (
            None
            if stored.parameters is None
            else description.parameters_cls.model_validate(stored.parameters)
        )
    except ValidationError as error:
        logger.warning(
            "Stored config for module no longer validates, starting from defaults in manual",
            module=module_name,
            error=str(error),
        )
        return None, "manual"
    return parameters, automation_mode


async def setup_control_modules(
    connector: MqttConnector,
    config: Config,
    control_modules: dict[str, ModuleDescription[Any, Any, Any, Any, Any]],
    time_fn: Callable[[], datetime],
    persistence: PersistManager,
    subscribe_device_values: bool = True,
) -> list[Module[Any, Any, Any, Any, Any]]:
    """Build the control modules.

    Each starts from its stored configuration if there is one and it still
    validates, or else from its default parameters in manual.
    """
    result = []

    for module_name, description in control_modules.items():
        stored = await persistence.load(module_name)
        parameters, automation_mode = _stored_configuration(
            module_name, description, stored
        )

        result.append(
            Module(
                module_name,
                description=description,
                channels=ControlChannels(
                    connector,
                    config,
                    module_name,
                    description,
                    subscribe_device_values,
                ),
                time_fn=time_fn,
                parameters=parameters,
                automation_mode=automation_mode,
            )
        )

    return result
