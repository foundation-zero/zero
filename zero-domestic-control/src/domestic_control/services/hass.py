import asyncio
import logging
import re
from asyncio import TaskGroup
from collections.abc import AsyncGenerator, Mapping
from concurrent.futures import Future
from contextlib import asynccontextmanager
from typing import Annotated, Literal, assert_never

from homeassistant_api import Client as HassClient
from homeassistant_api import Domain, Service
from homeassistant_api import WebsocketClient as HassWsClient
from pydantic import (
    BaseModel,
    Field,
    ValidationError,
    ValidatorFunctionWrapHandler,
    WrapValidator,
)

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


# Lighting group ID -> the ship's dim helper (input_number) in Home Assistant.
_LIGHT_GROUP_IDS = {
    "californian-lounge/ambient": "lounge_161_californian_ambient",
    "californian-lounge/main": "lounge_161_californian_main",
    "captains-cabin/bathroom-main": "captains_cabin_109_bathroom_main",
    "captains-cabin/bathroom-night": "captains_cabin_109_bathroom_night",
    "captains-cabin/desk": "captains_cabin_109_desk",
    "captains-cabin/main": "captains_cabin_109_main",
    "captains-cabin/night": "captains_cabin_109_night",
    "crew-corridor/corridor": "crew_corridor_142_corridor",
    "crew-corridor/fwd-main": "crew_corridor_114_fwd_main",
    "crew-corridor/fwd-night": "crew_corridor_114_fwd_night",
    "crew-corridor/stairs-stb": "crew_corridor_142_stairs_stb",
    "crew-mess/ambient": "crew_mess_counter_132_ambient",
    "crew-mess/main": "crew_mess_counter_132_main",
    "crew-mess/night": "crew_mess_counter_132_night",
    "crew-mess/stairs-to-cockpit": "crew_mess_counter_132_stairs_to_cockpit",
    "crew-ps-fwd-cabin/bathroom-main": "crew_cabin_102_bathroom_main",
    "crew-ps-fwd-cabin/bathroom-night": "crew_cabin_102_bathroom_night",
    "crew-ps-fwd-cabin/bed": "crew_cabin_102_bed",
    "crew-ps-fwd-cabin/main": "crew_cabin_102_main",
    "crew-ps-fwd-cabin/night": "crew_cabin_102_night",
    "crew-ps-mid-cabin/bathroom-main": "crew_cabin_106_bathroom_main",
    "crew-ps-mid-cabin/bathroom-night": "crew_cabin_106_bathroom_night",
    "crew-ps-mid-cabin/bed": "crew_cabin_106_bed",
    "crew-ps-mid-cabin/main": "crew_cabin_106_main",
    "crew-ps-mid-cabin/night": "crew_cabin_106_night",
    "crew-sb-aft-cabin/bathroom-main": "crew_cabin_111_bathroom_main",
    "crew-sb-aft-cabin/bathroom-night": "crew_cabin_111_bathroom_night",
    "crew-sb-aft-cabin/lower-bed": "crew_cabin_111_lower_bed",
    "crew-sb-aft-cabin/main": "crew_cabin_111_main",
    "crew-sb-aft-cabin/night": "crew_cabin_111_night",
    "crew-sb-aft-cabin/upper-bed": "crew_cabin_111_upper_bed",
    "crew-sb-fwd-cabin/bathroom-main": "crew_cabin_104_bathroom_main",
    "crew-sb-fwd-cabin/bathroom-night": "crew_cabin_104_bathroom_night",
    "crew-sb-fwd-cabin/bed": "crew_cabin_104_bed",
    "crew-sb-fwd-cabin/main": "crew_cabin_104_main",
    "crew-sb-fwd-cabin/night": "crew_cabin_104_night",
    "crew-sb-mid-cabin/bathroom-main": "crew_cabin_107_bathroom_main",
    "crew-sb-mid-cabin/bathroom-night": "crew_cabin_107_bathroom_night",
    "crew-sb-mid-cabin/bed": "crew_cabin_107_bed",
    "crew-sb-mid-cabin/main": "crew_cabin_107_main",
    "crew-sb-mid-cabin/night": "crew_cabin_107_night",
    "dayhead/ambient": "dayhead_163_ambient",
    "dayhead/main": "dayhead_163_main",
    "dutch-cabin/ambient": "lounge_guest_cabin_168_ambient",
    "dutch-cabin/bathroom-ambient": "guest_bathroom_169_ambient",
    "dutch-cabin/bathroom-main": "guest_bathroom_169_main",
    "dutch-cabin/main": "lounge_guest_cabin_168",
    "dutch-cabin/night": "lounge_guest_cabin_168_night",
    "dutch-cabin/sconces": "lounge_guest_cabin_168_scones",
    "engineers-office/main": "ships_office_141_main",
    "engineers-office/night": "ships_office_141_night",
    "french-cabin/ambient": "guest_cabin_166_ambient",
    "french-cabin/bathroom-ambient": "guest_bathroom_167_ambient",
    "french-cabin/bathroom-main": "guest_bathroom_167_main",
    "french-cabin/main": "guest_cabin_166_main",
    "french-cabin/night": "guest_cabin_166_night",
    "french-cabin/sconces": "guest_cabin_166_scones",
    "galley/main": "crew_mess_counter_132_galley_main",
    "galley/night": "crew_mess_counter_132_galley_night",
    "guest-corridor/ambient": "guest_corridor_aft_162_ambient",
    "guest-corridor/green-wall": "guest_corridor_aft_162_green_wall",
    "guest-corridor/main": "guest_corridor_aft_162_main",
    "guest-corridor/stairs": "guest_corridor_aft_162_stairs",
    "italian-cabin/ambient": "guest_cabin_164_ps_ambient",
    "italian-cabin/bathroom-ambient": "guest_bathroom_165_ambient",
    "italian-cabin/bathroom-main": "guest_bathroom_165_main",
    "italian-cabin/main": "guest_cabin_164_ps_main",
    "italian-cabin/night": "guest_cabin_164_ps_night",
    "italian-cabin/sconces": "guest_cabin_164_ps_scones",
    "laundry/main": "laundry_113_main",
    "main-cockpit/contour": "ext_contour_outside_light_main_aft_cockpit",
    "main-cockpit/main": "main_cockpit",
    "main-cockpit/overhead-central-lights": "ext_overhead_central_lights_main_cockpit",
    "main-cockpit/overhead-cl-lights": "ext_overhead_cl_lights_main_cockpit",
    "main-cockpit/overhead-cockpit-lights": "ext_overhead_cockpit_lights_main_cockpit",
    "main-cockpit/overhead-seats": "ext_overhead_seats_main_cockpit",
    "main-deckhouse/ambient": "main_salon_fwd_202_ambient",
    "main-deckhouse/bar": "main_salon_fwd_202_bar",
    "main-deckhouse/main": "main_salon_fwd_202_main",
    "main-deckhouse/night": "main_salon_fwd_202_night",
    "main-deckhouse/stairs-ps-fwd": "main_salon_fwd_202_stairs_ps_fwd",
    "mission-room/ambient": "mission_room_135_ambient",
    "mission-room/main": "mission_room_135_main",
    "mission-room/night": "mission_room_135_night",
    "owners-cabin/ambient": "owner_cabin_170_ambient",
    "owners-cabin/bathroom-ps-ambient": "owner_bathroom_ps_172_ambient",
    "owners-cabin/bathroom-ps-main": "owner_bathroom_ps_172_main",
    "owners-cabin/bathroom-ps-night": "owner_bathroom_ps_172_night",
    "owners-cabin/bathroom-sb-ambient": "owner_bathroom_stb_171_ambient",
    "owners-cabin/bathroom-sb-main": "owner_bathroom_stb_171_main",
    "owners-cabin/bathroom-sb-night": "owner_bathroom_stb_171_night",
    "owners-cabin/main": "owner_cabin_170_main",
    "owners-cabin/sconces": "owner_cabin_170_scones",
    "owners-cockpit/central-overhead-light": "ext_owners_central_overhead_light",
    "owners-cockpit/cockpit-outer-overhead-light": "ext_owners_cockpit_outer_overhead_light",
    "owners-cockpit/ps-strip-outside": "private_cockpit_ps_strip_outside",
    "owners-cockpit/strip-light-cockpit-steps": "private_cockpit_strip_light_cockpit_steps",
    "owners-deckhouse/ambient": "owner_private_salon_204_ambient",
    "owners-deckhouse/cockpit": "owner_private_salon_204_cockpit",
    "owners-deckhouse/main": "owner_private_salon_204_main",
    "owners-deckhouse/night": "owner_private_salon_204_night",
    "owners-deckhouse/table": "owner_private_salon_204_table",
    "owners-stairway/main": "owners_staircase_from_cabin_to_salon",
    "owners-stairway/sb-aft": "owners_stairs_stbd_aft",
    "polynesian-cabin/ambient": "guest_cabin_138_polynesian_ambient",
    "polynesian-cabin/bathroom-ambient": "guest_bathroom_139_ambient",
    "polynesian-cabin/bathroom-main": "guest_bathroom_139_main",
    "polynesian-cabin/main": "guest_cabin_138_polynesian_main",
    "polynesian-cabin/night": "guest_cabin_138_polynesian_night",
    "polynesian-cabin/sconces": "guest_cabin_138_polynesian_scones",
    "polynesian-corridor/main": "guest_staircase_polynesian_137_main",
    "racing-cockpit/outside-d": "racing_cockpit_outside_d",
    "racing-cockpit/step-lights-g": "racing_cockpit_step_lights_g",
    "rig/main-boom": "boomlight_main_mast",
    "rig/main-down-light": "main_rig_down_light",
    "rig/main-forward-light": "main_rig_forward_light",
    "rig/mizzen-down-lights": "mizzen_rig_down_lights",
    "rig/mizzen-forward-light": "mizzen_rig_forward_light",
    "storage/general-main": "storage_general_144_main",
    "storage/watersport-main": "watersport_storage_143_main",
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


def _find_service(
    domains: dict[str, Domain], domain_id: str, service_id: str
) -> Service | None:
    domain = domains.get(domain_id)
    return None if domain is None else domain.get_service(service_id)


class Hass:
    def __init__(self, client: HassClient) -> None:
        self._client = client
        self._domains: dict[str, Domain] | None = None
        self._domains_lock = asyncio.Lock()

    async def _service(self, domain_id: str, service_id: str) -> Service:
        # One lookup of Home Assistant's services per request, however many groups it
        # sets; read again when one is missing, as Home Assistant may have been starting.
        async with self._domains_lock:
            if (
                self._domains is None
                or _find_service(self._domains, domain_id, service_id) is None
            ):
                self._domains = await self._client.async_get_domains()
        service = _find_service(self._domains, domain_id, service_id)
        if service is None:
            raise LookupError(f"unable to find {domain_id}.{service_id} service")
        return service

    async def set_lighting_group(self, lighting_group: LightingGroup) -> None:
        self.validate_lighting_group_ids([lighting_group.id])
        entity_id = f"input_number.{_LIGHT_GROUP_IDS[lighting_group.id]}"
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


_HELPER_MIN, _HELPER_MAX = -100, 100
_COVER_MIN, _COVER_MAX = 0, 100


def _none_if_invalid(value: object, handler: ValidatorFunctionWrapHandler) -> object:
    """A state that does not fit, such as "unavailable", reads as no state."""
    try:
        return handler(value)
    except ValidationError:
        return None


_NoneIfInvalid = WrapValidator(_none_if_invalid)


class StateChanged(BaseModel):
    entity_id: str


class InputNumberChangedState(BaseModel):
    state: Annotated[float, Field(ge=_HELPER_MIN, le=_HELPER_MAX)]


class InputNumberChanged(StateChanged):
    old_state: Annotated[InputNumberChangedState | None, _NoneIfInvalid] = None
    new_state: Annotated[InputNumberChangedState | None, _NoneIfInvalid] = None

    @property
    def id(self) -> str | None:
        return hass_id_to_id(self.entity_id, "light_group")


class CoverChangeAttributes(BaseModel):
    current_position: Annotated[float, Field(ge=_COVER_MIN, le=_COVER_MAX)]


class CoverChangeState(BaseModel):
    state: Literal["open", "closed", "opening", "closing"]
    attributes: CoverChangeAttributes


class CoverChanged(StateChanged):
    old_state: Annotated[CoverChangeState | None, _NoneIfInvalid] = None
    new_state: Annotated[CoverChangeState | None, _NoneIfInvalid] = None

    @property
    def id(self) -> str | None:
        return hass_id_to_id(self.entity_id, "blinds")


def _group_message(change: InputNumberChanged) -> LightingGroup | None:
    if (group_id := change.id) is None or change.new_state is None:
        return None
    level = helper_value_to_level(change.new_state.state)
    if (
        change.old_state is not None
        and helper_value_to_level(change.old_state.state) == level
    ):
        return None
    return LightingGroup(id=group_id, room_id=id_to_room_id(group_id), level=level)


def _blind_message(change: CoverChanged) -> Blind | None:
    if (blind_id := change.id) is None or change.new_state is None:
        return None
    position = change.new_state.attributes.current_position
    if (
        change.old_state is not None
        and change.old_state.attributes.current_position == position
    ):
        return None
    return Blind(id=blind_id, room_id=id_to_room_id(blind_id), level=position / 100)


def message_for(event_data: object) -> LightingGroup | Blind | None:
    """The message to publish for a Home Assistant state change, or None to skip it.

    A change is published when the new state holds a value that differs from the old
    one; a missing or unavailable old state counts as different, so a value that comes
    back is published too.
    """
    try:
        entity_id = StateChanged.model_validate(event_data).entity_id
    except ValidationError:
        return None
    if entity_id.startswith("input_number."):
        return _group_message(InputNumberChanged.model_validate(event_data))
    if entity_id.startswith("cover."):
        return _blind_message(CoverChanged.model_validate(event_data))
    return None


def _log_send_error(sent: Future[None]) -> None:
    if sent.cancelled():
        return
    if (error := sent.exception()) is not None:
        logger.error("publishing a Home Assistant change failed", exc_info=error)


class HassControl:
    def __init__(self, hass: HassWsClient, data: Sink) -> None:
        self._hass = hass
        self._data = data

    def _publish(
        self, loop: asyncio.AbstractEventLoop, event_data: Mapping[str, object]
    ) -> None:
        try:
            message = message_for(event_data)
        except Exception:
            # One event must not stop the listener, and with it all control.
            logger.exception(
                "skipping a Home Assistant change of %s", event_data.get("entity_id")
            )
            return
        if message is not None:
            # _run is not on the loop's thread, so hand the send to the loop.
            sent = asyncio.run_coroutine_threadsafe(self._data.send(message), loop)
            sent.add_done_callback(_log_send_error)

    # _run is wrapped into run_in_executor to avoid blocking the event loop
    def _run(self, loop: asyncio.AbstractEventLoop) -> None:
        with self._hass.listen_events("state_changed") as events:
            # Values set while this process was not running never come as a change,
            # so publish the current state of every entity first. Subscribing before
            # reading them keeps a change in between: the client holds its event.
            try:
                states = self._hass.get_states()
            except Exception:
                # Without the current states the levels catch up with the next
                # changes; that must not stop the listener, and with it all control.
                logger.exception("reading Home Assistant's current states failed")
                states = ()
            for state in states:
                self._publish(
                    loop,
                    {
                        "entity_id": state.entity_id,
                        "old_state": None,
                        "new_state": state.model_dump(mode="json"),
                    },
                )
            for event in events:
                self._publish(loop, event.data)

    async def run(self) -> None:
        loop = asyncio.get_event_loop()
        await loop.run_in_executor(None, self._run, loop)
