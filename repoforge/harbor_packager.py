"""Harbor v0.25.x task package generator for RepoForge."""

from __future__ import annotations

import json
from pathlib import Path

from .ast_analyzer import RepoProfile
from .synthesizer import SynthesizedTask


def _build_dockerfile(base_commit: str) -> str:
    return f"""FROM python:3.12-slim

RUN apt-get update && apt-get install -y --no-install-recommends \\
    git \\
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

RUN git clone https://github.com/pallets/click.git /app \\
    && git checkout {base_commit} \\
    && pip install --no-cache-dir -e . pytest
"""


def _build_task_toml(profile: RepoProfile, task: SynthesizedTask) -> str:
    bp = task.blueprint
    return f"""version = "1.0"

[metadata]
task_id = "{bp.task_id}"
title = "{bp.title}"
repository = "https://github.com/pallets/click"
repo_name = "{profile.repo_name}"
base_commit = "{profile.base_commit}"
release_tag = "{profile.tag_or_branch}"
language = "python"
license = "BSD-3-Clause"
difficulty = "{bp.difficulty}"
variation_axis = "{bp.variation_axis}"
target_subsystem = "{bp.target_subsystem}"
synthesis_mode = "{task.synthesis_mode}"
author_name = "Team Pacers"

[verifier]
timeout_sec = 300.0

[agent]
timeout_sec = 600.0

[environment]
build_timeout_sec = 600.0
cpus = 2
memory_mb = 4096
storage_mb = 8192
"""


def _build_solve_sh() -> str:
    return """#!/bin/bash
set -euo pipefail

cd /app
git apply --check /solution/feature.patch
git apply /solution/feature.patch
"""


def _build_test_sh() -> str:
    return """#!/bin/bash
set -uo pipefail

mkdir -p /logs/verifier
cd /app

cp /tests/test_outputs.py /app/tests/test_outputs.py

# 1. Regression check: all existing pass_to_pass tests must pass.
if ! pytest -q -m "not stress" --ignore=tests/test_outputs.py; then
    echo "0.0" > /logs/verifier/reward.txt
    exit 0
fi

# 2. Feature check: evaluate new feature tests and compute Harbor reward.
python - << 'PY'
import json
import subprocess
from pathlib import Path

f2p = json.loads(Path("/tests/fail_to_pass.json").read_text(encoding="utf-8"))
passed = 0
total = len(f2p)

for node_id in f2p:
    proc = subprocess.run(["pytest", "-q", node_id], capture_output=True, text=True)
    if proc.returncode == 0:
        passed += 1

reward = 1.0 if (total > 0 and passed == total) else (passed / total if total else 0.0)
Path("/logs/verifier/reward.txt").write_text(f"{reward:.4f}\\n", encoding="utf-8")
print(f"Feature tests passed: {passed}/{total}, reward={reward:.4f}")
PY
"""


def write_harbor_package(
    output_root: str | Path,
    profile: RepoProfile,
    task: SynthesizedTask,
) -> Path:
    """Write a complete Harbor v0.25.x task package directory."""
    task_dir = Path(output_root) / task.blueprint.task_id
    solution_dir = task_dir / "solution"
    tests_dir = task_dir / "tests"
    env_dir = task_dir / "environment"

    for d in (task_dir, solution_dir, tests_dir, env_dir):
        d.mkdir(parents=True, exist_ok=True)

    (task_dir / "instruction.md").write_text(
        task.instruction_md.rstrip() + "\n", encoding="utf-8", newline="\n"
    )
    (task_dir / "task.toml").write_text(
        _build_task_toml(profile, task), encoding="utf-8", newline="\n"
    )

    (solution_dir / "feature.patch").write_text(
        task.patch_text, encoding="utf-8", newline="\n"
    )
    (solution_dir / "solve.sh").write_text(
        _build_solve_sh(), encoding="utf-8", newline="\n"
    )

    (tests_dir / "test_outputs.py").write_text(
        task.test_code.rstrip() + "\n", encoding="utf-8", newline="\n"
    )
    (tests_dir / "test.sh").write_text(
        _build_test_sh(), encoding="utf-8", newline="\n"
    )
    (tests_dir / "fail_to_pass.json").write_text(
        json.dumps(task.fail_to_pass, indent=2) + "\n",
        encoding="utf-8",
        newline="\n",
    )
    (tests_dir / "pass_to_pass.json").write_text(
        json.dumps(task.pass_to_pass, indent=2) + "\n",
        encoding="utf-8",
        newline="\n",
    )

    (env_dir / "Dockerfile").write_text(
        _build_dockerfile(profile.base_commit), encoding="utf-8", newline="\n"
    )

    return task_dir
