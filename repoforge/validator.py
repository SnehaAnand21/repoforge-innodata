"""Validation matrix runner (Harbor CLI + Local Git/Pytest + AST Mutation Testing)."""

from __future__ import annotations

import ast
import json
import os
import shutil
import subprocess
import sys
import tempfile
from dataclasses import asdict, dataclass, field
from pathlib import Path

from .ast_analyzer import copy_repo_snapshot


@dataclass
class MutationResult:
    """Result of injecting a single AST mutation into the oracle-patched code."""

    mutant_id: str
    description: str
    killed: bool
    detail: str


@dataclass
class TaskValidationResult:
    """Complete validation scorecard for one generated Harbor task package."""

    task_id: str
    task_dir: str
    harbor_cli_available: bool
    docker_available: bool
    nop_reward: float | None
    oracle_reward: float | None
    nop_feature_passed: int
    nop_feature_total: int
    nop_regression_passed: bool
    oracle_feature_passed: int
    oracle_feature_total: int
    oracle_regression_passed: bool
    mutants_killed: int
    mutants_total: int
    mutations: list[MutationResult] = field(default_factory=list)
    harbor_nop_reward: float | None = None
    harbor_oracle_reward: float | None = None
    notes: list[str] = field(default_factory=list)


def _run_pytest_nodes(
    repo_dir: Path,
    extra_pythonpath: Path | None,
    node_ids: list[str],
) -> tuple[int, int, str]:
    if not node_ids:
        return 0, 0, ""
    env = os.environ.copy()
    py_paths = [str(repo_dir / "src")]
    if extra_pythonpath is not None and extra_pythonpath.exists():
        py_paths.append(str(extra_pythonpath))
    env["PYTHONPATH"] = os.pathsep.join(py_paths)

    proc = subprocess.run(
        [sys.executable, "-m", "pytest", "-v", "--tb=short", *node_ids],
        cwd=str(repo_dir),
        env=env,
        capture_output=True,
        text=True,
    )
    out = proc.stdout + "\n" + proc.stderr
    passed = 0
    for nid in node_ids:
        short_name = nid.split("::")[-1]
        if any(f"::{short_name} PASSED" in ln for ln in out.splitlines()):
            passed += 1
    logs = "" if passed == len(node_ids) else out.strip()
    return passed, len(node_ids), logs


def _run_regression_suite(
    repo_dir: Path, extra_pythonpath: Path | None
) -> tuple[bool, str]:
    env = os.environ.copy()
    py_paths = [str(repo_dir / "src")]
    if extra_pythonpath is not None and extra_pythonpath.exists():
        py_paths.append(str(extra_pythonpath))
    env["PYTHONPATH"] = os.pathsep.join(py_paths)

    proc = subprocess.run(
        [
            sys.executable,
            "-m",
            "pytest",
            "-q",
            "-m",
            "not stress",
            "--ignore=tests/test_outputs.py",
        ],
        cwd=str(repo_dir),
        env=env,
        capture_output=True,
        text=True,
    )
    summary_line = (proc.stdout.strip().splitlines() or [""])[-1]
    return proc.returncode == 0, summary_line


def _extract_added_lines(patch_text: str) -> dict[str, list[str]]:
    """Map modified relative file paths to raw added lines (preserving indentation)."""
    added: dict[str, list[str]] = {}
    current_file: str | None = None
    for line in patch_text.splitlines():
        if line.startswith("+++ b/"):
            current_file = line[6:].strip()
            added.setdefault(current_file, [])
        elif current_file and line.startswith("+") and not line.startswith("+++"):
            raw = line[1:]
            if raw.strip():
                added[current_file].append(raw)
    return added


