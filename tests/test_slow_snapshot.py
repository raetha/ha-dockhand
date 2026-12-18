"""The slow data saved between restarts (slow_snapshot.py)."""

from __future__ import annotations

import asyncio
from typing import Any
from unittest.mock import MagicMock, patch

import pytest
from homeassistant.const import STATE_UNAVAILABLE
from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.dockhand.const import DOMAIN
from custom_components.dockhand.slow_snapshot import (
    SAVE_DELAY,
    SlowSnapshot,
    _decode,
    _encode,
)

from .conftest import api_client, config_entry

COUNTS = {"critical": 1, "high": 2, "medium": 0, "low": 0}


def _entry(hass: HomeAssistant) -> MockConfigEntry:
    return config_entry(
        hass,
        title="http://dh.test:3000",
        data={"api_url": "http://dh.test:3000", "api_token": "t"},
        options={},
    )


def _scanning_client(*names: str) -> MagicMock:
    """A Dockhand that scans, with each named container and its counts."""
    client = api_client()
    [template] = client.async_get_containers.return_value
    client.async_get_containers.return_value = [
        {**template, "id": name, "name": name} for name in names or ("my-app",)
    ]
    stats = dict(client.async_get_dashboard_stats.return_value, scannerEnabled=True)
    client.async_get_dashboard_stats.return_value = stats
    client.async_get_all_dashboard_stats.return_value = [stats]
    client.async_get_vulnerabilities_count.return_value = {"total": 3, "critical": 1}
    client.async_get_container_vulnerabilities.return_value = {
        "groupBy": "container",
        "groups": [
            {"id": name, "name": name, "image": f"{name}:1", "total": 3} | COUNTS
            for name in names
        ],
    }
    return client


def _hold(client: MagicMock) -> asyncio.Event:
    """Hold the slow fetch (its images) until set."""
    release = asyncio.Event()
    answer = client.async_get_images.return_value

    async def held(env_id: int) -> Any:
        await release.wait()
        return answer

    client.async_get_images.side_effect = held
    return release


def _uid(entry: MockConfigEntry, name: str, key: str = "vulnerabilities") -> str:
    return f"{entry.entry_id}_1_container_{name}_{key}"


async def test_entities_from_the_saved_data_exist_straight_after_a_reload(
    hass: HomeAssistant,
):
    """Unavailable while the first fetch runs in the background, never
    shown as no longer provided, and filled in when it lands."""
    entry = _entry(hass)
    client = _scanning_client("my-app")
    with (
        patch("custom_components.dockhand.async_get_clientsession"),
        patch("custom_components.dockhand.DockhandClient", return_value=client),
    ):
        assert await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done(wait_background_tasks=True)
        reg = er.async_get(hass)
        entity_id = reg.async_get_entity_id("sensor", DOMAIN, _uid(entry, "my-app"))
        reg.async_update_entity(entity_id, disabled_by=None)

        release = _hold(client)
        await hass.config_entries.async_reload(entry.entry_id)
        state = hass.states.get(entity_id)
        assert state.state == STATE_UNAVAILABLE
        assert not state.attributes.get("restored")  # added, not left over

        release.set()
        await hass.async_block_till_done(wait_background_tasks=True)
        assert hass.states.get(entity_id).state == "3"


async def test_cleanup_ignores_the_saved_data_then_acts_on_the_fetched(
    hass: HomeAssistant,
):
    """Scanning turned off while Home Assistant was down: the container's
    vulnerability sensors stay while only the saved data says anything, and
    go once the fetch confirms it."""
    entry = _entry(hass)
    client = _scanning_client("my-app")
    with (
        patch("custom_components.dockhand.async_get_clientsession"),
        patch("custom_components.dockhand.DockhandClient", return_value=client),
    ):
        assert await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done(wait_background_tasks=True)
        reg = er.async_get(hass)
        assert reg.async_get_entity_id("sensor", DOMAIN, _uid(entry, "my-app"))

        stats = dict(
            client.async_get_dashboard_stats.return_value, scannerEnabled=False
        )
        client.async_get_dashboard_stats.return_value = stats
        client.async_get_all_dashboard_stats.return_value = [stats]
        release = _hold(client)
        await hass.config_entries.async_reload(entry.entry_id)
        await hass.async_block_till_done()
        assert reg.async_get_entity_id("sensor", DOMAIN, _uid(entry, "my-app"))

        release.set()
        await hass.async_block_till_done(wait_background_tasks=True)
        assert reg.async_get_entity_id("sensor", DOMAIN, _uid(entry, "my-app")) is None


