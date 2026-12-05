"""The extras: remind me later, buttons, images, tags, resolve_when, bursts, voice, per-person quiet hours, escalation
in steps, languages, events, statistics, inbox, away mode switch and device triggers."""

from __future__ import annotations

from datetime import timedelta
from typing import Any

from homeassistant.core import HomeAssistant, ServiceCall
from homeassistant.helpers import device_registry as dr
from pytest_homeassistant_custom_component.common import async_capture_events, async_fire_time_changed

from custom_components.notify_hub import device_trigger
from custom_components.notify_hub.const import (
    CONF_BURST_COUNT,
    CONF_DND,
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


async def test_camera_snapshot(hass: HomeAssistant, sent) -> None:
    people(hass)
    await setup_hub(hass)
    shots = record(hass, "camera", "snapshot")
    await send(hass, message="Ring", camera="camera.door")
    entry = hub_of(hass).journal[0]
    assert shots[0]["entity_id"] == "camera.door" and entry["image"] == f"/local/notify_hub/{entry['id']}.jpg"
    assert to(sent, ANNE)[0]["data"]["image"] == entry["image"]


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
    print(hass.states.async_entity_ids("switch"))
    await hass.services.async_call("switch", "turn_on", {"entity_id": "switch.notify_hub_away_mode"}, blocking=True)
    assert entry.options["away_mode"] is True
    assert hass.states.get("switch.notify_hub_away_mode").state == "on"


async def test_device_triggers(hass: HomeAssistant, sent) -> None:
    people(hass)
    entry = await setup_hub(hass)
    device = dr.async_get(hass).async_get_device(identifiers={(DOMAIN, entry.entry_id)})
    triggers = await device_trigger.async_get_triggers(hass, device.id)
    assert {t["type"] for t in triggers} == {"acknowledged", "snoozed", "resolved", "escalated", "action"}
