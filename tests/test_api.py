"""
Tests for DockhandClient (api.py).

Covers: _request (all paths), async_probe, API endpoint URL construction,
        Bearer token header, Accept: application/json header,
        container/stack actions, host info, update-check settings,
        batch-update-stream, and job polling.
"""

from __future__ import annotations

import logging
from contextlib import asynccontextmanager
from unittest.mock import AsyncMock, MagicMock

import pytest

from custom_components.dockhand.api import (
    DockhandAuthError,
    DockhandClient,
    DockhandEnvUnreachableError,
    DockhandError,
    DockhandFailedError,
    DockhandNotFoundError,
    DockhandPermissionError,
    DockhandUnexpectedResponseError,
)


def _resp(status=200, json_data=None, text="", content_type=""):
    r = MagicMock()
    r.status = status
    r.headers = {"Content-Type": content_type} if content_type else {}
    r.json = (
        AsyncMock(return_value=json_data)
        if json_data is not None
        else AsyncMock(side_effect=ValueError("no json"))
    )
    r.text = AsyncMock(return_value=text)
    return r


def _session(response):
    s = MagicMock()

    @asynccontextmanager
    async def _ctx(*a, **kw):
        yield response

    s.request = MagicMock(return_value=_ctx())
    return s


def _client(session=None, token=None):
    """Build a DockhandClient with an optional Bearer token."""
    cfg = {"api_url": "http://dh.test:3000"}
    if token:
        cfg["api_token"] = token
    return DockhandClient(session or MagicMock(), cfg)


# ---------------------------------------------------------------------------
# _request
# ---------------------------------------------------------------------------


async def test_request_401_raises_auth_error():
    with pytest.raises(DockhandAuthError, match="Unauthorized"):
        await _client(_session(_resp(401)))._request("GET", "/api/x")


async def test_request_4xx_raises_dockhand_error():
    with pytest.raises(DockhandError, match="404"):
        await _client(_session(_resp(404, text="nf")))._request("GET", "/api/x")


async def test_request_5xx_raises_dockhand_error():
    with pytest.raises(DockhandError, match="HTTP 500: boom") as exc_info:
        await _client(_session(_resp(500, text="boom")))._request("GET", "/api/x")
    assert type(exc_info.value) is DockhandError


async def test_request_403_raises_permission_error():
    with pytest.raises(DockhandPermissionError, match="403"):
        await _client(_session(_resp(403, text="Permission denied")))._request(
            "GET", "/api/x"
        )


async def test_request_404_raises_not_found_error():
    with pytest.raises(DockhandNotFoundError, match="404"):
        await _client(_session(_resp(404, text="nf")))._request("GET", "/api/x")


async def test_request_other_4xx_is_not_a_not_found_error():
    with pytest.raises(DockhandError) as exc_info:
        await _client(_session(_resp(403, text="denied")))._request("GET", "/api/x")
    assert not isinstance(exc_info.value, DockhandNotFoundError)


async def test_request_200_returns_json():
    r = await _client(_session(_resp(200, {"k": "v"})))._request("GET", "/api/x")
    assert r == {"k": "v"}


async def test_request_unreachable_environment_is_not_an_empty_list():
    """Dockhand answers `[]` for an environment whose Docker it can't reach,
    with a header saying so: that's a failed fetch, not "nothing there"."""
    resp = _resp(200, json_data=[])
    resp.headers = {"X-Dockhand-Env-Error": "unreachable"}
    with pytest.raises(DockhandEnvUnreachableError, match="unreachable"):
        await _client(_session(resp)).async_get_containers(1)


async def test_request_200_web_page_is_not_dockhands_api(caplog):
    """Home Assistant's own page for a Dockhand app answers 200 with HTML."""
    page = "<!DOCTYPE html><html><head><title>Home Assistant</title>"
    resp = _resp(200, text=page, content_type="text/html; charset=utf-8")
    with (
        caplog.at_level(logging.DEBUG, logger="custom_components.dockhand.api"),
        pytest.raises(
            DockhandUnexpectedResponseError, match="a web page that isn't Dockhand"
        ) as err,
    ):
        await _client(_session(resp))._request("GET", "/api/x")
    assert "HTTP 200, text/html" in str(err.value)
    assert "check that the API URL" in str(err.value)
    assert "Home Assistant</title>" in caplog.text


async def test_request_200_other_text_is_not_dockhands_api():
    with pytest.raises(DockhandUnexpectedResponseError, match="something that") as err:
        await _client(_session(_resp(200, text="plain")))._request("GET", "/api/x")
    assert "no content type" in str(err.value)


async def test_request_body_that_cannot_be_read_still_raises():
    resp = _resp(200)
    resp.text = AsyncMock(side_effect=UnicodeDecodeError("utf-8", b"", 0, 1, "x"))
    with pytest.raises(DockhandUnexpectedResponseError):
        await _client(_session(resp))._request("GET", "/api/x")


async def test_request_correct_url_constructed():
    s = _session(_resp(200, {}))
    await _client(s)._request("GET", "/api/environments")
    url = s.request.call_args.args[1]
    assert url == "http://dh.test:3000/api/environments"


