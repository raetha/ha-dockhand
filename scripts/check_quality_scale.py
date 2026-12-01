"""Check quality_scale.yaml against Home Assistant core's current rule list.

Home Assistant adds, renames and retires quality scale rules over time, and
hassfest only validates quality_scale.yaml for core integrations, so nothing
else tells a custom integration its file has gone stale. This fetches the
rule list hassfest itself uses (script/hassfest/quality_scale.py on core's
dev branch) and fails if quality_scale.yaml:
  - is missing a rule, or lists one core no longer has
  - has a status other than done / todo / exempt
  - has a todo or exempt rule without a comment saying why
  - doesn't support the tier manifest.json declares as `quality_scale`: the
    highest tier whose rules, and every lower tier's, are all done or exempt.
    The README's Quality Scale badge reads that key, so this keeps it honest.

It doesn't judge whether a rule marked done really is done — that's the
audit in docs/quality-scale.md.

Usage:
  python3 scripts/check_quality_scale.py              # fetch from GitHub
  python3 scripts/check_quality_scale.py PATH         # a local copy of core's
                                                      # quality_scale.py
"""

import json
import os
import re
import sys
import time
import urllib.error
import urllib.request
from collections.abc import Callable
from pathlib import Path

RULES_URL = (
    "https://raw.githubusercontent.com/home-assistant/core/dev/"
    "script/hassfest/quality_scale.py"
)
# The same file through GitHub's API, used in CI with the workflow's token:
# raw.githubusercontent.com rate-limits unauthenticated requests per address,
# and CI runners share theirs, so it answers 429 for minutes at a time there;
# a token has a limit of its own.
RULES_API_URL = (
    "https://api.github.com/repos/home-assistant/core/contents/"
    "script/hassfest/quality_scale.py?ref=dev"
)
REPO_ROOT = Path(__file__).resolve().parent.parent
QUALITY_SCALE_YAML = REPO_ROOT / "custom_components/dockhand/quality_scale.yaml"
MANIFEST = REPO_ROOT / "custom_components/dockhand/manifest.json"
STATUSES = {"done", "todo", "exempt"}
TIERS = ("bronze", "silver", "gold", "platinum")
# Seconds to wait before each retry of the download. Rate limits and server
# errors usually clear within a minute; anything still failing after these
# (a moved URL, a long outage) fails the check rather than waiting on.
RETRY_DELAYS = (15, 60)


def core_rules(source: str) -> dict[str, str]:
    """Rule name -> tier, from core's quality_scale.py."""
    rules = dict(
        re.findall(r'Rule\(\s*"([a-z0-9-]+)",\s*ScaledQualityScaleTiers\.(\w+)', source)
    )
    if len(rules) < 40:  # the format changed; better to fail than pass silently
        sys.exit(f"Found only {len(rules)} rules in core's quality_scale.py")
    return {name: tier.lower() for name, tier in rules.items()}


def our_rules(text: str) -> dict[str, tuple[str, bool]]:
    """Rule name -> (status, has a comment), from quality_scale.yaml.

    A deliberately small parser for this file's own layout (two-space rule
    keys under `rules:`, four-space `status:`/`comment:`), so the check
    needs nothing beyond the standard library.
    """
    rules: dict[str, tuple[str, bool]] = {}
    current = None
    for line in text.splitlines():
        if m := re.match(r"^  ([a-z0-9-]+):\s*(\S*)\s*$", line):
            current = m.group(1)
            rules[current] = (m.group(2), False)  # `rule: done` shorthand
        elif current and (m := re.match(r"^    status:\s*(\S+)", line)):
            rules[current] = (m.group(1), rules[current][1])
        elif current and re.match(r"^    comment:", line):
            rules[current] = (rules[current][0], True)
    return rules


def earned_tier(expected: dict[str, str], ours: dict[str, tuple[str, bool]]) -> str:
    """The highest tier whose rules, and every lower tier's, are done or exempt."""
    earned = "no_score"
    for tier in TIERS:
        if any(
            ours.get(name, ("todo", False))[0] not in {"done", "exempt"}
            for name, rule_tier in expected.items()
            if rule_tier == tier
        ):
            break
        earned = tier
    return earned


def rules_request(token: str | None = None) -> urllib.request.Request:
    """Where to read core's rule list: through the API with a token, else
    the raw file."""
    if token is None and os.environ.get("GITHUB_ACTIONS") == "true":
        # Only the workflow's own token: elsewhere GITHUB_TOKEN may be one
        # that can't read other repositories, which would fail the check.
        token = os.environ.get("GITHUB_TOKEN") or None
    if not token:
        return urllib.request.Request(RULES_URL)
    return urllib.request.Request(
        RULES_API_URL,
        headers={
            "Accept": "application/vnd.github.raw",
            "Authorization": f"Bearer {token}",
            "X-GitHub-Api-Version": "2022-11-28",
        },
    )


def _retryable(err: Exception) -> bool:
    """A rate limit, a server error or a network failure: worth another try.
    Anything else (404 from a moved file, a 403 that isn't a rate limit)
    won't fix itself."""
    if isinstance(err, urllib.error.HTTPError):
        if err.code == 403:
            return bool(err.headers) and (
                err.headers.get("x-ratelimit-remaining") == "0"
            )
        return err.code == 429 or err.code >= 500
    return isinstance(err, urllib.error.URLError | TimeoutError | ConnectionError)


def fetch_rules(
    request: urllib.request.Request | None = None,
    sleep: Callable[[float], None] = time.sleep,
) -> str:
    """Core's quality_scale.py, retried a fixed number of times."""
    if request is None:
        request = rules_request()
    for attempt, delay in enumerate((*RETRY_DELAYS, None), start=1):
        try:
            with urllib.request.urlopen(request, timeout=30) as resp:
                body: bytes = resp.read()
                return body.decode()
        except Exception as err:
            if delay is None or not _retryable(err):
                raise
            print(
                f"Fetching the rule list failed ({err}); retry {attempt} of "
                f"{len(RETRY_DELAYS)} in {delay}s.",
                file=sys.stderr,
            )
            sleep(delay)
    raise AssertionError("unreachable")


def main() -> int:
    if len(sys.argv) > 1:
        source = Path(sys.argv[1]).read_text(encoding="utf-8")
    else:
        source = fetch_rules()
    expected = core_rules(source)
    ours = our_rules(QUALITY_SCALE_YAML.read_text(encoding="utf-8"))

    problems = [
        f"missing rule: {name} ({tier})"
        for name, tier in expected.items()
        if name not in ours
    ]
    problems += [
        f"rule no longer in Home Assistant: {name}"
        for name in ours
        if name not in expected
    ]
    for name, (status, has_comment) in ours.items():
        if status not in STATUSES:
            problems.append(f"{name}: unknown status {status!r}")
        elif status != "done" and not has_comment:
            problems.append(f"{name}: {status} without a comment saying why")

    earned = earned_tier(expected, ours)
    declared = json.loads(MANIFEST.read_text(encoding="utf-8")).get("quality_scale")
    if declared != earned:
        problems.append(
            f"manifest.json declares quality_scale {declared!r}, but the rules "
            f"support {earned!r}"
        )

    if problems:
        print("The quality scale needs attention:")
        print("\n".join(f"  - {p}" for p in problems))
        print("See docs/quality-scale.md for how to review a new or changed rule.")
        return 1
    todo = [name for name, (status, _) in ours.items() if status == "todo"]
    print(f"quality_scale.yaml covers all {len(expected)} rules; tier {earned}.")
    if todo:
        print(f"Still todo: {', '.join(todo)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
