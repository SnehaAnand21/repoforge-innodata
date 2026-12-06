"""5-Axis Orthogonal Task Variation Strategy for pallets/click."""

from __future__ import annotations

from dataclasses import dataclass

from .ast_analyzer import RepoProfile


@dataclass(frozen=True)
class TaskBlueprint:
    """Declarative specification for one distinct feature-development task."""

    task_id: str
    title: str
    variation_axis: str
    target_subsystem: str
    target_files: tuple[str, ...]
    novel_symbols: tuple[str, ...]
    difficulty: str
    summary: str


CLICK_FIVE_TASK_BLUEPRINTS: tuple[TaskBlueprint, ...] = (
    TaskBlueprint(
        task_id="click-01-option-mutex-requires",
        title="Mutually Exclusive and Dependent Option Constraints",
        variation_axis="Parameter Validation & Constraint Rules",
        target_subsystem="click.core.Option & Command.parse_args",
        target_files=("src/click/core.py",),
        novel_symbols=("mutually_exclusive", "_validate_option_constraints"),
        difficulty="medium",
        summary=(
            "Add `mutually_exclusive` and `requires` constraint parameters to `Option` "
            "and enforce cross-parameter validation after parsing in `Command.parse_args`."
        ),
    ),
    TaskBlueprint(
        task_id="click-02-group-aliases-prefix",
        title="Command Aliases and Ambiguity-Safe Prefix Dispatch",
        variation_axis="Command Routing & Name Resolution",
        target_subsystem="click.core.Group",
        target_files=("src/click/core.py",),
        novel_symbols=("allow_prefix_match", "_aliases"),
        difficulty="medium",
        summary=(
            "Support explicit command aliases via `Group.add_command(..., aliases=...)` / "
            "`@group.command(aliases=...)` and unique prefix resolution via `allow_prefix_match=True`."
        ),
    ),
    TaskBlueprint(
        task_id="click-03-command-help-json",
        title="Structured JSON Help & CLI Schema Export",
        variation_axis="Introspection & Structured Output Formatting",
        target_subsystem="click.core.Command, Group & Context",
        target_files=("src/click/core.py",),
        novel_symbols=("to_help_dict", "get_help_json"),
        difficulty="easy-medium",
        summary=(
            "Add `Command.to_help_dict`, `Group.to_help_dict`, `Command.get_help_json`, and "
            "`Context.get_help_json` to emit deterministic JSON-serializable CLI schemas."
        ),
    ),
    TaskBlueprint(
        task_id="click-04-param-secret-redaction",
        title="Secret Parameter Redaction in Diagnostics and Info Dicts",
        variation_axis="Security & Sensitive Diagnostic Redaction",
        target_subsystem="click.core.Parameter, Option, Context & BadParameter",
        target_files=("src/click/core.py", "src/click/exceptions.py"),
        novel_symbols=("redact", "redact_secrets"),
        difficulty="medium",
        summary=(
            "Add `redact` support to `Parameter` and `Option` (defaulting True when `hide_input=True`), "
            "masking secret values in `BadParameter` error messages and `Context.to_info_dict(redact_secrets=True)`."
        ),
    ),
    TaskBlueprint(
        task_id="click-05-command-lifecycle-hooks",
        title="Pre/Post Execution Lifecycle Hooks and Timing Metadata",
        variation_axis="Execution Lifecycle & Telemetry Hooks",
        target_subsystem="click.core.Command & Context",
        target_files=("src/click/core.py",),
        novel_symbols=("before_invoke", "after_invoke", "execution_stats"),
        difficulty="medium-hard",
        summary=(
            "Add `@cmd.before_invoke` and `@cmd.after_invoke` lifecycle hook decorators on `Command` "
            "plus `ctx.execution_stats` timing/outcome metadata populated during `Command.invoke`."
        ),
    ),
)


def select_orthogonal_tasks(
    profile: RepoProfile, count: int = 5
) -> list[TaskBlueprint]:
    """Select `count` non-overlapping feature blueprints verified absent upstream."""
    selected: list[TaskBlueprint] = []
    seen_axes: set[str] = set()

    for bp in CLICK_FIVE_TASK_BLUEPRINTS:
        if bp.variation_axis in seen_axes:
            continue
        # Anti-duplication check: reject if novel feature symbols already exist upstream.
        if any(profile.has_symbol(sym) for sym in bp.novel_symbols):
            continue
        seen_axes.add(bp.variation_axis)
        selected.append(bp)
        if len(selected) == count:
            break

    return selected