def _generate_mutants(
    work_dir: Path, patch_text: str
) -> list[tuple[str, str, Path, str, str]]:
    """Create up to 3 semantic AST-guided mutations strictly inside newly added patch lines."""
    added_by_file = _extract_added_lines(patch_text)
    mutants: list[tuple[str, str, Path, str, str]] = []

    candidate_rules = [
        ("source == ParameterSource.DEFAULT", "False", "Allow default options to trigger mutex conflict"),
        ("raise UsageError(", "return UsageError(", "Return UsageError instead of raising"),
        ("if target is None or not self._is_param_supplied(ctx, target):", "if False:", "Disable requires dependency check"),
        ("if len(matches) == 1:", "if len(matches) == 999:", "Break unique prefix match condition"),
        ("elif len(matches) > 1:", "elif len(matches) > 999:", "Disable ambiguity error check"),
        ("self._aliases[alias] = name", "self._aliases[alias] = alias", "Map alias to itself instead of canonical command"),
        ("if command is None or command.hidden:", "if command is None:", "Include hidden commands in JSON schema"),
        ("\"usage\": self.get_usage(ctx),", "\"usage\": \"\",", "Omit usage string in JSON help schema"),
        ("if self.redact and src != ParameterSource.PROMPT:", "if False:", "Disable secret redaction in BadParameter"),
        ("redact=bool(hide_input and not prompt) if redact is None else redact", "redact=False", "Disable hide_input auto-redaction"),
        ("if redact_secrets:", "if False:", "Disable redact_secrets masking in to_info_dict"),
        ("for hook in self._before_invoke_hooks:", "for hook in ():", "Skip before_invoke hooks"),
        ("for hook in self._after_invoke_hooks:", "for hook in ():", "Skip after_invoke hooks"),
        ("\"succeeded\": False,", "\"succeeded\": True,", "Report succeeded=True on command failure"),
    ]

    for rel_path, added_lines in added_by_file.items():
        target_file = work_dir / rel_path
        if not target_file.exists():
            continue
        source = target_file.read_text(encoding="utf-8")
        for old_tok, new_tok, desc in candidate_rules:
            if len(mutants) >= 3:
                break
            matching_line = next((ln for ln in added_lines if old_tok in ln), None)
            if matching_line is not None and matching_line in source:
                mutated_line = matching_line.replace(old_tok, new_tok, 1)
                mutated_src = source.replace(matching_line, mutated_line, 1)
                try:
                    ast.parse(mutated_src)
                except SyntaxError:
                    continue
                mutants.append(
                    (f"M{len(mutants) + 1}", desc, target_file, source, mutated_src)
                )
    return mutants


def _try_harbor_run(
    task_dir: Path, agent: str, out_dir: Path
) -> float | None:
    if shutil.which("harbor") is None or shutil.which("docker") is None:
        return None
    cmd = [
        "harbor",
        "run",
        "-p",
        str(task_dir),
        "-a",
        agent,
        "-k",
        "1",
        "-o",
        str(out_dir),
        "--no-delete",
        "-y",
    ]
    proc = subprocess.run(cmd, capture_output=True, text=True)
    if proc.returncode != 0:
        return None
    for reward_file in out_dir.rglob("reward.txt"):
        try:
            return float(reward_file.read_text(encoding="utf-8").strip())
        except ValueError:
            pass
    return None