async def test_slow_data_landing_after_setup_adds_its_entities_at_once(
    hass: HomeAssistant,
):
    """With nothing saved (a first install), the entities follow the slow
    fetch as soon as it lands, without waiting for the next fast poll."""
    client = _scanning_client("my-app")
    release = _hold(client)
    entry = _entry(hass)
    with (
        patch("custom_components.dockhand.async_get_clientsession"),
        patch("custom_components.dockhand.DockhandClient", return_value=client),
    ):
        assert await hass.config_entries.async_setup(entry.entry_id)
        reg = er.async_get(hass)
        assert reg.async_get_entity_id("sensor", DOMAIN, _uid(entry, "my-app")) is None
        release.set()
        await hass.async_block_till_done(wait_background_tasks=True)
        assert reg.async_get_entity_id("sensor", DOMAIN, _uid(entry, "my-app"))


async def test_removing_the_entry_deletes_its_saved_data(
    hass: HomeAssistant, hass_storage: dict[str, Any]
):
    entry = _entry(hass)
    with (
        patch("custom_components.dockhand.async_get_clientsession"),
        patch(
            "custom_components.dockhand.DockhandClient", return_value=_scanning_client()
        ),
    ):
        assert await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done(wait_background_tasks=True)
        await hass.config_entries.async_unload(entry.entry_id)
        key = f"{DOMAIN}.{entry.entry_id}.slow_data"
        assert key in hass_storage
        await hass.config_entries.async_remove(entry.entry_id)
        await hass.async_block_till_done()
    assert key not in hass_storage


def test_encoding_keeps_sets_and_non_string_keys():
    data = {
        "environments": {1: {"fetch_failures": {"images"}, "names": ["a"], "n": 2.5}},
        "schedules": [{"id": 3, "enabled": True, "next": None}],
        "fetch_failures": set(),
    }
    assert _decode(_encode(data)) == data


def test_encoding_refuses_what_json_cant_bring_back():
    with pytest.raises(TypeError):
        _encode({"when": object()})


async def test_restore_skips_another_release_or_nothing_saved(
    hass: HomeAssistant, hass_storage: dict[str, Any]
):
    slow = MagicMock(data=None, last_update_success=True)
    assert not await SlowSnapshot(hass, "e", "2.3.0").async_restore(slow)
    hass_storage[f"{DOMAIN}.e.slow_data"] = {
        "version": 1,
        "key": f"{DOMAIN}.e.slow_data",
        "data": {"version": "2.2.0", "data": {"environments": {}}},
    }
    assert not await SlowSnapshot(hass, "e", "2.3.0").async_restore(slow)
    assert slow.data is None and slow.last_update_success
    assert await SlowSnapshot(hass, "e", "2.2.0").async_restore(slow)
    assert slow.data == {"environments": {}} and not slow.last_update_success


async def test_only_fetched_data_that_json_can_carry_is_saved(hass: HomeAssistant):
    """Only data fetched cleanly throughout is saved, after SAVE_DELAY:
    never restored data, a poll with a failed or unconfirmed part, or data
    that wouldn't come back as it was."""
    snapshot = SlowSnapshot(hass, "e", "2.3.0")
    listeners: list = []
    slow = MagicMock(data={"environments": {}}, last_update_success=False)
    slow.async_add_listener.side_effect = lambda fn: listeners.append(fn)
    snapshot.async_track(slow)
    [fetched] = listeners
    with patch.object(snapshot._store, "async_delay_save") as delay_save:
        fetched()  # restored, not fetched
        slow.last_update_success, slow.data = True, {"bad": object()}
        fetched()
        # A successful poll that still had a part fail or come back
        # unconfirmed keeps the last clean copy.
        for partial in (
            {"environments": {}, "fetch_failures": {"schedules"}},
            {"environments": {1: {"fetch_failures": {"volumes"}}}},
            {"environments": {1: {"unconfirmed": {"images"}}}},
        ):
            slow.data = partial
            fetched()
        delay_save.assert_not_called()
        slow.data = {"environments": {1: {}}}
        fetched()
    [(payload, delay)] = [call.args for call in delay_save.call_args_list]
    assert delay == SAVE_DELAY
    assert _decode(payload()["data"]) == {"environments": {1: {}}}
