import asyncio
import logging
import re
from asyncio import TaskGroup
from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager
from datetime import datetime
from typing import Literal, assert_never

from homeassistant_api import Client as HassClient
from homeassistant_api import Service
from homeassistant_api import WebsocketClient as HassWsClient
from pydantic import BaseModel

from domestic_control.config import Settings
from domestic_control.messages import Blind, LightingGroup
from domestic_control.sink import Sink
from domestic_control.util import invert_dict

logger = logging.getLogger(__name__)

_id_replacer = re.compile(r"[-/]")


def id_to_hass_id(item_id: str) -> str:
    return _id_replacer.sub("_", item_id)


def hass_id_to_id(hass_id: str, kind: Literal["light_group", "blinds"]) -> str | None:
    match kind:
        case "light_group":
            return _LIGHT_GROUP_IDS_INV.get(hass_id.removeprefix("input_number."))
        case "blinds":
            return _BLIND_IDS_INV.get(hass_id.removeprefix("cover."))
        case default:
            assert_never(default)


_LIGHT_GROUP_IDS = {
    val: id_to_hass_id(val)
    for val in (
        "owners-cabin/ambient",
        "owners-cabin/mood",
        "dutch-cabin/ambient",
        "dutch-cabin/mood",
        "french-cabin/ambient",
        "french-cabin/mood",
        "italian-cabin/ambient",
        "italian-cabin/mood",
        "californian-lounge/ambient",
        "californian-lounge/mood",
        "polynesian-cabin/ambient",
        "polynesian-cabin/mood",
        "galley/ambient",
        "galley/mood",
        "crew-mess/ambient",
        "crew-mess/mood",
        "mission-room/ambient",
        "mission-room/mood",
        "laundry/ambient",
        "laundry/mood",
        "engineers-office/ambient",
        "engineers-office/mood",
        "captains-cabin/ambient",
        "captains-cabin/mood",
        "crew-sb-aft-cabin/ambient",
        "crew-sb-aft-cabin/mood",
        "crew-sb-mid-cabin/ambient",
        "crew-sb-mid-cabin/mood",
        "crew-sb-fwd-cabin/ambient",
        "crew-sb-fwd-cabin/mood",
        "crew-ps-mid-cabin/ambient",
        "crew-ps-mid-cabin/mood",
        "crew-ps-fwd-cabin/ambient",
        "crew-ps-fwd-cabin/mood",
        "owners-deckhouse/ambient",
        "owners-deckhouse/mood",
        "main-deckhouse/ambient",
        "main-deckhouse/mood",
        "owners-stairway/main",
        "guest-corridor/main",
        "polynesian-corrido/main",
    )
}

_BLIND_IDS = {
    val: id_to_hass_id(val)
    for val in (
        "owners-cabin/main/shear",
        "owners-cabin/main/blind",
        "owners-cabin/port/shear",
        "owners-cabin/port/blind",
        "owners-cabin/starboard/shear",
        "owners-cabin/starboard/blind",
        "owners-cabin/skyline_main/shear",
        "owners-cabin/skyline_main/blind",
        "owners-cabin/skyline_port/shear",
        "owners-cabin/skyline_port/blind",
        "owners-cabin/skyline_starboard/shear",
        "owners-cabin/skyline_starboard/blind",
        "dutch-cabin/blind",
        "french-cabin/blind",
        "italian-cabin/blind",
        "californian-lounge/blind",
        "polynesian-cabin/blind",
        "galley/blind",
        "crew-mess/blind",
        "mission-room/blind",
        "laundry/blind",
        "engineers-office/blind",
        "captains-cabin/blind",
        "crew-sb-aft-cabin/blind",
        "crew-sb-mid-cabin/blind",
        "crew-sb-fwd-cabin/blind",
        "crew-ps-mid-cabin/blind",
        "crew-ps-fwd-cabin/blind",
        "owners-deckhouse/blind",
        "owners-deckhouse/shear",
        "main-deckhouse/blind",
        "main-deckhouse/shear",
        "owners-stairway/blind",
        "guest-corridor/blind",
    )
}


_LIGHT_GROUP_IDS_INV = invert_dict(_LIGHT_GROUP_IDS)
_BLIND_IDS_INV = invert_dict(_BLIND_IDS)


def id_to_room_id(item_id: str) -> str:
    return item_id.split("/", maxsplit=1)[0]


# The ship's dim helpers run from -100 to 100: a negative value is off and keeps the
# level, so a wall button turns the lights back on at it.
def level_to_helper_value(level: float) -> int:
    return max(1, round(level * 100))


def helper_value_to_level(value: float) -> float:
    return max(value, 0) / 100


