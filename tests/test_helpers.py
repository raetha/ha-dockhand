"""
Tests for helpers.py — URL builders, DeviceInfo factories, and device registration.

Covers:
- _section_url / all section-specific URL helpers
- _container_device: freestanding vs Compose via_device, name format
- _stack_device: name format, via_device
- _env_device: name, connectionType as hw_version
- group device helpers: network, volume, image
- _sched_key / _sched_device
- image_repositories / image_groups: Dockhand's Images page grouping
- async_common_texts: the `common` translations
- _container_has_healthcheck: all states
- _compose_project: with/without label, None container
- _ensure_env_devices: all device creation branches
- _ensure_hub_devices: schedules hub and per-schedule devices
"""

from __future__ import annotations

import pytest
from unittest.mock import MagicMock

from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import device_registry as dr

from aiohttp import ClientConnectionError

from custom_components.dockhand.api import (
    DockhandAuthError,
    DockhandError,
    DockhandFailedError,
    DockhandPermissionError,
    DockhandUnexpectedResponseError,
)
from custom_components.dockhand.const import DOMAIN
from custom_components.dockhand.helpers import (
    UNTAGGED_IMAGES,
    async_common_texts,
    image_groups,
    image_repositories,
    image_tag,
    tag_repository,
    short_image_id,
    async_dockhand_action,
    _actionable_pending_update_container_ids,
    _device_by_identifier,
    create_issue,
    _all_envs,
    _compose_project,
    _container_device,
    _container_has_healthcheck,
    _container_has_pending_update,
    _container_is_bulk_update_eligible,
    _is_system_container,
    _container_url,
    _coordinator_env,
    _ensure_env_devices,
    _ensure_hub_devices,
    _find_container,
    _find_git_stack,
    _find_stack,
    _env_device,
    _env_settings_url,
    _image_group_device,
    _image_url,
    _image_version_label,
    _is_update_disabled_by_label,
    _network_group_device,
    _network_url,
    _sched_device,
    _sched_key,
    _schedules_url,
    _section_url,
    _stack_device,
    _stack_has_system_container,
    _stack_url,
    _volume_group_device,
    _volume_model,
    _volume_url,
)

ENTRY_ID = "test_helpers_eid"

# ---------------------------------------------------------------------------
# _section_url and derived helpers
# ---------------------------------------------------------------------------


def test_section_url_appends_section():
    assert (
        _section_url("http://dh.test:3000", "containers")
        == "http://dh.test:3000/containers"
    )


def test_section_url_strips_trailing_slash():
    assert (
        _section_url("http://dh.test:3000/", "stacks") == "http://dh.test:3000/stacks"
    )


def test_section_url_empty_base_returns_none():
    assert _section_url("", "containers") is None


def test_section_url_strips_leading_and_trailing_whitespace():
    """A base URL stored with surrounding whitespace still gives valid
    links: a space before the path breaks every "open in Dockhand" link
    in the browser. The config flow strips it too (test_config_flow.py);
    this covers entries saved before that, since every _*_url() helper
    goes through _section_url."""
    assert (
        _section_url(" http://dh.test:3000 ", "containers")
        == "http://dh.test:3000/containers"
    )


def test_section_url_whitespace_only_base_returns_none():
    assert _section_url("   ", "containers") is None


def test_container_url():
    assert _container_url("http://dh.test:3000") == "http://dh.test:3000/containers"


def test_stack_url():
    assert _stack_url("http://dh.test:3000") == "http://dh.test:3000/stacks"


def test_network_url():
    assert _network_url("http://dh.test:3000") == "http://dh.test:3000/networks"


def test_volume_url():
    assert _volume_url("http://dh.test:3000") == "http://dh.test:3000/volumes"


def test_image_url():
    assert _image_url("http://dh.test:3000") == "http://dh.test:3000/images"


def test_env_settings_url():
    assert (
        _env_settings_url("http://dh.test:3000", 5)
        == "http://dh.test:3000/settings?tab=environments&edit=5"
    )


def test_schedules_url():
    assert (
        _schedules_url("http://dh.test:3000")
        == "http://dh.test:3000/settings/schedules"
    )


def test_container_url_empty_base_returns_none():
    assert _container_url("") is None


# ---------------------------------------------------------------------------
# _env_device
# ---------------------------------------------------------------------------


def test_env_device_identifier():
    info = _env_device(ENTRY_ID, 1, "myenv", "http://dh.test:3000")
    assert ("dockhand", f"{ENTRY_ID}_env_1") in info["identifiers"]


def test_env_device_name():
    info = _env_device(ENTRY_ID, 1, "myenv", "http://dh.test:3000")
    assert info["name"] == "myenv"


def test_env_device_sets_hw_version_from_connection_type():
    info = _env_device(
        ENTRY_ID, 1, "myenv", "http://dh.test:3000", stats={"connectionType": "local"}
    )
    assert info["hw_version"] == "local"


def test_env_device_no_hw_version_when_stats_missing_connection():
    info = _env_device(ENTRY_ID, 1, "myenv", "http://dh.test:3000", stats={"cpu": 10})
    assert "hw_version" not in info


def test_env_device_no_hw_version_when_no_stats():
    info = _env_device(ENTRY_ID, 1, "myenv", "http://dh.test:3000")
    assert "hw_version" not in info


# ---------------------------------------------------------------------------
# Fixture: mock device registry for via_device_id tests
# ---------------------------------------------------------------------------


@pytest.fixture
def mock_dr(monkeypatch):
    """Patch helpers.dr so _device_entry_id resolves known identifiers to UUIDs.

    Returns (registry_map, mock_hass): populate registry_map with
    {identifier_string: uuid_string} before calling a factory function
    with mock_hass as the first argument.
    """
    registry_map: dict[str, str] = {}

    mock_reg = MagicMock()

    def _async_get_device_by_identifier(identifier, config_entry_id):
        key = identifier[1]
        if config_entry_id == ENTRY_ID and key in registry_map:
            dev = MagicMock()
            dev.id = registry_map[key]
            return dev
        return None

    mock_reg.async_get_device_by_identifier = _async_get_device_by_identifier

    mock_dr_module = MagicMock()
    mock_dr_module.async_get.return_value = mock_reg

    monkeypatch.setattr("custom_components.dockhand.helpers.dr", mock_dr_module)

    mock_hass = MagicMock()
    return registry_map, mock_hass


