"""A source's link, Android channel and conditions; the announcement volume; the migration assistant; "View as"."""

from __future__ import annotations

from typing import Any

import pytest
from homeassistant.core import HomeAssistant, ServiceCall
from homeassistant.util.yaml import dump, load_yaml

from custom_components.notify_hub import features
from custom_components.notify_hub.const import (
    CONF_SOURCES,
    CONF_SPEAKERS,
    CONF_SUBSCRIPTIONS,
    CONF_TTS_ENGINE,
    CONF_TTS_RESTORE,
    CONF_TTS_VOLUME,
    DOMAIN,
)

from .test_hub import ANNE, BEN, people, send, setup_hub, to


async def _ws(client, **message: Any) -> dict[str, Any]:
    await client.send_json_auto_id(message)
    return await client.receive_json()


def record(hass: HomeAssistant, domain: str, service: str) -> list[dict[str, Any]]:
    calls: list[dict[str, Any]] = []

    async def handle(call: ServiceCall) -> None:
        calls.append(dict(call.data))

    hass.services.async_register(domain, service, handle)
    return calls


async def test_source_link_and_channel(hass: HomeAssistant, sent) -> None:
    people(hass)
    rule = {"url": "/lovelace/doors", "channel": "Doors"}
    await setup_hub(hass, **{CONF_SOURCES: {"doors": rule}})
    await send(hass, message="Front door open", priority="alert", source="Doors")
    data = to(sent, ANNE)[0]["data"]
    assert data["url"] == data["clickAction"] == "/lovelace/doors" and data["channel"] == "Doors"
    # A link given to send wins over the source's; a critical one keeps the alarm channel.
    await send(hass, message="Back door open", source="Doors", url="/lovelace/back", priority="critical")
    data = to(sent, ANNE)[-1]["data"]
    assert data["url"] == "/lovelace/back" and data["channel"] == "alarm_stream"


async def test_source_conditions(hass: HomeAssistant, sent) -> None:
    """While its conditions are true the rule applies; while they are not, only its look."""
    people(hass)
    hass.states.async_set("input_boolean.guests", "on")
    rule = {
        "muted": True,
        "icon": "mdi:washing-machine",
        "conditions": [
            {
                "condition": "or",
                "conditions": [{"condition": "state", "entity_id": "input_boolean.guests", "state": "on"}],
            },
            {"condition": "template", "value_template": "{{ 'cycle' in notification.message }}"},
        ],
    }
    await setup_hub(hass, **{CONF_SOURCES: {"washer": rule}})
    assert (await send(hass, message="cycle done", source="Washer"))["status"] == "muted"
    # The template is false: the rule is off, the look stays.
    result = await send(hass, message="door open", source="Washer")
    hub = hass.config_entries.async_entries(DOMAIN)[0].runtime_data
    assert result["status"] == "delivered" and hub.journal[0]["rule_off"] is True
    assert to(sent, ANNE)[-1]["data"]["notification_icon"] == "mdi:washing-machine"
    hass.states.async_set("input_boolean.guests", "off")
    assert (await send(hass, message="cycle done again", source="Washer"))["status"] == "delivered"


