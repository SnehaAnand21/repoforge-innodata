"""Unit tests for the RepoForge task factory pipeline."""

from __future__ import annotations

import ast
import json
import tomllib
from pathlib import Path

from repoforge.ast_analyzer import profile_repository
from repoforge.variation import select_orthogonal_tasks
from server import _collect_status, run_live_feature_demo

ROOT = Path(__file__).resolve().parent.parent
CLICK_REPO = ROOT / "repos" / "click"
TASKS_DIR = ROOT / "generated_tasks"


def test_profile_repository_click_8_5_1():
    profile = profile_repository(CLICK_REPO)
    assert profile.repo_name == "pallets/click"
    assert len(profile.base_commit) == 40
    assert profile.base_commit == "cf19179e8e2fd54c601378cec9e0d21bb12b6fb1"
    assert profile.is_clean is True
    assert profile.has_symbol("deprecated") is True
    assert profile.has_symbol("mutually_exclusive") is False


def test_five_orthogonal_tasks_selected():
    profile = profile_repository(CLICK_REPO)
    tasks = select_orthogonal_tasks(profile, count=5)
    assert len(tasks) == 5
    axes = {t.variation_axis for t in tasks}
    assert len(axes) == 5


def test_generated_harbor_packages_have_required_files():
    assert TASKS_DIR.exists()
    pkg_dirs = sorted(p for p in TASKS_DIR.iterdir() if p.is_dir())
    assert len(pkg_dirs) == 5

    for td in pkg_dirs:
        assert (td / "instruction.md").is_file()
        assert (td / "task.toml").is_file()
        assert (td / "environment" / "Dockerfile").is_file()
        assert (td / "solution" / "feature.patch").is_file()
        assert (td / "solution" / "solve.sh").is_file()
        assert (td / "tests" / "test_outputs.py").is_file()
        assert (td / "tests" / "test.sh").is_file()
        f2p = json.loads((td / "tests" / "fail_to_pass.json").read_text(encoding="utf-8"))
        p2p = json.loads((td / "tests" / "pass_to_pass.json").read_text(encoding="utf-8"))
        assert len(f2p) >= 2
        assert len(p2p) >= 40
        toml_text = (td / "task.toml").read_text(encoding="utf-8")
        parsed_toml = tomllib.loads(toml_text)
        assert parsed_toml["metadata"]["base_commit"] == "cf19179e8e2fd54c601378cec9e0d21bb12b6fb1"
        assert (td / "solution" / "feature.patch").read_text(encoding="utf-8").strip()
        ast.parse((td / "tests" / "test_outputs.py").read_text(encoding="utf-8"))


def test_dashboard_backend_status_and_live_feature_demo():
    status = _collect_status()
    assert status["repo"]["repo_name"] == "pallets/click"
    assert len(status["tasks"]) == 5

    demo = run_live_feature_demo("click-01-option-mutex-requires")
    assert demo["nop"]["reward"] == 0.0
    assert demo["oracle"]["reward"] == 1.0
    assert len(demo["mutations"]) == 3
    assert all(m["killed"] for m in demo["mutations"])