class Hass:
    def __init__(self, client: HassClient) -> None:
        self._client = client

    async def _service(self, domain_id: str, service_id: str) -> Service:
        domain = await self._client.async_get_domain(domain_id)
        if domain is None:
            raise LookupError(f"unable to find {domain_id} domain")
        service = domain.get_service(service_id)
        if service is None:
            raise LookupError(f"unable to find {domain_id}.{service_id} service")
        return service

    async def set_lighting_group(self, lighting_group: LightingGroup) -> None:
        self.validate_lighting_group_ids([lighting_group.id])
        entity_id = f"input_number.{id_to_hass_id(lighting_group.id)}"
        # On and off run the ship's scripts, which flip the helper's sign inside Home
        # Assistant, so the level is kept; a light that never had one goes on at 100.
        if lighting_group.level >= 1:
            logger.info(f"turning on {entity_id}")
            turn_on = await self._service("script", "light_turn_on")
            await turn_on.async_trigger(dim_level=entity_id, min_level=100)
        elif lighting_group.level > 0:
            value = level_to_helper_value(lighting_group.level)
            logger.info(f"sending {value} to {entity_id}")
            set_value = await self._service("input_number", "set_value")
            await set_value.async_trigger(value=value, entity_id=entity_id)
        else:
            logger.info(f"turning off {entity_id}")
            turn_off = await self._service("script", "light_turn_off")
            await turn_off.async_trigger(dim_level=entity_id)

    async def set_lighting_group_all(self, level: float) -> None:
        async with TaskGroup() as tg:
            for lighting_group_id in _LIGHT_GROUP_IDS:
                tg.create_task(
                    self.set_lighting_group(
                        LightingGroup(
                            id=lighting_group_id,
                            room_id=id_to_room_id(lighting_group_id),
                            level=level,
                        )
                    )
                )

    async def set_blind(self, blind: Blind) -> None:
        self.validate_blind_group_ids([blind.id])
        cover = await self._client.async_get_domain("cover")
        if cover is None:
            raise LookupError("unable to find cover domain")
        set_cover_position = cover.get_service("set_cover_position")
        if set_cover_position is None:
            raise LookupError("unable to find set_cover_position service")
        logger.info(f"sending {blind.level} to cover.{id_to_hass_id(blind.id)}")
        await set_cover_position.async_trigger(
            position=blind.level * 100, entity_id=f"cover.{id_to_hass_id(blind.id)}"
        )

    def validate_level(self, level: float) -> None:
        if not 0 <= level <= 1:
            raise ValueError(f"level {level} is not between 0 and 1")

    def validate_lighting_group_ids(self, ids: list[str]) -> None:
        if invalid := set(ids) - set(_LIGHT_GROUP_IDS):
            raise ValueError(f"unknown lighting group IDs {invalid}")

    def validate_blind_group_ids(self, ids: list[str]) -> None:
        if invalid := set(ids) - set(_BLIND_IDS):
            raise ValueError(f"unknown blind group IDs {invalid}")

    @asynccontextmanager
    @staticmethod
    async def init_from_settings(settings: Settings) -> AsyncGenerator[Hass]:
        client = HassClient(
            settings.home_assistant_url, settings.home_assistant_token, use_async=True
        )
        async with client:
            yield Hass(client)


class InputNumberChangedState(BaseModel):
    entity_id: str
    state: float
    last_changed: datetime
    last_reported: datetime
    last_updated: datetime


class InputNumberChanged(BaseModel):
    entity_id: str
    old_state: InputNumberChangedState
    new_state: InputNumberChangedState

    @property
    def id(self) -> str | None:
        return hass_id_to_id(self.entity_id, "light_group")


class CoverChangeAttributes(BaseModel):
    current_position: int


class CoverChangeState(BaseModel):
    entity_id: str
    attributes: CoverChangeAttributes
    last_changed: datetime
    last_reported: datetime
    last_updated: datetime


class CoverChanged(BaseModel):
    entity_id: str
    old_state: CoverChangeState
    new_state: CoverChangeState

    @property
    def id(self) -> str | None:
        return hass_id_to_id(self.entity_id, "blinds")


class HassControl:
    def __init__(self, hass: HassWsClient, data: Sink) -> None:
        self._hass = hass
        self._data = data

    # _run is wrapped into run_in_executor to avoid blocking the event loop
    def _run(self, loop: asyncio.AbstractEventLoop) -> None:
        with self._hass.listen_events("state_changed") as events:
            for event in events:
                event_data = event.data
                if not isinstance(event_data, dict):
                    continue

                entity_id = event_data.get("entity_id")
                if not isinstance(entity_id, str):
                    continue

                if entity_id.startswith("input_number."):
                    number_change = InputNumberChanged.model_validate(event_data)
                    if (
                        number_change.id in _LIGHT_GROUP_IDS
                        and number_change.id is not None
                        and helper_value_to_level(number_change.old_state.state)
                        != helper_value_to_level(number_change.new_state.state)
                    ):  # is not None check superfluous, just for type checking
                        lighting_group_msg = LightingGroup(
                            id=number_change.id,
                            room_id=id_to_room_id(number_change.id),
                            level=helper_value_to_level(number_change.new_state.state),
                        )
                        loop.create_task(self._data.send(lighting_group_msg))
                elif entity_id.startswith("cover."):
                    cover_change = CoverChanged.model_validate(event_data)
                    if (
                        (cover_change.id in _BLIND_IDS)
                        and cover_change.id is not None
                        and (
                            cover_change.old_state.attributes.current_position
                            != cover_change.new_state.attributes.current_position
                        )
                    ):
                        blind_msg = Blind(
                            id=cover_change.id,
                            room_id=id_to_room_id(cover_change.id),
                            level=cover_change.new_state.attributes.current_position
                            / 100,
                        )
                        loop.create_task(self._data.send(blind_msg))

    async def run(self) -> None:
        loop = asyncio.get_event_loop()
        await loop.run_in_executor(None, self._run, loop)