async def test_request_bearer_token_in_header_when_token_set():
    s = _session(_resp(200, {}))
    await _client(s, token="dh_mytoken")._request("GET", "/api/x")
    headers = s.request.call_args.kwargs.get("headers", {})
    assert headers.get("Authorization") == "Bearer dh_mytoken"


async def test_request_no_auth_header_when_no_token():
    """No-auth install: no Authorization header should be sent."""
    s = _session(_resp(200, {}))
    await _client(s)._request("GET", "/api/x")
    headers = s.request.call_args.kwargs.get("headers", {})
    assert "Authorization" not in headers


async def test_request_accept_json_header_always_set():
    """Accept: application/json must be present on every request."""
    s = _session(_resp(200, {}))
    await _client(s, token="dh_tok")._request("GET", "/api/x")
    headers = s.request.call_args.kwargs.get("headers", {})
    assert headers.get("Accept") == "application/json"


async def test_request_accept_json_without_token():
    """Accept header must also be set on no-auth requests."""
    s = _session(_resp(200, {}))
    await _client(s)._request("GET", "/api/x")
    headers = s.request.call_args.kwargs.get("headers", {})
    assert headers.get("Accept") == "application/json"


# ---------------------------------------------------------------------------
# async_probe
# ---------------------------------------------------------------------------


async def test_probe_success_calls_host_with_no_env_param():
    c = _client(token="dh_tok")
    c._request = AsyncMock(
        return_value={"hostname": "docker-host", "platform": "linux"}
    )
    await c.async_probe()
    c._request.assert_called_once_with("GET", "/api/host")


@pytest.mark.parametrize(
    ("answer", "message"),
    [
        ({"result": "ok"}, "an object with result"),
        ({"hostname": "h"}, "an object with hostname"),
        ({}, "no keys"),
    ],
)
async def test_probe_refuses_an_answer_that_isnt_dockhands(answer, message):
    c = _client()
    c._request = AsyncMock(return_value=answer)
    with pytest.raises(DockhandUnexpectedResponseError, match=message):
        await c.async_probe()


@pytest.mark.parametrize(
    ("answer", "message"),
    [
        ({"error": "Environment not found"}, "Dockhand said: Environment not found"),
        ({"message": "nope"}, "Dockhand said: nope"),
        (None, "got nothing"),
        ("text", "got str 'text'"),
    ],
)
async def test_unexpected_shapes_say_what_came_back(answer, message):
    c = _client()
    c._request = AsyncMock(return_value=answer)
    with pytest.raises(DockhandUnexpectedResponseError, match=message):
        await c._get_list("/api/x")


async def test_probe_propagates_auth_error():
    c = _client(token="dh_tok")
    c._request = AsyncMock(side_effect=DockhandAuthError("401"))
    with pytest.raises(DockhandAuthError):
        await c.async_probe()


async def test_probe_propagates_other_error():
    c = _client(token="dh_tok")
    c._request = AsyncMock(side_effect=DockhandError("500"))
    with pytest.raises(DockhandError):
        await c.async_probe()


# ---------------------------------------------------------------------------
# Endpoint URL construction
# ---------------------------------------------------------------------------


@pytest.fixture
def client_with_mock_request():
    c = _client(token="dh_tok")
    c._request = AsyncMock(return_value=[])
    return c


async def test_get_environments(client_with_mock_request):
    await client_with_mock_request.async_get_environments()
    assert client_with_mock_request._request.call_args.args[1] == "/api/environments"


async def test_get_dashboard_stats(client_with_mock_request):
    client_with_mock_request._request.return_value = {}
    await client_with_mock_request.async_get_dashboard_stats(7)
    assert (
        client_with_mock_request._request.call_args.args[1]
        == "/api/dashboard/stats?env=7"
    )


async def test_env_id_is_url_encoded(client_with_mock_request):
    """Defense in depth: env_id (and every other identifier this client
    builds URLs from) ultimately comes from Dockhand's own API responses,
    not directly from user input. If a Dockhand release were ever
    compromised, a malicious response could return a crafted identifier
    specifically to inject extra query parameters into the next request
    this integration makes back to it — confirm that's neutralized rather
    than assume it, since a plain f-string interpolation (the previous
    implementation) would have passed an injected `&other_param=x` straight
    through unescaped."""
    client_with_mock_request._request.return_value = {}
    await client_with_mock_request.async_get_dashboard_stats("1&admin=true")
    assert (
        client_with_mock_request._request.call_args.args[1]
        == "/api/dashboard/stats?env=1%26admin%3Dtrue"
    )


async def test_container_id_is_url_encoded(client_with_mock_request):
    """Same defense-in-depth concern as env_id, but for a path segment
    rather than a query value — confirm a crafted container_id can't be
    used to escape into a different path (e.g. "../other-endpoint")."""
    client_with_mock_request._request.return_value = None
    await client_with_mock_request.async_start_container(2, "../evil")
    assert (
        client_with_mock_request._request.call_args.args[1]
        == "/api/containers/..%2Fevil/start?env=2"
    )


