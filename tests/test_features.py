"""The extras: remind me later, buttons, images, tags, resolve_when, bursts, voice, per-person quiet hours, escalation
in steps, languages, events, statistics, inbox, away mode switch and device triggers."""

from __future__ import annotations

import asyncio
import os
from datetime import timedelta
from pathlib import Path
from typing import Any
from unittest.mock import patch

import pytest
from homeassistant.core import Context, HomeAssistant, ServiceCall
from homeassistant.exceptions import Unauthorized
from homeassistant.helpers import device_registry as dr
from homeassistant.setup import async_setup_component
from homeassistant.util import dt as dt_util
from pytest_homeassistant_custom_component.common import async_capture_events, async_fire_time_changed

from custom_components.notify_hub import device_trigger
from custom_components.notify_hub.const import (
    CONF_BURST_COUNT,
    CONF_DND,
    CONF_ESCALATION_POLICIES,
    CONF_ESCALATION_STEPS,
    CONF_LANGUAGES,
    CONF_ON_CALL_CALENDAR,
    CONF_PERSON_QUIET,
    CONF_SPEAKERS,
    CONF_TTS_ENGINE,
    DO_ACTION,
    DOMAIN,
    EVENT_ACTION,
    SNOOZE_ACTION,
)
from custom_components.notify_hub.websocket import _hub as hub_of

from .test_hub import ANNE, BEN, SMS, people, send, setup_hub, to


async def tick(hass: HomeAssistant, freezer, minutes: float) -> None:
    freezer.tick(timedelta(minutes=minutes))
    async_fire_time_changed(hass)
    await hass.async_block_till_done()


def record(hass: HomeAssistant, domain: str, service: str) -> list[dict[str, Any]]:
    calls: list[dict[str, Any]] = []

    async def handle(call: ServiceCall) -> None:
        calls.append(dict(call.data))

    hass.services.async_register(domain, service, handle)
    return calls


async def test_snooze_from_the_phone(hass: HomeAssistant, sent, freezer) -> None:
    people(hass)
    await setup_hub(hass)
    events = async_capture_events(hass, f"{DOMAIN}_snoozed")
    result = await send(hass, message="Leak!", priority="critical")
    buttons = to(sent, ANNE)[0]["data"]["actions"]
    assert [b["action"] for b in buttons] == [f"NOTIFY_HUB_ACK_{result['id']}", f"{SNOOZE_ACTION}_{result['id']}"]
    hass.bus.async_fire(EVENT_ACTION, {"action": f"{SNOOZE_ACTION}_{result['id']}"})
    await hass.async_block_till_done()
    entry = hub_of(hass).journal[0]
    assert entry["status"] == "snoozed" and events
    # No escalation while snoozed; back after 30 min, pending again.
    await tick(hass, freezer, 10)
    assert len([d for d in to(sent, ANNE) if d["message"] == "Leak!"]) == 1
    await tick(hass, freezer, 21)
    assert entry["status"] == "pending" and len([d for d in to(sent, ANNE) if d["message"] == "Leak!"]) == 2


async def test_alerts_get_a_snooze_button(hass: HomeAssistant, sent) -> None:
    people(hass)
    await setup_hub(hass)
    await send(hass, message="Door open", priority="alert")
    assert to(sent, ANNE)[0]["data"]["actions"][0]["action"].startswith(SNOOZE_ACTION)
    await send(hass, message="Hello", priority="info")
    assert "actions" not in to(sent, ANNE)[1]["data"]