async def test_conditions_checked_when_saved(hass: HomeAssistant, hass_ws_client, sent) -> None:
    people(hass)
    entry = await setup_hub(hass)
    client = await hass_ws_client(hass)
    bad = await _ws(
        client, type=f"{DOMAIN}/save", options={CONF_SOURCES: {"x": {"conditions": [{"condition": "nope"}]}}}
    )
    assert not bad["success"] and bad["error"]["code"] == "invalid" and "x:" in bad["error"]["message"]
    good = {"conditions": {"condition": "state", "entity_id": "sun.sun", "state": "above_horizon"}, "muted": True}
    assert (await _ws(client, type=f"{DOMAIN}/save", options={CONF_SOURCES: {"x": good}}))["success"]
    assert entry.options[CONF_SOURCES]["x"]["conditions"] == [good["conditions"]]
    # As YAML (the panel's editor), and shown back as YAML.
    text = "- condition: state\n  entity_id: sun.sun\n  state: below_horizon\n"
    assert (await _ws(client, type=f"{DOMAIN}/save", options={CONF_SOURCES: {"x": {"conditions": text}}}))["success"]
    assert entry.options[CONF_SOURCES]["x"]["conditions"][0]["state"] == "below_horizon"
    state = (await _ws(client, type=f"{DOMAIN}/state"))["result"]
    assert "below_horizon" in next(s for s in state["sources"] if s["key"] == "x")["conditions_yaml"]
    assert (await _ws(client, type=f"{DOMAIN}/save", options={CONF_SOURCES: {"x": {"conditions": "a: ["}}}))["error"][
        "code"
    ] == "invalid"
    for url, ok in (("javascript:1", False), ("//evil.example", False), ("entityId:sensor.door", True), ("/a", True)):
        saved = await _ws(client, type=f"{DOMAIN}/save", options={CONF_SOURCES: {"x": {"url": url}}})
        assert saved["success"] is ok, url


