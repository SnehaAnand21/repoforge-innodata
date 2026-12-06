# Feature Request: Mutually Exclusive and Dependent Option Constraints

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
