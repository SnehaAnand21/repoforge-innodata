"""Export static GitHub Pages snapshot of the responsive prototype (`docs/index.html` + `docs/prototype_data.json`)."""

from __future__ import annotations

import json
import shutil
from pathlib import Path

from server import ROOT, TASKS_DIR, WEB_DIR, _collect_status, run_live_feature_demo

DOCS_DIR = ROOT / "docs"


def main() -> None:
    DOCS_DIR.mkdir(parents=True, exist_ok=True)
    status = _collect_status()

    tasks_detail: dict[str, dict[str, object]] = {}
    live_demos: dict[str, dict[str, object]] = {}

    for td in sorted(p for p in TASKS_DIR.iterdir() if p.is_dir()):
        tid = td.name
        tasks_detail[tid] = {
            "task_id": tid,
            "instruction": (td / "instruction.md").read_text(encoding="utf-8"),
            "patch": (td / "solution" / "feature.patch").read_text(encoding="utf-8"),
            "task_toml": (td / "task.toml").read_text(encoding="utf-8"),
            "dockerfile": (td / "environment" / "Dockerfile").read_text(encoding="utf-8"),
            "test_outputs": (td / "tests" / "test_outputs.py").read_text(encoding="utf-8"),
            "test_sh": (td / "tests" / "test.sh").read_text(encoding="utf-8"),
            "fail_to_pass": json.loads((td / "tests" / "fail_to_pass.json").read_text(encoding="utf-8")),
            "pass_to_pass": json.loads((td / "tests" / "pass_to_pass.json").read_text(encoding="utf-8")),
        }
        live_demos[tid] = run_live_feature_demo(tid)

    payload = {
        "status": status,
        "tasks_detail": tasks_detail,
        "live_demos": live_demos,
    }
    (DOCS_DIR / "prototype_data.json").write_text(
        json.dumps(payload, indent=2), encoding="utf-8"
    )
    shutil.copyfile(WEB_DIR / "index.html", DOCS_DIR / "index.html")
    mp4 = ROOT / "RepoForge_Prototype_Demo_Team_Pacers.mp4"
    if mp4.exists():
        shutil.copyfile(mp4, DOCS_DIR / mp4.name)
    print(f"Exported static prototype to {DOCS_DIR / 'index.html'} and {DOCS_DIR / 'prototype_data.json'}")


if __name__ == "__main__":
    main()
