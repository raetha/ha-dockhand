"""The integration's own icon set, dockhand:logo."""

from __future__ import annotations

import re
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock, patch

from homeassistant.core import HomeAssistant

from custom_components.dockhand.frontend import (
    DOCKHAND_ICON,
    ICONS_URL,
    async_register_icons,
)

ROOT = Path(__file__).resolve().parent.parent


async def test_icons_loaded_on_every_page_versioned_by_release(hass: HomeAssistant):
    hass.config.components.add("frontend")
    hass.http = MagicMock(async_register_static_paths=AsyncMock())
    with patch("custom_components.dockhand.frontend.add_extra_js_url") as add:
        await async_register_icons(hass)
    [[configs]] = hass.http.async_register_static_paths.call_args.args
    assert configs.url_path == ICONS_URL
    assert Path(configs.path).is_file()
    version = (ROOT / "custom_components/dockhand/manifest.json").read_text()
    [[_, url]] = [call.args for call in add.call_args_list]
    assert url == f"{ICONS_URL}?v={re.search(r'"version": "([^"]+)"', version)[1]}"


async def test_no_icons_without_a_frontend(hass: HomeAssistant):
    hass.http = MagicMock(async_register_static_paths=AsyncMock())
    with patch("custom_components.dockhand.frontend.add_extra_js_url") as add:
        await async_register_icons(hass)
    hass.http.async_register_static_paths.assert_not_called()
    add.assert_not_called()


def test_icon_set_draws_the_traced_ship():
    """The script registers dockhand:logo with the path scripts/icon.py
    traced, so the shipped icon and docs/brand/icon-24.svg can't drift."""
    script = (ROOT / "custom_components/dockhand/static/dockhand-icons.js").read_text()
    traced = re.search(r'd="([^"]+)"', (ROOT / "docs/brand/icon-24.svg").read_text())[1]
    prefix, name = DOCKHAND_ICON.split(":")
    assert f"window.customIcons.{prefix} =" in script
    assert f"name === '{name}'" in script
    assert f"const PATH = '{traced}';" in script
