"""A container's State since sensor: when it entered its current state, read
from Docker's inspect data only for enabled sensors and only on a change."""

from __future__ import annotations

from datetime import UTC, datetime
from unittest.mock import AsyncMock

import pytest
from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.dockhand.api import DockhandError
from custom_components.dockhand.const import DOMAIN
from custom_components.dockhand.coordinator import DockhandFastCoordinator
from custom_components.dockhand.helpers import (
    container_state_since,
    container_state_since_unique_id,
)
from custom_components.dockhand.sensor import DockhandContainerStateSinceSensor

from .conftest import container, fast_coordinator
from .test_coordinator import _make_client as _client

STARTED = "2026-11-30T09:15:00.123456789Z"
FINISHED = "2026-11-29T22:00:00Z"
NEVER = "0001-01-01T00:00:00Z"


def _inspect(status: str, started: str = STARTED, finished: str = NEVER) -> dict:
    return {"State": {"Status": status, "StartedAt": started, "FinishedAt": finished}}


@pytest.mark.parametrize(
    ("status", "finished", "expected"),
    [
        ("running", NEVER, datetime(2026, 11, 30, 9, 15, 0, 123456, tzinfo=UTC)),
        ("paused", NEVER, datetime(2026, 11, 30, 9, 15, 0, 123456, tzinfo=UTC)),
        ("restarting", FINISHED, datetime(2026, 11, 30, 9, 15, 0, 123456, tzinfo=UTC)),
        ("exited", FINISHED, datetime(2026, 11, 29, 22, 0, tzinfo=UTC)),
        ("dead", FINISHED, datetime(2026, 11, 29, 22, 0, tzinfo=UTC)),
        ("exited", NEVER, None),
    ],
)
def test_state_since_reads_the_time_that_fits_the_state(status, finished, expected):
    assert container_state_since(_inspect(status, finished=finished), {}) == expected


def test_a_container_that_never_ran_is_in_its_state_since_it_was_created():
    never_ran = _inspect("created", started=NEVER)
    assert container_state_since(never_ran, {"created": 1764400000}) == datetime(
        2025, 11, 29, 7, 6, 40, tzinfo=UTC
    )
    assert container_state_since(never_ran, {}) is None


def test_inspect_data_without_a_state_falls_back_to_the_list():
    assert container_state_since({}, {"state": "exited"}) is None
    assert container_state_since({"State": "odd"}, {"state": "created"}) is None


async def _setup(hass: HomeAssistant, enabled=("web",), disabled=("db",)):
    entry = MockConfigEntry(domain=DOMAIN, entry_id="e1")
    entry.add_to_hass(hass)
    registry = er.async_get(hass)
    for name in (*enabled, *disabled):
        registry.async_get_or_create(
            "sensor",
            DOMAIN,
            container_state_since_unique_id("e1", 1, name),
            config_entry=entry,
            disabled_by=er.RegistryEntryDisabler.USER if name in disabled else None,
        )
    return entry


def _containers(**states: str) -> list[dict]:
    return [
        {**container(name, id=f"id-{name}"), "state": state, "restartCount": 0}
        for name, state in states.items()
    ]


async def test_only_enabled_sensors_are_read_and_only_on_a_change(hass: HomeAssistant):
    entry = await _setup(hass)
    client = _client(containers=_containers(web="running", db="running"))
    client.async_get_container_inspect = AsyncMock(return_value=_inspect("running"))
    coord = DockhandFastCoordinator(hass, client, {}, entry=entry)

    data = await coord._fetch()
    since = data["environments"][1]["state_since"]
    assert since == {"web": datetime(2026, 11, 30, 9, 15, 0, 123456, tzinfo=UTC)}
    client.async_get_container_inspect.assert_awaited_once_with(1, "id-web")

    # Nothing changed: no new read.
    await coord._fetch()
    assert client.async_get_container_inspect.await_count == 1

    # It stopped: read again, and now it's when it finished.
    client.async_get_containers.return_value = _containers(web="exited", db="running")
    client.async_get_container_inspect.return_value = _inspect(
        "exited", finished=FINISHED
    )
    data = await coord._fetch()
    assert client.async_get_container_inspect.await_count == 2
    assert data["environments"][1]["state_since"]["web"] == datetime(
        2026, 11, 29, 22, 0, tzinfo=UTC
    )


async def test_a_restart_or_recreate_reads_it_again(hass: HomeAssistant):
    entry = await _setup(hass)
    client = _client(containers=_containers(web="running"))
    client.async_get_container_inspect = AsyncMock(return_value=_inspect("running"))
    coord = DockhandFastCoordinator(hass, client, {}, entry=entry)
    await coord._fetch()

    restarted = _containers(web="running")
    restarted[0]["restartCount"] = 1
    client.async_get_containers.return_value = restarted
    await coord._fetch()
    recreated = [{**restarted[0], "id": "new-id"}]
    client.async_get_containers.return_value = recreated
    await coord._fetch()
    assert [c.args for c in client.async_get_container_inspect.await_args_list] == [
        (1, "id-web"),
        (1, "id-web"),
        (1, "new-id"),
    ]


async def test_a_failed_read_is_tried_again_next_poll(hass: HomeAssistant):
    entry = await _setup(hass)
    client = _client(containers=_containers(web="running"))
    client.async_get_container_inspect = AsyncMock(
        side_effect=[DockhandError("boom"), _inspect("running")]
    )
    coord = DockhandFastCoordinator(hass, client, {}, entry=entry)

    data = await coord._fetch()
    assert data["environments"][1]["state_since"] == {}
    data = await coord._fetch()
    assert data["environments"][1]["state_since"]["web"] is not None


async def test_gone_containers_are_forgotten_and_failed_lists_change_nothing(
    hass: HomeAssistant,
):
    entry = await _setup(hass)
    client = _client(containers=_containers(web="running"))
    client.async_get_container_inspect = AsyncMock(return_value=_inspect("running"))
    coord = DockhandFastCoordinator(hass, client, {}, entry=entry)
    await coord._fetch()

    client.async_get_containers.side_effect = DockhandError("down")
    data = await coord._fetch()
    assert data["environments"][1]["state_since"] is None

    client.async_get_containers.side_effect = None
    client.async_get_containers.return_value = []
    data = await coord._fetch()
    assert data["environments"][1]["state_since"] == {}
    assert coord._state_since[1] == {}


async def test_nothing_is_read_while_no_sensor_is_enabled(hass: HomeAssistant):
    entry = await _setup(hass, enabled=(), disabled=("web",))
    client = _client(containers=_containers(web="running", other="running"))
    coord = DockhandFastCoordinator(hass, client, {}, entry=entry)
    data = await coord._fetch()
    assert data["environments"][1]["state_since"] == {}
    client.async_get_container_inspect.assert_not_awaited()


def test_sensor_shows_the_time_from_the_coordinator():
    when = datetime(2026, 11, 30, 9, 15, tzinfo=UTC)
    web = container("web", id="c1")
    fast = fast_coordinator(
        {1: {"stats": {}, "containers": [web], "state_since": {"web": when}}}
    )
    sensor = DockhandContainerStateSinceSensor(
        fast, "e1", 1, "local", "http://dh.test:3000", web
    )
    assert sensor.unique_id == "e1_1_container_web_state_since"
    assert sensor.native_value == when
    assert sensor.entity_registry_enabled_default is False

    fast.data["environments"][1]["state_since"] = None
    assert sensor.native_value is None
