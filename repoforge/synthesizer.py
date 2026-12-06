"""Feature specification, reference patch, and test synthesizer for RepoForge."""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import tempfile
import urllib.error
import urllib.request
from dataclasses import dataclass
from pathlib import Path

from .ast_analyzer import RepoProfile, copy_repo_snapshot
from .variation import TaskBlueprint


@dataclass
class SynthesizedTask:
    """All generated artifacts for a single coding task before packaging."""

    blueprint: TaskBlueprint
    instruction_md: str
    patch_text: str
    test_code: str
    fail_to_pass: list[str]
    pass_to_pass: list[str]
    synthesis_mode: str


def _apply_replacements(file_path: Path, replacements: list[tuple[str, str]]) -> None:
    """Apply exact string replacements to a target source file."""
    text = file_path.read_text(encoding="utf-8")
    for target, replacement in replacements:
        if target not in text:
            raise ValueError(
                f"Anchor not found in {file_path.name}: {target[:80]!r}..."
            )
        text = text.replace(target, replacement, 1)
    file_path.write_text(text, encoding="utf-8")


def _generate_git_diff(repo_dir: Path, edits: dict[str, list[tuple[str, str]]]) -> str:
    """Apply edits in an isolated temporary copy and capture `git diff`."""
    scratch_root = repo_dir.parent / ".repoforge_tmp"
    scratch_root.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="diff_", dir=str(scratch_root)) as tmp:
        work_dir = Path(tmp) / "repo"
        copy_repo_snapshot(repo_dir, work_dir)

        for rel_path, replacements in edits.items():
            _apply_replacements(work_dir / rel_path, replacements)

        diff = subprocess.run(
            ["git", "-c", "safe.directory=*", "-C", str(work_dir), "diff"],
            check=True,
            capture_output=True,
            text=True,
        ).stdout
        if not diff.strip():
            raise RuntimeError("Generated git diff is empty.")
        return diff


def _optional_llm_refine_instruction(
    blueprint: TaskBlueprint, draft_instruction: str
) -> tuple[str, str]:
    """Optionally polish/audit instruction.md via configured LLM API, keeping zero leakage."""
    api_key = os.environ.get("ANTHROPIC_API_KEY") or os.environ.get("OPENAI_API_KEY")
    if not api_key:
        return draft_instruction, "deterministic-ast"

    # Optional OpenAI-compatible or Anthropic refinement when explicitly configured.
    if os.environ.get("OPENAI_API_KEY"):
        payload = {
            "model": os.environ.get("REPOFORGE_MODEL", "gpt-4o-mini"),
            "messages": [
                {
                    "role": "system",
                    "content": (
                        "You are a benchmark specification auditor. Keep every public API "
                        "requirement and edge case intact, ensure zero internal helper/test "
                        "names are leaked, and return clean Markdown only."
                    ),
                },
                {"role": "user", "content": draft_instruction},
            ],
            "temperature": 0.1,
        }
        req = urllib.request.Request(
            "https://api.openai.com/v1/chat/completions",
            data=json.dumps(payload).encode("utf-8"),
            headers={
                "Content-Type": "application/json",
                "Authorization": f"Bearer {os.environ['OPENAI_API_KEY']}",
            },
        )
        try:
            with urllib.request.urlopen(req, timeout=20) as resp:
                data = json.loads(resp.read().decode("utf-8"))
                content = data["choices"][0]["message"]["content"].strip()
                if content:
                    return content + "\n", "llm-audited-openai"
        except (urllib.error.URLError, KeyError, TimeoutError, ValueError):
            pass

    return draft_instruction, "deterministic-ast"