async def test_buttons_run_their_action(hass: HomeAssistant, sent) -> None:
    people(hass)
    await setup_hub(hass)
    opened = record(hass, "script", "open_gate")
    events = async_capture_events(hass, f"{DOMAIN}_action")
    result = await send(
        hass,
        message="Someone at the gate",
        priority="critical",
        actions=[{"title": "Open", "action": "script.open_gate", "data": {"who": "x"}}, {"title": "See", "uri": "/x"}],
    )
    buttons = to(sent, ANNE)[0]["data"]["actions"]
    assert [b["title"] for b in buttons] == ["Acknowledge", "Open", "See"]
    assert buttons[2] == {"action": "URI", "title": "See", "uri": "/x"}
    hass.bus.async_fire(EVENT_ACTION, {"action": f"{DO_ACTION}_{result['id']}_0"})
    await hass.async_block_till_done()
    entry = hub_of(hass).journal[0]
    assert opened == [{"who": "x"}] and entry["answer"]["title"] == "Open" and entry["status"] == "acknowledged"
    assert events[0].data["button"] == "Open"
    assert any(d["message"] == "clear_notification" for d in to(sent, ANNE))


async def test_resolve_when(hass: HomeAssistant, sent, freezer) -> None:
    people(hass)
    await setup_hub(hass, **{"sms_service": SMS})
    hass.states.async_set("binary_sensor.garage", "on")
    result = await send(
        hass, message="Garage open", priority="critical", resolve_when={"entity_id": "binary_sensor.garage"}
    )
    hass.states.async_set("binary_sensor.garage", "off")
    await hass.async_block_till_done()
    entry = hub_of(hass).journal[0]
    assert entry["id"] == result["id"] and entry["status"] == "resolved"
    assert any(d["message"] == "clear_notification" for d in to(sent, ANNE))
    await tick(hass, freezer, 20)
    assert not to(sent, SMS)
    # Already true: not sent at all.
    before = len(sent)
    result = await send(hass, message="Garage open", priority="alert", resolve_when="binary_sensor.garage")
    assert result["status"] == "resolved" and len(sent) == before


async def test_tag_replaces(hass: HomeAssistant, sent) -> None:
    people(hass)
    await setup_hub(hass)
    first = await send(hass, message="Washing 10%", tag="wash", priority="digest")
    second = await send(hass, message="Washing 50%", tag="wash", priority="digest")
    journal = hub_of(hass).journal
    assert journal[1]["id"] == first["id"] and journal[1]["status"] == "resolved"
    assert journal[1]["replaced_by"] == second["id"] and journal[0]["status"] == "grouped"
    await send(hass, message="Done", tag="wash")
    assert to(sent, ANNE)[0]["data"]["tag"] == "wash"


async def test_camera_snapshot(hass: HomeAssistant, sent, hass_client, hass_client_no_auth) -> None:
    people(hass)
    assert await async_setup_component(hass, "http", {})
    await setup_hub(hass)
    with patch("custom_components.notify_hub.features.camera_picture", return_value=b"jpeg-bytes") as get:
        await send(hass, message="Ring", camera="camera.door")
    entry = hub_of(hass).journal[0]
    assert get.call_args.args[1] == "camera.door"
    assert entry["image"] == f"/api/notify_hub/image/{entry['id']}.jpg"
    assert to(sent, ANNE)[0]["data"]["image"] == entry["image"]
    # Not under www/: served to signed-in users only.
    assert not Path(hass.config.path("www")).exists() or not any(Path(hass.config.path("www")).rglob("*.jpg"))
    client = await hass_client()
    response = await client.get(entry["image"])
    assert response.status == 200 and await response.read() == b"jpeg-bytes"
    assert (await client.get("/api/notify_hub/image/../secrets.yaml")).status == 404
    anonymous = await hass_client_no_auth()
    assert (await anonymous.get(entry["image"])).status == 401
    # Gone with its journal entry.
    hub_of(hass).forget_images([entry])
    await hass.async_block_till_done()
    assert (await client.get(entry["image"])).status == 404


async def test_camera_without_picture(hass: HomeAssistant, sent) -> None:
    people(hass)
    await setup_hub(hass)
    with patch("custom_components.notify_hub.features.camera_picture", side_effect=RuntimeError):
        await send(hass, message="Ring", camera="camera.door")
    assert hub_of(hass).journal[0]["image"] == "/api/camera_proxy/camera.door"


