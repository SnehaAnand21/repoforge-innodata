# End-to-End Walkthrough Demo Video Guide (3–4 Minutes)

Use this checklist to record your demo video and upload it to YouTube (Unlisted) or Google Drive (Anyone with link can view):

1. **0:00–0:35 — Problem & Architecture Intro**
   - Open `README.md` / Slide 7 and explain RepoForge's 5-axis Task Variation Factory on `pallets/click` (`8.5.1`, commit `cf19179e8e2fd54c601378cec9e0d21bb12b6fb1`).
2. **0:35–1:25 — Live CLI Inspection & Generation**
   - Run in terminal:
     ```bash
     python -m repoforge inspect --repo repos/click
     python -m repoforge generate --repo repos/click --out generated_tasks --count 5
     ```
   - Briefly show the generated `generated_tasks/click-01-option-mutex-requires/` structure (`instruction.md`, `solution/`, `tests/`, `environment/Dockerfile`, `task.toml`).
3. **1:25–2:30 — Responsive Prototype Web Dashboard**
   - Start `python server.py` and open `http://127.0.0.1:8080`.
   - Click through 2–3 tasks (`instruction.md`, `solution/feature.patch`, `tests/test_outputs.py`) and resize the browser window to demonstrate responsive mobile/desktop layout.
4. **2:30–3:30 — Validation Matrix & Mutation Testing Evidence**
   - Show `reports/validation_report.md` (or click **Run Validation & Mutation Suite** in the UI) highlighting `nop = 0.0`, `oracle = 1.0`, full `pallets/click` regression pass, and AST mutants killed.
   - If you run Harbor inside Docker on a Docker-enabled host/WSL/Codespace, run:
     ```bash
     harbor run -p generated_tasks/click-01-option-mutex-requires -a nop -k 1 -o harbor_out/nop --no-delete -y
     harbor run -p generated_tasks/click-01-option-mutex-requires -a oracle -k 1 -o harbor_out/oracle --no-delete -y
     ```