async def test_announcement_volume_put_back(hass: HomeAssistant, sent, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(features, "SPEAK_START", 0)
    monkeypatch.setattr(features, "WORDS_PER_SECOND", 1000)
    people(hass)
    hass.states.async_set("media_player.kitchen", "idle", {"volume_level": 0.2, "supported_features": 4})
    volumes = record(hass, "media_player", "volume_set")
    spoken = record(hass, "tts", "speak")
    await setup_hub(
        hass,
        **{CONF_TTS_ENGINE: "tts.cloud", CONF_SPEAKERS: [{"speaker": "media_player.kitchen"}], CONF_TTS_VOLUME: 70},
    )
    await send(hass, message="Smoke", priority="critical")
    await hass.async_block_till_done(wait_background_tasks=True)
    assert [v["volume_level"] for v in volumes] == [0.7, 0.2] and len(spoken) == 1


async def test_announce_capable_player(hass: HomeAssistant, sent, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(features, "SPEAK_START", 0)
    monkeypatch.setattr(features, "WORDS_PER_SECOND", 1000)
    monkeypatch.setattr(features, "tts_media", lambda _h, msg, engine: f"tts:{engine}:{msg}")
    people(hass)
    hass.states.async_set(
        "media_player.kitchen", "playing", {"volume_level": 0.3, "supported_features": features.MEDIA_ANNOUNCE}
    )
    volumes = record(hass, "media_player", "volume_set")
    played = record(hass, "media_player", "play_media")
    spoken = record(hass, "tts", "speak")
    await setup_hub(
        hass,
        **{
            CONF_TTS_ENGINE: "tts.cloud",
            CONF_SPEAKERS: [{"speaker": "media_player.kitchen"}],
            CONF_TTS_VOLUME: 60,
            CONF_TTS_RESTORE: False,
        },
    )
    await send(hass, message="Smoke", priority="critical")
    await hass.async_block_till_done(wait_background_tasks=True)
    assert played[0]["announce"] is True and played[0]["media_content_id"] == "tts:tts.cloud:Smoke"
    assert [v["volume_level"] for v in volumes] == [0.6] and not spoken


AUTOMATIONS = [
    {
        "id": "1",
        "alias": "Door",
        "triggers": [{"trigger": "state", "entity_id": "binary_sensor.door", "to": "on"}],
        "actions": [
            {"action": "notify.mobile_app_anne_phone", "data": {"message": "Door open", "data": {"priority": "high"}}},
            {
                "choose": [
                    {
                        "conditions": [],
                        "sequence": [
                            {"action": "notify.notify", "data": {"message": "Hi", "title": "Hub"}},
                            {"action": "notify.sms", "data": {"message": "SMS"}},
                        ],
                    }
                ]
            },
            {
                "action": "notify.mobile_app_ben_phone",
                "data": {"message": "Gate", "data": {"actions": [{"action": "OPEN_GATE", "title": "Open"}]}},
            },
            {"action": "notify.mobile_app_nobody", "data": {"message": "Lost"}},
            {"action": "notify.notify_hub", "data": {"message": "Already"}},
        ],
    }
]


async def test_migration(hass: HomeAssistant, hass_ws_client, sent, tmp_path) -> None:
    hass.config.config_dir = str(tmp_path)
    (tmp_path / "automations.yaml").write_text(dump(AUTOMATIONS))
    (tmp_path / "scripts.yaml").write_text(
        dump(
            {
                "bye": {
                    "alias": "Bye",
                    "sequence": {
                        "action": "notify.mobile_app_ben_phone",
                        "data": {"message": "Bye", "data": {"push": {"interruption-level": "critical", "badge": 1}}},
                    },
                }
            }
        )
    )
    reloaded = {"automation": record(hass, "automation", "reload"), "script": record(hass, "script", "reload")}
    people(hass)
    await setup_hub(hass)
    client = await hass_ws_client(hass)
    scan = await _ws(client, type=f"{DOMAIN}/migration/scan")
    assert scan["success"]
    items = {i["before"].split("\n")[0]: i for i in scan["result"]["items"]}
    reasons = sorted((i["reason"] or "") for i in scan["result"]["items"])
    assert reasons == ["", "", "buttons", "channel", "default", "no_person"]
    assert scan["result"]["unreadable"] == []
    door = next(i for i in scan["result"]["items"] if "Door open" in i["before"])
    assert (
        "notify.notify_hub" in door["after"] and "person.anne" in door["after"] and "priority: alert" in door["after"]
    )
    assert items  # every line read
    todo = [i["id"] for i in scan["result"]["items"] if not i["reason"]]
    done = await _ws(client, type=f"{DOMAIN}/migration/apply", ids=[*todo, "automation:1:9:gone"])
    assert done["success"]
    result = done["result"]
    assert len(result["applied"]) == 2 and result["skipped"] == [{"id": "automation:1:9:gone", "reason": "changed"}]
    assert len(result["backups"]) == 2 and len(reloaded["automation"]) == len(reloaded["script"]) == 1
    saved = load_yaml(str(tmp_path / "automations.yaml"))
    actions = saved[0]["actions"]
    assert actions[0] == {
        "action": "notify.notify_hub",
        "data": {"message": "Door open", "target": ["person.anne"], "data": {"priority": "alert"}},
    }
    assert actions[1]["choose"][0]["sequence"][0]["action"] == "notify.notify"
    assert actions[1]["choose"][0]["sequence"][1]["action"] == "notify.sms"
    assert actions[2]["action"] == "notify.mobile_app_ben_phone"
    script = load_yaml(str(tmp_path / "scripts.yaml"))["bye"]["sequence"]
    assert script["data"] == {
        "message": "Bye",
        "target": ["person.ben"],
        "data": {"push": {"badge": 1}, "priority": "critical"},
    }
    assert len((await _ws(client, type=f"{DOMAIN}/migration/scan"))["result"]["items"]) == 4
    assert len(list(tmp_path.glob("automations.yaml.notify_hub-*.bak"))) == 1


async def test_migration_unreadable_file(hass: HomeAssistant, hass_ws_client, sent, tmp_path) -> None:
    hass.config.config_dir = str(tmp_path)
    (tmp_path / "automations.yaml").write_text("- id: '1'\n  actions: !secret nope\n")
    people(hass)
    await setup_hub(hass)
    client = await hass_ws_client(hass)
    scan = (await _ws(client, type=f"{DOMAIN}/migration/scan"))["result"]
    assert scan == {"items": [], "unreadable": ["automations.yaml"]}


async def test_view_as(hass: HomeAssistant, hass_ws_client, hass_admin_user, sent) -> None:
    """An administrator opens and changes another person's "My notifications"; a user cannot."""
    people(hass, anne="home", ben="home")
    entry = await setup_hub(hass)
    client = await hass_ws_client(hass)
    mine = await _ws(client, type=f"{DOMAIN}/mine", person="person.ben")
    assert mine["success"] and mine["result"]["person"]["entity_id"] == "person.ben"
    saved = await _ws(client, type=f"{DOMAIN}/mine/save", person="person.ben", sources=[], priorities=["info"])
    assert saved["success"] and entry.options[CONF_SUBSCRIPTIONS] == {
        "person.ben": {"sources": [], "priorities": ["info"]}
    }
    assert (await send(hass, message="Hello"))["people"] == ["Anne"] and not to(sent, BEN)
    assert (await _ws(client, type=f"{DOMAIN}/mine/read", person="person.ben"))["success"]
    hass_admin_user.groups = []
    refused = await _ws(client, type=f"{DOMAIN}/mine", person="person.ben")
    assert not refused["success"] and refused["error"]["code"] == "unauthorized"


async def test_announcements_follow_one_another(hass: HomeAssistant, sent, monkeypatch: pytest.MonkeyPatch) -> None:
    """A second announcement on a player waits for the first one's volume to be put back, then takes it as its own."""
    monkeypatch.setattr(features, "SPEAK_START", 0)
    monkeypatch.setattr(features, "WORDS_PER_SECOND", 1000)
    people(hass)
    hass.states.async_set("media_player.kitchen", "idle", {"volume_level": 0.2, "supported_features": 4})
    volumes: list[float] = []

    async def volume_set(call: ServiceCall) -> None:
        volumes.append(call.data["volume_level"])
        hass.states.async_set("media_player.kitchen", "idle", {"volume_level": call.data["volume_level"]})

    hass.services.async_register("media_player", "volume_set", volume_set)
    record(hass, "tts", "speak")
    await setup_hub(
        hass,
        **{CONF_TTS_ENGINE: "tts.cloud", CONF_SPEAKERS: [{"speaker": "media_player.kitchen"}], CONF_TTS_VOLUME: 70},
    )
    await send(hass, message="Smoke", priority="critical")
    await send(hass, message="Smoke again", priority="critical", topic="other")
    await hass.async_block_till_done(wait_background_tasks=True)
    assert volumes == [0.7, 0.2, 0.7, 0.2]
    assert hass.states.get("media_player.kitchen").attributes["volume_level"] == 0.2


async def test_announce_falls_back_to_tts_speak(hass: HomeAssistant, sent, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(features, "tts_media", lambda _h, msg, engine: f"tts:{engine}:{msg}")
    people(hass)
    hass.states.async_set("media_player.kitchen", "idle", {"supported_features": features.MEDIA_ANNOUNCE})

    async def broken(_call: ServiceCall) -> None:
        raise RuntimeError("no announce")

    hass.services.async_register("media_player", "play_media", broken)
    spoken = record(hass, "tts", "speak")
    await setup_hub(hass, **{CONF_TTS_ENGINE: "tts.cloud", CONF_SPEAKERS: [{"speaker": "media_player.kitchen"}]})
    await send(hass, message="Smoke", priority="critical")
    await hass.async_block_till_done(wait_background_tasks=True)
    assert [c["message"] for c in spoken] == ["Smoke"]


async def test_critical_keeps_the_callers_push_keys(hass: HomeAssistant, sent) -> None:
    people(hass)
    await setup_hub(hass)
    await send(hass, message="Leak", priority="critical", data={"push": {"badge": 3}})
    push = to(sent, ANNE)[0]["data"]["push"]
    assert push["badge"] == 3 and push["interruption-level"] == "critical" and push["sound"]["critical"] == 1


async def test_capture_delay_follows_the_conditions(hass: HomeAssistant, sent) -> None:
    people(hass)
    hass.states.async_set("input_boolean.armed", "on")
    armed = [{"condition": "state", "entity_id": "input_boolean.armed", "state": "on"}]
    entry = await setup_hub(
        hass, **{CONF_SOURCES: {"acme": {"priority": "critical", "conditions": armed}}, "capture_delay_minutes": 5}
    )
    await hass.async_block_till_done()
    hub = entry.runtime_data
    assert hub.capture._wait({}, "acme") == 0
    hass.states.async_set("input_boolean.armed", "off")
    assert hub.capture._wait({}, "acme") == 300