async def test_bursts_are_summed_up(hass: HomeAssistant, sent, freezer) -> None:
    people(hass)
    await setup_hub(hass, **{CONF_BURST_COUNT: 3})
    for i in range(6):
        await send(hass, message=f"Motion {i}", source="Frigate")
    assert len(to(sent, ANNE)) == 3
    assert [e["status"] for e in hub_of(hass).journal[:3]] == ["burst"] * 3
    await tick(hass, freezer, 6)
    assert to(sent, ANNE)[-1]["message"] == "3 more notifications from Frigate"


async def test_critical_never_in_a_burst(hass: HomeAssistant, sent) -> None:
    people(hass)
    await setup_hub(hass, **{CONF_BURST_COUNT: 1})
    await send(hass, message="a", source="Smoke")
    result = await send(hass, message="b", source="Smoke", priority="critical")
    assert result["status"] == "pending"


async def test_voice_announcements(hass: HomeAssistant, sent) -> None:
    people(hass)
    spoken = record(hass, "tts", "speak")
    announced = record(hass, "assist_satellite", "announce")
    hass.states.async_set("binary_sensor.kitchen", "on")
    hass.states.async_set("binary_sensor.bedroom", "off")
    await setup_hub(
        hass,
        **{
            CONF_TTS_ENGINE: "tts.cloud",
            CONF_SPEAKERS: [
                {"speaker": "media_player.kitchen", "presence": "binary_sensor.kitchen"},
                {"speaker": "media_player.bedroom", "presence": "binary_sensor.bedroom"},
                {"speaker": "assist_satellite.hall"},
            ],
        },
    )
    await send(hass, message="Smoke", title="Kitchen", priority="critical")
    await hass.async_block_till_done()
    assert [c["media_player_entity_id"] for c in spoken] == ["media_player.kitchen"]
    assert spoken[0]["message"] == "Kitchen. Smoke" and announced[0]["entity_id"] == "assist_satellite.hall"
    await send(hass, message="Hello")
    await send(hass, message="Hello there", speak=False, priority="critical")
    await hass.async_block_till_done()
    assert len(spoken) == 1


async def test_person_quiet_hours(hass: HomeAssistant, sent) -> None:
    people(hass, ben="home")
    hass.states.async_set("input_boolean.ben_dnd", "on")
    await setup_hub(hass, **{CONF_DND: {"person.ben": "input_boolean.ben_dnd"}})
    await send(hass, message="Dinner", priority="alert")
    entry = hub_of(hass).journal[0]
    assert to(sent, ANNE) and not to(sent, BEN) and entry["later"] == ["person.ben"]
    hass.states.async_set("input_boolean.ben_dnd", "off")
    await hub_of(hass)._async_tick()
    assert to(sent, BEN) and "later" not in entry and entry["status"] == "delivered"
    # A critical one goes through.
    hass.states.async_set("input_boolean.ben_dnd", "on")
    await send(hass, message="Fire", priority="critical")
    assert to(sent, BEN)[-1]["message"] == "Fire"


async def test_person_quiet_window(hass: HomeAssistant, sent) -> None:
    people(hass, ben="home")
    await setup_hub(hass, **{CONF_PERSON_QUIET: {"person.ben": {"start": "00:00", "end": "23:59"}}})
    result = await send(hass, message="Dinner", priority="info")
    assert result["people"] == ["Anne"]


