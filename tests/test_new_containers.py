"""A container first seen less than a minute ago gets no device or entities
yet, so a throwaway one doesn't leave orphaned statistics behind."""

from __future__ import annotations

from unittest.mock import patch

from homeassistant.core import HomeAssistant

from custom_components.dockhand.api import DockhandError
from custom_components.dockhand.coordinator import (
    NEW_CONTAINER_SETTLE,
    DockhandFastCoordinator,
)

from .conftest import container
from .test_coordinator import _make_client


def _names(data: dict) -> list[str]:
    return [c["name"] for c in data["environments"][1]["containers"]]


async def _fetch_at(coord: DockhandFastCoordinator, now: float) -> list[str]:
    with patch.object(coord.hass.loop, "time", return_value=now):
        return _names(await coord._fetch())


async def test_a_new_container_waits_a_minute_and_the_first_read_does_not(
    hass: HomeAssistant,
):
    client = _make_client(containers=[container("web")])
    coord = DockhandFastCoordinator(hass, client, {})
    # The first read after setup: everything there is settled.
    assert await _fetch_at(coord, 1000.0) == ["web"]

    client.async_get_containers.return_value = [container("web"), container("job")]
    assert await _fetch_at(coord, 1002.0) == ["web"]
    assert await _fetch_at(coord, 1002.0 + NEW_CONTAINER_SETTLE - 1) == ["web"]
    assert await _fetch_at(coord, 1002.0 + NEW_CONTAINER_SETTLE) == ["web", "job"]


async def test_a_throwaway_container_never_shows_and_is_forgotten(
    hass: HomeAssistant,
):
    client = _make_client(containers=[container("web")])
    coord = DockhandFastCoordinator(hass, client, {})
    await _fetch_at(coord, 0.0)

    client.async_get_containers.return_value = [container("web"), container("job")]
    assert await _fetch_at(coord, 10.0) == ["web"]
    client.async_get_containers.return_value = [container("web")]
    assert await _fetch_at(coord, 40.0) == ["web"]
    assert "job" not in coord._first_seen[1]

    # Run again later: a new first sighting, not the old one.
    client.async_get_containers.return_value = [container("web"), container("job")]
    assert await _fetch_at(coord, 500.0) == ["web"]


async def test_a_settled_container_coming_back_shows_at_once(hass: HomeAssistant):
    """An update or redeploy recreates it under the same name; a read in
    between misses it."""
    client = _make_client(containers=[container("web")])
    coord = DockhandFastCoordinator(hass, client, {})
    await _fetch_at(coord, 0.0)
    client.async_get_containers.return_value = []
    assert await _fetch_at(coord, 5.0) == []
    client.async_get_containers.return_value = [container("web")]
    assert await _fetch_at(coord, 7.0) == ["web"]


async def test_a_failed_read_is_not_a_first_read(hass: HomeAssistant):
    client = _make_client(containers=[container("web")])
    client.async_get_containers.side_effect = DockhandError("down")
    coord = DockhandFastCoordinator(hass, client, {})
    await _fetch_at(coord, 0.0)
    assert 1 not in coord._first_seen

    client.async_get_containers.side_effect = None
    assert await _fetch_at(coord, 5.0) == ["web"]
