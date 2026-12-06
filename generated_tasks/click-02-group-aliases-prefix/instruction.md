# Feature Request: Command Aliases and Ambiguity-Safe Prefix Dispatch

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
