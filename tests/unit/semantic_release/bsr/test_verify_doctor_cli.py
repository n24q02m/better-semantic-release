"""
End-to-end tests for `semantic-release verify` and `doctor`.

Task 3 Step 4: real broken fixtures — a repo with unparseable tags, a missing
remote, a non-release branch — must produce structured findings, and `verify`
must fail closed (exit 1) when a policy blocker trips.
"""

from __future__ import annotations

import json
import shutil
import subprocess
from typing import TYPE_CHECKING

import pytest
from git import Actor, Repo

from semantic_release.cli.commands.main import main

from tests.conftest import get_cli_runner

if TYPE_CHECKING:
    from pathlib import Path

_AUTHOR = Actor("demo", "demo@example.com")


def _write(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")


def _build_repo(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    *,
    branch: str = "main",
    remote: bool = True,
    garbage_tags: bool = False,
    token: str | None = "test-token",
) -> Path:
    if token is None:
        monkeypatch.delenv("GH_TOKEN", raising=False)
    else:
        monkeypatch.setenv("GH_TOKEN", token)
    proj = tmp_path / "proj"
    _write(
        proj / "pyproject.toml",
        '[project]\nname = "demo"\nversion = "0.1.0"\n\n'
        "[tool.semantic_release]\nallow_zero_version = true\n",
    )
    _write(proj / "apps" / "api" / "x.py", "print('api')\n")
    repo = Repo.init(proj, initial_branch=branch)
    repo.index.add(["pyproject.toml", "apps/api/x.py"])
    repo.index.commit("feat: initial", author=_AUTHOR, committer=_AUTHOR)
    repo.create_tag("v0.1.0")
    if remote:
        repo.create_remote(
            "origin", "https://github.com/example-owner/example-repo.git"
        )
    if garbage_tags:
        repo.create_tag("v1")
        repo.create_tag("v1.0")
    monkeypatch.chdir(proj)
    return proj


def _invoke(*args: str) -> object:
    # Env is passed through CliRunner's own env mechanism so the HVCS token
    # resolution sees it regardless of how the runner isolates os.environ.
    return get_cli_runner().invoke(
        main, ["--noop", *args], env={"GH_TOKEN": "test-token"}
    )


def test_verify_offline_clean_repo_exits_zero(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _build_repo(tmp_path, monkeypatch)
    result = _invoke("verify", "--offline")
    assert result.exit_code == 0
    out = str(result.stdout)
    assert "[pass] blocker" in out
    assert "RESULT: OK" in out


def test_verify_json_document(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    _build_repo(tmp_path, monkeypatch)
    result = _invoke("verify", "--offline", "--format", "json")
    assert result.exit_code == 0
    doc = json.loads(str(result.stdout))
    assert doc["blocked"] is False
    codes = {c["code"] for c in doc["checks"]}
    assert {"MISSING_REMOTE", "BRANCH_CONFIG", "HVCS_TOKEN", "REGISTRY"} <= codes


def test_verify_fails_on_missing_remote(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _build_repo(tmp_path, monkeypatch, remote=False)
    result = _invoke("verify", "--offline")
    assert result.exit_code == 1
    assert "MISSING_REMOTE" in str(result.stdout)
    assert "BLOCKED" in str(result.stdout)


def test_verify_fails_on_non_release_branch(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _build_repo(tmp_path, monkeypatch, branch="feature/side")
    result = _invoke("verify", "--offline")
    assert result.exit_code == 1
    assert "BRANCH_CONFIG" in str(result.stdout)


def test_doctor_reports_warnings_and_skips(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _build_repo(tmp_path, monkeypatch, garbage_tags=True)
    result = _invoke("doctor")
    assert result.exit_code == 0
    out = str(result.stdout)
    assert "TAG_FORMAT_MISMATCH" in out
    assert "REGISTRY" in out
    assert "RESULT:" in out


def test_doctor_json_has_all_catalog_codes(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _build_repo(tmp_path, monkeypatch)
    result = _invoke("doctor", "--format", "json")
    assert result.exit_code == 0
    doc = json.loads(str(result.stdout))
    codes = {c["code"] for c in doc["checks"]}
    assert {
        "MISSING_REMOTE",
        "TAG_FORMAT_MISMATCH",
        "BRANCH_CONFIG",
        "PRERELEASE_MISMATCH",
        "HVCS_TOKEN",
        "VERSION_TARGETS",
        "VERSION_CONSISTENCY",
        "TRUSTED_PUBLISHING",
        "REGISTRY",
    } <= codes
    for check in doc["checks"]:
        assert set(check) == {"code", "severity", "status", "what", "why", "fix"}


def test_doctor_strict_exits_nonzero_when_blocked(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _build_repo(tmp_path, monkeypatch, remote=False)
    result = _invoke("doctor", "--strict")
    assert result.exit_code == 1


def test_plan_verify_doctor_never_mutate(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    proj = _build_repo(tmp_path, monkeypatch)
    repo = Repo(str(proj))
    head_before = str(repo.head.commit)
    for cmd in ("plan", "verify --offline", "doctor"):
        _invoke(*cmd.split())
    repo = Repo(str(proj))
    assert [str(t) for t in repo.tags] == ["v0.1.0"]
    assert str(repo.head.commit) == head_before


def test_verify_repair_check_offline_reports_repair_rows(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _build_repo(tmp_path, monkeypatch)
    result = _invoke("verify", "--offline", "--repair-check", "--format", "json")
    assert result.exit_code == 0
    doc = json.loads(str(result.stdout))
    codes = {c["code"] for c in doc["checks"]}
    assert {
        "REPAIR_LOCAL_TAG",
        "REPAIR_REGISTRY_STATE",
        "REPAIR_NEXT_ACTION",
    } <= codes


def test_doctor_reports_undeclared_monorepo_manifest(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    proj = _build_repo(tmp_path, monkeypatch)
    pyproject = proj / "pyproject.toml"
    pyproject.write_text(
        pyproject.read_text(encoding="utf-8")
        + "\n[tool.semantic_release.bsr]\nschema_version = 1\n"
        + '[[tool.semantic_release.bsr.components]]\nname = "api"\npaths = ["apps/api/**"]\n',
        encoding="utf-8",
    )
    _write(proj / "apps" / "web" / "package.json", '{"name": "web"}\n')
    result = _invoke("doctor", "--format", "json")
    assert result.exit_code == 0
    doc = json.loads(str(result.stdout))
    manifest_row = next(c for c in doc["checks"] if c["code"] == "MONOREPO_MANIFESTS")
    assert manifest_row["status"] == "fail"
    assert manifest_row["severity"] == "warning"
    assert "apps/web/package.json" in manifest_row["why"]


def _git(cwd: Path | None, *args: str) -> None:
    git_exe = shutil.which("git") or "git"
    subprocess.run(  # noqa: S603
        [
            git_exe,
            "-c",
            "user.name=demo",
            "-c",
            "user.email=demo@example.com",
            "-c",
            "commit.gpgsign=false",
            *args,
        ],
        cwd=cwd,
        check=True,
    )


def _pyproject_base() -> str:
    return (
        '[project]\nname = "demo"\nversion = "0.1.0"\n'
        '[tool.semantic_release]\nversion_toml = ["pyproject.toml:project.version"]\n'
    )


def test_detached_head_doctor_and_verify_report_structured_json(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    proj = _build_repo(tmp_path, monkeypatch)
    _git(proj, "checkout", "--detach", "HEAD")

    doc_res = _invoke("doctor", "--offline", "--format", "json")
    assert doc_res.exit_code == 0
    doc = json.loads(str(doc_res.stdout))
    assert doc["blocked"] is True
    branch_row = next(c for c in doc["checks"] if c["code"] == "BRANCH_CONFIG")
    assert branch_row["status"] == "fail"
    assert "(detached)" in branch_row["what"]

    ver_res = _invoke("verify", "--offline", "--format", "json")
    assert ver_res.exit_code == 1
    vdoc = json.loads(str(ver_res.stdout))
    assert vdoc["blocked"] is True
    v_branch = next(c for c in vdoc["checks"] if c["code"] == "BRANCH_CONFIG")
    assert "(detached)" in v_branch["what"]


def test_unborn_branch_doctor_verify_and_plan_handle_zero_commits(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    proj = tmp_path / "unborn"
    proj.mkdir()
    _git(proj, "init", "-b", "main")
    _git(proj, "remote", "add", "origin", "https://github.com/example/demo.git")
    _write(proj / "pyproject.toml", _pyproject_base())
    monkeypatch.chdir(proj)

    doc_res = _invoke("doctor", "--offline", "--format", "json")
    assert doc_res.exit_code == 0
    doc = json.loads(str(doc_res.stdout))
    assert any(
        c["code"] == "BRANCH_SYNC" and c["status"] == "skip" for c in doc["checks"]
    )

    ver_res = _invoke("verify", "--offline", "--format", "json")
    assert ver_res.exit_code == 0
    vdoc = json.loads(str(ver_res.stdout))
    assert vdoc["blocked"] is False
    assert any(
        c["code"] == "BRANCH_SYNC" and c["status"] == "skip" for c in vdoc["checks"]
    )

    plan_res = _invoke("plan", "--format", "json")
    assert plan_res.exit_code == 0
    pdoc = json.loads(str(plan_res.stdout))
    assert pdoc["head_sha"] is None
    assert pdoc["version"] == "0.0.0"


@pytest.mark.parametrize("depth", [1, 2])
def test_shallow_clone_reports_shallow_check_without_crashing(
    depth: int, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    origin = _build_repo(tmp_path / f"origin_{depth}", monkeypatch)
    _write(origin / "f1.txt", "1\n")
    _git(origin, "add", ".")
    _git(origin, "commit", "-m", "fix: c1")
    _write(origin / "f2.txt", "2\n")
    _git(origin, "add", ".")
    _git(origin, "commit", "-m", "fix: c2")

    shallow = tmp_path / f"shallow_{depth}"
    _git(None, "clone", f"--depth={depth}", origin.as_uri(), str(shallow))
    monkeypatch.chdir(shallow)

    doc_res = _invoke("doctor", "--offline", "--format", "json")
    assert doc_res.exit_code == 0
    doc = json.loads(str(doc_res.stdout))
    shallow_row = next(c for c in doc["checks"] if c["code"] == "SHALLOW_CLONE")
    assert shallow_row["status"] == "fail"
    assert shallow_row["severity"] == "blocker"

    ver_res = _invoke("verify", "--offline", "--format", "json")
    assert ver_res.exit_code == 1
    vdoc = json.loads(str(ver_res.stdout))
    assert any(
        c["code"] == "SHALLOW_CLONE" and c["status"] == "fail" for c in vdoc["checks"]
    )

    plan_res = _invoke("plan", "--format", "json")
    assert plan_res.exit_code == 0
    pdoc = json.loads(str(plan_res.stdout))
    assert any(b["code"] == "SHALLOW_CLONE" for b in pdoc["blockers"])