async def test_stack_name_with_legitimate_special_characters(
    client_with_mock_request,
):
    """Not just an attack scenario — a stack or container name containing a
    space or other URL-meaningful character is a legitimate, non-malicious
    case this encoding also has to get right."""
    client_with_mock_request._request.return_value = None
    await client_with_mock_request.async_start_stack(2, "my stack")
    assert (
        client_with_mock_request._request.call_args.args[1]
        == "/api/stacks/my%20stack/start?env=2"
    )


async def test_get_containers(client_with_mock_request):
    await client_with_mock_request.async_get_containers(2)
    assert (
        client_with_mock_request._request.call_args.args[1] == "/api/containers?env=2"
    )


async def test_get_stacks(client_with_mock_request):
    await client_with_mock_request.async_get_stacks(2)
    assert client_with_mock_request._request.call_args.args[1] == "/api/stacks?env=2"


async def test_get_stack_stats_url_and_list(client_with_mock_request):
    client_with_mock_request._request.return_value = [{"name": "myapp"}]
    assert await client_with_mock_request.async_get_stack_stats(2) == [
        {"name": "myapp"}
    ]
    assert (
        client_with_mock_request._request.call_args.args[1] == "/api/stack-stats?env=2"
    )


async def test_get_stack_stats_non_list_becomes_empty(client_with_mock_request):
    client_with_mock_request._request.return_value = {"error": "x"}
    assert await client_with_mock_request.async_get_stack_stats(2) == []


async def test_check_container_updates_url(client_with_mock_request):
    client_with_mock_request._request.return_value = []
    await client_with_mock_request.async_check_container_updates(2)
    assert (
        client_with_mock_request._request.call_args.args[1]
        == "/api/containers/check-updates?env=2"
    )


async def test_check_container_updates_extended_timeout(client_with_mock_request):
    """A real registry check across every container in an environment can
    legitimately take a minute or more — the default 30s timeout meant
    the client gave up (and any UI awaiting this, like the "Check for
    updates" button, saw its promise settle) well before Dockhand's
    server actually finished the check. See api.py's own comment on this
    call for the full story."""
    client_with_mock_request._request.return_value = []
    await client_with_mock_request.async_check_container_updates(2)
    assert client_with_mock_request._request.call_args.kwargs["timeout_seconds"] == 180


async def test_get_networks(client_with_mock_request):
    await client_with_mock_request.async_get_networks(2)
    assert client_with_mock_request._request.call_args.args[1] == "/api/networks?env=2"


async def test_get_images(client_with_mock_request):
    await client_with_mock_request.async_get_images(2)
    assert client_with_mock_request._request.call_args.args[1] == "/api/images?env=2"


async def test_get_volumes(client_with_mock_request):
    await client_with_mock_request.async_get_volumes(2)
    assert client_with_mock_request._request.call_args.args[1] == "/api/volumes?env=2"


async def test_get_volume_sizes(client_with_mock_request):
    """Docker's system df, keyed by volume name; a size Docker didn't work
    out (-1) and entries that aren't volumes are left out."""
    client_with_mock_request._request.return_value = {
        "diskUsage": {
            "Volumes": [
                {"Name": "db_data", "UsageData": {"Size": 4096, "RefCount": 1}},
                {"Name": "cache", "UsageData": {"Size": -1, "RefCount": 0}},
                {"Name": "no_usage"},
                "junk",
            ]
        }
    }
    r = await client_with_mock_request.async_get_volume_sizes(2)
    assert client_with_mock_request._request.call_args.args[1] == (
        "/api/system/disk?env=2"
    )
    assert r == {"db_data": 4096}


async def test_get_volume_sizes_when_dockhand_skips_disk_usage(
    client_with_mock_request,
):
    client_with_mock_request._request.return_value = {"diskUsage": None}
    assert await client_with_mock_request.async_get_volume_sizes(2) == {}


async def test_get_schedules_list(client_with_mock_request):
    client_with_mock_request._request.return_value = [{"id": "s1"}]
    r = await client_with_mock_request.async_get_schedules()
    assert r == [{"id": "s1"}]


async def test_get_schedules_dict_unwraps(client_with_mock_request):
    client_with_mock_request._request.return_value = {"schedules": [{"id": "s1"}]}
    r = await client_with_mock_request.async_get_schedules()
    assert r == [{"id": "s1"}]


async def test_get_schedules_bad_type_returns_empty(client_with_mock_request):
    client_with_mock_request._request.return_value = "oops"
    assert await client_with_mock_request.async_get_schedules() == []


# ---------------------------------------------------------------------------
# Container/stack actions
# ---------------------------------------------------------------------------


@pytest.fixture
def action_client():
    c = _client(token="dh_tok")
    c._request = AsyncMock(return_value=None)
    return c


async def test_start_container(action_client):
    await action_client.async_start_container(1, "cid")
    assert action_client._request.call_args.args == (
        "POST",
        "/api/containers/cid/start?env=1",
    )


async def test_stop_container(action_client):
    await action_client.async_stop_container(1, "cid")
    assert action_client._request.call_args.args == (
        "POST",
        "/api/containers/cid/stop?env=1",
    )


