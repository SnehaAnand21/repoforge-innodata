"""Responsive Web Dashboard server for RepoForge."""

from __future__ import annotations

import json
import shutil
import subprocess
import sys
import tempfile
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse

from repoforge.ast_analyzer import copy_repo_snapshot, profile_repository
from repoforge.cli import run_generate
from repoforge.validator import (
    _generate_mutants,
    _run_pytest_nodes,
    save_validation_report,
    validate_task_package,
)

ROOT = Path(__file__).resolve().parent
REPO_DIR = ROOT / "repos" / "click"
TASKS_DIR = ROOT / "generated_tasks"
REPORTS_DIR = ROOT / "reports"
WEB_DIR = ROOT / "web"


def _collect_status() -> dict[str, object]:
    profile_data: dict[str, object] = {}
    if (REPO_DIR / ".git").exists():
        profile_data = profile_repository(REPO_DIR).to_summary_dict()

    tasks: list[dict[str, object]] = []
    if TASKS_DIR.exists():
        for td in sorted(p for p in TASKS_DIR.iterdir() if p.is_dir()):
            f2p = json.loads((td / "tests" / "fail_to_pass.json").read_text(encoding="utf-8"))
            p2p = json.loads((td / "tests" / "pass_to_pass.json").read_text(encoding="utf-8"))
            tasks.append(
                {
                    "task_id": td.name,
                    "fail_to_pass_count": len(f2p),
                    "pass_to_pass_count": len(p2p),
                }
            )

    report_path = REPORTS_DIR / "validation_report.json"
    validation = (
        json.loads(report_path.read_text(encoding="utf-8"))
        if report_path.exists()
        else []
    )

    return {
        "repo": profile_data,
        "harbor_available": shutil.which("harbor") is not None,
        "docker_available": shutil.which("docker") is not None,
        "tasks": tasks,
        "validation": validation,
    }


def run_live_feature_demo(task_id: str) -> dict[str, object]:
    """Run live nop vs oracle feature tests + AST mutations for one task (~2s)."""
    td = TASKS_DIR / task_id
    if not td.exists():
        raise FileNotFoundError(f"Task not found: {task_id}")

    f2p_nodes = json.loads((td / "tests" / "fail_to_pass.json").read_text(encoding="utf-8"))
    patch_text = (td / "solution" / "feature.patch").read_text(encoding="utf-8")
    test_outputs_src = (td / "tests" / "test_outputs.py").read_text(encoding="utf-8")
    extra_pp = ROOT / ".click_editable"

    scratch_root = ROOT / ".repoforge_tmp"
    scratch_root.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="demo_", dir=str(scratch_root), ignore_cleanup_errors=True) as tmp:
        work_dir = Path(tmp) / "click_demo"
        copy_repo_snapshot(REPO_DIR, work_dir)
        (work_dir / "tests" / "test_outputs.py").write_text(test_outputs_src, encoding="utf-8")

        nop_passed, nop_total, nop_log = _run_pytest_nodes(work_dir, extra_pp, f2p_nodes)

        patch_file = Path(tmp) / "feature.patch"
        patch_file.write_text(patch_text, encoding="utf-8")
        subprocess.run(
            ["git", "-c", "safe.directory=*", "-C", str(work_dir), "apply", str(patch_file)],
            check=True,
            capture_output=True,
            text=True,
        )

        ora_passed, ora_total, ora_log = _run_pytest_nodes(work_dir, extra_pp, f2p_nodes)

        mutants_out = []
        for mid, desc, mfile, orig_src, mut_src in _generate_mutants(work_dir, patch_text):
            mfile.write_text(mut_src, encoding="utf-8")
            mp, mt, _ = _run_pytest_nodes(work_dir, extra_pp, f2p_nodes)
            mfile.write_text(orig_src, encoding="utf-8")
            mutants_out.append(
                {
                    "mutant_id": mid,
                    "description": desc,
                    "killed": mp < mt,
                    "passed": mp,
                    "total": mt,
                }
            )

    return {
        "task_id": task_id,
        "nop": {"passed": nop_passed, "total": nop_total, "reward": 0.0 if nop_passed < nop_total else 1.0, "log": nop_log},
        "oracle": {"passed": ora_passed, "total": ora_total, "reward": 1.0 if ora_passed == ora_total else ora_passed / ora_total, "log": ora_log or "All feature tests passed!"},
        "mutations": mutants_out,
    }


