"""A phone without cloud push, not connected to Home Assistant: its notifications wait for it (#49)."""

from __future__ import annotations

import asyncio
from datetime import timedelta
from types import SimpleNamespace
from typing import Any

import pytest
from homeassistant.core import HomeAssistant, ServiceCall
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import entity_registry as er
from homeassistant.util import dt as dt_util
from pytest_homeassistant_custom_component.common import MockConfigEntry, async_fire_time_changed

from custom_components.notify_hub.const import (
    CONF_PEOPLE,
    CONF_QUIET_ENABLED,
    CONF_QUIET_END,
    CONF_QUIET_START,
    CONF_SMS_SERVICE,
)

from .test_hub import ANNE, BEN, SMS, people, send, setup_hub, to


@pytest.fixture
def phone(hass: HomeAssistant, sent) -> dict[str, Any]:
    """Anne's phone only takes local push: its service raises while it is not connected."""
    state = {"connected": False, "tries": 0}

    async def notify(call: ServiceCall) -> None:
        state["tries"] += 1
        if not state["connected"]:
            raise HomeAssistantError("Device(s) with webhook id(s) abc not connected to local push notifications")
        sent.append((ANNE, dict(call.data)))

    hass.services.async_register("notify", "mobile_app_anne_phone", notify)
    return state


async def tick(hass: HomeAssistant, freezer, **delta: float) -> None:
    freezer.tick(timedelta(**(delta or {"seconds": 31})))
    async_fire_time_changed(hass)
    await hass.async_block_till_done()


async def test_waits_for_the_phone(hass: HomeAssistant, sent, phone, freezer, caplog) -> None:
    people(hass)
    entry = await setup_hub(hass)
    result = await send(hass, message="Window open", priority="alert")
    assert result["status"] == "offline" and result["people"] == []
    # Said once, without a traceback; the same notification again is a duplicate.
    assert caplog.text.count("is not connected to Home Assistant and has no cloud push") == 1
    assert "Traceback" not in caplog.text
    assert (await send(hass, message="Window open", priority="alert"))["status"] == "duplicate"
    await tick(hass, freezer)
    assert not to(sent, ANNE)
    phone["connected"] = True
    await tick(hass, freezer)
    assert [d["message"] for d in to(sent, ANNE)] == ["Window open"]
    row = entry.runtime_data.journal[1]
    assert row["status"] == "delivered" and row["people"] == ["Anne"] and "offline" not in row
    # Sent once.
    await tick(hass, freezer)
    assert len(to(sent, ANNE)) == 1


async def test_the_others_get_it_at_once(hass: HomeAssistant, sent, phone, freezer) -> None:
    people(hass, ben="home")
    entry = await setup_hub(hass)
    result = await send(hass, message="Window open", priority="alert")
    assert result["status"] == "delivered" and result["people"] == ["Ben"]
    phone["connected"] = True
    await tick(hass, freezer)
    assert len(to(sent, ANNE)) == 1 and len(to(sent, BEN)) == 1
    assert entry.runtime_data.journal[0]["people"] == ["Anne", "Ben"]


async def test_another_channel_reached_nothing_waits(hass: HomeAssistant, sent, phone) -> None:
    people(hass)
    entry = await setup_hub(hass, **{CONF_PEOPLE: {"person.anne": [ANNE, SMS]}})
    assert (await send(hass, message="Window open", priority="alert"))["status"] == "delivered"
    assert "offline" not in entry.runtime_data.journal[0]


async def test_resolved_meanwhile_is_not_sent(hass: HomeAssistant, sent, phone, freezer) -> None:
    people(hass)
    await setup_hub(hass)
    await send(hass, message="Door open", priority="alert", tag="door")
    await hass.services.async_call("notify_hub", "resolve", {"tag": "door"}, blocking=True)
    phone["connected"] = True
    await tick(hass, freezer)
    assert not to(sent, ANNE)


async def test_critical_escalates_meanwhile(hass: HomeAssistant, sent, phone, freezer) -> None:
    people(hass)
    entry = await setup_hub(hass, **{CONF_PEOPLE: {"person.anne": [ANNE]}, CONF_SMS_SERVICE: SMS})
    assert (await send(hass, message="Leak!", priority="critical"))["status"] == "pending"
    await tick(hass, freezer, minutes=6)
    await tick(hass, freezer, minutes=6)
    assert len(to(sent, SMS)) == 1
    phone["connected"] = True
    await tick(hass, freezer)
    assert to(sent, ANNE)[0]["data"]["push"]["interruption-level"] == "critical"
    assert entry.runtime_data.journal[0]["status"] == "pending"


async def test_not_during_the_quiet_hours(hass: HomeAssistant, sent, phone, freezer) -> None:
    freezer.move_to(dt_util.as_utc(dt_util.now().replace(hour=21, minute=50)))
    people(hass)
    await setup_hub(hass, **{CONF_QUIET_ENABLED: True, CONF_QUIET_START: "22:00", CONF_QUIET_END: "07:00"})
    assert (await send(hass, message="Window open", priority="alert"))["status"] == "offline"
    phone["connected"] = True
    await tick(hass, freezer, minutes=20)
    assert not to(sent, ANNE)
    await tick(hass, freezer, hours=9)
    assert len(to(sent, ANNE)) == 1