async def test_restart_container(action_client):
    await action_client.async_restart_container(1, "cid")
    assert action_client._request.call_args.args == (
        "POST",
        "/api/containers/cid/restart?env=1",
    )


@pytest.mark.parametrize("action", ["pause", "unpause"])
async def test_pause_and_unpause_container(action_client, action: str):
    await getattr(action_client, f"async_{action}_container")(1, "cid")
    assert action_client._request.call_args.args == (
        "POST",
        f"/api/containers/cid/{action}?env=1",
    )


async def test_recreate_container_sends_the_current_name_and_image(action_client):
    action_client._request.return_value = {"success": True, "id": "new"}
    result = await action_client.async_recreate_container(
        1, "cid", name="web", image="nginx:1", pull=True, start=False
    )
    assert result == {"success": True, "id": "new"}
    call = action_client._request.call_args
    assert call.args == ("POST", "/api/containers/cid/update?env=1")
    assert call.kwargs["json"] == {
        "name": "web",
        "image": "nginx:1",
        "repullImage": True,
        "startAfterUpdate": False,
    }


async def test_recreate_container_tolerates_a_non_object_reply(action_client):
    action_client._request.return_value = "ok"
    assert (
        await action_client.async_recreate_container(
            1, "cid", name="web", image="nginx", pull=False, start=True
        )
        == {}
    )


@pytest.mark.parametrize(
    ("resource", "all_images", "path"),
    [
        ("images", False, "/api/prune/images?env=1&dangling=true"),
        ("images", True, "/api/prune/images?env=1&dangling=false"),
        ("volumes", True, "/api/prune/volumes?env=1"),
        ("build_cache", False, "/api/prune/build-cache?env=1&all=false"),
        ("build_cache", True, "/api/prune/build-cache?env=1&all=true"),
    ],
)
async def test_prune_returns_dockers_report(
    action_client, resource: str, all_images: bool, path: str
):
    action_client._request.return_value = {
        "success": True,
        "result": {"SpaceReclaimed": 5},
    }
    report = await action_client.async_prune(
        1, resource, all_images=all_images, all_build_cache=all_images
    )
    assert report == {"SpaceReclaimed": 5}
    assert action_client._request.call_args.args == ("POST", path)


@pytest.mark.parametrize(
    ("reply", "error", "message"),
    [
        ("not json", DockhandUnexpectedResponseError, "prune images"),
        (
            {"success": False, "error": "Failed to prune images"},
            DockhandError,
            "Failed to prune",
        ),
        ({"success": False}, DockhandFailedError, None),
    ],
)
async def test_prune_raises_when_dockhand_reports_a_failure(
    action_client, reply, error: type[Exception], message: str | None
):
    """Dockhand's own reason when it gives one; otherwise an error the action
    turns into a translated message, so no English of ours reaches users."""
    action_client._request.return_value = reply
    with pytest.raises(error, match=message) as exc_info:
        await action_client.async_prune(1, "images")
    assert type(exc_info.value) is error


async def test_prune_without_a_report(action_client):
    action_client._request.return_value = {"success": True, "result": None}
    assert await action_client.async_prune(1, "networks") == {}


async def test_run_schedule(action_client):
    action_client._request.return_value = {"success": True, "message": "ok"}
    await action_client.async_run_schedule("image_prune", 3)
    assert action_client._request.call_args.args == (
        "POST",
        "/api/schedules/image_prune/3/run",
    )


async def test_run_schedule_raises_when_the_task_fails(action_client):
    action_client._request.return_value = {"success": False, "message": "No disk"}
    with pytest.raises(DockhandError, match="No disk"):
        await action_client.async_run_schedule("backup", 3)


@pytest.mark.parametrize(
    ("system", "path"),
    [
        (False, "/api/schedules/image_prune/3/toggle"),
        (True, "/api/schedules/system/3/toggle"),
    ],
)
async def test_toggle_schedule_returns_the_new_state(
    action_client, system: bool, path: str
):
    action_client._request.return_value = {"success": True, "enabled": False}
    assert (
        await action_client.async_toggle_schedule("image_prune", 3, system=system)
        is False
    )
    assert action_client._request.call_args.args == ("POST", path)


@pytest.mark.parametrize("reply", [None, {"success": True}])
async def test_toggle_schedule_rejects_an_unexpected_reply(action_client, reply):
    action_client._request.return_value = reply
    with pytest.raises(DockhandError):
        await action_client.async_toggle_schedule("image_prune", 3)


async def test_start_stack(action_client):
    await action_client.async_start_stack(1, "myapp")
    assert action_client._request.call_args.args == (
        "POST",
        "/api/stacks/myapp/start?env=1",
    )


async def test_stop_stack(action_client):
    await action_client.async_stop_stack(1, "myapp")
    assert action_client._request.call_args.args == (
        "POST",
        "/api/stacks/myapp/stop?env=1",
    )


async def test_restart_stack(action_client):
    await action_client.async_restart_stack(1, "myapp")
    assert action_client._request.call_args.args == (
        "POST",
        "/api/stacks/myapp/restart?env=1",
    )