# ---------------------------------------------------------------------------
# _container_device
# ---------------------------------------------------------------------------


def test_container_device_identifier():
    info = _container_device(None, ENTRY_ID, "nginx", 1, "myenv", "http://dh.test:3000")
    assert ("dockhand", f"{ENTRY_ID}_container_1_nginx") in info["identifiers"]


def test_container_device_name_format():
    info = _container_device(None, ENTRY_ID, "nginx", 1, "myenv", "http://dh.test:3000")
    assert info["name"] == "myenv – Containers – nginx"


def test_container_device_via_containers_group_when_freestanding(mock_dr):
    registry_map, mock_hass = mock_dr
    parent_uuid = "uuid-containers-group-001"
    registry_map[f"{ENTRY_ID}_env_1_Containers"] = parent_uuid
    info = _container_device(
        mock_hass, ENTRY_ID, "nginx", 1, "myenv", "http://dh.test:3000", stack_name=None
    )
    assert info["via_device_id"] == parent_uuid


def test_container_device_via_stack_when_compose(mock_dr):
    registry_map, mock_hass = mock_dr
    parent_uuid = "uuid-stack-myapp-001"
    registry_map[f"{ENTRY_ID}_stack_1_myapp"] = parent_uuid
    info = _container_device(
        mock_hass,
        ENTRY_ID,
        "web",
        1,
        "myenv",
        "http://dh.test:3000",
        stack_name="myapp",
    )
    assert info["via_device_id"] == parent_uuid


def test_container_device_via_device_id_absent_when_parent_not_registered():
    """When hass is None (unit-test context), via_device_id is not set."""
    info = _container_device(None, ENTRY_ID, "nginx", 1, "myenv", "http://dh.test:3000")
    assert "via_device_id" not in info


def test_container_device_configuration_url():
    info = _container_device(None, ENTRY_ID, "nginx", 1, "myenv", "http://dh.test:3000")
    assert info["configuration_url"] == "http://dh.test:3000/containers"


# ---------------------------------------------------------------------------
# _stack_device
# ---------------------------------------------------------------------------


def test_stack_device_identifier():
    info = _stack_device(None, ENTRY_ID, "myapp", 1, "myenv", "http://dh.test:3000")
    assert ("dockhand", f"{ENTRY_ID}_stack_1_myapp") in info["identifiers"]


def test_stack_device_name_format():
    info = _stack_device(None, ENTRY_ID, "myapp", 1, "myenv", "http://dh.test:3000")
    assert info["name"] == "myenv – Stacks – myapp"


def test_stack_device_via_stacks_group(mock_dr):
    registry_map, mock_hass = mock_dr
    parent_uuid = "uuid-stacks-group-001"
    registry_map[f"{ENTRY_ID}_env_1_Stacks"] = parent_uuid
    info = _stack_device(
        mock_hass, ENTRY_ID, "myapp", 1, "myenv", "http://dh.test:3000"
    )
    assert info["via_device_id"] == parent_uuid


# ---------------------------------------------------------------------------
# Group device helpers
# ---------------------------------------------------------------------------


def test_network_group_device_identifier():
    info = _network_group_device(None, ENTRY_ID, 1, "myenv", "http://dh.test:3000")
    assert ("dockhand", f"{ENTRY_ID}_env_1_Networks") in info["identifiers"]


def test_network_group_device_via_env(mock_dr):
    registry_map, mock_hass = mock_dr
    parent_uuid = "uuid-env-1-device-001"
    registry_map[f"{ENTRY_ID}_env_1"] = parent_uuid
    info = _network_group_device(mock_hass, ENTRY_ID, 1, "myenv", "http://dh.test:3000")
    assert info["via_device_id"] == parent_uuid


def test_volume_group_device_identifier():
    info = _volume_group_device(None, ENTRY_ID, 1, "myenv", "http://dh.test:3000")
    assert ("dockhand", f"{ENTRY_ID}_env_1_Volumes") in info["identifiers"]


def test_image_group_device_identifier():
    info = _image_group_device(None, ENTRY_ID, 1, "myenv", "http://dh.test:3000")
    assert ("dockhand", f"{ENTRY_ID}_env_1_Images") in info["identifiers"]


# ---------------------------------------------------------------------------
# _sched_key / _sched_device
# ---------------------------------------------------------------------------


def test_sched_key_format():
    assert _sched_key({"id": 5, "type": "maintenance"}) == "5_maintenance"


def test_sched_device_identifier():
    info = _sched_device(
        None, ENTRY_ID, 5, "maintenance", "nightly", "http://dh.test:3000"
    )
    assert ("dockhand", f"{ENTRY_ID}_schedule_5_maintenance") in info["identifiers"]


def test_sched_device_name_format():
    info = _sched_device(
        None, ENTRY_ID, 5, "maintenance", "nightly", "http://dh.test:3000"
    )
    assert info["name"] == "Dockhand – Schedules – nightly"


def test_sched_device_via_schedules_hub(mock_dr):
    registry_map, mock_hass = mock_dr
    parent_uuid = "uuid-schedules-hub-001"
    registry_map[f"{ENTRY_ID}_schedules_hub"] = parent_uuid
    info = _sched_device(
        mock_hass, ENTRY_ID, 5, "maintenance", "nightly", "http://dh.test:3000"
    )
    assert info["via_device_id"] == parent_uuid


def test_sched_device_env_scoped_name_uses_environment_prefix():
    """An environment's schedule device is named after the environment,
    not "Dockhand", and sits under that environment's group."""
    info = _sched_device(
        None,
        ENTRY_ID,
        5,
        "container_update",
        "nightly",
        "http://dh.test:3000",
        environment_id=3,
        environment_name="Aurora",
    )
    assert info["name"] == "Aurora – Schedules – nightly"


def test_sched_device_env_scoped_via_group_device(mock_dr):
    registry_map, mock_hass = mock_dr
    parent_uuid = "uuid-env-3-schedules-001"
    registry_map[f"{ENTRY_ID}_env_3_Schedules"] = parent_uuid
    info = _sched_device(
        mock_hass,
        ENTRY_ID,
        5,
        "container_update",
        "nightly",
        "http://dh.test:3000",
        environment_id=3,
        environment_name="Aurora",
    )
    assert info["via_device_id"] == parent_uuid