def _build_task_01(
    profile: RepoProfile,
) -> tuple[str, dict[str, list[tuple[str, str]]], str, list[str]]:
    instruction = """# Feature Request: Mutually Exclusive and Dependent Option Constraints

## Overview
Extend `click.Option` and `click.Command` so CLI authors can declaratively enforce cross-option relationships during argument parsing without writing custom parameter callbacks.

## Requirements
1. **`Option` Constructor Parameters**:
   - Add two optional keyword arguments to `click.Option.__init__` (and store them on the `Option` instance as `tuple[str, ...]`):
     - `mutually_exclusive: Sequence[str] | None = None` — names of other parameters that cannot be supplied alongside this option.
     - `requires: Sequence[str] | None = None` — names of other parameters that must also be supplied whenever this option is supplied.
   - Referenced names may be provided either as Python parameter names (e.g. `"json_output"`) or option flag spellings (e.g. `"--json-output"`). Normalize leading dashes and hyphens-to-underscores when matching target parameters.
2. **Validation Timing & Semantics**:
   - Perform constraint validation in `Command.parse_args` after all parameters have been parsed and `UNSET` values have been resolved, skipping checks when `ctx.resilient_parsing` is `True`.
   - Consider a parameter "supplied" when its `ParameterSource` is neither `None` nor `ParameterSource.DEFAULT`, and:
     - For boolean flags (`is_bool_flag`), its resolved value is truthy (`True`).
     - For non-flag options, its resolved value is not `None`.
   - When an option with `mutually_exclusive` is supplied and any listed conflicting parameter is also supplied, raise `click.UsageError` describing the conflicting options.
   - When an option with `requires` is supplied and any listed required parameter is not supplied, raise `click.UsageError` describing the missing required dependency.
3. **Compatibility**:
   - Existing `Option` definitions, `to_info_dict()` schemas, and help output must remain unchanged when neither constraint is used.
"""

    edits = {
        "src/click/core.py": [
            (
                "        ctx.args = args\n"
                "        ctx._opt_prefixes.update(parser._opt_prefixes)\n"
                "        return args",
                "        if not ctx.resilient_parsing:\n"
                "            self._validate_option_constraints(ctx)\n\n"
                "        ctx.args = args\n"
                "        ctx._opt_prefixes.update(parser._opt_prefixes)\n"
                "        return args\n\n"
                "    @staticmethod\n"
                "    def _normalize_constraint_name(name: str) -> str:\n"
                "        return name.lstrip(\"-\").replace(\"-\", \"_\")\n\n"
                "    @staticmethod\n"
                "    def _is_param_supplied(ctx: Context, param: Parameter) -> bool:\n"
                "        if param.name is None:\n"
                "            return False\n"
                "        source = ctx.get_parameter_source(param.name)\n"
                "        if source is None or source == ParameterSource.DEFAULT:\n"
                "            return False\n"
                "        value = ctx.params.get(param.name)\n"
                "        if isinstance(param, Option) and param.is_bool_flag:\n"
                "            return bool(value)\n"
                "        return value is not None\n\n"
                "    def _validate_option_constraints(self, ctx: Context) -> None:\n"
                "        params = self.get_params(ctx)\n"
                "        by_name: dict[str, Parameter] = {}\n"
                "        for param in params:\n"
                "            if param.name is not None:\n"
                "                by_name[param.name] = param\n"
                "                by_name[self._normalize_constraint_name(param.name)] = param\n"
                "        for param in params:\n"
                "            if not isinstance(param, Option):\n"
                "                continue\n"
                "            if not self._is_param_supplied(ctx, param):\n"
                "                continue\n"
                "            src_label = param.get_error_hint(ctx)\n"
                "            for conflict in param.mutually_exclusive:\n"
                "                target = by_name.get(self._normalize_constraint_name(conflict))\n"
                "                if target is not None and self._is_param_supplied(ctx, target):\n"
                "                    tgt_label = target.get_error_hint(ctx)\n"
                "                    raise UsageError(\n"
                "                        f\"Illegal usage: {src_label} is mutually exclusive with {tgt_label}.\",\n"
                "                        ctx=ctx,\n"
                "                    )\n"
                "            for dep in param.requires:\n"
                "                target = by_name.get(self._normalize_constraint_name(dep))\n"
                "                if target is None or not self._is_param_supplied(ctx, target):\n"
                "                    tgt_label = target.get_error_hint(ctx) if target is not None else f\"'{dep}'\"\n"
                "                    raise UsageError(\n"
                "                        f\"Illegal usage: {src_label} requires {tgt_label}.\",\n"
                "                        ctx=ctx,\n"
                "                    )",
            ),
            (
                "        show_envvar: bool = False,\n"
                "        deprecated: bool | str = False,\n"
                "        **attrs: t.Any,",
                "        show_envvar: bool = False,\n"
                "        deprecated: bool | str = False,\n"
                "        mutually_exclusive: cabc.Sequence[str] | None = None,\n"
                "        requires: cabc.Sequence[str] | None = None,\n"
                "        **attrs: t.Any,",
            ),
            (
                "        self.show_choices = show_choices\n"
                "        self.show_envvar = show_envvar",
                "        self.show_choices = show_choices\n"
                "        self.show_envvar = show_envvar\n"
                "        self.mutually_exclusive: tuple[str, ...] = tuple(mutually_exclusive or ())\n"
                "        self.requires: tuple[str, ...] = tuple(requires or ())",
            ),
        ]
    }

    test_code = '''import click


def test_mutually_exclusive_rejects_both_options(runner):
    @click.command()
    @click.option("--json", "as_json", is_flag=True, mutually_exclusive=["as_yaml"])
    @click.option("--yaml", "as_yaml", is_flag=True)
    def export(as_json, as_yaml):
        click.echo(f"json={as_json},yaml={as_yaml}")

    ok = runner.invoke(export, ["--json"])
    assert ok.exit_code == 0
    assert "json=True" in ok.output

    bad = runner.invoke(export, ["--json", "--yaml"])
    assert bad.exit_code == 2
    assert "mutually exclusive" in bad.output.lower()


def test_mutually_exclusive_ignores_false_negated_flag(runner):
    @click.command()
    @click.option("--json/--no-json", default=False, mutually_exclusive=["--yaml"])
    @click.option("--yaml", is_flag=True)
    @click.option("--xml", default="fallback", mutually_exclusive=["--yaml"])
    def export(json, yaml, xml):
        click.echo(f"json={json},yaml={yaml},xml={xml}")

    res = runner.invoke(export, ["--no-json", "--yaml"])
    assert res.exit_code == 0
    assert "json=False,yaml=True,xml=fallback" in res.output


def test_requires_enforces_companion_option(runner):
    @click.command()
    @click.option("--ssl", is_flag=True, requires=["cert_path"])
    @click.option("--cert-path", default=None)
    def serve(ssl, cert_path):
        click.echo(f"ssl={ssl},cert={cert_path}")

    missing = runner.invoke(serve, ["--ssl"])
    assert missing.exit_code == 2
    assert "requires" in missing.output.lower()

    ok = runner.invoke(serve, ["--ssl", "--cert-path", "/etc/cert.pem"])
    assert ok.exit_code == 0
    assert "cert=/etc/cert.pem" in ok.output


def test_requires_accepts_envvar_source(runner):
    @click.command()
    @click.option("--deploy", is_flag=True, requires=["token"])
    @click.option("--token", envvar="APP_DEPLOY_TOKEN")
    def run(deploy, token):
        click.echo(f"deploy={deploy},ok={bool(token)}")

    res = runner.invoke(run, ["--deploy"], env={"APP_DEPLOY_TOKEN": "tok-123"})
    assert res.exit_code == 0
    assert "ok=True" in res.output
'''

    f2p = [
        "tests/test_outputs.py::test_mutually_exclusive_rejects_both_options",
        "tests/test_outputs.py::test_mutually_exclusive_ignores_false_negated_flag",
        "tests/test_outputs.py::test_requires_enforces_companion_option",
        "tests/test_outputs.py::test_requires_accepts_envvar_source",
    ]
    return instruction, edits, test_code, f2p