# ---------------------------------------------------------------------------
# Host info / update-check settings / batch-update-stream / jobs
# ---------------------------------------------------------------------------


async def test_get_host_info(client_with_mock_request):
    client_with_mock_request._request.return_value = {
        "environment": {"hawserVersion": "1.5.1"}
    }
    r = await client_with_mock_request.async_get_host_info(3)
    assert client_with_mock_request._request.call_args.args[1] == "/api/host?env=3"
    assert r["environment"]["hawserVersion"] == "1.5.1"


async def test_get_host_info_non_dict_response_returns_empty(client_with_mock_request):
    client_with_mock_request._request.return_value = "oops"
    assert await client_with_mock_request.async_get_host_info(3) == {}


async def test_get_update_check_settings(client_with_mock_request):
    client_with_mock_request._request.return_value = {
        "settings": {"enabled": True, "vulnerabilityCriteria": "critical_high"}
    }
    r = await client_with_mock_request.async_get_update_check_settings(5)
    assert (
        client_with_mock_request._request.call_args.args[1]
        == "/api/environments/5/update-check"
    )
    assert r["vulnerabilityCriteria"] == "critical_high"


async def test_get_update_check_settings_missing_settings_key_returns_empty(
    client_with_mock_request,
):
    client_with_mock_request._request.return_value = {}
    assert await client_with_mock_request.async_get_update_check_settings(5) == {}


async def test_get_version_notes_url_and_params(client_with_mock_request):
    client_with_mock_request._request.return_value = {
        "changelogUrl": "https://github.com/nginxinc/docker-nginx/releases",
        "source": "nginxinc/docker-nginx",
        "rateLimited": False,
        "notes": [],
    }
    result = await client_with_mock_request.async_get_version_notes(
        5, "abc123", ["16.3-alpine", "16.4-alpine"]
    )
    assert (
        client_with_mock_request._request.call_args.args[1]
        == "/api/containers/abc123/version-notes?env=5&versions=16.3-alpine%2C16.4-alpine"
    )
    assert result["source"] == "nginxinc/docker-nginx"


async def test_get_version_notes_non_dict_response_returns_empty(
    client_with_mock_request,
):
    client_with_mock_request._request.return_value = None
    assert (
        await client_with_mock_request.async_get_version_notes(5, "abc123", ["1.0"])
        == {}
    )


async def test_get_version_notes_empty_versions_produces_well_formed_url(
    client_with_mock_request,
):
    """versions=[] must still produce a well-formed URL — confirmed against
    Dockhand's own route (version-notes/+server.ts): it parses an empty
    `versions` query param the same way whether it's omitted or sent as
    an empty string (`.split(',').filter(Boolean)` on '' yields []), so
    ",".join([]) producing a bare "versions=" is correct and equivalent
    to omitting the param."""
    client_with_mock_request._request.return_value = {
        "changelogUrl": "https://github.com/nginxinc/docker-nginx/releases",
        "source": "nginxinc/docker-nginx",
        "rateLimited": False,
        "notes": [],
    }
    result = await client_with_mock_request.async_get_version_notes(5, "abc123", [])
    assert (
        client_with_mock_request._request.call_args.args[1]
        == "/api/containers/abc123/version-notes?env=5&versions="
    )
    assert result["changelogUrl"] == "https://github.com/nginxinc/docker-nginx/releases"


async def test_get_version_notes_encodes_special_characters(client_with_mock_request):
    """Container id and versions both get URL-encoded, same defense-in-depth
    reasoning as every other identifier this client builds URLs from — a
    crafted version string containing '&env=' must not inject an extra
    query parameter."""
    client_with_mock_request._request.return_value = {}
    await client_with_mock_request.async_get_version_notes(
        5, "weird/id", ["16.4-alpine&env=99"]
    )
    url = client_with_mock_request._request.call_args.args[1]
    assert "weird%2Fid" in url
    assert "16.4-alpine%26env%3D99" in url
    assert "&env=99" not in url


async def test_start_batch_update_stream_includes_criteria(action_client):
    action_client._request.return_value = {"jobId": "job-42"}
    job_id = await action_client.async_start_batch_update_stream(
        1, ["cid"], vulnerability_criteria="critical"
    )
    assert job_id == "job-42"
    assert action_client._request.call_args.args == (
        "POST",
        "/api/containers/batch-update-stream?env=1",
    )
    assert action_client._request.call_args.kwargs["json"] == {
        "containerIds": ["cid"],
        "vulnerabilityCriteria": "critical",
    }


async def test_start_batch_update_stream_omits_criteria_when_none(action_client):
    action_client._request.return_value = {"jobId": "job-1"}
    await action_client.async_start_batch_update_stream(1, ["cid"])
    assert action_client._request.call_args.kwargs["json"] == {"containerIds": ["cid"]}


async def test_start_batch_update_stream_raises_without_job_id(action_client):
    action_client._request.return_value = {}
    with pytest.raises(DockhandError):
        await action_client.async_start_batch_update_stream(1, ["cid"])