def test_sched_device_env_scoped_falls_back_when_name_missing():
    """environmentName can legitimately be null on Dockhand's own data
    (confirmed from its /api/schedules source) even when environmentId is
    set — falls back to a generic but still environment-specific label,
    matching the same fallback pattern used elsewhere (e.g. the env hub's
    own "Environment {id}" default) rather than silently reverting to the
    "Dockhand" global prefix, which would misrepresent it as unscoped."""
    info = _sched_device(
        None,
        ENTRY_ID,
        5,
        "container_update",
        "nightly",
        "http://dh.test:3000",
        environment_id=3,
        environment_name=None,
    )
    assert info["name"] == "Environment 3 – Schedules – nightly"


def test_ensure_env_devices_schedule_name_uses_environment_prefix(hass):
    """The same through _ensure_env_devices(), the call site that
    registers the devices."""
    entry = _make_entry(hass)
    schedules = [
        {
            "id": 5,
            "type": "container_update",
            "name": "nightly",
            "environmentId": 3,
            "environmentName": "Aurora",
        }
    ]
    _ensure_env_devices(
        hass,
        entry.entry_id,
        "http://dh.test:3000",
        3,
        "Aurora",
        schedules=schedules,
        enable_schedules=True,
    )
    device = _device_by_id_suffix(hass, entry, "schedule_5_container_update")
    assert device is not None
    assert device.name == "Aurora – Schedules – nightly"


# ---------------------------------------------------------------------------
# image_repositories / image_groups
# ---------------------------------------------------------------------------


def test_an_image_belongs_to_each_repository_it_is_tagged_in():
    image = {
        "repoTags": ["jellyfin/jellyfin:latest", "jellyfin/jellyfin:10.11", "media:1"]
    }
    assert image_repositories(image) == ["jellyfin/jellyfin", "media"]


def test_a_registry_port_is_part_of_the_repository():
    assert image_repositories({"repoTags": ["registry.lan:5000/app:2"]}) == [
        "registry.lan:5000/app"
    ]
    assert image_tag("registry.lan:5000/app:2") == "2"
    assert tag_repository("registry.lan:5000/app") == "registry.lan:5000/app"
    assert image_tag("registry.lan:5000/app") == "latest"


def test_an_untagged_image_belongs_to_the_repository_its_digest_names():
    image = {"repoTags": ["<none>:<none>"], "repoDigests": ["nginx@sha256:abc"]}
    assert image_repositories(image) == ["nginx"]


def test_an_image_with_neither_is_untagged():
    assert image_repositories({"repoTags": [], "repoDigests": []}) == [UNTAGGED_IMAGES]
    assert image_repositories({}) == [UNTAGGED_IMAGES]


def test_two_tags_of_one_repository_are_one_group_and_each_image_counts_once():
    """jellyfin/jellyfin:latest and :1.0 on two images, and a third image
    tagged twice in the repository: one group of three images."""
    images = [
        {"id": "sha256:a", "repoTags": ["jellyfin/jellyfin:latest"]},
        {"id": "sha256:b", "repoTags": ["jellyfin/jellyfin:1.0"]},
        {
            "id": "sha256:c",
            "repoTags": ["jellyfin/jellyfin:10.11", "jellyfin/jellyfin:10"],
        },
        "not an image",
    ]
    groups = image_groups(images)
    assert list(groups) == ["jellyfin/jellyfin"]
    assert [short_image_id(i) for i in groups["jellyfin/jellyfin"]] == ["a", "b", "c"]


def test_short_image_id_without_a_prefix():
    assert short_image_id({"id": "deadbeef"}) == "deadbeef"
    assert short_image_id({}) == ""


# ---------------------------------------------------------------------------
# async_common_texts
# ---------------------------------------------------------------------------


async def test_common_texts_come_from_the_translations(hass):
    text = await async_common_texts(hass)
    assert text("release_notes_image", image="nginx:latest") == "Image: nginx:latest"


async def test_common_texts_without_home_assistant_give_the_key():
    text = await async_common_texts(None)
    assert text("release_notes_image", image="x") == "release_notes_image"


# ---------------------------------------------------------------------------
# _container_has_healthcheck
# ---------------------------------------------------------------------------


def test_has_healthcheck_healthy():
    assert _container_has_healthcheck({"health": "healthy"}) is True


def test_has_healthcheck_unhealthy():
    assert _container_has_healthcheck({"health": "unhealthy"}) is True


def test_has_healthcheck_starting():
    assert _container_has_healthcheck({"health": "starting"}) is True


def test_no_healthcheck_when_none():
    assert _container_has_healthcheck({"health": "none"}) is False


def test_no_healthcheck_when_unknown():
    assert _container_has_healthcheck({"health": "unknown"}) is False


def test_no_healthcheck_when_null():
    assert _container_has_healthcheck({"health": None}) is False


def test_no_healthcheck_when_missing():
    assert _container_has_healthcheck({}) is False


# ---------------------------------------------------------------------------
# _compose_project
# ---------------------------------------------------------------------------


def test_compose_project_returns_project_name():
    c = {"labels": {"com.docker.compose.project": "myapp"}}
    assert _compose_project(c) == "myapp"


def test_compose_project_none_for_freestanding():
    assert _compose_project({"labels": {}}) is None


def test_compose_project_none_for_no_labels():
    assert _compose_project({"name": "nginx"}) is None


def test_compose_project_none_for_none_container():
    assert _compose_project(None) is None


# ---------------------------------------------------------------------------
# _image_version_label
# ---------------------------------------------------------------------------


def test_image_version_label_returns_value():
    labels = {"org.opencontainers.image.version": "v3.1.0"}
    assert _image_version_label(labels) == "v3.1.0"


def test_image_version_label_strips_whitespace():
    labels = {"org.opencontainers.image.version": "  v3.1.0  "}
    assert _image_version_label(labels) == "v3.1.0"


def test_image_version_label_none_for_blank_value():
    labels = {"org.opencontainers.image.version": "   "}
    assert _image_version_label(labels) is None


