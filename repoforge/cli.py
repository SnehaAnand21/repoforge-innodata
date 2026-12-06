"""Command-line interface for RepoForge."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from .ast_analyzer import profile_repository
from .harbor_packager import write_harbor_package
from .synthesizer import synthesize_task
from .validator import save_validation_report, validate_task_package
from .variation import select_orthogonal_tasks


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="repoforge",
        description="Automated AST-driven Coding Task Factory for Harbor v0.25.x",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_inspect = sub.add_parser("inspect", help="Inspect repository AST and baseline metadata")
    p_inspect.add_argument("--repo", default="repos/click", help="Path to local git repository")

    p_gen = sub.add_parser("generate", help="Generate Harbor v0.25.x task packages")
    p_gen.add_argument("--repo", default="repos/click", help="Path to local git repository")
    p_gen.add_argument("--out", default="generated_tasks", help="Output folder for task packages")
    p_gen.add_argument("--count", type=int, default=5, help="Number of orthogonal tasks")
    p_gen.add_argument(
        "--mode",
        choices=["auto", "deterministic"],
        default="auto",
        help="Synthesis mode (auto uses configured LLM key if present)",
    )

    p_val = sub.add_parser("validate", help="Run nop, oracle, and mutation validation")
    p_val.add_argument("--repo", default="repos/click", help="Path to local git repository")
    p_val.add_argument("--tasks-dir", default="generated_tasks", help="Folder containing task dirs")
    p_val.add_argument("--report-dir", default="reports", help="Output folder for validation reports")
    p_val.add_argument("--extra-pythonpath", default=".click_editable", help="Metadata path if needed")
    p_val.add_argument("--no-mutations", action="store_true", help="Skip AST mutation testing")

    p_serve = sub.add_parser("serve", help="Start the responsive RepoForge web dashboard")
    p_serve.add_argument("--host", default="127.0.0.1", help="Bind host")
    p_serve.add_argument("--port", type=int, default=8080, help="Bind port")

    return parser


def run_generate(
    repo_path: str | Path,
    out_dir: str | Path,
    count: int = 5,
    mode: str = "auto",
) -> list[dict[str, object]]:
    profile = profile_repository(repo_path)
    blueprints = select_orthogonal_tasks(profile, count=count)
    created: list[dict[str, object]] = []
    for bp in blueprints:
        synth = synthesize_task(profile, bp, mode=mode)
        pkg_dir = write_harbor_package(out_dir, profile, synth)
        created.append(
            {
                "task_id": bp.task_id,
                "title": bp.title,
                "variation_axis": bp.variation_axis,
                "target_subsystem": bp.target_subsystem,
                "synthesis_mode": synth.synthesis_mode,
                "fail_to_pass_count": len(synth.fail_to_pass),
                "pass_to_pass_count": len(synth.pass_to_pass),
                "package_dir": str(pkg_dir),
            }
        )
    return created


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.command == "inspect":
        profile = profile_repository(args.repo)
        print(json.dumps(profile.to_summary_dict(), indent=2))
        return 0

    if args.command == "generate":
        created = run_generate(args.repo, args.out, count=args.count, mode=args.mode)
        print(json.dumps(created, indent=2))
        return 0

    if args.command == "validate":
        tasks_root = Path(args.tasks_dir)
        task_dirs = sorted([p for p in tasks_root.iterdir() if p.is_dir()])
        results = [
            validate_task_package(
                td,
                source_repo=args.repo,
                extra_pythonpath=args.extra_pythonpath,
                run_mutations=not args.no_mutations,
            )
            for td in task_dirs
        ]
        json_p, md_p = save_validation_report(results, args.report_dir)
        print(f"Saved validation reports: {json_p} and {md_p}")
        return 0

    if args.command == "serve":
        from server import run_server

        run_server(host=args.host, port=args.port)
        return 0

    return 1
