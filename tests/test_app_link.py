"""Links to a Dockhand that runs as a Home Assistant app go to its page in
Home Assistant (app_link.py)."""

from __future__ import annotations

from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from homeassistant.core import HomeAssistant
from homeassistant.helpers import device_registry as dr

from custom_components.dockhand.app_link import async_link_url, is_app_link
from custom_components.dockhand.const import DOMAIN
from custom_components.dockhand.diagnostics import (
    async_get_config_entry_diagnostics,
)
from custom_components.dockhand.helpers import _device_by_identifier

from .conftest import api_client, config_entry

APP_URL = "http://008b33df-dockhand:3001"


def _supervisor(
    apps=("008b33df_dockhand", "core_mosquitto"),
    *,
    ingress=True,
    hostname="008b33df-dockhand",
):
    client = MagicMock()
    client.addons.list = AsyncMock(return_value=[SimpleNamespace(slug=s) for s in apps])
    client.addons.addon_info = AsyncMock(
        return_value=SimpleNamespace(hostname=hostname, ingress=ingress)
    )
    return client


async def _link(hass: HomeAssistant, url: str, client, *, hassio: bool = True) -> str:
    with (
        patch("custom_components.dockhand.app_link.is_hassio", return_value=hassio),
        patch(
            "homeassistant.components.hassio.get_supervisor_client",
            return_value=client,
        ),
    ):
        return await async_link_url(hass, url)


async def test_an_app_with_ingress_links_to_its_page(hass: HomeAssistant):
    client = _supervisor()
    assert await _link(hass, APP_URL, client) == "homeassistant://app/008b33df_dockhand"
    client.addons.addon_info.assert_awaited_once_with("008b33df_dockhand")
    assert is_app_link("homeassistant://app/008b33df_dockhand")
    assert not is_app_link(APP_URL)


@pytest.mark.parametrize(
    ("url", "client", "hassio"),
    [
        # Not a Supervisor install.
        (APP_URL, _supervisor(), False),
        # A host with a dot, or an address, is never an app's.
        ("http://dockhand.example.com:3000", _supervisor(), True),
        ("http://192.168.1.5:3000", _supervisor(), True),
        # No app has that hostname.
        ("http://dockhand:3000", _supervisor(), True),
        # The app doesn't open inside Home Assistant.
        (APP_URL, _supervisor(ingress=False), True),
        # Its info says another hostname.
        (APP_URL, _supervisor(hostname="other"), True),
        ("", _supervisor(), True),
    ],
)
async def test_everything_else_keeps_the_api_url(hass, url, client, hassio):
    assert await _link(hass, url, client, hassio=hassio) == url


async def test_a_supervisor_error_keeps_the_api_url(hass: HomeAssistant):
    client = _supervisor()
    client.addons.list = AsyncMock(side_effect=RuntimeError("supervisor down"))
    assert await _link(hass, APP_URL, client) == APP_URL


async def test_the_devices_link_to_the_app(hass: HomeAssistant):
    entry = config_entry(
        hass, title=APP_URL, data={"api_url": APP_URL, "api_token": "t"}, options={}
    )
    with (
        patch("custom_components.dockhand.async_get_clientsession"),
        patch("custom_components.dockhand.DockhandClient", return_value=api_client()),
        patch("custom_components.dockhand.app_link.is_hassio", return_value=True),
        patch(
            "homeassistant.components.hassio.get_supervisor_client",
            return_value=_supervisor(),
        ),
    ):
        assert await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done()
    registry = dr.async_get(hass)
    instance = _device_by_identifier(
        registry, (DOMAIN, f"{entry.entry_id}_instance"), entry.entry_id
    )
    env = _device_by_identifier(
        registry, (DOMAIN, f"{entry.entry_id}_env_1"), entry.entry_id
    )
    assert instance is not None and env is not None
    # Still named after the host the integration reaches.
    assert instance.name == "Dockhand (008b33df-dockhand:3001)"
    assert instance.configuration_url == "homeassistant://app/008b33df_dockhand"
    assert env.configuration_url == (
        "homeassistant://app/008b33df_dockhand/settings?tab=environments&edit=1"
    )
    diagnostics = await async_get_config_entry_diagnostics(hass, entry)
    assert diagnostics["app_link"] is True