def _build_task_02(
    profile: RepoProfile,
) -> tuple[str, dict[str, list[tuple[str, str]]], str, list[str]]:
    instruction = """# Feature Request: Command Aliases and Ambiguity-Safe Prefix Dispatch

## Overview
Extend `click.Group` to support explicit command aliases and optional unique-prefix command matching.

## Requirements
1. **Explicit Command Aliases**:
   - Update `Group.add_command(self, cmd, name=None, aliases=None)` to accept an optional `aliases: Sequence[str] | None = None` argument.
   - Update `@group.command(...)` and `@group.group(...)` decorators so `aliases=[...]` can be passed directly when registering commands or nested groups.
   - If an alias collides with an already registered command name or alias, raise `ValueError`.
   - Invoking an alias must resolve to and execute the underlying canonical command (returning the canonical command name from `resolve_command`).
   - In `Group.format_commands`, display registered aliases alongside the canonical command name (e.g. `status (st, stat)`).
2. **Ambiguity-Safe Prefix Matching**:
   - Add `allow_prefix_match: bool = False` to `Group.__init__`.
   - When `allow_prefix_match=True` and an exact command or alias lookup fails (and the token is not an option flag):
     - Match prefixes against registered command names and aliases.
     - If all matching names/aliases map to a **single** canonical command, dispatch that canonical command.
     - If matches map to **multiple** distinct canonical commands, raise `click.UsageError` listing the ambiguous matches.
     - If zero matches exist, preserve the standard `NoSuchCommand` behavior.
"""

    edits = {
        "src/click/core.py": [
            (
                "        chain: bool = False,\n"
                "        result_callback: t.Callable[..., t.Any] | None = None,\n"
                "        **kwargs: t.Any,",
                "        chain: bool = False,\n"
                "        result_callback: t.Callable[..., t.Any] | None = None,\n"
                "        allow_prefix_match: bool = False,\n"
                "        **kwargs: t.Any,",
            ),
            (
                "        self.chain = chain\n"
                "        # The result callback that is stored. This can be set or\n"
                "        # overridden with the :func:`result_callback` decorator.\n"
                "        self._result_callback = result_callback",
                "        self.chain = chain\n"
                "        self.allow_prefix_match = allow_prefix_match\n"
                "        self._aliases: dict[str, str] = {}\n"
                "        self._command_aliases: dict[str, list[str]] = {}\n"
                "        # The result callback that is stored. This can be set or\n"
                "        # overridden with the :func:`result_callback` decorator.\n"
                "        self._result_callback = result_callback",
            ),
            (
                "    def add_command(self, cmd: Command, name: str | None = None) -> None:\n"
                "        \"\"\"Registers another :class:`Command` with this group.  If the name\n"
                "        is not provided, the name of the command is used.\n"
                "        \"\"\"\n"
                "        name = name or cmd.name\n"
                "        if name is None:\n"
                "            raise TypeError(\"Command has no name.\")\n"
                "        _check_nested_chain(self, name, cmd, register=True)\n"
                "        self.commands[name] = cmd",
                "    def add_command(\n"
                "        self,\n"
                "        cmd: Command,\n"
                "        name: str | None = None,\n"
                "        aliases: cabc.Sequence[str] | None = None,\n"
                "    ) -> None:\n"
                "        \"\"\"Registers another :class:`Command` with this group.  If the name\n"
                "        is not provided, the name of the command is used.\n"
                "        \"\"\"\n"
                "        name = name or cmd.name\n"
                "        if name is None:\n"
                "            raise TypeError(\"Command has no name.\")\n"
                "        _check_nested_chain(self, name, cmd, register=True)\n"
                "        if name in self._aliases:\n"
                "            raise ValueError(f\"Command name {name!r} conflicts with existing alias.\")\n"
                "        self.commands[name] = cmd\n"
                "        if aliases:\n"
                "            registered: list[str] = self._command_aliases.setdefault(name, [])\n"
                "            for alias in aliases:\n"
                "                if alias in self.commands or alias in self._aliases:\n"
                "                    raise ValueError(f\"Alias {alias!r} is already registered.\")\n"
                "                self._aliases[alias] = name\n"
                "                registered.append(alias)",
            ),
            (
                "        def decorator(f: t.Callable[..., t.Any]) -> Command:\n"
                "            cmd: Command = command(*args, **kwargs)(f)\n"
                "            self.add_command(cmd)\n"
                "            return cmd",
                "        aliases = kwargs.pop(\"aliases\", None)\n\n"
                "        def decorator(f: t.Callable[..., t.Any]) -> Command:\n"
                "            cmd: Command = command(*args, **kwargs)(f)\n"
                "            self.add_command(cmd, aliases=aliases)\n"
                "            return cmd",
            ),
            (
                "        def decorator(f: t.Callable[..., t.Any]) -> Group:\n"
                "            cmd: Group = group(*args, **kwargs)(f)\n"
                "            self.add_command(cmd)\n"
                "            return cmd",
                "        aliases = kwargs.pop(\"aliases\", None)\n\n"
                "        def decorator(f: t.Callable[..., t.Any]) -> Group:\n"
                "            cmd: Group = group(*args, **kwargs)(f)\n"
                "            self.add_command(cmd, aliases=aliases)\n"
                "            return cmd",
            ),
            (
                "            rows = []\n"
                "            for subcommand, cmd in commands:\n"
                "                help = cmd.get_short_help_str(limit)\n"
                "                rows.append((subcommand, help))",
                "            rows = []\n"
                "            for subcommand, cmd in commands:\n"
                "                help = cmd.get_short_help_str(limit)\n"
                "                aliases = self._command_aliases.get(subcommand)\n"
                "                label = f\"{subcommand} ({', '.join(aliases)})\" if aliases else subcommand\n"
                "                rows.append((label, help))",
            ),
            (
                "        if cmd is None and ctx.token_normalize_func is not None:\n"
                "            cmd_name = ctx.token_normalize_func(cmd_name)\n"
                "            cmd = self.get_command(ctx, cmd_name)\n\n"
                "        # If we don't find the command we want to show an error message",
                "        if cmd is None and ctx.token_normalize_func is not None:\n"
                "            cmd_name = ctx.token_normalize_func(cmd_name)\n"
                "            cmd = self.get_command(ctx, cmd_name)\n\n"
                "        if cmd is None and cmd_name in self._aliases:\n"
                "            cmd_name = self._aliases[cmd_name]\n"
                "            cmd = self.get_command(ctx, cmd_name)\n\n"
                "        if cmd is None and self.allow_prefix_match and not _split_opt(cmd_name)[0]:\n"
                "            matches: dict[str, Command] = {}\n"
                "            for candidate in self.list_commands(ctx):\n"
                "                if candidate.startswith(cmd_name):\n"
                "                    c_obj = self.get_command(ctx, candidate)\n"
                "                    if c_obj is not None:\n"
                "                        matches[candidate] = c_obj\n"
                "            for alias_key, canonical in self._aliases.items():\n"
                "                if alias_key.startswith(cmd_name):\n"
                "                    c_obj = self.get_command(ctx, canonical)\n"
                "                    if c_obj is not None:\n"
                "                        matches[canonical] = c_obj\n"
                "            if len(matches) == 1:\n"
                "                cmd_name, cmd = next(iter(matches.items()))\n"
                "            elif len(matches) > 1:\n"
                "                joined = \", \".join(sorted(matches))\n"
                "                raise UsageError(\n"
                "                    f\"Ambiguous command {cmd_name!r}; matches: {joined}.\",\n"
                "                    ctx=ctx,\n"
                "                )\n\n"
                "        # If we don't find the command we want to show an error message",
            ),
        ]
    }

    test_code = '''import pytest
import click


def test_command_aliases_dispatch_and_help(runner):
    @click.group()
    def cli():
        pass

    @cli.command(aliases=["st", "stat"])
    def status():
        """Show repository status."""
        click.echo("status-ok")

    res1 = runner.invoke(cli, ["st"])
    assert res1.exit_code == 0
    assert res1.output.strip() == "status-ok"

    res2 = runner.invoke(cli, ["stat"])
    assert res2.exit_code == 0
    assert res2.output.strip() == "status-ok"

    help_res = runner.invoke(cli, ["--help"])
    assert help_res.exit_code == 0
    assert "status (st, stat)" in help_res.output


def test_alias_collision_raises_value_error():
    @click.group()
    def cli():
        pass

    @cli.command(aliases=["d"])
    def deploy():
        pass

    with pytest.raises(ValueError):
        @cli.command(aliases=["d"])
        def destroy():
            pass


def test_prefix_match_unique_and_ambiguous(runner):
    @click.group(allow_prefix_match=True)
    def cli():
        pass

    @cli.command()
    def build():
        click.echo("built")

    @cli.command()
    def deploy():
        click.echo("deployed")

    @cli.command()
    def describe():
        click.echo("described")

    ok = runner.invoke(cli, ["bui"])
    assert ok.exit_code == 0
    assert ok.output.strip() == "built"

    amb = runner.invoke(cli, ["de"])
    assert amb.exit_code == 2
    assert "ambiguous command" in amb.output.lower()
    assert "deploy" in amb.output and "describe" in amb.output

    miss = runner.invoke(cli, ["zzz"])
    assert miss.exit_code == 2
    assert "no such command" in miss.output.lower()
'''

    f2p = [
        "tests/test_outputs.py::test_command_aliases_dispatch_and_help",
        "tests/test_outputs.py::test_alias_collision_raises_value_error",
        "tests/test_outputs.py::test_prefix_match_unique_and_ambiguous",
    ]
    return instruction, edits, test_code, f2p