def test_image_version_label_none_when_missing():
    assert _image_version_label({"some.other.label": "x"}) is None


def test_image_version_label_none_for_no_labels():
    assert _image_version_label({}) is None
    assert _image_version_label(None) is None


# ---------------------------------------------------------------------------
# _extract_runtime_config
# ---------------------------------------------------------------------------


def test_extract_runtime_config_normal_values():
    from custom_components.dockhand.helpers import _extract_runtime_config

    inspect_data = {
        "HostConfig": {
            "Memory": 536870912,
            "NanoCpus": 1500000000,
            "PidsLimit": 100,
            "RestartPolicy": {"Name": "unless-stopped"},
        }
    }
    result = _extract_runtime_config(inspect_data)
    assert result == {
        "memory": 536870912,
        "nano_cpus": 1500000000,
        "pids_limit": 100,
        "restart_policy": "unless-stopped",
    }


def test_extract_runtime_config_unlimited_defaults():
    """Memory/NanoCpus 0 = unlimited (Docker's own convention); PidsLimit
    missing entirely also means unlimited, represented as -1 to match
    Docker's own sentinel for this field; RestartPolicy missing means "no"."""
    from custom_components.dockhand.helpers import _extract_runtime_config

    result = _extract_runtime_config({"HostConfig": {}})
    assert result == {
        "memory": 0,
        "nano_cpus": 0,
        "pids_limit": -1,
        "restart_policy": "no",
    }


def test_extract_runtime_config_explicit_pids_limit_zero_preserved():
    """PidsLimit=0 is an explicit value from Docker, distinct from the key
    being absent — our -1 "unlimited" default only kicks in when the key
    is truly missing, so an explicit 0 is passed through as-is."""
    from custom_components.dockhand.helpers import _extract_runtime_config

    result = _extract_runtime_config({"HostConfig": {"PidsLimit": 0}})
    assert result["pids_limit"] == 0


def test_extract_runtime_config_missing_host_config():
    from custom_components.dockhand.helpers import _extract_runtime_config

    assert _extract_runtime_config({}) == {
        "memory": 0,
        "nano_cpus": 0,
        "pids_limit": -1,
        "restart_policy": "no",
    }


# ---------------------------------------------------------------------------
# _ensure_env_devices
# ---------------------------------------------------------------------------


def _make_entry(hass):
    from pytest_homeassistant_custom_component.common import MockConfigEntry

    entry = MockConfigEntry(domain="dockhand", data={}, title="test")
    entry.add_to_hass(hass)
    return entry


def _device_ids(hass, entry) -> set[str]:
    """Return bare identifier suffixes (entry_id prefix stripped)."""
    from homeassistant.helpers import device_registry as dr

    devs = dr.async_entries_for_config_entry(dr.async_get(hass), entry.entry_id)
    prefix = f"{entry.entry_id}_"
    result = set()
    for d in devs:
        raw = next(iter(d.identifiers))[1]
        result.add(raw.removeprefix(prefix))
    return result


def _device_by_id_suffix(hass, entry, id_suffix: str):
    """Find a device by bare identifier suffix (entry_id prefix is added internally)."""
    from homeassistant.helpers import device_registry as dr

    devs = dr.async_entries_for_config_entry(dr.async_get(hass), entry.entry_id)
    full_id = f"{entry.entry_id}_{id_suffix}"
    for d in devs:
        if next(iter(d.identifiers))[1] == full_id:
            return d
    return None


def test_ensure_env_devices_stack_model_reflects_source_type(hass):
    """_ensure_env_devices() registers stack devices on every update,
    separately from the entities' device_info (_stack_device()): both
    must give the same model, or each poll would overwrite the other's."""
    entry = _make_entry(hass)
    stacks = [{"name": "myapp", "sourceType": "git"}]
    _ensure_env_devices(
        hass, entry.entry_id, "http://dh.test:3000", 1, "myenv", stacks=stacks
    )
    device = _device_by_id_suffix(hass, entry, "stack_1_myapp")
    assert device is not None
    assert device.model == "Git Stack"


def test_ensure_env_devices_stack_model_internal(hass):
    entry = _make_entry(hass)
    stacks = [{"name": "myapp", "sourceType": "internal"}]
    _ensure_env_devices(
        hass, entry.entry_id, "http://dh.test:3000", 1, "myenv", stacks=stacks
    )
    device = _device_by_id_suffix(hass, entry, "stack_1_myapp")
    assert device.model == "Internal Stack"


def test_ensure_env_devices_stack_model_untracked_when_source_type_absent(hass):
    """No sourceType at all (no stackSources DB record) — matches
    Dockhand's own frontend default of 'external', not a generic
    fallback."""
    entry = _make_entry(hass)
    stacks = [{"name": "myapp"}]
    _ensure_env_devices(
        hass, entry.entry_id, "http://dh.test:3000", 1, "myenv", stacks=stacks
    )
    device = _device_by_id_suffix(hass, entry, "stack_1_myapp")
    assert device.model == "Untracked Stack"


def test_ensure_env_devices_stack_model_survives_repeated_calls(hass):
    """_ensure_env_devices() runs on every coordinator update, so a second
    call with the same data keeps the model the first one set."""
    entry = _make_entry(hass)
    stacks = [{"name": "myapp", "sourceType": "git"}]
    for _ in range(3):
        _ensure_env_devices(
            hass, entry.entry_id, "http://dh.test:3000", 1, "myenv", stacks=stacks
        )
    device = _device_by_id_suffix(hass, entry, "stack_1_myapp")
    assert device.model == "Git Stack"


def test_ensure_env_devices_creates_env_hub(hass):
    entry = _make_entry(hass)
    _ensure_env_devices(hass, entry.entry_id, "http://dh.test:3000", 1, "myenv")
    assert "env_1" in _device_ids(hass, entry)


def test_ensure_env_devices_creates_containers_group_for_freestanding(hass):
    entry = _make_entry(hass)
    containers = [{"name": "nginx", "labels": {}}]
    _ensure_env_devices(
        hass,
        entry.entry_id,
        "http://dh.test:3000",
        1,
        "myenv",
        containers=containers,
    )
    assert "env_1_Containers" in _device_ids(hass, entry)


