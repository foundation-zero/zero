from typing import Annotated

from pydantic import BaseModel
from pyModbusTCP.constants import EXP_NONE, EXP_SLAVE_DEVICE_FAILURE
from pyModbusTCP.server import ModbusServer

from zero_modbus_bridge.io import AnnotationModbusTopic, ModbusField
from zero_modbus_bridge.stub import MultiUnitDataHandler, Stub


def _srv_info(unit_id: int) -> ModbusServer.ServerInfo:
    srv_info = ModbusServer.ServerInfo()
    srv_info.recv_frame.mbap.unit_id = unit_id
    return srv_info


class TwoRegistersModel(BaseModel):
    first: Annotated[int | None, ModbusField(offset=0)]
    second: Annotated[int | None, ModbusField(offset=1)]


class TwoCoilsModel(BaseModel):
    first: Annotated[
        bool | None, ModbusField(offset=0, modbus_type="coil", data_type="bool")
    ]
    second: Annotated[
        bool | None, ModbusField(offset=1, modbus_type="coil", data_type="bool")
    ]


def test_stub_read_h_regs_returns_multiple_registers():
    topic = AnnotationModbusTopic(
        topic="test/regs", model=TwoRegistersModel, start_register=10
    )
    handler = MultiUnitDataHandler([topic], default_value=7)

    ret = handler.read_h_regs(10, 2, _srv_info(1))
    assert ret.exp_code == EXP_NONE
    assert ret.data == [7, 7]


def test_stub_read_h_regs_missing_address_returns_error():
    topic = AnnotationModbusTopic(
        topic="test/regs", model=TwoRegistersModel, start_register=10
    )
    handler = MultiUnitDataHandler([topic], default_value=7)

    ret = handler.read_h_regs(999, 1, _srv_info(1))
    assert ret.exp_code == EXP_SLAVE_DEVICE_FAILURE


def test_stub_read_coils_missing_address_returns_error():
    topic = AnnotationModbusTopic(
        topic="test/coils", model=TwoCoilsModel, start_register=20
    )
    handler = MultiUnitDataHandler([topic], default_value=1)

    ret = handler.read_coils(999, 1, _srv_info(1))
    assert ret.exp_code == EXP_SLAVE_DEVICE_FAILURE


def test_stub_read_coils_returns_multiple_values():
    topic = AnnotationModbusTopic(
        topic="test/coils", model=TwoCoilsModel, start_register=20
    )
    handler = MultiUnitDataHandler([topic], default_value=1)

    ret = handler.read_coils(20, 2, _srv_info(1))
    assert ret.exp_code == EXP_NONE
    assert ret.data == [1, 1]


def test_stub_from_topic_groups_creates_one_server_per_group():
    topics_a = [
        AnnotationModbusTopic(
            topic="test/a", model=TwoRegistersModel, start_register=10
        )
    ]
    topics_b = [
        AnnotationModbusTopic(
            topic="test/b", model=TwoRegistersModel, start_register=20
        )
    ]

    stub = Stub.from_topic_groups([(topics_a, 15021), (topics_b, 15022)])

    assert [server.port for server in stub.servers] == [15021, 15022]


def test_stub_topic_groups_have_isolated_register_spaces():
    topics_a = [
        AnnotationModbusTopic(
            topic="test/a", model=TwoRegistersModel, start_register=10, unit_id=1
        )
    ]
    topics_b = [
        AnnotationModbusTopic(
            topic="test/b", model=TwoRegistersModel, start_register=10, unit_id=2
        )
    ]

    stub = Stub.from_topic_groups(
        [(topics_a, 15021), (topics_b, 15022)], default_value=3
    )

    ret_a = stub.servers[0].data_hdl.read_h_regs(10, 2, _srv_info(1))
    ret_b = stub.servers[1].data_hdl.read_h_regs(10, 2, _srv_info(2))
    assert ret_a.data == [3, 3]
    assert ret_b.data == [3, 3]
    assert stub.servers[0].data_hdl is not stub.servers[1].data_hdl


def test_stub_stores_writes_to_registers_no_topic_reads():
    topic = AnnotationModbusTopic(
        topic="test/regs", model=TwoRegistersModel, start_register=10, unit_id=35
    )
    handler = MultiUnitDataHandler([topic], default_value=0)

    ret = handler.write_h_regs(11, [1], _srv_info(35))

    assert ret.exp_code == EXP_NONE
    assert handler.read_register(35, 11) == 1
    assert handler.read_register(35, 10) == 0


def test_stub_rejects_writes_to_unknown_unit():
    topic = AnnotationModbusTopic(topic="test/regs", model=TwoRegistersModel)
    handler = MultiUnitDataHandler([topic], default_value=0)

    ret = handler.write_h_regs(10, [1], _srv_info(99))

    assert ret.exp_code == EXP_SLAVE_DEVICE_FAILURE


def test_stub_write_to_a_float_register_shows_in_float_reads():
    class FloatModel(BaseModel):
        value: Annotated[float | None, ModbusField(offset=0, data_type="float32")]

    topic = AnnotationModbusTopic(
        topic="test/float", model=FloatModel, start_register=10
    )
    handler = MultiUnitDataHandler([topic], default_value=0)

    handler.write_h_regs(10, [0x4248, 0x0000], _srv_info(1))

    assert handler.read_h_regs(10, 2, _srv_info(1)).data == [0x4248, 0x0000]
    assert handler.read_float(1, 10) == 50.0