async def test_escalation_steps_and_on_call(hass: HomeAssistant, sent, freezer) -> None:
    people(hass)
    hass.states.async_set("calendar.on_call", "on", {"message": "On call: Ben"})
    events = async_capture_events(hass, f"{DOMAIN}_escalated")
    await setup_hub(
        hass,
        **{
            CONF_ON_CALL_CALENDAR: "calendar.on_call",
            CONF_ESCALATION_STEPS: [{"after": 2, "on_call": True}, {"after": 3, "channels": [SMS]}],
        },
    )
    await send(hass, message="Leak!", priority="critical", people=["person.anne"])
    assert not to(sent, BEN)
    await tick(hass, freezer, 2.5)
    assert to(sent, BEN) and not to(sent, SMS)
    await tick(hass, freezer, 3.5)
    assert to(sent, SMS) and [e.data["stage"] for e in events] == [1, 2]


POLICIES = {
    "household": [{"after": 2}, {"after": 5, "channels": [SMS]}],
    "server": [{"after": 5, "people": ["person.ben"]}],
}


async def test_two_policies_at_the_same_time(hass: HomeAssistant, sent, freezer) -> None:
    """Each pending notification follows its own steps."""
    people(hass)
    await setup_hub(hass, **{CONF_ESCALATION_POLICIES: POLICIES})
    anne = ["person.anne"]
    await send(hass, message="Leak", priority="critical", people=anne, policy="household")
    await send(hass, message="Disk", priority="critical", people=anne, policy="server")
    await tick(hass, freezer, 2.5)
    assert [d["message"] for d in to(sent, BEN)] == ["Leak"] and not to(sent, SMS)
    await tick(hass, freezer, 3)
    assert [d["message"] for d in to(sent, BEN)] == ["Leak", "Disk"]
    await tick(hass, freezer, 3)
    assert [d["message"] for d in to(sent, SMS)] == ["Leak"]
    disk, leak = hub_of(hass).journal
    assert (disk["policy"], leak["policy"]) == ("server", "household")
    assert disk["status"] == leak["status"] == "pending" and "next" not in disk and "next" not in leak


@pytest.mark.parametrize("options", [{}, {CONF_ESCALATION_POLICIES: POLICIES}])
@pytest.mark.parametrize("during", ["Leak", "Smoke"])
async def test_acknowledged_while_escalating(hass: HomeAssistant, sent, freezer, options, during) -> None:
    """Acknowledged while another one, or itself, is sent again: it stays so and leaves the phones."""
    people(hass)
    await setup_hub(hass, **options)
    extra = {"policy": "household"} if options else {}
    leak = await send(hass, message="Leak", priority="critical", people=["person.anne"], **extra)
    await send(hass, message="Smoke", priority="critical", people=["person.anne"], **extra)
    received: list[str] = []

    async def ben(call: ServiceCall) -> None:
        received.append(call.data["message"])
        if call.data["message"] == during and received.count(during) == 1:
            await hub_of(hass).async_acknowledge(leak["id"], "Ben")

    hass.services.async_register("notify", "mobile_app_ben_phone", ben)
    await tick(hass, freezer, 2.5 if options else 5.5)
    smoke, entry = hub_of(hass).journal
    assert entry["status"] == "acknowledged" and "next" not in entry and smoke["status"] == "pending"
    assert received.count("Leak") == (during == "Leak") and received[-1] != "Leak"
    await tick(hass, freezer, 6)
    assert entry["status"] == "acknowledged" and [d["message"] for d in to(sent, SMS)] == (["Smoke"] if options else [])


async def test_acknowledged_during_the_first_alert(hass: HomeAssistant, sent, freezer) -> None:
    """The first person acknowledges while the next one is sent to: no escalation, off every phone."""
    people(hass)
    await setup_hub(hass, **{"sms_service": SMS})
    received: list[str] = []

    async def anne(call: ServiceCall) -> None:
        if call.data["message"] == "Leak":
            action = call.data["data"]["actions"][0]["action"]
            hass.bus.async_fire(EVENT_ACTION, {"action": action})
            await asyncio.sleep(0)

    async def ben(call: ServiceCall) -> None:
        received.append(call.data["message"])

    hass.services.async_register("notify", "mobile_app_anne_phone", anne)
    hass.services.async_register("notify", "mobile_app_ben_phone", ben)
    events = async_capture_events(hass, f"{DOMAIN}_notification")
    await send(hass, message="Leak", priority="critical", tag="leak")
    await hass.async_block_till_done()
    journal = hub_of(hass).journal
    assert len(journal) == len(events) == 1 and journal[0]["status"] == "acknowledged"
    assert received[-1] == "clear_notification"
    await tick(hass, freezer, 6)
    await tick(hass, freezer, 6)
    assert received.count("Leak") <= 1 and not to(sent, SMS)


