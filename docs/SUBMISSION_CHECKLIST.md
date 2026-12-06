# Innodata AI Hackathon — Final Submission Checklist (Team Pacers)

**Deadline:** 6 December 2026 | 11:59 PM IST  
**Team Name:** Pacers  
**Team Leader:** Sneha A

---

## 1. Hack2skill Portal Fields (Copy-Paste Ready)

- **Challenge:** `Coding Task Factory`
- **Prototype Brief (866 / 1024 chars):**
  > RepoForge is an automated, AST-driven Coding Task Factory built on pallets/click at a verified release commit. Instead of hand-crafting tasks or superficial LLM rewrites, it parses Python ASTs and baseline pytest coverage to enforce a 5-axis Variation Matrix across distinct CLI subsystems: option constraints, structured JSON help output, secret redaction, lifecycle hooks, and command alias routing. For each feature, the pipeline synthesizes an isolated instruction.md (zero solution leakage), a reference patch (solution/), and fail_to_pass.json / pass_to_pass.json pytest suites inside Harbor v0.25.x Docker packages (task.toml with 40-char base_commit + Dockerfile). Every package must clear a 3-gate automated verifier: harbor run -a nop (0.0 reward), harbor run -a oracle (1.0 reward), and AST mutation testing proving tests detect faulty code.
- **Technology Stack being used (412 / 1024 chars):**
  > Python 3.11+, Harbor CLI (harbor==0.25.*), Docker Engine, Git, Target Repository: pallets/click (pytest), Python AST & AST-based Mutation Testing Engine, Coding Agent / LLM APIs (configured via environment variables), Pydantic (strict schema validation for task.toml, fail_to_pass.json, and pass_to_pass.json), GitPython & subprocess automation, Rich CLI & lightweight HTML/Streamlit Validation Viewer.
- **Solution Deck PDF:** `Innodata_Hackathon_Team_Pacers_Deck.pdf` (under 5 MB)

---

## 2. Push to Your Public GitHub Repository (`SnehaAnand21`)

1. On GitHub (`https://github.com/SnehaAnand21`), click **New repository**, name it **`repoforge-innodata`**, set visibility to **Public**, and leave it empty (no README/license).
2. The local Git repo in `c:\Users\user\Downloads\Innodata` is already initialized and committed on branch `main`. Run these two commands to push:
```bash
git remote add origin https://github.com/SnehaAnand21/repoforge-innodata.git
git push -u origin main
```
3. Once pushed, your Hack2skill **GitHub Public Repository Link** is:
   `https://github.com/SnehaAnand21/repoforge-innodata`
4. Open the **Actions** tab on GitHub to watch `.github/workflows/harbor_ci.yml` automatically run real Docker + `harbor==0.25.*` `nop` and `oracle` checks across all 5 tasks!

---

## 3. Run Harbor `v0.25.x` in Docker (Required Before Final Submission)

Since Docker Desktop is not currently installed on this Windows machine, run the Harbor Docker validation on a Docker-enabled PC, WSL2, or GitHub Codespace:
```bash
pip install "harbor==0.25.*"
for task in generated_tasks/click-*; do
  harbor run -p "$task" -a nop -k 1 -o harbor_out/nop --no-delete -y
  harbor run -p "$task" -a oracle -k 1 -o harbor_out/oracle --no-delete -y
done
```
Commit the resulting `harbor_out/` logs (or summary) to your repo and include a live Harbor run in your demo video!