def test_ensure_env_devices_skips_containers_group_for_compose_only(hass):
    entry = _make_entry(hass)
    containers = [{"name": "web", "labels": {"com.docker.compose.project": "myapp"}}]
    _ensure_env_devices(
        hass,
        entry.entry_id,
        "http://dh.test:3000",
        1,
        "myenv",
        containers=containers,
    )
    assert "env_1_Containers" not in _device_ids(hass, entry)


def test_ensure_env_devices_creates_stacks_group_when_stacks(hass):
    entry = _make_entry(hass)
    stacks = [{"name": "myapp"}]
    _ensure_env_devices(
        hass,
        entry.entry_id,
        "http://dh.test:3000",
        1,
        "myenv",
        stacks=stacks,
    )
    ids = _device_ids(hass, entry)
    assert "env_1_Stacks" in ids
    assert "stack_1_myapp" in ids


def test_ensure_env_devices_creates_individual_stack_device(hass):
    entry = _make_entry(hass)
    stacks = [{"name": "alpha"}, {"name": "beta"}]
    _ensure_env_devices(
        hass,
        entry.entry_id,
        "http://dh.test:3000",
        1,
        "myenv",
        stacks=stacks,
    )
    ids = _device_ids(hass, entry)
    assert "stack_1_alpha" in ids
    assert "stack_1_beta" in ids


def test_ensure_env_devices_skips_individual_stack_device_with_empty_name(hass):
    """Stacks group is created for any non-empty stacks list, but the per-stack
    device is skipped when the stack name is empty."""
    entry = _make_entry(hass)
    stacks = [{"name": ""}]
    _ensure_env_devices(
        hass,
        entry.entry_id,
        "http://dh.test:3000",
        1,
        "myenv",
        stacks=stacks,
    )
    ids = _device_ids(hass, entry)
    # Group created (stacks list is truthy), but no individual device
    assert "env_1_Stacks" in ids
    assert "stack_1_" not in str(ids)


def test_ensure_env_devices_creates_networks_group_when_enabled(hass):
    entry = _make_entry(hass)
    _ensure_env_devices(
        hass,
        entry.entry_id,
        "http://dh.test:3000",
        1,
        "myenv",
        networks=[{"id": "n1"}],
        enable_networks=True,
    )
    assert "env_1_Networks" in _device_ids(hass, entry)


def test_ensure_env_devices_skips_networks_group_when_disabled(hass):
    entry = _make_entry(hass)
    _ensure_env_devices(
        hass,
        entry.entry_id,
        "http://dh.test:3000",
        1,
        "myenv",
        networks=[{"id": "n1"}],
        enable_networks=False,
    )
    assert "env_1_Networks" not in _device_ids(hass, entry)


def test_ensure_env_devices_skips_networks_group_when_empty_list(hass):
    entry = _make_entry(hass)
    _ensure_env_devices(
        hass,
        entry.entry_id,
        "http://dh.test:3000",
        1,
        "myenv",
        networks=[],
        enable_networks=True,
    )
    assert "env_1_Networks" not in _device_ids(hass, entry)


def test_ensure_env_devices_creates_images_group_when_enabled(hass):
    entry = _make_entry(hass)
    _ensure_env_devices(
        hass,
        entry.entry_id,
        "http://dh.test:3000",
        1,
        "myenv",
        images=[{"id": "sha256:abc"}],
        enable_images=True,
    )
    assert "env_1_Images" in _device_ids(hass, entry)


def test_ensure_env_devices_creates_volumes_group_when_enabled(hass):
    entry = _make_entry(hass)
    _ensure_env_devices(
        hass,
        entry.entry_id,
        "http://dh.test:3000",
        1,
        "myenv",
        volumes=[{"name": "mydata", "usedBy": []}, {"driver": "local"}],
        enable_volumes=True,
    )
    assert {"env_1_Volumes", "volume_1_mydata"} <= _device_ids(hass, entry)
    registry = dr.async_get(hass)
    volume = _device_by_identifier(
        registry, (DOMAIN, f"{entry.entry_id}_volume_1_mydata"), entry.entry_id
    )
    group = _device_by_identifier(
        registry, (DOMAIN, f"{entry.entry_id}_env_1_Volumes"), entry.entry_id
    )
    assert volume is not None and group is not None
    assert volume.via_device_id == group.id
    assert volume.model == "Volume"


@pytest.mark.parametrize(
    ("driver", "model"),
    [("local", "Local Volume"), ("rclone", "rclone Volume"), (None, "Volume")],
)
def test_volume_model_is_its_driver(driver, model):
    assert _volume_model(driver) == model


def test_ensure_env_devices_is_idempotent(hass):
    entry = _make_entry(hass)
    stacks = [{"name": "app"}]
    for _ in range(3):
        _ensure_env_devices(
            hass,
            entry.entry_id,
            "http://dh.test:3000",
            1,
            "myenv",
            stacks=stacks,
        )
    from homeassistant.helpers import device_registry as dr

    devs = dr.async_entries_for_config_entry(dr.async_get(hass), entry.entry_id)
    ids = [next(iter(d.identifiers))[1] for d in devs]
    assert len(ids) == len(set(ids))  # no duplicates


# ---------------------------------------------------------------------------
# _ensure_hub_devices
# ---------------------------------------------------------------------------


def test_ensure_hub_devices_creates_schedules_hub(hass):
    entry = _make_entry(hass)
    _ensure_hub_devices(hass, entry.entry_id, "http://dh.test:3000", schedules=[])
    assert "schedules_hub" in _device_ids(hass, entry)


def test_ensure_hub_devices_creates_per_schedule_device(hass):
    entry = _make_entry(hass)
    schedules = [{"id": 5, "type": "maintenance", "name": "nightly"}]
    _ensure_hub_devices(
        hass, entry.entry_id, "http://dh.test:3000", schedules=schedules
    )
    assert "schedule_5_maintenance" in _device_ids(hass, entry)


def test_ensure_hub_devices_creates_multiple_schedules(hass):
    entry = _make_entry(hass)
    schedules = [
        {"id": 1, "type": "backup", "name": "nightly-backup"},
        {"id": 2, "type": "maintenance", "name": "weekly-clean"},
    ]
    _ensure_hub_devices(
        hass, entry.entry_id, "http://dh.test:3000", schedules=schedules
    )
    ids = _device_ids(hass, entry)
    assert "schedule_1_backup" in ids
    assert "schedule_2_maintenance" in ids