def _build_task_03(
    profile: RepoProfile,
) -> tuple[str, dict[str, list[tuple[str, str]]], str, list[str]]:
    instruction = """# Feature Request: Structured JSON Help & CLI Schema Export

## Overview
Add deterministic JSON-serializable help schema export methods to `click.Command`, `click.Group`, and `click.Context` so external tools, documentation generators, and agent frameworks can inspect CLI interfaces without scraping plain-text `--help` output.

## Requirements
1. **`Command.to_help_dict(self, ctx: Context) -> dict[str, Any]`**:
   - Return a JSON-serializable dictionary containing:
     - `"name"`: `self.name`
     - `"usage"`: `self.get_usage(ctx)`
     - `"help"`: `self.help`
     - `"short_help"`: `self.get_short_help_str()`
     - `"epilog"`: `self.epilog`
     - `"hidden"`: `self.hidden`
     - `"deprecated"`: `self.deprecated`
     - `"params"`: list of parameter dictionaries derived from `self.get_params(ctx)`, safely normalizing non-JSON types (such as tuples, callables, or enums) into JSON-compatible primitives.
2. **`Group.to_help_dict(self, ctx: Context) -> dict[str, Any]`**:
   - Extend `Command.to_help_dict` with `"chain": self.chain` and `"commands"`, mapping each visible (`not cmd.hidden`) subcommand name in `self.list_commands(ctx)` to its `to_help_dict` output using a properly scoped sub-context.
3. **`get_help_json` Helpers**:
   - Add `Command.get_help_json(self, ctx: Context, indent: int | None = 2) -> str` returning `json.dumps(self.to_help_dict(ctx), indent=indent)`.
   - Add `Context.get_help_json(self, indent: int | None = 2) -> str` delegating to `self.command.get_help_json(self, indent=indent)`.
4. **Backward Compatibility**:
   - Do not modify existing `to_info_dict()` keys or formats.
"""

    edits = {
        "src/click/core.py": [
            (
                "        return {\n"
                "            \"command\": self.command.to_info_dict(self),\n"
                "            \"info_name\": self.info_name,\n"
                "            \"allow_extra_args\": self.allow_extra_args,\n"
                "            \"allow_interspersed_args\": self.allow_interspersed_args,\n"
                "            \"ignore_unknown_options\": self.ignore_unknown_options,\n"
                "            \"auto_envvar_prefix\": self.auto_envvar_prefix,\n"
                "        }",
                "        return {\n"
                "            \"command\": self.command.to_info_dict(self),\n"
                "            \"info_name\": self.info_name,\n"
                "            \"allow_extra_args\": self.allow_extra_args,\n"
                "            \"allow_interspersed_args\": self.allow_interspersed_args,\n"
                "            \"ignore_unknown_options\": self.ignore_unknown_options,\n"
                "            \"auto_envvar_prefix\": self.auto_envvar_prefix,\n"
                "        }\n\n"
                "    def get_help_json(self, indent: int | None = 2) -> str:\n"
                "        \"\"\"Serialize the command's structured help schema as JSON.\"\"\"\n"
                "        return self.command.get_help_json(self, indent=indent)",
            ),
            (
                "    def to_info_dict(self, ctx: Context) -> dict[str, t.Any]:\n"
                "        return {\n"
                "            \"name\": self.name,\n"
                "            \"params\": [param.to_info_dict() for param in self.get_params(ctx)],\n"
                "            \"help\": self.help,\n"
                "            \"epilog\": self.epilog,\n"
                "            \"short_help\": self.short_help,\n"
                "            \"hidden\": self.hidden,\n"
                "            \"deprecated\": self.deprecated,\n"
                "        }",
                "    def to_info_dict(self, ctx: Context) -> dict[str, t.Any]:\n"
                "        return {\n"
                "            \"name\": self.name,\n"
                "            \"params\": [param.to_info_dict() for param in self.get_params(ctx)],\n"
                "            \"help\": self.help,\n"
                "            \"epilog\": self.epilog,\n"
                "            \"short_help\": self.short_help,\n"
                "            \"hidden\": self.hidden,\n"
                "            \"deprecated\": self.deprecated,\n"
                "        }\n\n"
                "    @classmethod\n"
                "    def _json_safe(cls, value: t.Any) -> t.Any:\n"
                "        if value is None or isinstance(value, (bool, int, float, str)):\n"
                "            return value\n"
                "        if isinstance(value, dict):\n"
                "            return {str(k): cls._json_safe(v) for k, v in value.items()}\n"
                "        if isinstance(value, (list, tuple, set)):\n"
                "            return [cls._json_safe(item) for item in value]\n"
                "        if callable(value):\n"
                "            return getattr(value, \"__name__\", repr(value))\n"
                "        return str(value)\n\n"
                "    def to_help_dict(self, ctx: Context) -> dict[str, t.Any]:\n"
                "        \"\"\"Return a JSON-serializable help schema dictionary.\"\"\"\n"
                "        return {\n"
                "            \"name\": self.name,\n"
                "            \"usage\": self.get_usage(ctx),\n"
                "            \"help\": self.help,\n"
                "            \"short_help\": self.get_short_help_str(),\n"
                "            \"epilog\": self.epilog,\n"
                "            \"hidden\": self.hidden,\n"
                "            \"deprecated\": self.deprecated,\n"
                "            \"params\": [\n"
                "                self._json_safe(param.to_info_dict())\n"
                "                for param in self.get_params(ctx)\n"
                "            ],\n"
                "        }\n\n"
                "    def get_help_json(self, ctx: Context, indent: int | None = 2) -> str:\n"
                "        \"\"\"Return this command's structured help schema as a JSON string.\"\"\"\n"
                "        import json\n\n"
                "        return json.dumps(self.to_help_dict(ctx), indent=indent)",
            ),
            (
                "        info_dict.update(commands=commands, chain=self.chain)\n"
                "        return info_dict",
                "        info_dict.update(commands=commands, chain=self.chain)\n"
                "        return info_dict\n\n"
                "    def to_help_dict(self, ctx: Context) -> dict[str, t.Any]:\n"
                "        help_dict = super().to_help_dict(ctx)\n"
                "        commands: dict[str, dict[str, t.Any]] = {}\n"
                "        for name in self.list_commands(ctx):\n"
                "            command = self.get_command(ctx, name)\n"
                "            if command is None or command.hidden:\n"
                "                continue\n"
                "            sub_ctx = ctx._make_sub_context(command)\n"
                "            with sub_ctx.scope(cleanup=False):\n"
                "                commands[name] = command.to_help_dict(sub_ctx)\n"
                "        help_dict[\"chain\"] = self.chain\n"
                "        help_dict[\"commands\"] = commands\n"
                "        return help_dict",
            ),
        ]
    }

    test_code = '''import json
import click


def test_command_help_json_serializable_with_callables():
    @click.command()
    @click.option("--count", default=lambda: 3, type=click.Choice(["1", "3", "5"]))
    @click.argument("target")
    def sync(count, target):
        """Synchronize target artifacts."""

    with click.Context(sync, info_name="sync") as ctx:
        raw = ctx.get_help_json()
        parsed = json.loads(raw)

    assert parsed["name"] == "sync"
    assert "Usage: sync" in parsed["usage"]
    assert parsed["short_help"] == "Synchronize target artifacts."
    param_names = [p["name"] for p in parsed["params"]]
    assert "count" in param_names and "target" in param_names


def test_group_to_help_dict_skips_hidden_commands():
    @click.group()
    def cli():
        """Root CLI."""

    @cli.command()
    def visible():
        """Visible subcommand."""

    @cli.command(hidden=True)
    def secret():
        """Hidden subcommand."""

    with click.Context(cli, info_name="cli") as ctx:
        data = json.loads(cli.get_help_json(ctx, indent=None))

    assert "visible" in data["commands"]
    assert "secret" not in data["commands"]
    assert data["commands"]["visible"]["usage"].startswith("Usage: cli visible")
'''

    f2p = [
        "tests/test_outputs.py::test_command_help_json_serializable_with_callables",
        "tests/test_outputs.py::test_group_to_help_dict_skips_hidden_commands",
    ]
    return instruction, edits, test_code, f2p