async def test_critical_replaced_by_its_tag(hass: HomeAssistant, sent) -> None:
    """A critical one replaces the previous one with its tag, not itself."""
    people(hass)
    await setup_hub(hass)
    await send(hass, message="Leak 1", priority="critical", tag="leak")
    await send(hass, message="Leak 2", priority="critical", tag="leak")
    assert [(e["message"], e["status"]) for e in hub_of(hass).journal] == [
        ("Leak 2", "pending"),
        ("Leak 1", "resolved"),
    ]


async def test_critical_said_aloud_once(hass: HomeAssistant, sent, freezer) -> None:
    people(hass)
    spoken = record(hass, "assist_satellite", "announce")
    await setup_hub(hass, **{CONF_SPEAKERS: [{"speaker": "assist_satellite.hall"}]})
    await send(hass, message="Leak", priority="critical")
    await tick(hass, freezer, 5.5)
    assert len(spoken) == 1


async def test_critical_without_anyone(hass: HomeAssistant, sent) -> None:
    await setup_hub(hass)
    result = await send(hass, message="Leak", priority="critical")
    assert result["status"] == "nobody" and [e["status"] for e in hub_of(hass).journal] == ["nobody"]


async def test_acknowledged_while_coming_back(hass: HomeAssistant, sent, freezer) -> None:
    """The same when a snoozed one is sent again."""
    people(hass)
    await setup_hub(hass)
    result = await send(hass, message="Leak", priority="critical")
    await hass.services.async_call(DOMAIN, "snooze", {"id": result["id"], "minutes": 5}, blocking=True)

    async def anne(call: ServiceCall) -> None:
        if call.data["message"] == "Leak":
            await hub_of(hass).async_acknowledge(result["id"], "Anne")

    hass.services.async_register("notify", "mobile_app_anne_phone", anne)
    await tick(hass, freezer, 5.5)
    entry = hub_of(hass).journal[0]
    assert entry["status"] == "acknowledged" and "next" not in entry


@pytest.mark.parametrize(
    ("policy", "followed"), [(" household ", "household"), ("", None), (None, None), (["household"], None), (5, None)]
)
async def test_a_wrong_policy_never_stops_a_critical(hass: HomeAssistant, sent, policy, followed) -> None:
    people(hass)
    await setup_hub(hass, **{CONF_ESCALATION_POLICIES: POLICIES})
    result = await send(hass, message="Leak", priority="critical", policy=policy)
    assert result["status"] == "pending" and to(sent, ANNE)
    assert hub_of(hass).journal[0].get("policy") == followed


@pytest.mark.parametrize("policy", [None, "typo"])
async def test_default_escalation_beside_policies(hass: HomeAssistant, sent, freezer, caplog, policy) -> None:
    """Without a policy, or with one that does not exist: the hub's own escalation, and a warning for the latter."""
    people(hass)
    await setup_hub(hass, **{CONF_ESCALATION_POLICIES: POLICIES, "escalation_minutes": [5, 10], "sms_service": SMS})
    extra = {"policy": policy} if policy else {}
    result = await send(hass, message="Leak", priority="critical", people=["person.anne"], **extra)
    assert result["status"] == "pending" and "policy" not in hub_of(hass).journal[0]
    assert ("no escalation policy named typo" in caplog.text) is (policy == "typo")
    await tick(hass, freezer, 3)
    assert not to(sent, BEN)
    await tick(hass, freezer, 3)
    assert to(sent, BEN) and not to(sent, SMS)
    await tick(hass, freezer, 6)
    assert to(sent, SMS)


