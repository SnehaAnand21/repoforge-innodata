# RepoForge Validation & Mutation Testing Report

| Task ID | nop Reward | oracle Reward | Feature Tests (nop -> oracle) | Regression (nop / oracle) | Mutants Killed |
| :--- | :---: | :---: | :---: | :---: | :---: |
| `click-01-option-mutex-requires` | `0.0` | `1.0` | 0/4 -> 4/4 | PASS / PASS | 3/3 |
| `click-02-group-aliases-prefix` | `0.0` | `1.0` | 0/3 -> 3/3 | PASS / PASS | 3/3 |
| `click-03-command-help-json` | `0.0` | `1.0` | 0/2 -> 2/2 | PASS / PASS | 2/2 |
| `click-04-param-secret-redaction` | `0.0` | `1.0` | 0/3 -> 3/3 | PASS / PASS | 3/3 |
| `click-05-command-lifecycle-hooks` | `0.0` | `1.0` | 0/2 -> 2/2 | PASS / PASS | 3/3 |

## click-01-option-mutex-requires
- **M1** [KILLED]: Allow default options to trigger mutex conflict (Feature tests passed under mutant: 3/4)
- **M2** [KILLED]: Return UsageError instead of raising (Feature tests passed under mutant: 3/4)
- **M3** [KILLED]: Disable requires dependency check (Feature tests passed under mutant: 3/4)
- Note: nop regression: 2350 passed, 108 skipped, 31000 deselected, 1 xfailed in 13.67s
- Note: oracle regression: 2350 passed, 108 skipped, 31000 deselected, 1 xfailed in 14.23s
- Note: Docker/Harbor CLI not installed on this host; ran local clean-clone pytest matrix + AST mutation testing.

## click-02-group-aliases-prefix
- **M1** [KILLED]: Return UsageError instead of raising (Feature tests passed under mutant: 2/3)
- **M2** [KILLED]: Break unique prefix match condition (Feature tests passed under mutant: 2/3)
- **M3** [KILLED]: Disable ambiguity error check (Feature tests passed under mutant: 2/3)
- Note: nop regression: 2350 passed, 108 skipped, 31000 deselected, 1 xfailed in 13.80s
- Note: oracle regression: 2350 passed, 108 skipped, 31000 deselected, 1 xfailed in 21.80s
- Note: Docker/Harbor CLI not installed on this host; ran local clean-clone pytest matrix + AST mutation testing.

## click-03-command-help-json
- **M1** [KILLED]: Include hidden commands in JSON schema (Feature tests passed under mutant: 1/2)
- **M2** [KILLED]: Omit usage string in JSON help schema (Feature tests passed under mutant: 0/2)
- Note: nop regression: 2350 passed, 108 skipped, 31000 deselected, 1 xfailed in 14.51s
- Note: oracle regression: 2350 passed, 108 skipped, 31000 deselected, 1 xfailed in 14.49s
- Note: Docker/Harbor CLI not installed on this host; ran local clean-clone pytest matrix + AST mutation testing.

## click-04-param-secret-redaction
- **M1** [KILLED]: Disable secret redaction in BadParameter (Feature tests passed under mutant: 1/3)
- **M2** [KILLED]: Disable hide_input auto-redaction (Feature tests passed under mutant: 0/3)
- **M3** [KILLED]: Disable redact_secrets masking in to_info_dict (Feature tests passed under mutant: 2/3)
- Note: nop regression: 2350 passed, 108 skipped, 31000 deselected, 1 xfailed in 14.52s
- Note: oracle regression: 2350 passed, 108 skipped, 31000 deselected, 1 xfailed in 14.58s
- Note: Docker/Harbor CLI not installed on this host; ran local clean-clone pytest matrix + AST mutation testing.

## click-05-command-lifecycle-hooks
- **M1** [KILLED]: Skip before_invoke hooks (Feature tests passed under mutant: 1/2)
- **M2** [KILLED]: Skip after_invoke hooks (Feature tests passed under mutant: 1/2)
- **M3** [KILLED]: Report succeeded=True on command failure (Feature tests passed under mutant: 1/2)
- Note: nop regression: 2350 passed, 108 skipped, 31000 deselected, 1 xfailed in 14.44s
- Note: oracle regression: 2350 passed, 108 skipped, 31000 deselected, 1 xfailed in 14.69s
- Note: Docker/Harbor CLI not installed on this host; ran local clean-clone pytest matrix + AST mutation testing.
