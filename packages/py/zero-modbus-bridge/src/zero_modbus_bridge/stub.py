"""A Modbus server that serves the registers of the bridge's topics, for tests and local runs."""

import logging
import time
from collections.abc import Sequence
from typing import override

from pydantic import BaseModel
from pyModbusTCP.constants import EXP_NONE, EXP_SLAVE_DEVICE_FAILURE
from pyModbusTCP.server import DataHandler, ModbusServer

from zero_modbus_bridge.bit_ops import float_to_lsw_registers, lsw_registers_to_float
from zero_modbus_bridge.io import (
    _FLOAT32_REGISTER_COUNT,
    ModbusField,
    ModbusTopic,
    extract_modbus_fields,
)
from zero_modbus_bridge.settings import ModbusSettings

logger = logging.getLogger(__name__)


def _resolve_register(field: ModbusField, start: int) -> int:
    if field.offset is not None:
        return start + field.offset
    if field.register is not None:
        return field.register
    raise ValueError("ModbusField has neither register nor offset")


def _iter_fields(
    topics: Sequence[ModbusTopic[BaseModel]],
) -> list[tuple[int, ModbusField]]:
    """Flatten all fields from every topic into ``(register, ModbusField)`` pairs."""
    topic_fields = [
        (
            topic.start_register,
            topic.fields or list(extract_modbus_fields(topic.model).values()),
        )
        for topic in topics
    ]

    return [
        (_resolve_register(field, start_register), field)
        for start_register, fields in topic_fields
        for field in fields
    ]