async def test_policy_ignored_unless_critical(hass: HomeAssistant, sent, caplog) -> None:
    people(hass)
    await setup_hub(hass, **{CONF_ESCALATION_POLICIES: POLICIES})
    await send(hass, message="Door", priority="alert", policy="typo")
    assert "policy" not in hub_of(hass).journal[0] and "policy named" not in caplog.text


async def test_snoozed_notification_keeps_its_policy(hass: HomeAssistant, sent, freezer) -> None:
    people(hass)
    await setup_hub(hass, **{CONF_ESCALATION_POLICIES: POLICIES})
    result = await send(hass, message="Leak", priority="critical", people=["person.anne"], policy="household")
    await tick(hass, freezer, 2.5)
    await hass.services.async_call(DOMAIN, "snooze", {"id": result["id"], "minutes": 10}, blocking=True)
    sent.clear()
    await tick(hass, freezer, 10.5)
    entry = hub_of(hass).journal[0]
    assert entry["status"] == "pending" and entry["stage"] == 0
    # Its first step again, 2 min later (5 min for the hub's own escalation).
    await tick(hass, freezer, 2.5)
    assert entry["stage"] == 1 and not to(sent, SMS)
    await tick(hass, freezer, 5.5)
    assert to(sent, SMS)


async def test_policy_removed_while_pending(hass: HomeAssistant, sent, freezer) -> None:
    """The notification goes on with the hub's own escalation."""
    people(hass)
    entry = await setup_hub(hass, **{CONF_ESCALATION_POLICIES: POLICIES})
    await send(hass, message="Leak", priority="critical", people=["person.anne"], policy="household")
    hass.config_entries.async_update_entry(entry, options={**entry.options, CONF_ESCALATION_POLICIES: {}})
    await tick(hass, freezer, 2.5)
    assert to(sent, BEN)


async def test_policy_through_the_notify_service(hass: HomeAssistant, sent) -> None:
    people(hass)
    await setup_hub(hass, **{CONF_ESCALATION_POLICIES: POLICIES})
    data = {"message": "Leak", "data": {"priority": "critical", "policy": "household"}}
    await hass.services.async_call("notify", "notify_hub", data, blocking=True)
    assert hub_of(hass).journal[0]["policy"] == "household"
    assert "policy" not in to(sent, ANNE)[0]["data"]


async def test_language_per_person(hass: HomeAssistant, sent) -> None:
    people(hass, ben="home")
    await setup_hub(hass, **{CONF_LANGUAGES: {"person.ben": "fr"}})
    await send(
        hass,
        message="Leak!",
        priority="critical",
        translations={"fr": {"title": "Fuite", "message": "Fuite !"}},
    )
    assert to(sent, ANNE)[0]["message"] == "Leak!"
    ben = to(sent, BEN)[0]
    assert (ben["title"], ben["message"]) == ("Fuite", "Fuite !")
    assert ben["data"]["actions"][0]["title"] == "Acquitter"


async def test_stats_and_inbox(hass: HomeAssistant, sent, hass_ws_client, hass_admin_user) -> None:
    people(hass)
    hass.states.async_set(
        "person.anne", "home", {"friendly_name": "Anne", "user_id": hass_admin_user.id, "device_trackers": []}
    )
    await setup_hub(hass)
    for i in range(3):
        await send(hass, message=f"m{i}", source="Frigate")
    result = await send(hass, message="Leak!", priority="critical")
    await hass.services.async_call(DOMAIN, "acknowledge", {"id": result["id"]}, blocking=True)
    client = await hass_ws_client(hass)
    await client.send_json_auto_id({"type": f"{DOMAIN}/stats", "days": 7})
    stats = (await client.receive_json())["result"]
    assert stats["total"] == 4 and stats["critical"] == 1 and stats["ack_rate"] == 100
    assert stats["sources"][0]["name"] == "Frigate" and stats["sources"][0]["count"] == 3
    await client.send_json_auto_id({"type": f"{DOMAIN}/mine"})
    mine = (await client.receive_json())["result"]
    assert mine["inbox"]["unread"] == 4 and mine["inbox"]["items"][0]["message"] == "Leak!"
    await client.send_json_auto_id({"type": f"{DOMAIN}/mine/read"})
    assert (await client.receive_json())["result"]["inbox"]["unread"] == 0


