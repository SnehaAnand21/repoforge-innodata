# Technical Explanation — RepoForge Coding Task Factory

## 1. Design Decisions & Architecture
RepoForge separates **repository profiling**, **orthogonal task planning**, **artifact synthesis**, **Harbor packaging**, and **3-gate verification** into independent modules:

1. **Repository & AST Profiler (`repoforge/ast_analyzer.py`)**:
   - Inspects `pallets/click` at release tag `8.5.1` (`cf19179e8e2fd54c601378cec9e0d21bb12b6fb1`).
   - Uses Python's `ast` module to index 17 source modules, 81 classes, 387 methods, and 152 functions, plus 43 existing test files (`pass_to_pass` inventory).
   - Verifies clean working tree and checks candidate feature symbols against existing AST definitions to ensure generated features do **not** exist upstream (for example, `deprecated` already exists in `click 8.5.1` and is explicitly excluded).

2. **5-Axis Task Variation Strategy (`repoforge/variation.py`)**:
   Rather than prompting an LLM to invent arbitrary tasks (which causes superficial renames or duplicate validation tasks), RepoForge enforces one feature per distinct CLI subsystem:
   - `click-01-option-mutex-requires`: Parameter validation & cross-option constraints (`Option.mutually_exclusive`, `Option.requires`, `Command.parse_args`).
   - `click-02-group-aliases-prefix`: Command routing & ambiguity-safe prefix dispatch (`Group.add_command(..., aliases=...)`, `Group(allow_prefix_match=True)`).
   - `click-03-command-help-json`: Introspection & deterministic JSON help schema export (`Command.to_help_dict`, `Group.to_help_dict`, `Context.get_help_json`).
   - `click-04-param-secret-redaction`: Security & diagnostic redaction (`Parameter.redact`, `Option` auto-redaction on `hide_input=True`, `BadParameter` masking, `Context.to_info_dict(redact_secrets=True)`).
   - `click-05-command-lifecycle-hooks`: Execution lifecycle decorators & timing stats (`@cmd.before_invoke`, `@cmd.after_invoke`, `ctx.execution_stats`).

3. **Zero-Leakage & Reproducible Synthesis (`repoforge/synthesizer.py`)**:
   - Supports live LLM specification auditing via `OPENAI_API_KEY` (when configured in environment variables) as well as a deterministic AST-grounded synthesis mode (`deterministic-ast`) so judges can reproduce outputs without API keys.
   - Reference patches (`solution/feature.patch`) are generated as real `git diff` outputs inside an isolated clean copy of the repository.

4. **Harbor `v0.25.x` Packaging (`repoforge/harbor_packager.py`)**:
   - Emits `instruction.md`, `solution/solve.sh`, `solution/feature.patch`, `tests/test_outputs.py`, `tests/test.sh`, `tests/fail_to_pass.json`, `tests/pass_to_pass.json`, `environment/Dockerfile`, and `task.toml` (with 40-char `base_commit`).
   - `tests/test.sh` implements Harbor's exact reward rules (`0.0` if any regression test fails; `1.0` if all feature tests pass; fractional score otherwise).

5. **Validation Matrix & AST Mutation Testing (`repoforge/validator.py`)**:
   - Executes `nop` (unmodified repo: feature tests fail, full regression suite passes -> `0.0` reward) and `oracle` (patched repo: feature + regression tests pass -> `1.0` reward).
   - Runs **AST-verified mutation testing** by injecting targeted semantic faults into newly added lines (e.g., disabling `UsageError` guards, flipping boolean returns, disabling redaction/hooks) and confirming `fail_to_pass` tests catch them.
   - Delegates directly to `harbor run -a nop` and `harbor run -a oracle` whenever Docker and `harbor==0.25.*` are available on PATH.

## 2. Declared Tools & Models
- **Static Analysis & Execution:** Python 3.14, `ast`, `git`, `pytest`
- **Container & Benchmark Spec:** Docker + Harbor `v0.25.x` (`harbor==0.25.*`)
- **Optional LLM Mode:** Configurable OpenAI-compatible API via `OPENAI_API_KEY` / `REPOFORGE_MODEL` (all generated sample outputs verified deterministically without hardcoded credentials).
- **Development Assistance:** Antigravity AI coding assistant used to scaffold, test, and refine the `RepoForge` codebase and documentation.