class MultiUnitDataHandler(DataHandler):
    """Registers and coils for every unit the topics name, starting at their defaults."""

    def __init__(
        self,
        data: Sequence[ModbusTopic[BaseModel]],
        default_value: int = 0,
        float_default: float | None = None,
    ) -> None:
        super().__init__()
        self.data: dict[int, dict[int, int]] = {}
        self._float_registers: dict[int, dict[int, list[int]]] = {}
        self._coils: dict[int, dict[int, bool]] = {}
        self._coil_default: bool = bool(default_value)
        for topic in data:
            self._init_topic(topic, default_value, float_default)

    def _init_topic(
        self,
        topic: ModbusTopic[BaseModel],
        default_value: int,
        float_default: float | None,
    ) -> None:
        """Initialize register maps for one topic."""
        uid = topic.unit_id
        if uid not in self.data:
            self.data[uid] = {}
            self._float_registers[uid] = {}
            self._coils[uid] = {}
        for reg, field in _iter_fields([topic]):
            if field.modbus_type == "coil":
                self._coils[uid][reg] = self._coil_default
            elif field.data_type == "float32":
                regs = (
                    float_to_lsw_registers(float_default)
                    if float_default is not None
                    else [default_value, default_value]
                )
                self._float_registers[uid][reg] = regs
                self.data[uid][reg] = regs[0]
                self.data[uid][reg + 1] = regs[1]
            else:
                self.data[uid][reg] = default_value

    def read_register(self, unit_id: int, address: int) -> int:
        """Return the raw uint16 value stored at ``address`` for ``unit_id``."""
        if unit_id not in self.data or address not in self.data[unit_id]:
            raise ValueError(f"Register {address} not defined for unit {unit_id}")
        return self.data[unit_id][address]

    def read_float(self, unit_id: int, address: int) -> float:
        """Return the float32 value stored at ``address`` for ``unit_id``."""
        if (
            unit_id not in self._float_registers
            or address not in self._float_registers[unit_id]
        ):
            raise ValueError(f"Float register {address} not defined for unit {unit_id}")
        return lsw_registers_to_float(self._float_registers[unit_id][address])

    def set_register(self, unit_id: int, address: int, value: int) -> None:
        """Store a raw uint16 value at ``address`` for ``unit_id``."""
        if unit_id not in self.data or address not in self.data[unit_id]:
            raise ValueError(f"Register {address} not defined for unit {unit_id}")
        self.data[unit_id][address] = value

    def set_float(self, unit_id: int, address: int, value: float) -> None:
        """Store a float32 value at ``address`` for ``unit_id``.

        ``address`` is the first of the two registers backing the float.
        """
        if (
            unit_id not in self._float_registers
            or address not in self._float_registers[unit_id]
        ):
            raise ValueError(f"Float register {address} not defined for unit {unit_id}")
        low, high = float_to_lsw_registers(value)
        self._float_registers[unit_id][address] = [low, high]
        self.data[unit_id][address] = low
        self.data[unit_id][address + 1] = high

    @override
    def read_h_regs(
        self, address: int, count: int, srv_info: ModbusServer.ServerInfo
    ) -> DataHandler.Return:
        unit_id = srv_info.recv_frame.mbap.unit_id
        if unit_id not in self.data:
            logger.warning("Unit ID %s not found", unit_id)
            return DataHandler.Return(exp_code=EXP_SLAVE_DEVICE_FAILURE)
        if count == _FLOAT32_REGISTER_COUNT and unit_id in self._float_registers:
            float_regs = self._float_registers[unit_id]
            if address in float_regs:
                return DataHandler.Return(EXP_NONE, data=float_regs[address])
        unit_registers = self.data[unit_id]
        if address not in unit_registers:
            logger.warning("Address %s not found for unit %s", address, unit_id)
            return DataHandler.Return(exp_code=EXP_SLAVE_DEVICE_FAILURE)

        registers = range(address, address + count)
        missing_register = next(
            (register for register in registers if register not in unit_registers),
            None,
        )
        if missing_register is not None:
            logger.warning(
                "Address %s not found for unit %s", missing_register, unit_id
            )
            return DataHandler.Return(exp_code=EXP_SLAVE_DEVICE_FAILURE)

        values = [unit_registers[register] for register in registers]
        return DataHandler.Return(EXP_NONE, data=values)

    @override
    def write_h_regs(
        self, address: int, words_l: list[int], srv_info: ModbusServer.ServerInfo
    ) -> DataHandler.Return:
        """Store written registers of a known unit, also ones no topic reads.

        Commands often write registers (selection, set points) that are only
        read back elsewhere; accepting them lets a stub take any command.
        """
        unit_id = srv_info.recv_frame.mbap.unit_id
        if unit_id not in self.data:
            logger.warning("Unit ID %s not found", unit_id)
            return DataHandler.Return(exp_code=EXP_SLAVE_DEVICE_FAILURE)
        for register, value in enumerate(words_l, start=address):
            logger.info("Unit %s: register %s set to %s", unit_id, register, value)
            self.data[unit_id][register] = value
        written = range(address, address + len(words_l))
        for start, pair in self._float_registers[unit_id].items():
            if start in written or start + 1 in written:
                pair[:] = [self.data[unit_id][start], self.data[unit_id][start + 1]]
        return DataHandler.Return(EXP_NONE)

    @override
    def read_coils(
        self, address: int, count: int, srv_info: ModbusServer.ServerInfo
    ) -> DataHandler.Return:
        unit_id = srv_info.recv_frame.mbap.unit_id
        if unit_id not in self._coils:
            logger.warning("Unit ID %s not found for coils", unit_id)
            return DataHandler.Return(exp_code=EXP_SLAVE_DEVICE_FAILURE)
        coil_map = self._coils[unit_id]
        if address not in coil_map:
            logger.warning("Coil address %s not found for unit %s", address, unit_id)
            return DataHandler.Return(exp_code=EXP_SLAVE_DEVICE_FAILURE)

        registers = range(address, address + count)
        missing_register = next(
            (register for register in registers if register not in coil_map),
            None,
        )
        if missing_register is not None:
            logger.warning(
                "Coil address %s not found for unit %s", missing_register, unit_id
            )
            return DataHandler.Return(exp_code=EXP_SLAVE_DEVICE_FAILURE)

        values = [int(coil_map[register]) for register in registers]
        return DataHandler.Return(EXP_NONE, data=values)


class Stub:
    """Modbus servers that serve their topics until the process stops."""

    def __init__(self, modbus_servers: list[ModbusServer]) -> None:
        self.servers = modbus_servers

    @staticmethod
    def from_settings(
        modbus_settings: ModbusSettings,
        modbus_data: Sequence[ModbusTopic[BaseModel]],
        default_value: int = 0,
        float_default: float | None = None,
    ) -> Stub:
        """One server on the address in ``modbus_settings``."""
        return Stub.from_topic_groups(
            [(modbus_data, modbus_settings.modbus_port)],
            bind_host=modbus_settings.modbus_host,
            default_value=default_value,
            float_default=float_default,
        )

    @staticmethod
    def from_topic_groups(
        topic_groups: Sequence[tuple[Sequence[ModbusTopic[BaseModel]], int]],
        bind_host: str = "0.0.0.0",
        default_value: int = 0,
        float_default: float | None = None,
    ) -> Stub:
        """One server per ``(topics, port)`` group.

        Serves setups with several gateways that each expose their own topic
        group; every group gets a private register space, mirroring physically
        separate devices.
        """
        servers = [
            ModbusServer(
                bind_host,
                port,
                no_block=True,
                data_hdl=MultiUnitDataHandler(
                    list(topics), default_value, float_default
                ),
            )
            for topics, port in topic_groups
        ]
        return Stub(servers)

    def run(self) -> None:
        """Start every server and block."""
        for server in self.servers:
            server.start()
        while True:
            time.sleep(1)