def _build_task_04(
    profile: RepoProfile,
) -> tuple[str, dict[str, list[tuple[str, str]]], str, list[str]]:
    instruction = """# Feature Request: Secret Parameter Redaction in Diagnostics and Info Dicts

## Overview
Prevent sensitive parameter values (API keys, tokens, passwords) from leaking into validation error messages and serialized CLI introspection dictionaries.

## Requirements
1. **`redact` Flag on `Parameter` and `Option`**:
   - Add `redact: bool = False` to `Parameter.__init__` and store `self.redact`.
   - Add `redact: bool | None = None` to `Option.__init__`. When `redact is None`, it must default to `bool(hide_input and not prompt)` so non-prompt options with `hide_input=True` automatically enable CLI/envvar redaction unless explicitly overridden with `redact=False` (preserving `click.termui`'s native prompt masking when `prompt` is enabled).
2. **Error Message Redaction**:
   - In `Parameter.process_value`, if `self.redact` is `True` and `type_cast_value` raises `click.BadParameter`, sanitize `exc.message` so the raw offending value (and its `repr()`) is replaced with `"***"` / `"'***'"` before propagating.
3. **Context Info Dict Redaction**:
   - Update `Context.to_info_dict(self, redact_secrets: bool = False) -> dict[str, Any]`.
   - When `redact_secrets=False` (default), behavior and keys remain 100% identical to baseline.
   - When `redact_secrets=True`, replace any non-`None` `"default"` value of parameters with `redact=True` across the command tree (including nested subcommands) with `"***"`.
"""

    edits = {
        "src/click/core.py": [
            (
                "    def to_info_dict(self) -> dict[str, t.Any]:\n"
                "        \"\"\"Gather information that could be useful for a tool generating\n"
                "        user-facing documentation. This traverses the entire CLI\n"
                "        structure.\n\n"
                "        .. code-block:: python\n\n"
                "            with Context(cli) as ctx:\n"
                "                info = ctx.to_info_dict()\n\n"
                "        .. versionadded:: 8.0\n"
                "        \"\"\"\n"
                "        return {\n"
                "            \"command\": self.command.to_info_dict(self),\n"
                "            \"info_name\": self.info_name,\n"
                "            \"allow_extra_args\": self.allow_extra_args,\n"
                "            \"allow_interspersed_args\": self.allow_interspersed_args,\n"
                "            \"ignore_unknown_options\": self.ignore_unknown_options,\n"
                "            \"auto_envvar_prefix\": self.auto_envvar_prefix,\n"
                "        }",
                "    @classmethod\n"
                "    def _redact_command_info(\n"
                "        cls, info: dict[str, t.Any], cmd: Command, ctx: Context\n"
                "    ) -> None:\n"
                "        redacted_names = {\n"
                "            p.name\n"
                "            for p in cmd.get_params(ctx)\n"
                "            if p.name is not None and getattr(p, \"redact\", False)\n"
                "        }\n"
                "        for param_info in info.get(\"params\", []):\n"
                "            if param_info.get(\"name\") in redacted_names and param_info.get(\"default\") is not None:\n"
                "                param_info[\"default\"] = \"***\"\n"
                "        if isinstance(cmd, Group) and \"commands\" in info:\n"
                "            for sub_name, sub_info in info[\"commands\"].items():\n"
                "                sub_cmd = cmd.get_command(ctx, sub_name)\n"
                "                if sub_cmd is not None:\n"
                "                    sub_ctx = ctx._make_sub_context(sub_cmd)\n"
                "                    with sub_ctx.scope(cleanup=False):\n"
                "                        cls._redact_command_info(sub_info, sub_cmd, sub_ctx)\n\n"
                "    def to_info_dict(self, redact_secrets: bool = False) -> dict[str, t.Any]:\n"
                "        \"\"\"Gather information that could be useful for a tool generating\n"
                "        user-facing documentation. This traverses the entire CLI\n"
                "        structure.\n\n"
                "        .. code-block:: python\n\n"
                "            with Context(cli) as ctx:\n"
                "                info = ctx.to_info_dict()\n\n"
                "        .. versionadded:: 8.0\n"
                "        \"\"\"\n"
                "        command_info = self.command.to_info_dict(self)\n"
                "        if redact_secrets:\n"
                "            self._redact_command_info(command_info, self.command, self)\n"
                "        return {\n"
                "            \"command\": command_info,\n"
                "            \"info_name\": self.info_name,\n"
                "            \"allow_extra_args\": self.allow_extra_args,\n"
                "            \"allow_interspersed_args\": self.allow_interspersed_args,\n"
                "            \"ignore_unknown_options\": self.ignore_unknown_options,\n"
                "            \"auto_envvar_prefix\": self.auto_envvar_prefix,\n"
                "        }",
            ),
            (
                "        deprecated: bool | str = False,\n"
                "        help: str | None = None,\n"
                "    ) -> None:",
                "        deprecated: bool | str = False,\n"
                "        help: str | None = None,\n"
                "        redact: bool = False,\n"
                "    ) -> None:",
            ),
            (
                "        self._custom_shell_complete = shell_complete\n"
                "        self.deprecated = deprecated\n",
                "        self._custom_shell_complete = shell_complete\n"
                "        self.deprecated = deprecated\n"
                "        self.redact = redact\n",
            ),
            (
                "        else:\n"
                "            value = self.type_cast_value(ctx, value)",
                "        else:\n"
                "            try:\n"
                "                value = self.type_cast_value(ctx, value)\n"
                "            except BadParameter as exc:\n"
                "                src = ctx.get_parameter_source(self.name) if self.name else None\n"
                "                if self.redact and src != ParameterSource.PROMPT:\n"
                "                    items = value if isinstance(value, (list, tuple)) else (value,)\n"
                "                    for item in items:\n"
                "                        raw = str(item)\n"
                "                        if raw:\n"
                "                            exc.message = exc.message.replace(repr(item), \"'***'\").replace(raw, \"***\")\n"
                "                raise",
            ),
            (
                "        show_envvar: bool = False,\n"
                "        deprecated: bool | str = False,\n"
                "        **attrs: t.Any,",
                "        show_envvar: bool = False,\n"
                "        deprecated: bool | str = False,\n"
                "        redact: bool | None = None,\n"
                "        **attrs: t.Any,",
            ),
            (
                "        super().__init__(\n"
                "            param_decls,\n"
                "            type=type,\n"
                "            multiple=multiple,\n"
                "            deprecated=deprecated,\n"
                "            help=help,\n"
                "            **attrs,\n"
                "        )",
                "        super().__init__(\n"
                "            param_decls,\n"
                "            type=type,\n"
                "            multiple=multiple,\n"
                "            deprecated=deprecated,\n"
                "            help=help,\n"
                "            redact=bool(hide_input and not prompt) if redact is None else redact,\n"
                "            **attrs,\n"
                "        )",
            ),
        ]
    }

    test_code = '''import click


def test_bad_parameter_redacts_secret_value(runner):
    @click.command()
    @click.option("--pin", type=click.INT, redact=True)
    def auth(pin):
        click.echo("ok")

    res = runner.invoke(auth, ["--pin", "my-secret-token-999"])
    assert res.exit_code == 2
    assert "my-secret-token-999" not in res.output
    assert "***" in res.output


def test_hide_input_enables_redaction_unless_overridden(runner):
    @click.command()
    @click.option("--code", type=click.INT, hide_input=True)
    @click.option("--visible", type=click.INT, hide_input=True, redact=False)
    def login(code, visible):
        pass

    r1 = runner.invoke(login, ["--code", "secret123"])
    assert r1.exit_code == 2
    assert "secret123" not in r1.output

    r2 = runner.invoke(login, ["--visible", "shown123"])
    assert r2.exit_code == 2
    assert "shown123" in r2.output


def test_context_to_info_dict_redact_secrets_nested_group():
    @click.group()
    def cli():
        pass

    @cli.command()
    @click.option("--token", default="top-secret-default", redact=True)
    @click.option("--mode", default="prod")
    def push(token, mode):
        pass

    with click.Context(cli, info_name="cli") as ctx:
        unredacted = ctx.to_info_dict()
        redacted = ctx.to_info_dict(redact_secrets=True)

    push_unredacted = {
        p["name"]: p["default"] for p in unredacted["command"]["commands"]["push"]["params"]
    }
    push_redacted = {
        p["name"]: p["default"] for p in redacted["command"]["commands"]["push"]["params"]
    }
    assert push_unredacted["token"] == "top-secret-default"
    assert push_redacted["token"] == "***"
    assert push_redacted["mode"] == "prod"
'''

    f2p = [
        "tests/test_outputs.py::test_bad_parameter_redacts_secret_value",
        "tests/test_outputs.py::test_hide_input_enables_redaction_unless_overridden",
        "tests/test_outputs.py::test_context_to_info_dict_redact_secrets_nested_group",
    ]
    return instruction, edits, test_code, f2p