async def test_given_up_after_a_day(hass: HomeAssistant, sent, phone, freezer) -> None:
    people(hass)
    entry = await setup_hub(hass)
    await send(hass, message="Window open", priority="alert")
    await tick(hass, freezer, hours=25)
    assert entry.runtime_data.journal[0]["status"] == "failed"
    phone["connected"] = True
    await tick(hass, freezer)
    assert not to(sent, ANNE)


async def test_no_call_while_home_assistant_has_no_connection(hass: HomeAssistant, sent, phone, freezer) -> None:
    """The mobile app integration's own data say whether the phone is connected: no try every 30 seconds."""
    channels: dict[str, Any] = {}
    hass.data["mobile_app"] = {
        "notify": SimpleNamespace(registered_targets={"mobile_app_anne_phone": "abc"}),
        "push_channel": channels,
        "config_entries": {"abc": SimpleNamespace(data={"app_data": {}})},
    }
    people(hass)
    await setup_hub(hass)
    await send(hass, message="Window open", priority="alert")
    assert phone["tries"] == 1
    await tick(hass, freezer)
    assert phone["tries"] == 1
    channels["abc"] = object()
    phone["connected"] = True
    await tick(hass, freezer)
    assert phone["tries"] == 2 and len(to(sent, ANNE)) == 1


async def test_another_error_still_fails(hass: HomeAssistant, sent, caplog) -> None:
    async def broken(call: ServiceCall) -> None:
        raise ValueError("boom")

    hass.services.async_register("notify", "mobile_app_anne_phone", broken)
    people(hass)
    await setup_hub(hass)
    assert (await send(hass, message="Window open", priority="alert"))["status"] == "failed"
    assert "could not send through notify.mobile_app_anne_phone" in caplog.text


async def test_the_phones_notify_entity(hass: HomeAssistant, sent, freezer, caplog) -> None:
    """The channel can be the phone's notify entity: the same error, by its translation key."""
    app = MockConfigEntry(domain="mobile_app", data={"webhook_id": "abc", "app_data": {}})
    app.add_to_hass(hass)
    entity = er.async_get(hass).async_get_or_create(
        "notify", "mobile_app", "x", suggested_object_id="poco", config_entry=app
    )
    channels: dict[str, Any] = {}
    hass.data["mobile_app"] = {"push_channel": channels}
    people(hass)
    entry = await setup_hub(hass, **{CONF_PEOPLE: {"person.anne": [entity.entity_id]}})
    hass.states.async_set(entity.entity_id, "unknown")
    got: list[str] = []
    key = "device_not_connected_for_local_push_notifications"

    async def send_message(call: ServiceCall) -> None:
        if not channels:
            raise HomeAssistantError(translation_domain="mobile_app", translation_key=key)
        got.append(call.data["message"])

    hass.services.async_register("notify", "send_message", send_message)
    assert (await send(hass, message="Window open", priority="alert"))["status"] == "offline"
    assert (await send(hass, message="Leak!", priority="critical"))["status"] == "pending"
    assert "Traceback" not in caplog.text
    await tick(hass, freezer)
    assert not got
    channels["abc"] = object()
    await tick(hass, freezer)
    assert got == ["Window open", "Leak!"]
    assert entry.runtime_data.journal[1]["status"] == "delivered"
    # Another error of the entity (the cloud's rate limit) is still a failure.
    key = "rate_limit_exceeded_sending_notification"
    channels.clear()
    assert (await send(hass, message="Door open", priority="alert"))["status"] == "failed"


async def test_a_slow_phone_gets_it_once(hass: HomeAssistant, sent, phone) -> None:
    people(hass)
    entry = await setup_hub(hass)
    await send(hass, message="Window open", priority="alert")
    gate = asyncio.Event()
    calls: list[str] = []

    async def slow(call: ServiceCall) -> None:
        calls.append(call.data["message"])
        await gate.wait()

    hass.services.async_register("notify", "mobile_app_anne_phone", slow)
    hub = entry.runtime_data
    first = asyncio.ensure_future(hub._release_offline(dt_util.utcnow()))
    await asyncio.sleep(0.01)
    assert await hub._release_offline(dt_util.utcnow()) is False
    gate.set()
    assert await first is True
    assert calls == ["Window open"]


async def test_acknowledged_during_the_send(hass: HomeAssistant, sent, freezer) -> None:
    people(hass, ben="home")
    entry = await setup_hub(hass)
    connected = False
    bens: list[str] = []

    async def anne(call: ServiceCall) -> None:
        if not connected:
            raise HomeAssistantError("not connected")
        if call.data["message"] == "Leak!":
            await entry.runtime_data.async_acknowledge()

    async def ben(call: ServiceCall) -> None:
        if not connected:
            raise HomeAssistantError("not connected")
        bens.append(call.data["message"])

    hass.services.async_register("notify", "mobile_app_anne_phone", anne)
    hass.services.async_register("notify", "mobile_app_ben_phone", ben)
    await send(hass, message="Leak!", priority="critical")
    connected = True
    await tick(hass, freezer)
    assert "Leak!" not in bens