def test_ensure_hub_devices_skips_schedule_with_no_id(hass):
    entry = _make_entry(hass)
    schedules = [{"id": None, "type": "maintenance", "name": "bad"}]
    _ensure_hub_devices(
        hass, entry.entry_id, "http://dh.test:3000", schedules=schedules
    )
    ids = _device_ids(hass, entry)
    # Only hub itself, no schedule device
    assert ids == {"schedules_hub"}


def test_ensure_hub_devices_is_idempotent(hass):
    entry = _make_entry(hass)
    schedules = [{"id": 5, "type": "maintenance", "name": "nightly"}]
    for _ in range(3):
        _ensure_hub_devices(
            hass, entry.entry_id, "http://dh.test:3000", schedules=schedules
        )
    from homeassistant.helpers import device_registry as dr

    devs = dr.async_entries_for_config_entry(dr.async_get(hass), entry.entry_id)
    ids = [next(iter(d.identifiers))[1] for d in devs]
    assert len(ids) == len(set(ids))


# ---------------------------------------------------------------------------
# _network_group_device / _volume_group_device / _image_group_device
# — via_device and configuration_url (identifier already tested above)
# ---------------------------------------------------------------------------


def test_network_group_device_configuration_url():
    info = _network_group_device(None, ENTRY_ID, 1, "myenv", "http://dh.test:3000")
    assert info["configuration_url"] == "http://dh.test:3000/networks"


def test_volume_group_device_via_env(mock_dr):
    registry_map, mock_hass = mock_dr
    parent_uuid = "uuid-env-1-device-002"
    registry_map[f"{ENTRY_ID}_env_1"] = parent_uuid
    info = _volume_group_device(mock_hass, ENTRY_ID, 1, "myenv", "http://dh.test:3000")
    assert info["via_device_id"] == parent_uuid


def test_volume_group_device_configuration_url():
    info = _volume_group_device(None, ENTRY_ID, 1, "myenv", "http://dh.test:3000")
    assert info["configuration_url"] == "http://dh.test:3000/volumes"


def test_image_group_device_via_env(mock_dr):
    registry_map, mock_hass = mock_dr
    parent_uuid = "uuid-env-1-device-003"
    registry_map[f"{ENTRY_ID}_env_1"] = parent_uuid
    info = _image_group_device(mock_hass, ENTRY_ID, 1, "myenv", "http://dh.test:3000")
    assert info["via_device_id"] == parent_uuid


def test_image_group_device_configuration_url():
    info = _image_group_device(None, ENTRY_ID, 1, "myenv", "http://dh.test:3000")
    assert info["configuration_url"] == "http://dh.test:3000/images"


def test_image_group_device_name():
    info = _image_group_device(None, ENTRY_ID, 2, "prodenv", "http://dh.test:3000")
    assert info["name"] == "prodenv \u2013 Images"


def test_volume_group_device_name():
    info = _volume_group_device(None, ENTRY_ID, 2, "prodenv", "http://dh.test:3000")
    assert info["name"] == "prodenv \u2013 Volumes"


def test_network_group_device_name():
    info = _network_group_device(None, ENTRY_ID, 2, "prodenv", "http://dh.test:3000")
    assert info["name"] == "prodenv \u2013 Networks"


# ---------------------------------------------------------------------------
# _ensure_env_devices — individual container device creation
# ---------------------------------------------------------------------------


def test_ensure_env_devices_no_containers_group_when_all_compose_managed(hass):
    """Containers group is not created when every container is Compose-managed."""
    from custom_components.dockhand.helpers import _ensure_env_devices
    from homeassistant.helpers import device_registry as dr

    entry = _make_entry(hass)
    # compose.project label → compose-managed, not freestanding
    containers = [
        {
            "name": "web",
            "id": "abc",
            "state": "running",
            "labels": {"com.docker.compose.project": "myapp"},
        }
    ]
    _ensure_env_devices(
        hass,
        entry.entry_id,
        "http://dh.test:3000",
        1,
        "myenv",
        containers=containers,
    )
    devs = dr.async_entries_for_config_entry(dr.async_get(hass), entry.entry_id)
    ids = {next(iter(d.identifiers))[1] for d in devs}
    assert "env_1_Containers" not in ids


# ---------------------------------------------------------------------------
# _find_container, _find_stack, _find_git_stack
# ---------------------------------------------------------------------------


def _lookup_coordinator(env: dict) -> MagicMock:
    coordinator = MagicMock()
    coordinator.data = {"environments": {1: env}}
    return coordinator


def test_find_by_name_skips_what_is_not_an_item():
    web = {"id": "id-web", "name": "web"}
    coordinator = _lookup_coordinator(
        {
            "containers": [None, {"id": "id-anon"}, web],
            "stacks": ["junk", {"name": "app"}],
            "git_stacks": [{"stackName": "site"}],
        }
    )
    assert _find_container(coordinator, 1, "web") is web
    assert _find_stack(coordinator, 1, "app") == {"name": "app"}
    assert _find_git_stack(coordinator, 1, "site") == {"stackName": "site"}
    assert _find_container(coordinator, 2, "web") is None


def test_find_by_name_takes_the_first_of_a_duplicate_name():
    first, second = {"id": "a", "name": "web"}, {"id": "b", "name": "web"}
    coordinator = _lookup_coordinator({"containers": [first, second]})
    assert _find_container(coordinator, 1, "web") is first


def test_find_by_name_follows_a_poll():
    """A poll replaces the coordinator's data, and the lookup follows it."""
    coordinator = _lookup_coordinator({"containers": [{"name": "web"}]})
    assert _find_container(coordinator, 1, "db") is None
    coordinator.data = {"environments": {1: {"containers": [{"name": "db"}]}}}
    assert _find_container(coordinator, 1, "db") == {"name": "db"}


# ---------------------------------------------------------------------------
# _stack_has_system_container
# ---------------------------------------------------------------------------


def _stack_check(stack, all_containers) -> bool:
    coordinator = MagicMock()
    coordinator.data = {"environments": {1: {"containers": all_containers}}}
    return _stack_has_system_container(coordinator, 1, stack)


