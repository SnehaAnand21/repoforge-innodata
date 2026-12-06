# RepoForge — Automated Coding Task Factory (Innodata AI Hackathon)

**Team:** Pacers  
**Team Leader:** Sneha A | **Team Member:** Sanjeev.V.M  
**Challenge:** Track 1 — Coding Task Factory  
**Target Repository:** `pallets/click` (`8.5.1`, `base_commit`: `cf19179e8e2fd54c601378cec9e0d21bb12b6fb1`)  
**Benchmark Interface:** Harbor `v0.25.x` (`harbor==0.25.*`)

### Quick Links (Prototype & Solution Decks)
- **Working Responsive Prototype (GitHub Pages):** https://snehaanand21.github.io/repoforge-innodata/ *(or run `python server.py` locally at `http://127.0.0.1:8080`)*
- **Prototype Walkthrough Video (Direct Play):** https://snehaanand21.github.io/repoforge-innodata/demo.html *(Direct MP4 stream: https://snehaanand21.github.io/repoforge-innodata/RepoForge_Prototype_Demo_Team_Pacers.mp4)*
- **Solution Deck (PDF):** [Innodata_Hackathon_Team_Pacers_Deck.pdf](https://github.com/SnehaAnand21/repoforge-innodata/blob/main/Innodata_Hackathon_Team_Pacers_Deck.pdf)
- **Solution Deck (Editable PPTX):** [Innodata_Hackathon_Team_Pacers_Deck.pptx](https://github.com/SnehaAnand21/repoforge-innodata/blob/main/Innodata_Hackathon_Team_Pacers_Deck.pptx)
- **Validation & Mutation Evidence:** [reports/validation_report.md](https://github.com/SnehaAnand21/repoforge-innodata/blob/main/reports/validation_report.md)

---

## Overview

**RepoForge** is an automated, AST-guided Coding Task Factory that ingests a clean, passing commit of `pallets/click` and synthesizes **5 substantively different, non-bug-fix feature-development task packages** formatted strictly for Harbor `v0.25.x`.

Each generated task package under `generated_tasks/<task_id>/` includes:
- `instruction.md` — Leakage-audited requirement specification (the only file visible to the evaluated agent)
- `solution/feature.patch` & `solution/solve.sh` — Verified `git diff` reference implementation
- `tests/test_outputs.py`, `tests/test.sh`, `tests/fail_to_pass.json`, `tests/pass_to_pass.json`
- `environment/Dockerfile` — Reproducible container cloning `pallets/click` at `base_commit`
- `task.toml` — Harbor metadata including the 40-character `base_commit`

---

## Quick Start

### 1. Prerequisites
- Python `3.10+` (`pytest` installed)
- `git`
- For containerized Harbor validation: Docker Desktop / Engine running + `pip install "harbor==0.25.*"`
- Optional LLM specification audit: set `OPENAI_API_KEY` (or leave unset to run deterministic AST synthesis offline)

### 2. Clone Target Repository & Run the Pipeline CLI
```bash
git clone https://github.com/pallets/click.git repos/click
git -C repos/click checkout cf19179e8e2fd54c601378cec9e0d21bb12b6fb1

# Inspect repository AST, classes, symbols, and baseline test inventory
python -m repoforge inspect --repo repos/click

# Generate 5 orthogonal Harbor v0.25.x task packages
python -m repoforge generate --repo repos/click --out generated_tasks --count 5

# Run nop (0.0), oracle (1.0), regression, and AST mutation testing
python -m repoforge validate --repo repos/click --tasks-dir generated_tasks --report-dir reports
```

### 3. Launch the Responsive Web Dashboard
```bash
python server.py
# Open http://127.0.0.1:8080 in your browser (responsive mobile + desktop UI)
```

### 4. Harbor CLI Validation Commands (Docker Required)
```bash
harbor run -p generated_tasks/click-01-option-mutex-requires -a nop -k 1 -o harbor_out/nop --no-delete -y
harbor run -p generated_tasks/click-01-option-mutex-requires -a oracle -k 1 -o harbor_out/oracle --no-delete -y
```

---

## Project Structure
```text
.
├── repoforge/
│   ├── ast_analyzer.py      # Python AST + Git clean-commit profiler
│   ├── variation.py         # 5-Axis Orthogonal Task Variation Engine
│   ├── synthesizer.py       # Feature spec, git patch & pytest synthesizer
│   ├── harbor_packager.py   # Harbor v0.25.x package emitter
│   ├── validator.py         # nop / oracle / regression / AST mutation runner
│   └── cli.py               # CLI entrypoint
├── web/index.html           # Responsive web prototype UI
├── server.py                # Lightweight Python HTTP + REST dashboard server
├── generated_tasks/         # 5 generated Harbor v0.25.x task packages
├── reports/                 # Validation & mutation testing JSON/Markdown logs
├── scripts/build_deck.py    # Generates 11-slide PPTX + PDF presentation deck
└── docs/                    # Technical explanation & demo recording guide
```