async def test_get_job(client_with_mock_request):
    client_with_mock_request._request.return_value = {
        "id": "job-1",
        "status": "done",
        "lines": [],
    }
    r = await client_with_mock_request.async_get_job("job-1")
    assert client_with_mock_request._request.call_args.args[1] == "/api/jobs/job-1"
    assert r["status"] == "done"


async def test_get_job_non_dict_response_returns_empty(client_with_mock_request):
    client_with_mock_request._request.return_value = None
    assert await client_with_mock_request.async_get_job("job-1") == {}


# ---------------------------------------------------------------------------
# Git stacks
# ---------------------------------------------------------------------------


async def test_get_git_stacks(client_with_mock_request):
    client_with_mock_request._request.return_value = [{"id": 1, "stackName": "app"}]
    r = await client_with_mock_request.async_get_git_stacks(2)
    assert client_with_mock_request._request.call_args.args == (
        "GET",
        "/api/git/stacks?env=2",
    )
    assert r == [{"id": 1, "stackName": "app"}]


async def test_get_git_stacks_non_list_returns_empty(client_with_mock_request):
    client_with_mock_request._request.return_value = {"error": "oops"}
    assert await client_with_mock_request.async_get_git_stacks(2) == []


async def test_deploy_git_stack(action_client):
    action_client._request.return_value = {"success": True}
    r = await action_client.async_deploy_git_stack(7)
    assert action_client._request.call_args.args == (
        "POST",
        "/api/git/stacks/7/deploy",
    )
    assert r == {"success": True}


async def test_update_git_stack_partial_body(action_client):
    action_client._request.return_value = {"success": True}
    await action_client.async_update_git_stack(7, {"autoUpdate": True})
    assert action_client._request.call_args.args == ("PUT", "/api/git/stacks/7")
    assert action_client._request.call_args.kwargs["json"] == {"autoUpdate": True}


# ---------------------------------------------------------------------------
# Container auto-update
# ---------------------------------------------------------------------------


async def test_get_auto_update_settings(client_with_mock_request):
    client_with_mock_request._request.return_value = {"web": {"enabled": True}}
    r = await client_with_mock_request.async_get_auto_update_settings(3)
    assert (
        client_with_mock_request._request.call_args.args[1] == "/api/auto-update?env=3"
    )
    assert r == {"web": {"enabled": True}}


async def test_set_container_auto_update_enable_includes_defaults(action_client):
    action_client._request.return_value = {"success": True}
    await action_client.async_set_container_auto_update(3, "web", True)
    assert action_client._request.call_args.args == (
        "POST",
        "/api/auto-update/web?env=3",
    )
    body = action_client._request.call_args.kwargs["json"]
    assert body["enabled"] is True
    assert body["cronExpression"]
    assert body["vulnerabilityCriteria"] == "never"


async def test_set_container_auto_update_disable_sends_only_enabled(action_client):
    action_client._request.return_value = {"success": True, "deleted": True}
    await action_client.async_set_container_auto_update(3, "web", False)
    assert action_client._request.call_args.kwargs["json"] == {"enabled": False}


# ---------------------------------------------------------------------------
# Pending updates (Dockhand's own cached update-check results)
# ---------------------------------------------------------------------------


async def test_get_pending_updates(client_with_mock_request):
    client_with_mock_request._request.return_value = {
        "environmentId": 1,
        "pendingUpdates": [
            {
                "containerId": "abc",
                "containerName": "web",
                "currentImage": "nginx:latest",
                "checkedAt": "2026-07-01T00:00:00Z",
                "hasImageUpdate": True,
                "newerVersion": None,
            }
        ],
    }
    r = await client_with_mock_request.async_get_pending_updates(1)
    assert (
        client_with_mock_request._request.call_args.args[1]
        == "/api/containers/pending-updates?env=1"
    )
    assert r[0]["containerId"] == "abc"
    assert r[0]["hasImageUpdate"] is True


async def test_get_pending_updates_carries_semver_only_newer_version(
    client_with_mock_request,
):
    """Confirmed from Dockhand's own source: hasImageUpdate can be False
    while newerVersion is still populated — a pure semver-only suggestion
    with no actionable digest update, still persisted here. See
    coordinator.py's DockhandFastCoordinator docstring for why this
    matters (it's what made pending_update_container_ids over-inclusive
    before that fix)."""
    newer_version = {"tag": "16.4-alpine", "bump": "minor", "skipped": ["16.4-alpine"]}
    client_with_mock_request._request.return_value = {
        "environmentId": 1,
        "pendingUpdates": [
            {
                "containerId": "abc",
                "containerName": "web",
                "currentImage": "nginx:1.2",
                "checkedAt": "2026-07-01T00:00:00Z",
                "hasImageUpdate": False,
                "newerVersion": newer_version,
            }
        ],
    }
    r = await client_with_mock_request.async_get_pending_updates(1)
    assert r[0]["hasImageUpdate"] is False
    assert r[0]["newerVersion"] == newer_version


async def test_get_pending_updates_empty_when_none_configured(
    client_with_mock_request,
):
    """A normal, expected state — not an error — when the user hasn't
    configured update-check in Dockhand for this environment."""
    client_with_mock_request._request.return_value = {
        "environmentId": 1,
        "pendingUpdates": [],
    }
    assert await client_with_mock_request.async_get_pending_updates(1) == []


