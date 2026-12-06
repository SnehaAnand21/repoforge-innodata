# Feature Request: Secret Parameter Redaction in Diagnostics and Info Dicts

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