def _build_task_05(
    profile: RepoProfile,
) -> tuple[str, dict[str, list[tuple[str, str]]], str, list[str]]:
    instruction = """# Feature Request: Pre/Post Execution Lifecycle Hooks and Timing Metadata

## Overview
Add lightweight per-command `before_invoke` and `after_invoke` lifecycle hook decorators on `click.Command` along with structured execution statistics on `click.Context`.

## Requirements
1. **Hook Registration Decorators on `Command`**:
   - Add `@cmd.before_invoke` decorator: registers a callable `hook(ctx: Context) -> Any` executed immediately before `cmd.callback` in registration order, and returns the decorated callable unchanged.
   - Add `@cmd.after_invoke` decorator: registers a callable `hook(ctx: Context, result: Any) -> Any` executed immediately after `cmd.callback` succeeds, in registration order, and returns the decorated callable unchanged.
2. **Execution Statistics (`ctx.execution_stats`)**:
   - Initialize `Context.execution_stats: dict[str, Any] | None = None`.
   - During `Command.invoke(ctx)`, measure execution duration using a monotonic high-resolution timer (`time.perf_counter()`).
   - Set `ctx.execution_stats` to:
     - `"command"`: `self.name`
     - `"duration_ms"`: non-negative float duration in milliseconds
     - `"succeeded"`: `True` if callback completed without raising, `False` if an exception occurred (re-raising the original exception after recording stats).
   - `ctx.execution_stats` must be populated *before* `after_invoke` hooks execute so post-hooks can inspect timing and success metadata.
3. **Compatibility**:
   - Preserve existing `Command.invoke`, `Group.invoke`, `result_callback`, and `CliRunner` return values.
"""

    edits = {
        "src/click/core.py": [
            (
                "        self.invoked_subcommand = None",
                "        self.invoked_subcommand = None\n"
                "        self.execution_stats: dict[str, t.Any] | None = None",
            ),
            (
                "        self.hidden = hidden\n"
                "        self.deprecated = deprecated",
                "        self.hidden = hidden\n"
                "        self.deprecated = deprecated\n"
                "        self._before_invoke_hooks: list[t.Callable[[Context], t.Any]] = []\n"
                "        self._after_invoke_hooks: list[t.Callable[[Context, t.Any], t.Any]] = []",
            ),
            (
                "        if self.callback is not None:\n"
                "            return ctx.invoke(self.callback, **ctx.params)",
                "        import time\n\n"
                "        for hook in self._before_invoke_hooks:\n"
                "            hook(ctx)\n\n"
                "        start = time.perf_counter()\n"
                "        result: t.Any = None\n"
                "        try:\n"
                "            if self.callback is not None:\n"
                "                result = ctx.invoke(self.callback, **ctx.params)\n"
                "        except BaseException:\n"
                "            ctx.execution_stats = {\n"
                "                \"command\": self.name,\n"
                "                \"duration_ms\": round((time.perf_counter() - start) * 1000.0, 3),\n"
                "                \"succeeded\": False,\n"
                "            }\n"
                "            raise\n\n"
                "        ctx.execution_stats = {\n"
                "            \"command\": self.name,\n"
                "            \"duration_ms\": round((time.perf_counter() - start) * 1000.0, 3),\n"
                "            \"succeeded\": True,\n"
                "        }\n"
                "        for hook in self._after_invoke_hooks:\n"
                "            hook(ctx, result)\n"
                "        return result",
            ),
            (
                "    def __repr__(self) -> str:\n"
                "        return f\"<{self.__class__.__name__} {self.name}>\"\n\n"
                "    def get_usage(self, ctx: Context) -> str:",
                "    def before_invoke(\n"
                "        self, func: t.Callable[[Context], t.Any]\n"
                "    ) -> t.Callable[[Context], t.Any]:\n"
                "        \"\"\"Register a hook invoked right before the command callback.\"\"\"\n"
                "        self._before_invoke_hooks.append(func)\n"
                "        return func\n\n"
                "    def after_invoke(\n"
                "        self, func: t.Callable[[Context, t.Any], t.Any]\n"
                "    ) -> t.Callable[[Context, t.Any], t.Any]:\n"
                "        \"\"\"Register a hook invoked after the command callback succeeds.\"\"\"\n"
                "        self._after_invoke_hooks.append(func)\n"
                "        return func\n\n"
                "    def __repr__(self) -> str:\n"
                "        return f\"<{self.__class__.__name__} {self.name}>\"\n\n"
                "    def get_usage(self, ctx: Context) -> str:",
            ),
        ]
    }

    test_code = '''import click


def test_before_and_after_invoke_hook_ordering_and_stats(runner):
    events = []
    observed_stats = {}

    @click.command()
    @click.option("--name", default="world")
    @click.pass_context
    def greet(ctx, name):
        events.append(("body", ctx.execution_stats))
        return f"hello {name}"

    @greet.before_invoke
    def on_before(ctx):
        events.append(("before_1", ctx.params["name"]))

    @greet.before_invoke
    def on_before_two(ctx):
        events.append(("before_2", ctx.info_name))

    @greet.after_invoke
    def on_after(ctx, result):
        events.append(("after", result))
        observed_stats.update(ctx.execution_stats or {})

    res = runner.invoke(greet, ["--name", "pacers"], standalone_mode=False)
    assert res.exit_code == 0
    assert res.return_value == "hello pacers"
    assert [e[0] for e in events] == ["before_1", "before_2", "body", "after"]
    assert events[2][1] is None
    assert events[3][1] == "hello pacers"
    assert observed_stats["command"] == "greet"
    assert observed_stats["succeeded"] is True
    assert isinstance(observed_stats["duration_ms"], float)
    assert observed_stats["duration_ms"] >= 0.0


def test_execution_stats_records_failure_and_skips_after_hooks(runner):
    after_called = False
    captured_ctx = []

    @click.command()
    @click.pass_context
    def boom(ctx):
        captured_ctx.append(ctx)
        raise click.ClickException("intentional failure")

    @boom.after_invoke
    def on_after(ctx, result):
        nonlocal after_called
        after_called = True

    res = runner.invoke(boom)
    assert res.exit_code == 1
    assert after_called is False
    assert len(captured_ctx) == 1
    assert captured_ctx[0].execution_stats["succeeded"] is False
    assert captured_ctx[0].execution_stats["command"] == "boom"
'''

    f2p = [
        "tests/test_outputs.py::test_before_and_after_invoke_hook_ordering_and_stats",
        "tests/test_outputs.py::test_execution_stats_records_failure_and_skips_after_hooks",
    ]
    return instruction, edits, test_code, f2p