async def test_get_pending_updates_non_dict_returns_empty(client_with_mock_request):
    client_with_mock_request._request.return_value = None
    assert await client_with_mock_request.async_get_pending_updates(1) == []


# ---------------------------------------------------------------------------
# Runtime controls (update-runtime, inspect)
# ---------------------------------------------------------------------------


async def test_get_container_inspect(client_with_mock_request):
    client_with_mock_request._request.return_value = {"HostConfig": {"Memory": 100}}
    r = await client_with_mock_request.async_get_container_inspect(1, "cid")
    assert (
        client_with_mock_request._request.call_args.args[1]
        == "/api/containers/cid/inspect?env=1"
    )
    assert r["HostConfig"]["Memory"] == 100


async def test_get_container_inspect_non_dict_returns_empty(client_with_mock_request):
    client_with_mock_request._request.return_value = "oops"
    assert await client_with_mock_request.async_get_container_inspect(1, "cid") == {}


async def test_update_container_runtime(action_client):
    action_client._request.return_value = {"success": True, "warnings": []}
    r = await action_client.async_update_container_runtime(
        1, "cid", {"Memory": 536870912}
    )
    assert action_client._request.call_args.args == (
        "POST",
        "/api/containers/cid/update-runtime?env=1",
    )
    assert action_client._request.call_args.kwargs["json"] == {"Memory": 536870912}
    assert r == {"success": True, "warnings": []}


async def test_update_container_runtime_non_dict_returns_empty(action_client):
    action_client._request.return_value = None
    r = await action_client.async_update_container_runtime(1, "cid", {"Memory": 1})
    assert r == {}


# ---------------------------------------------------------------------------
# Response shapes and remaining endpoints
# ---------------------------------------------------------------------------


async def test_request_401_with_unreadable_body_still_raises_auth_error():
    resp = _resp(401)
    resp.text = AsyncMock(side_effect=Exception("connection closed"))
    with pytest.raises(DockhandAuthError):
        await _client(_session(resp))._request("GET", "/api/x")


@pytest.mark.parametrize(
    ("method", "args", "wrong_shape"),
    [
        ("async_get_containers", (1,), {"error": "x"}),
        ("async_get_environments", (), "text"),
        ("async_get_vulnerabilities_count", (1,), []),
        ("async_get_recent_activity", (1,), []),
    ],
)
async def test_wrong_response_shape_is_a_dockhand_error(
    client_with_mock_request, method, args, wrong_shape
):
    """A reply of the wrong JSON type fails the fetch cleanly instead of
    breaking whatever reads it later."""
    client_with_mock_request._request.return_value = wrong_shape
    with pytest.raises(DockhandUnexpectedResponseError):
        await getattr(client_with_mock_request, method)(*args)


async def test_get_vulnerabilities_count(client_with_mock_request):
    client_with_mock_request._request.return_value = {"summary": {"total": 2}}
    result = await client_with_mock_request.async_get_vulnerabilities_count(3)
    assert result == {"summary": {"total": 2}}
    assert (
        client_with_mock_request._request.call_args.args[1]
        == "/api/vulnerabilities/count?env=3"
    )


async def test_get_container_vulnerabilities(client_with_mock_request):
    client_with_mock_request._request.return_value = {"groupBy": "container"}
    result = await client_with_mock_request.async_get_container_vulnerabilities(3)
    assert result == {"groupBy": "container"}
    assert (
        client_with_mock_request._request.call_args.args[1]
        == "/api/vulnerabilities/count?env=3&groupBy=container"
    )


async def test_get_recent_activity(client_with_mock_request):
    client_with_mock_request._request.return_value = {"events": [], "total": 0}
    await client_with_mock_request.async_get_recent_activity(3, limit=5)
    assert (
        client_with_mock_request._request.call_args.args[1]
        == "/api/activity?environmentId=3&limit=5"
    )


@pytest.mark.parametrize(
    ("method", "args", "path"),
    [
        ("async_get_all_dashboard_stats", (), "/api/dashboard/stats"),
        ("async_get_container_stats", (2,), "/api/containers/stats?env=2"),
    ],
)
async def test_list_endpoints_tolerate_a_non_list(
    client_with_mock_request, method, args, path
):
    client_with_mock_request._request.return_value = {"unexpected": True}
    assert await getattr(client_with_mock_request, method)(*args) == []
    assert client_with_mock_request._request.call_args.args[1] == path
    client_with_mock_request._request.return_value = [{"id": 1}]
    assert await getattr(client_with_mock_request, method)(*args) == [{"id": 1}]


async def test_deploy_stack(client_with_mock_request):
    client_with_mock_request._request.return_value = {"success": True}
    result = await client_with_mock_request.async_deploy_stack(2, "my stack")
    assert result == {"success": True}
    call = client_with_mock_request._request.call_args
    assert call.args == ("POST", "/api/stacks/my%20stack/deploy?env=2")
    assert call.kwargs["json"] == {"pull": True, "build": False, "forceRecreate": False}
    client_with_mock_request._request.return_value = "not json"
    assert await client_with_mock_request.async_deploy_stack(2, "s") == {}