def test_stack_has_system_container_true_when_member_is_system():
    """stack['containers'] lists container IDs, not names (Dockhand's
    stacks.ts fills it from container.id), so membership is checked by
    ID."""
    stack = {"name": "infra", "containers": ["id-dockhand", "id-web"]}
    all_containers = [
        {"id": "id-dockhand", "name": "dockhand", "systemContainer": "dockhand"},
        {"id": "id-web", "name": "web", "systemContainer": None},
    ]
    assert _stack_check(stack, all_containers) is True


def test_stack_has_system_container_false_when_no_member_is_system():
    stack = {"name": "myapp", "containers": ["id-web", "id-db"]}
    all_containers = [
        {"id": "id-web", "name": "web", "systemContainer": None},
        {"id": "id-db", "name": "db", "systemContainer": None},
    ]
    assert _stack_check(stack, all_containers) is False


def test_stack_has_system_container_false_for_empty_container_list():
    stack = {"name": "myapp", "containers": []}
    all_containers = [
        {"id": "id-dockhand", "name": "dockhand", "systemContainer": "dockhand"}
    ]
    assert _stack_check(stack, all_containers) is False


def test_stack_has_system_container_false_for_none_stack():
    assert _stack_check(None, []) is False


def test_stack_has_system_container_false_when_ids_dont_match():
    """The stack's container IDs must actually match an entry in the
    full container list — an ID that doesn't appear there at all (e.g.
    a stale ID after recreation) is not treated as a match."""
    stack = {"name": "myapp", "containers": ["id-ghost"]}
    all_containers = [
        {"id": "id-dockhand", "name": "dockhand", "systemContainer": "dockhand"}
    ]
    assert _stack_check(stack, all_containers) is False


def test_stack_has_system_container_ignores_name_collision_with_id():
    """A container whose name equals another container's ID string must
    not match: only ID-to-ID equality counts."""
    stack = {"name": "myapp", "containers": ["dockhand"]}  # looks like a name!
    all_containers = [
        {"id": "id-dockhand", "name": "dockhand", "systemContainer": "dockhand"}
    ]
    assert _stack_check(stack, all_containers) is False


# ---------------------------------------------------------------------------
# _container_has_pending_update
# ---------------------------------------------------------------------------


def test_container_has_pending_update_true_via_tier1_only():
    container = {"id": "id-web"}
    assert _container_has_pending_update(container, {"id-web"}, None) is True


def test_container_has_pending_update_true_via_tier2_only():
    """Tier 2's hasUpdate alone is a valid reason, even with an empty
    Tier 1 pending set — Tier 2 can catch real digest-level updates
    Dockhand's own cheap scheduled check hasn't (yet)."""
    container = {"id": "id-web"}
    update_env_data = {"id-web": {"containerName": "web", "hasUpdate": True}}
    assert _container_has_pending_update(container, set(), update_env_data) is True


def test_container_has_pending_update_false_when_neither_tier_says_so():
    container = {"id": "id-web"}
    update_env_data = {"id-web": {"containerName": "web", "hasUpdate": False}}
    assert _container_has_pending_update(container, set(), update_env_data) is False


def test_container_has_pending_update_false_for_no_container_id():
    assert _container_has_pending_update({}, {"id-web"}, None) is False


def test_container_has_pending_update_ignores_stale_tier2_entry():
    """A Tier 2 entry under an ID the container no longer has (from before
    an update recreated it) doesn't count: looking up the container's
    current ID leaves it out, where a lookup by name would keep a finished
    update pending until Tier 2's next poll."""
    container = {"id": "id-web-new"}  # recreated since Tier 2 last ran
    update_env_data = {"id-web-old": {"containerName": "web", "hasUpdate": True}}
    assert _container_has_pending_update(container, set(), update_env_data) is False


def test_container_has_pending_update_tier1_still_wins_over_stale_tier2():
    """Even when Tier 2's cached entry is stale/invisible for the current
    id, Tier 1's own live signal must still be honored on its own."""
    container = {"id": "id-web-new"}
    update_env_data = {"id-web-old": {"containerName": "web", "hasUpdate": True}}
    assert (
        _container_has_pending_update(container, {"id-web-new"}, update_env_data)
        is True
    )


def test_container_has_pending_update_handles_none_update_env_data():
    """update_env_data is None when Tier 2 (update_coordinator) isn't
    configured at all — must behave exactly like Tier 1 alone."""
    container = {"id": "id-web"}
    assert _container_has_pending_update(container, {"id-web"}, None) is True
    assert _container_has_pending_update(container, set(), None) is False


# ---------------------------------------------------------------------------
# _container_is_bulk_update_eligible / _actionable_pending_update_container_ids
# ---------------------------------------------------------------------------


def test_container_is_bulk_update_eligible_true_for_normal_container():
    assert (
        _container_is_bulk_update_eligible({"id": "id-web", "systemContainer": None})
        is True
    )


def test_container_is_bulk_update_eligible_false_for_system_container():
    assert (
        _container_is_bulk_update_eligible(
            {"id": "id-dockhand", "systemContainer": "dockhand"}
        )
        is False
    )


def test_container_is_bulk_update_eligible_true_when_field_absent():
    """A container dict missing systemContainer entirely (rather than
    explicitly None) must still be treated as eligible, not excluded by
    a missing-key default working out the wrong way."""
    assert _container_is_bulk_update_eligible({"id": "id-web"}) is True


def test_actionable_pending_update_container_ids_excludes_system_containers():
    """The core safety guarantee this function exists for: a system
    container with a genuine pending update must never appear in its
    result, regardless of which tier flags it."""
    containers = [
        {"id": "id-web", "systemContainer": None},
        {"id": "id-dockhand", "systemContainer": "dockhand"},
    ]
    pending = {"id-web", "id-dockhand"}
    assert _actionable_pending_update_container_ids(containers, pending, None) == [
        "id-web"
    ]


def test_actionable_pending_update_container_ids_empty_when_only_system_pending():
    containers = [
        {"id": "id-web", "systemContainer": None},
        {"id": "id-dockhand", "systemContainer": "dockhand"},
    ]
    pending = {"id-dockhand"}
    assert _actionable_pending_update_container_ids(containers, pending, None) == []


