"""Every state a state-icon sensor can take has its own icon."""

import json
from pathlib import Path

from custom_components.dockhand.sensor import CONTAINER_STATES, STACK_STATES

ICONS = json.loads(
    (Path(__file__).parent.parent / "custom_components/dockhand/icons.json").read_text()
)["entity"]["sensor"]


def test_container_and_stack_states_have_icons() -> None:
    assert set(ICONS["state"]["state"]) == set(CONTAINER_STATES)
    assert set(ICONS["status"]["state"]) == set(STACK_STATES)