async def test_check_updates_a_moved_digest_on_a_pinned_image_is_not_an_update(
    client_with_mock_request,
):
    """Dockhand 1.0.54+ flags it hasUpdate with pinnedToDigest; pulling the
    pinned reference returns the same image, so Install couldn't apply it."""
    client_with_mock_request._request.return_value = {
        "results": [
            {"containerId": "a", "hasUpdate": True, "pinnedToDigest": True},
            {"containerId": "b", "hasUpdate": True},
            "junk",
        ]
    }
    results = await client_with_mock_request.async_check_container_updates(2)
    assert results[0]["hasUpdate"] is False
    assert results[0]["pinnedToDigest"] is True
    assert results[1]["hasUpdate"] is True
    assert results[2] == "junk"
    # Stamped with when the check ran, for the held-update countdown.
    assert results[0]["checkedAt"] == results[1]["checkedAt"]


async def test_check_updates_tolerates_an_unexpected_reply(client_with_mock_request):
    client_with_mock_request._request.return_value = {"results": "nope"}
    assert await client_with_mock_request.async_check_container_updates(2) == []


async def test_check_self_update_url(client_with_mock_request):
    client_with_mock_request._request.return_value = {"updateAvailable": False}
    assert await client_with_mock_request.async_check_self_update() == {
        "updateAvailable": False
    }
    assert client_with_mock_request._request.call_args.args == (
        "GET",
        "/api/self-update/check",
    )


async def test_check_self_update_non_dict_becomes_empty(client_with_mock_request):
    client_with_mock_request._request.return_value = "Admin access required"
    assert await client_with_mock_request.async_check_self_update() == {}


@pytest.mark.parametrize(
    ("call", "path"),
    [
        (lambda c: c.async_get_tags(), "/api/tags"),
        (lambda c: c.async_get_container_tags(3), "/api/container-tags?env=3"),
        (lambda c: c.async_get_stack_tags(3), "/api/stack-tags?env=3"),
    ],
)
async def test_tag_reads(action_client, call, path):
    await call(action_client)
    assert action_client._request.call_args.args == ("GET", path)


async def test_environment_settings_requests(client_with_mock_request):
    c = client_with_mock_request
    calls = [
        (
            c.async_update_environment(5, collectMetrics=True),
            "PUT",
            "/api/environments/5",
            {"collectMetrics": True},
        ),
        (
            c.async_set_update_check_settings(
                5,
                {
                    "enabled": True,
                    "cron": "x",
                    "autoUpdate": False,
                    "minimumReleaseAgeHours": 3,
                },
            ),
            "POST",
            "/api/environments/5/update-check",
            {"enabled": True, "cron": "x", "autoUpdate": False},
        ),
        (
            c.async_set_image_prune_settings(5, {"enabled": False, "pruneMode": "all"}),
            "POST",
            "/api/environments/5/image-prune",
            {"enabled": False, "pruneMode": "all"},
        ),
        (
            c.async_set_build_cache_prune_settings(
                5,
                {
                    "enabled": True,
                    "cronExpression": "0 3 * * 0",
                    "pruneMode": "all",
                    "until": "336h",
                    "reservedSpace": 1024,
                    "lastPruned": "2026-11-29T03:00:00Z",
                },
            ),
            "POST",
            "/api/environments/5/build-cache-prune",
            {
                "enabled": True,
                "cronExpression": "0 3 * * 0",
                "pruneMode": "all",
                "until": "336h",
                "reservedSpace": 1024,
            },
        ),
        (
            c.async_set_scanner(5, "trivy"),
            "POST",
            "/api/settings/scanner",
            {"scanner": "trivy", "envId": 5},
        ),
    ]
    for call, method, path, body in calls:
        await call
        assert c._request.call_args.args == (method, path)
        assert c._request.call_args.kwargs["json"] == body


async def test_environment_settings_reads(client_with_mock_request):
    c = client_with_mock_request
    c._request.return_value = {"settings": {"enabled": True, "pruneMode": "all"}}
    assert (await c.async_get_image_prune_settings(5))["pruneMode"] == "all"
    assert c._request.call_args.args[1] == "/api/environments/5/image-prune"
    assert (await c.async_get_build_cache_prune_settings(5))["pruneMode"] == "all"
    assert c._request.call_args.args[1] == "/api/environments/5/build-cache-prune"
    c._request.return_value = {"settings": {"scanner": "both"}}
    assert await c.async_get_scanner_setting(5) == "both"
    assert (
        c._request.call_args.args[1] == "/api/settings/scanner?env=5&settingsOnly=true"
    )
    await c.async_get_scanner_setting(None)
    assert c._request.call_args.args[1] == "/api/settings/scanner?settingsOnly=true"
    await c.async_set_scanner(None, "none")
    assert c._request.call_args.kwargs["json"] == {"scanner": "none"}
    c._request.return_value = "oops"
    assert await c.async_get_image_prune_settings(5) == {}
    assert await c.async_get_build_cache_prune_settings(5) == {}
    assert await c.async_get_scanner_setting(5) is None
