"""Release notes for Dockhand's own update entity (release_notes.py)."""

from __future__ import annotations

from typing import Any

from homeassistant.core import HomeAssistant
from pytest_homeassistant_custom_component.test_util.aiohttp import AiohttpClientMocker

from custom_components.dockhand.release_notes import (
    CHANGELOG_URL,
    RELEASES_URL,
    UPGRADE_NOTES_URL,
    async_dockhand_release_notes,
    compose,
    parse_upgrade_notes,
    releases_between,
)

UPGRADE_NOTES = """# Upgrade notes

Behaviour changes to check before you update Dockhand.

## 1.0.62

These changes affect **git stacks**.

### The env file is applied

**Check before updating:** the variables in that file.

## 1.0.60

Backups are on by default.
"""

CHANGELOG: list[dict[str, Any]] = [
    {"version": "1.0.63", "date": "2027-01-04", "comingSoon": True, "changes": []},
    {
        "version": "1.0.62",
        "date": "2026-12-20",
        "changes": [
            {"type": "feature", "text": "Vaultwarden as a secret provider"},
            {"type": "fix", "text": "self-update works on SELinux hosts"},
        ],
    },
    {"version": "1.0.61", "date": "2026-12-12", "changes": ["clipboard fix"]},
    {"version": "1.0.60", "date": "2026-11-30", "changes": []},
]


def _text(key: str, **placeholders: object) -> str:
    return {
        "dockhand_upgrade_notes": "Upgrade notes",
        "dockhand_release_notes_unavailable": "Unavailable.",
        "view_release_notes": "View release notes",
        "release_notes_truncated": "… (truncated)",
    }[key]


def test_parse_upgrade_notes():
    notes = parse_upgrade_notes(UPGRADE_NOTES)
    assert list(notes) == ["1.0.62", "1.0.60"]
    assert notes["1.0.62"].startswith("These changes affect")
    assert "### The env file is applied" in notes["1.0.62"]
    assert notes["1.0.60"] == "Backups are on by default."


def test_releases_between():
    versions = lambda *args: [e["version"] for e in releases_between(CHANGELOG, *args)]  # noqa: E731
    assert versions("1.0.60", "1.0.62") == ["1.0.62", "1.0.61"]
    assert versions("1.0.61", "1.0.61") == []
    # A moving tag offers no version: every newer release, never one that
    # isn't out yet.
    assert versions("1.0.60", None) == ["1.0.62", "1.0.61"]
    assert versions(None, "1.0.61") == ["1.0.61", "1.0.60"]
    assert releases_between([{"version": "not a version"}, "junk"], "1.0.0", None) == []


def test_compose_puts_upgrade_notes_first():
    notes = compose(
        releases_between(CHANGELOG, "1.0.59", "1.0.62"),
        parse_upgrade_notes(UPGRADE_NOTES),
        _text,
    )
    assert notes.index("## Upgrade notes") < notes.index("## 1.0.62 (2026-12-20)")
    assert "### 1.0.62\n\nThese changes affect" in notes
    # The file's subheadings move one level down, under their version.
    assert "#### The env file is applied" in notes
    assert "### 1.0.60\n\nBackups are on by default." in notes
    assert "- Vaultwarden as a secret provider" in notes
    assert "## 1.0.61 (2026-12-12)\n\n- clipboard fix" in notes
    assert notes.endswith(f"[View release notes]({RELEASES_URL})")


def test_compose_without_upgrade_notes_or_room():
    releases = releases_between(CHANGELOG, "1.0.61", "1.0.62")
    assert "Upgrade notes" not in compose(releases, {}, _text)
    long = [{"version": "1.0.62", "changes": ["x" * 13000]}]
    assert "… (truncated)" in compose(long, {}, _text)


async def test_fetches_both_files(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker
):
    aioclient_mock.get(CHANGELOG_URL, json=CHANGELOG)
    aioclient_mock.get(UPGRADE_NOTES_URL, text=UPGRADE_NOTES)
    notes = await async_dockhand_release_notes(hass, "1.0.61", "1.0.62", _text)
    assert "#### The env file is applied" in notes
    assert "## 1.0.61" not in notes


async def test_upgrade_notes_are_optional(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker
):
    aioclient_mock.get(CHANGELOG_URL, json=CHANGELOG)
    aioclient_mock.get(UPGRADE_NOTES_URL, status=404)
    notes = await async_dockhand_release_notes(hass, "1.0.61", "1.0.62", _text)
    assert "Upgrade notes" not in notes
    assert "- self-update works on SELinux hosts" in notes


async def test_falls_back_to_the_releases_link(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker
):
    aioclient_mock.get(CHANGELOG_URL, status=500)
    notes = await async_dockhand_release_notes(hass, "1.0.61", "1.0.62", _text)
    assert notes == f"Unavailable.\n\n[View release notes]({RELEASES_URL})"
    # Nothing newer in the changelog: the link alone.
    aioclient_mock.clear_requests()
    aioclient_mock.get(CHANGELOG_URL, json=CHANGELOG)
    aioclient_mock.get(UPGRADE_NOTES_URL, text="")
    assert await async_dockhand_release_notes(hass, "1.0.62", "1.0.62", _text) == (
        f"[View release notes]({RELEASES_URL})"
    )
