# Feature Request: Structured JSON Help & CLI Schema Export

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
