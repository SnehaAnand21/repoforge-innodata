# Feature Request: Pre/Post Execution Lifecycle Hooks and Timing Metadata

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