_BUILDERS = {
    "click-01-option-mutex-requires": _build_task_01,
    "click-02-group-aliases-prefix": _build_task_02,
    "click-03-command-help-json": _build_task_03,
    "click-04-param-secret-redaction": _build_task_04,
    "click-05-command-lifecycle-hooks": _build_task_05,
}


def synthesize_task(
    profile: RepoProfile,
    blueprint: TaskBlueprint,
    mode: str = "auto",
) -> SynthesizedTask:
    """Synthesize instruction, reference git patch, and pytest tests for a blueprint."""
    builder = _BUILDERS.get(blueprint.task_id)
    if builder is None:
        raise ValueError(f"Unsupported task blueprint: {blueprint.task_id}")

    draft_instruction, edits, test_code, fail_to_pass = builder(profile)
    patch_text = _generate_git_diff(Path(profile.repo_path), edits)

    if mode == "auto":
        instruction_md, synth_mode = _optional_llm_refine_instruction(
            blueprint, draft_instruction
        )
    else:
        instruction_md, synth_mode = draft_instruction, "deterministic-ast"

    return SynthesizedTask(
        blueprint=blueprint,
        instruction_md=instruction_md,
        patch_text=patch_text,
        test_code=test_code,
        fail_to_pass=fail_to_pass,
        pass_to_pass=list(profile.test_files),
        synthesis_mode=synth_mode,
    )