async def test_snooze_resolve_and_press_from_the_panel(hass: HomeAssistant, sent, hass_ws_client) -> None:
    people(hass)
    await setup_hub(hass)
    ran = record(hass, "script", "go")
    first = await send(hass, message="a", priority="critical")
    second = await send(hass, message="b", priority="alert", actions=[{"title": "Go", "action": "script.go"}])
    client = await hass_ws_client(hass)
    await client.send_json_auto_id({"type": f"{DOMAIN}/snooze", "entry": first["id"], "minutes": 5})
    assert (await client.receive_json())["result"] == {"snoozed": True}
    await client.send_json_auto_id({"type": f"{DOMAIN}/press", "entry": second["id"], "index": 0})
    assert (await client.receive_json())["result"] == {"pressed": True}
    await hass.async_block_till_done()
    assert ran
    await client.send_json_auto_id({"type": f"{DOMAIN}/resolve", "entry": first["id"]})
    assert (await client.receive_json())["result"] == {"resolved": 1}


async def test_services_snooze_and_resolve(hass: HomeAssistant, sent) -> None:
    people(hass)
    await setup_hub(hass)
    result = await send(hass, message="x", priority="alert")
    response = await hass.services.async_call(
        DOMAIN, "snooze", {"id": result["id"], "minutes": 10}, blocking=True, return_response=True
    )
    assert response == {"snoozed": True}
    response = await hass.services.async_call(
        DOMAIN, "resolve", {"id": result["id"]}, blocking=True, return_response=True
    )
    assert response == {"resolved": 1}


async def test_away_mode_switch(hass: HomeAssistant, sent) -> None:
    people(hass)
    entry = await setup_hub(hass)
    await hass.services.async_call("switch", "turn_on", {"entity_id": "switch.notify_hub_away_mode"}, blocking=True)
    assert entry.options["away_mode"] is True
    assert hass.states.get("switch.notify_hub_away_mode").state == "on"


async def test_device_triggers(hass: HomeAssistant, sent) -> None:
    people(hass)
    entry = await setup_hub(hass)
    device = dr.async_entries_for_config_entry(dr.async_get(hass), entry.entry_id)[0]
    triggers = await device_trigger.async_get_triggers(hass, device.id)
    assert {t["type"] for t in triggers} == {"acknowledged", "snoozed", "resolved", "escalated", "action"}


async def test_snoozed_alert_waits_for_the_end_of_the_quiet_hours(hass: HomeAssistant, sent, freezer) -> None:
    people(hass)
    freezer.move_to(dt_util.as_utc(dt_util.now().replace(hour=21, minute=50)))
    await setup_hub(hass, quiet_enabled=True, quiet_start="22:00", quiet_end="07:00")
    result = await send(hass, message="Freezer ajar", priority="alert")
    await hass.services.async_call(DOMAIN, "snooze", {"id": result["id"]}, blocking=True)
    await tick(hass, freezer, 31)
    entry = hub_of(hass).journal[0]
    assert entry["status"] == "held" and entry["requested"] == ["person.anne"]
    assert len([d for d in to(sent, ANNE) if d["message"] == "Freezer ajar"]) == 1