def _safe_task_id(raw: str) -> str | None:
    task_id = raw.strip("/")
    if not task_id or "/" in task_id or "\\" in task_id or ".." in task_id:
        return None
    return task_id


class RepoForgeHandler(BaseHTTPRequestHandler):
    """Serve the responsive web UI and JSON API endpoints."""

    def _send_json(self, payload: object, status: int = 200) -> None:
        body = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _send_html(self, html_bytes: bytes) -> None:
        self.send_response(HTTPStatus.OK)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(html_bytes)))
        self.end_headers()
        self.wfile.write(html_bytes)

    def do_GET(self) -> None:
        parsed = urlparse(self.path)
        if parsed.path in ("/", "/index.html"):
            index_file = WEB_DIR / "index.html"
            if not index_file.exists():
                self._send_json({"error": "Missing web/index.html"}, status=404)
                return
            self._send_html(index_file.read_bytes())
            return

        if parsed.path == "/api/status":
            self._send_json(_collect_status())
            return

        if parsed.path.startswith("/api/task/"):
            task_id = _safe_task_id(parsed.path[len("/api/task/") :])
            if not task_id:
                self._send_json({"error": "Invalid task id"}, status=400)
                return
            td = TASKS_DIR / task_id
            if not td.exists():
                self._send_json({"error": "Task not found"}, status=404)
                return
            self._send_json(
                {
                    "task_id": task_id,
                    "instruction": (td / "instruction.md").read_text(encoding="utf-8"),
                    "patch": (td / "solution" / "feature.patch").read_text(encoding="utf-8"),
                    "task_toml": (td / "task.toml").read_text(encoding="utf-8"),
                    "dockerfile": (td / "environment" / "Dockerfile").read_text(encoding="utf-8"),
                    "test_outputs": (td / "tests" / "test_outputs.py").read_text(encoding="utf-8"),
                    "test_sh": (td / "tests" / "test.sh").read_text(encoding="utf-8"),
                    "fail_to_pass": json.loads((td / "tests" / "fail_to_pass.json").read_text(encoding="utf-8")),
                    "pass_to_pass": json.loads((td / "tests" / "pass_to_pass.json").read_text(encoding="utf-8")),
                }
            )
            return

        self._send_json({"error": "Not found"}, status=404)

    def do_POST(self) -> None:
        parsed = urlparse(self.path)
        if parsed.path == "/api/generate":
            created = run_generate(REPO_DIR, TASKS_DIR, count=5, mode="auto")
            self._send_json({"created": created, "status": _collect_status()})
            return

        if parsed.path == "/api/validate":
            task_dirs = sorted([p for p in TASKS_DIR.iterdir() if p.is_dir()]) if TASKS_DIR.exists() else []
            results = [
                validate_task_package(
                    td,
                    source_repo=REPO_DIR,
                    extra_pythonpath=ROOT / ".click_editable",
                    run_mutations=True,
                )
                for td in task_dirs
            ]
            save_validation_report(results, REPORTS_DIR)
            self._send_json({"status": _collect_status()})
            return

        if parsed.path.startswith("/api/run-feature/"):
            task_id = _safe_task_id(parsed.path[len("/api/run-feature/") :])
            if not task_id:
                self._send_json({"error": "Invalid task id"}, status=400)
                return
            try:
                result = run_live_feature_demo(task_id)
                self._send_json(result)
            except FileNotFoundError:
                self._send_json({"error": "Task not found"}, status=404)
            return

        self._send_json({"error": "Not found"}, status=404)

    def log_message(self, format: str, *args: object) -> None:
        return


def run_server(host: str = "127.0.0.1", port: int = 8080) -> None:
    server = ThreadingHTTPServer((host, port), RepoForgeHandler)
    print(f"RepoForge dashboard listening on http://{host}:{port}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    run_server()