def test_actionable_pending_update_container_ids_folds_in_tier_2():
    """Same Tier 1-or-Tier 2 definition as _container_has_pending_update,
    applied per container, not just Tier 1's cached set."""
    containers = [{"id": "id-web", "systemContainer": None}]
    update_env_data = {"id-web": {"hasUpdate": True}}
    assert _actionable_pending_update_container_ids(
        containers, set(), update_env_data
    ) == ["id-web"]


def test_a_check_catches_a_system_container_the_list_misses():
    """Dockhand's containers list classifies the image as Docker lists it,
    which can be a bare id; check-updates classifies the configured image.
    Either tier's check result is enough."""
    container = {"id": "id-dockhand", "image": "sha256:53fd", "systemContainer": None}
    tier2 = {"id-dockhand": {"hasUpdate": True, "systemContainer": "dockhand"}}
    tier1 = {"id-dockhand": {"hasImageUpdate": True, "systemContainer": "dockhand"}}
    assert _is_system_container(container) is False
    assert _is_system_container(container, update_env_data=tier2) is True
    assert _is_system_container(container, pending_details=tier1) is True
    assert _container_is_bulk_update_eligible(container, tier1) is False
    assert _actionable_pending_update_container_ids([container], set(), tier2) == []
    assert (
        _actionable_pending_update_container_ids(
            [container], {"id-dockhand"}, None, tier1
        )
        == []
    )


def test_actionable_pending_update_container_ids_skips_containers_without_id():
    containers = [{"systemContainer": None}]
    assert _actionable_pending_update_container_ids(containers, {"id-web"}, None) == []


# ---------------------------------------------------------------------------
# _coordinator_env / _all_envs — null-safety for Dockhand sending an
# explicit null, and a single accessor shared by all three coordinators
# ---------------------------------------------------------------------------
#
# Dockhand sends some keys present but null rather than absent
# (github.com/raetha/ha-dockhand/issues/20), and `dict.get(key, {})` only
# supplies the default for an absent key: the next `.get()` would raise
# AttributeError on None. These helpers use `or` instead, which covers both.
# The fast, slow and update coordinators share one shape,
# {"environments": {env_id: {...}}}, so one accessor serves all three.


def test_coordinator_env_missing_key_entirely():
    assert _coordinator_env({}, 1) == {}
    assert _coordinator_env(None, 1) == {}


def test_coordinator_env_environments_key_explicitly_null():
    """ "environments" present but null, not absent."""
    assert _coordinator_env({"environments": None}, 1) == {}


def test_coordinator_env_specific_env_id_explicitly_null():
    """An environment's slice of coordinator data present but null."""
    assert _coordinator_env({"environments": {1: None, 2: {"host": {}}}}, 1) == {}


def test_coordinator_env_returns_real_data_when_present():
    data = {"environments": {1: {"host": {"cpus": 8}}}}
    assert _coordinator_env(data, 1) == {"host": {"cpus": 8}}


def test_all_envs_missing_key_entirely():
    assert _all_envs({}) == {}
    assert _all_envs(None) == {}


def test_all_envs_environments_key_explicitly_null():
    assert _all_envs({"environments": None}) == {}


def test_all_envs_returns_real_data_when_present():
    data = {"environments": {1: {"host": {}}, 2: {"host": {}}}}
    assert _all_envs(data) == {1: {"host": {}}, 2: {"host": {}}}


def test_already_registered_without_a_unique_id_is_never_registered(hass):
    from custom_components.dockhand.helpers import already_registered

    known: set[str] = set()
    assert already_registered(hass, known, "sensor", None) is False
    assert known == set()


async def test_dockhand_action_returns_the_result():
    async def ok() -> str:
        return "done"

    assert await async_dockhand_action(ok()) == "done"


@pytest.mark.parametrize(
    ("error", "translation_key"),
    [
        (DockhandPermissionError("403"), "permission_denied"),
        (DockhandAuthError("401"), "token_invalid"),
        (DockhandUnexpectedResponseError("shape"), "unexpected_response"),
        (DockhandFailedError(), "dockhand_failed"),
        (DockhandError("HTTP 500: boom"), "action_failed"),
        (TimeoutError(), "cannot_connect"),
        (ClientConnectionError(), "cannot_connect"),
        (ValueError("bug"), "action_failed"),
    ],
)
async def test_dockhand_action_turns_failures_into_user_errors(
    error: Exception, translation_key: str
):
    async def fail() -> None:
        raise error

    with pytest.raises(HomeAssistantError) as exc_info:
        await async_dockhand_action(fail())
    assert exc_info.value.translation_key == translation_key
    assert exc_info.value.__cause__ is error


def test_create_issue_links_the_entry_where_home_assistant_can(monkeypatch):
    calls = []

    def current(hass, domain, issue_id, *, config_entry_id=None, **kwargs):
        calls.append((domain, issue_id, config_entry_id))

    monkeypatch.setattr(
        "custom_components.dockhand.helpers.ir.async_create_issue", current
    )
    create_issue(MagicMock(), "entry_a", "x", is_fixable=False)
    assert calls == [("dockhand", "x", "entry_a")]


def test_create_issue_without_entry_links_before_2026_11(monkeypatch):
    calls = []

    def before(hass, domain, issue_id, *, is_fixable):
        calls.append((domain, issue_id))

    monkeypatch.setattr(
        "custom_components.dockhand.helpers.ir.async_create_issue", before
    )
    create_issue(MagicMock(), "entry_a", "x", is_fixable=False)
    assert calls == [("dockhand", "x")]


def test_device_fields_reads_both_kinds_of_device_info():
    """Before Home Assistant 2026.11 a DeviceInfo is a dict; from then on a
    dataclass whose mapping use (`**info`) 2026.12 deprecates, read through
    as_dict() instead."""
    from custom_components.dockhand.helpers import device_fields

    class DataclassDeviceInfo:
        def as_dict(self):
            return {"name": "web", "model": "Container"}

        def keys(self):  # pragma: no cover - must not be called
            raise AssertionError("unpacked as a mapping")

    assert device_fields(DataclassDeviceInfo()) == {"name": "web", "model": "Container"}
    assert device_fields({"name": "web"}) == {"name": "web"}
