"""Static policy tests for the dispatch-only release workflow."""

from __future__ import annotations

from pathlib import Path

import yaml

WORKFLOW = Path(__file__).parents[1] / ".github" / "workflows" / "cd.yml"


def _load_workflow() -> dict[str, object]:
    # BaseLoader keeps the `on:` key as a string instead of the YAML 1.1 boolean.
    return yaml.load(
        WORKFLOW.read_text(encoding="utf-8"),
        Loader=yaml.BaseLoader,  # noqa: S506
    )


def test_release_job_is_bound_to_channel_environment() -> None:
    document = _load_workflow()
    release_job = document["jobs"]["release"]

    assert release_job["environment"]["name"] == (
        "${{ inputs.release_type == 'beta' && 'beta-publish' || 'stable-publish' }}"
    )


EXPECTED_RELEASE_IF = (
    "!failure() && !cancelled() && inputs.operation == 'release' && "
    "(inputs.parent_run_id != '' || (needs.inspect.result == 'success' && needs.inspect.outputs.refresh != 'true'))"
)
EXPECTED_INSPECT_IF = (
    "github.event_name == 'workflow_dispatch' && "
    "inputs.operation == 'release' && inputs.parent_run_id == ''"
)


def test_release_is_dispatch_only() -> None:
    document = _load_workflow()
    triggers = document["on"]

    assert "push" not in triggers
    assert "pull_request" not in triggers
    assert document["env"]["RELEASE_TYPE"] == "${{ inputs.release_type }}"
    assert document["jobs"]["release"]["if"] == EXPECTED_RELEASE_IF
    assert document["jobs"]["release"]["needs"] == ["inspect"]
    assert document["jobs"]["inspect"]["if"] == EXPECTED_INSPECT_IF
    assert (
        document["jobs"]["refresh"]["if"]
        == "needs.inspect.outputs.refresh == 'true' && inputs.parent_run_id == ''"
    )

    release_type = triggers["workflow_dispatch"]["inputs"]["release_type"]
    assert release_type["type"] == "choice"
    assert release_type["required"] == "true"
    assert release_type["options"] == ["beta", "stable"]
    assert "default" not in release_type

    assert "event_name == 'push'" not in WORKFLOW.read_text(encoding="utf-8")


def test_inspect_runs_only_for_top_level_release_and_release_stays_fail_closed() -> (
    None
):
    document = _load_workflow()
    inspect_if = document["jobs"]["inspect"]["if"]
    release_if = document["jobs"]["release"]["if"]
    refresh_if = document["jobs"]["refresh"]["if"]

    def eval_inspect(event_name: str, operation: str, parent_run_id: str) -> bool:
        return (
            event_name == "workflow_dispatch"
            and operation == "release"
            and parent_run_id == ""
        )

    def eval_release(
        operation: str,
        parent_run_id: str,
        inspect_result: str,
        inspect_refresh: str,
    ) -> bool:
        failed = inspect_result == "failure"
        cancelled = inspect_result == "cancelled"
        return (
            not failed
            and not cancelled
            and operation == "release"
            and (
                parent_run_id != ""
                or (inspect_result == "success" and inspect_refresh != "true")
            )
        )

    assert inspect_if == EXPECTED_INSPECT_IF
    assert release_if == EXPECTED_RELEASE_IF
    assert refresh_if == (
        "needs.inspect.outputs.refresh == 'true' && inputs.parent_run_id == ''"
    )

    # Top-level release runs inspect and fails closed unless inspect succeeds with refresh != true.
    assert eval_inspect("workflow_dispatch", "release", "") is True
    assert eval_release("release", "", "success", "false") is True
    assert eval_release("release", "", "success", "") is True
    assert eval_release("release", "", "success", "true") is False
    assert eval_release("release", "", "failure", "false") is False
    assert eval_release("release", "", "cancelled", "false") is False
    assert eval_release("release", "", "skipped", "false") is False

    # Nested child release skips inspect yet still executes release; refresh stays skipped.
    assert eval_inspect("workflow_dispatch", "release", "12345") is False
    assert eval_release("release", "12345", "skipped", "") is True

    # Non-release operations never trigger inspect.
    for op in ("publisher-image", "registry-g1", "upstream-sync"):
        assert eval_inspect("workflow_dispatch", op, "") is False
        assert eval_release(op, "", "skipped", "") is False