async def test_a_burst_over_is_not_joined(hass: HomeAssistant, sent, freezer) -> None:
    people(hass)
    await setup_hub(hass, **{CONF_BURST_COUNT: 2, "burst_minutes": 5})
    for i in range(3):
        await send(hass, message=f"m{i}", source="Frigate")
    await tick(hass, freezer, 6)
    result = await send(hass, message="later", source="Frigate")
    assert result["status"] == "delivered"


async def test_sms_step_only_sends_the_sms(hass: HomeAssistant, sent, freezer) -> None:
    people(hass)
    await setup_hub(hass, **{CONF_ESCALATION_STEPS: [{"after": 2, "channels": [SMS]}]})
    await send(hass, message="Leak!", priority="critical", people=["person.anne"])
    await tick(hass, freezer, 2.5)
    assert to(sent, SMS) and not to(sent, BEN)


async def test_private_notifications_are_not_announced(hass: HomeAssistant, sent) -> None:
    people(hass)
    spoken = record(hass, "tts", "speak")
    await setup_hub(hass, **{CONF_TTS_ENGINE: "tts.cloud", CONF_SPEAKERS: [{"speaker": "media_player.kitchen"}]})
    await send(hass, message="For Anne", priority="critical", people=["person.anne"])
    await hass.async_block_till_done()
    assert not spoken
    await send(hass, message="For Anne, aloud", priority="critical", people=["person.anne"], speak=True)
    await hass.async_block_till_done()
    assert len(spoken) == 1


async def test_buttons_with_an_action_need_an_admin(hass: HomeAssistant, sent, hass_read_only_user) -> None:
    people(hass)
    await setup_hub(hass)
    data = {"message": "x", "actions": [{"title": "Go", "action": "script.go"}]}
    with pytest.raises(Unauthorized):
        await hass.services.async_call(
            DOMAIN, "send", data, blocking=True, context=Context(user_id=hass_read_only_user.id)
        )
    # A link is fine.
    data["actions"] = [{"title": "See", "uri": "/x"}]
    await hass.services.async_call(DOMAIN, "send", data, blocking=True, context=Context(user_id=hass_read_only_user.id))


async def test_resolved_after_sending_still_counts_as_sent(hass: HomeAssistant, sent) -> None:
    people(hass)
    await setup_hub(hass)
    hass.states.async_set("binary_sensor.door", "on")
    await send(hass, message="Door open", resolve_when="binary_sensor.door")
    hass.states.async_set("binary_sensor.door", "off")
    await hass.async_block_till_done()
    assert hub_of(hass).journal[0]["status"] == "resolved"
    assert hass.states.get("sensor.notify_hub_sent_today").state == "1"


async def test_orphan_snapshots_are_swept(hass: HomeAssistant, sent) -> None:
    people(hass)
    entry = await setup_hub(hass)
    hub = hub_of(hass)
    with patch("custom_components.notify_hub.features.camera_picture", return_value=b"jpeg"):
        await send(hass, message="Ring", camera="camera.door")
    kept = hub.journal[0]["id"]
    folder = Path(hass.config.path(".storage", "notify_hub_images"))
    old, fresh = folder / "aaaaaaaaaaaa.jpg", folder / "bbbbbbbbbbbb.jpg"

    def make() -> None:
        old.write_bytes(b"x")
        fresh.write_bytes(b"x")
        os.utime(old, (0, 0))
        os.utime(folder / f"{kept}.jpg", (0, 0))

    await hass.async_add_executor_job(make)
    await hub.sweep_images()
    await hass.async_block_till_done()
    names = await hass.async_add_executor_job(lambda: sorted(p.stem for p in folder.glob("*.jpg")))
    # The orphan gone; the snapshot of the journal and the one just taken kept.
    assert names == sorted(["bbbbbbbbbbbb", kept])
    # The integration removed: the folder goes with it.
    await hass.config_entries.async_remove(entry.entry_id)
    await hass.async_block_till_done()
    assert not await hass.async_add_executor_job(folder.exists)
