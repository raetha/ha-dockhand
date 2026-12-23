"""Release notes for Dockhand's own update entity.

Dockhand's update dialog reads them from GitHub, not from the running
build (whose bundled changelog stops at itself): `changelog.json` for each
release's changes and `upgrade-notes.md` for the behaviour changes to check
before updating, one `## X.Y.Z` section per release that has any. The
entity does the same, for the releases between the installed version and
the one on offer, upgrade notes first, since they're what to read before
installing.
"""

import asyncio
import logging
import re
from typing import Any

from awesomeversion import AwesomeVersion, AwesomeVersionStrategy
from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .helpers import Texts

_LOGGER = logging.getLogger(__name__)

_SOURCE = "https://raw.githubusercontent.com/Finsys/dockhand/main/src/lib/data"
CHANGELOG_URL = f"{_SOURCE}/changelog.json"
UPGRADE_NOTES_URL = f"{_SOURCE}/upgrade-notes.md"
RELEASES_URL = "https://github.com/Finsys/dockhand/releases"
_TIMEOUT_SECONDS = 10
# Keep the dialog readable when an update crosses many releases.
_MAX_CHARS = 12000

_SECTION = re.compile(r"^## +(\S+)\s*$", re.MULTILINE)


def parse_upgrade_notes(markdown: str) -> dict[str, str]:
    """Each `## X.Y.Z` section's body, by version (as Dockhand's own
    parseUpgradeNotes reads the file)."""
    sections: dict[str, str] = {}
    matches = list(_SECTION.finditer(markdown))
    for i, match in enumerate(matches):
        end = matches[i + 1].start() if i + 1 < len(matches) else len(markdown)
        body = markdown[match.end() : end].strip()
        if body:
            sections[match.group(1).removeprefix("v")] = body
    return sections


def _version(value: Any) -> AwesomeVersion | None:
    version = AwesomeVersion(str(value).removeprefix("v"))
    return None if version.strategy == AwesomeVersionStrategy.UNKNOWN else version


def releases_between(
    changelog: list[dict[str, Any]], installed: str | None, latest: str | None
) -> list[dict[str, Any]]:
    """The released entries newer than `installed`, up to `latest` when
    it's a version (a moving tag such as `latest` offers no version, so
    every newer release counts), newest first. Entries Dockhand flags
    `comingSoon` aren't out yet."""
    low = _version(installed) if installed else None
    high = _version(latest) if latest else None
    picked = []
    for entry in changelog:
        if not isinstance(entry, dict) or entry.get("comingSoon"):
            continue
        version = _version(entry.get("version"))
        if version is None or (low is not None and version <= low):
            continue
        if high is not None and version > high:
            continue
        picked.append((version, entry))
    picked.sort(key=lambda pair: pair[0], reverse=True)
    return [entry for _, entry in picked]


def compose(
    releases: list[dict[str, Any]], upgrade_notes: dict[str, str], text: Texts
) -> str:
    """The Markdown the more-info dialog shows."""
    parts: list[str] = []
    noted = [r for r in releases if str(r.get("version")) in upgrade_notes]
    if noted:
        parts.append(f"## {text('dockhand_upgrade_notes')}")
        for release in noted:
            version = str(release["version"])
            # The file's own subheadings sit one level below its versions.
            body = re.sub(r"^###", "####", upgrade_notes[version], flags=re.MULTILINE)
            parts.append(f"### {version}\n\n{body}")
    for release in releases:
        date = release.get("date")
        heading = f"## {release['version']}" + (f" ({date})" if date else "")
        changes = [
            str(change.get("text") if isinstance(change, dict) else change).strip()
            for change in release.get("changes") or []
        ]
        parts.append("\n".join([heading, "", *(f"- {c}" for c in changes if c)]))
    notes = "\n\n".join(parts)
    if len(notes) > _MAX_CHARS:
        notes = notes[:_MAX_CHARS].rstrip() + "\n\n" + text("release_notes_truncated")
    return f"{notes}\n\n[{text('view_release_notes')}]({RELEASES_URL})"


async def async_dockhand_release_notes(
    hass: HomeAssistant, installed: str | None, latest: str | None, text: Texts
) -> str:
    """Release notes for an update from `installed` to `latest`, or a link
    to Dockhand's releases when GitHub can't be read."""
    session = async_get_clientsession(hass)
    try:
        async with asyncio.timeout(_TIMEOUT_SECONDS):
            async with session.get(CHANGELOG_URL) as response:
                response.raise_for_status()
                changelog = await response.json(content_type=None)
            async with session.get(UPGRADE_NOTES_URL) as response:
                # A missing file only means no upgrade notes.
                notes_md = await response.text() if response.status == 200 else ""
    except Exception as err:  # noqa: BLE001 - any failure falls back to the link
        _LOGGER.debug("Dockhand: couldn't read Dockhand's release notes: %s", err)
        link = f"[{text('view_release_notes')}]({RELEASES_URL})"
        return f"{text('dockhand_release_notes_unavailable')}\n\n{link}"
    releases = releases_between(
        changelog if isinstance(changelog, list) else [], installed, latest
    )
    if not releases:
        return f"[{text('view_release_notes')}]({RELEASES_URL})"
    return compose(releases, parse_upgrade_notes(notes_md), text)
