from asyncio import (
    Task,
    create_task,
    get_running_loop,
)
from typing import override

import structlog
from pyModbusTCP.server import DataBank, ModbusServer

from domestic_control.services.ventilation.constants import (
    CO2_SETPOINT_START_ADDRESS,
)

logger = structlog.stdlib.get_logger(__name__)


class VentilationDataBank(DataBank):
    @override
    def on_holding_registers_change(
        self,
        address: int,
        from_value: int,
        to_value: int,
        srv_info: ModbusServer.ServerInfo,
    ) -> None:
        logger.debug(
            "Stub register changed",
            register=address,
            from_value=from_value,
            to_value=to_value,
        )
        if address >= CO2_SETPOINT_START_ADDRESS.start and address < (
            CO2_SETPOINT_START_ADDRESS.start + 100
        ):
            self.set_holding_registers(address - 100, [to_value])
        return super().on_holding_registers_change(
            address, from_value, to_value, srv_info
        )


class VentilationStub:
    """Stub for a Ventilation Modbus TCP control system."""

    def __init__(self, host: str, port: int) -> None:
        self._server = ModbusServer(
            host=host, port=port, data_bank=VentilationDataBank()
        )
        self._host = host
        self._port = port

    def _start_server(self) -> Task[None]:
        async def _start() -> None:
            await get_running_loop().run_in_executor(None, self._server.start)

        server_run = create_task(_start())
        server_run.add_done_callback(lambda _: self._server.stop())
        return server_run

    async def run(self) -> None:
        logger.info("Starting Ventilation stub", address=f"{self._host}:{self._port}")
        await self._start_server()