def validate_task_package(
    task_dir: str | Path,
    source_repo: str | Path,
    extra_pythonpath: str | Path | None = None,
    run_mutations: bool = True,
) -> TaskValidationResult:
    """Validate a Harbor task package in an isolated clean git clone."""
    task_path = Path(task_dir).resolve()
    repo_path = Path(source_repo).resolve()
    extra_pp = Path(extra_pythonpath).resolve() if extra_pythonpath else None

    f2p_nodes = json.loads(
        (task_path / "tests" / "fail_to_pass.json").read_text(encoding="utf-8")
    )
    patch_text = (task_path / "solution" / "feature.patch").read_text(encoding="utf-8")
    test_outputs_src = (task_path / "tests" / "test_outputs.py").read_text(
        encoding="utf-8"
    )

    harbor_avail = shutil.which("harbor") is not None
    docker_avail = shutil.which("docker") is not None
    notes: list[str] = []

    scratch_root = repo_path.parent / ".repoforge_tmp"
    scratch_root.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="val_", dir=str(scratch_root)) as tmp:
        work_dir = Path(tmp) / "click_work"
        copy_repo_snapshot(repo_path, work_dir)

        # Stage the task's feature tests without modifying source code (nop check).
        (work_dir / "tests" / "test_outputs.py").write_text(
            test_outputs_src, encoding="utf-8"
        )
        nop_passed, nop_total, _ = _run_pytest_nodes(work_dir, extra_pp, f2p_nodes)
        nop_reg_ok, nop_reg_msg = _run_regression_suite(work_dir, extra_pp)
        notes.append(f"nop regression: {nop_reg_msg}")

        nop_reward = (
            0.0
            if not nop_reg_ok
            else (1.0 if nop_total and nop_passed == nop_total else nop_passed / nop_total)
        )

        # Apply the reference solution patch (oracle check).
        patch_file = Path(tmp) / "feature.patch"
        patch_file.write_text(patch_text, encoding="utf-8")
        subprocess.run(
            ["git", "-c", "safe.directory=*", "-C", str(work_dir), "apply", str(patch_file)],
            check=True,
            capture_output=True,
            text=True,
        )

        oracle_passed, oracle_total, oracle_fail_msg = _run_pytest_nodes(
            work_dir, extra_pp, f2p_nodes
        )
        oracle_reg_ok, oracle_reg_msg = _run_regression_suite(work_dir, extra_pp)
        notes.append(f"oracle regression: {oracle_reg_msg}")
        if oracle_fail_msg:
            notes.append(f"oracle failures: {oracle_fail_msg}")

        oracle_reward = (
            0.0
            if not oracle_reg_ok
            else (
                1.0
                if oracle_total and oracle_passed == oracle_total
                else oracle_passed / oracle_total
            )
        )

        # Run AST-validated mutation testing on newly synthesized code.
        mutation_results: list[MutationResult] = []
        if run_mutations:
            for mid, desc, mfile, orig_src, mut_src in _generate_mutants(
                work_dir, patch_text
            ):
                mfile.write_text(mut_src, encoding="utf-8")
                m_passed, m_total, _ = _run_pytest_nodes(work_dir, extra_pp, f2p_nodes)
                mfile.write_text(orig_src, encoding="utf-8")
                killed = m_passed < m_total
                mutation_results.append(
                    MutationResult(
                        mutant_id=mid,
                        description=desc,
                        killed=killed,
                        detail=f"Feature tests passed under mutant: {m_passed}/{m_total}",
                    )
                )

    harbor_nop = None
    harbor_oracle = None
    if harbor_avail and docker_avail:
        out_base = task_path / ".harbor_runs"
        harbor_nop = _try_harbor_run(task_path, "nop", out_base / "nop")
        harbor_oracle = _try_harbor_run(task_path, "oracle", out_base / "oracle")
    else:
        notes.append(
            "Docker/Harbor CLI not installed on this host; ran local clean-clone pytest matrix + AST mutation testing."
        )

    killed_count = sum(1 for m in mutation_results if m.killed)
    return TaskValidationResult(
        task_id=task_path.name,
        task_dir=str(task_path),
        harbor_cli_available=harbor_avail,
        docker_available=docker_avail,
        nop_reward=round(nop_reward, 4),
        oracle_reward=round(oracle_reward, 4),
        nop_feature_passed=nop_passed,
        nop_feature_total=nop_total,
        nop_regression_passed=nop_reg_ok,
        oracle_feature_passed=oracle_passed,
        oracle_feature_total=oracle_total,
        oracle_regression_passed=oracle_reg_ok,
        mutants_killed=killed_count,
        mutants_total=len(mutation_results),
        mutations=mutation_results,
        harbor_nop_reward=harbor_nop,
        harbor_oracle_reward=harbor_oracle,
        notes=notes,
    )


def save_validation_report(
    results: list[TaskValidationResult], report_dir: str | Path
) -> tuple[Path, Path]:
    """Write machine-readable JSON and human-readable Markdown validation reports."""
    out = Path(report_dir)
    out.mkdir(parents=True, exist_ok=True)
    json_path = out / "validation_report.json"
    md_path = out / "validation_report.md"

    json_path.write_text(
        json.dumps([asdict(r) for r in results], indent=2) + "\n",
        encoding="utf-8",
    )

    lines = [
        "# RepoForge Validation & Mutation Testing Report\n",
        "| Task ID | nop Reward | oracle Reward | Feature Tests (nop -> oracle) | Regression (nop / oracle) | Mutants Killed |",
        "| :--- | :---: | :---: | :---: | :---: | :---: |",
    ]
    for r in results:
        lines.append(
            f"| `{r.task_id}` | `{r.nop_reward}` | `{r.oracle_reward}` | "
            f"{r.nop_feature_passed}/{r.nop_feature_total} -> {r.oracle_feature_passed}/{r.oracle_feature_total} | "
            f"{'PASS' if r.nop_regression_passed else 'FAIL'} / {'PASS' if r.oracle_regression_passed else 'FAIL'} | "
            f"{r.mutants_killed}/{r.mutants_total} |"
        )
    lines.append("")
    for r in results:
        lines.append(f"## {r.task_id}")
        for m in r.mutations:
            status = "KILLED" if m.killed else "SURVIVED"
            lines.append(f"- **{m.mutant_id}** [{status}]: {m.description} ({m.detail})")
        for note in r.notes:
            lines.append(f"- Note: {note}")
        lines.append("")

    md_path.write_text("\n".join(lines), encoding="utf-8")
    return json_path, md_path
