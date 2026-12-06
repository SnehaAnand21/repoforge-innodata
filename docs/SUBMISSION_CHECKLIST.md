# Innodata AI Hackathon — Final Submission Checklist (Team Pacers)

**Deadline:** 6 December 2026 | 11:59 PM IST  
**Team Name:** Pacers  
**Team Leader:** Sneha A  
**Team Member:** Sanjeev.V.M

---

## 1. Hack2skill Portal Fields (Copy-Paste Ready)

- **Challenge:** `Coding Task Factory`
- **Prototype Brief (862 / 1024 chars):**
  > RepoForge is an automated, AST-driven Coding Task Factory built on pallets/click (v8.5.1, base_commit cf19179e8e2fd54c601378cec9e0d21bb12b6fb1). Instead of hand-crafting tasks or naive LLM rewrites, it parses Python ASTs and baseline pytest coverage to enforce a 5-axis Variation Matrix across distinct CLI subsystems: option mutex/requires constraints, command aliases/prefix dispatch, JSON help schema export, secret redaction, and lifecycle hooks. For each feature, the pipeline synthesizes an isolated instruction.md (zero solution leakage), a real git diff patch (solution/), and fail_to_pass.json / pass_to_pass.json pytest suites packaged for Harbor v0.25.x (task.toml + Dockerfile). Every package is verified through a 3-gate validator: nop (0.0 reward), oracle (1.0 reward), 2,350-test regression safety, and AST mutation testing (14/14 mutants killed).
- **Technology Stack being used (366 / 1024 chars):**
  > Python 3.14, Python AST & AST-guided Mutation Testing Engine, Harbor CLI (harbor==0.25.*), Docker Engine, Git, Target Repository: pallets/click (v8.5.1, pytest), Responsive Web Dashboard (Python http.server + HTML5/CSS3/JS), GitHub Actions Docker CI, Optional LLM Specification Auditor (via environment API key), PyMuPDF / python-pptx / Matplotlib (deck generation).
- **GitHub Public Repository Link:** `https://github.com/SnehaAnand21/repoforge-innodata`
- **Live Responsive Prototype URL:** `https://snehaanand21.github.io/repoforge-innodata/`
- **Solution Deck PDF:** `Innodata_Hackathon_Team_Pacers_Deck.pdf` (859.4 KB < 5 MB)

---

## 2. Harbor `v0.25.x` Docker Validation

Run Harbor in any Docker-enabled environment (or trigger `.github/workflows/harbor_ci.yml` in GitHub Actions):
```bash
pip install "harbor==0.25.*"
for task in generated_tasks/click-*; do
  harbor run -p "$task" -a nop -k 1 -o harbor_out/nop --no-delete -y
  harbor run -p "$task" -a oracle -k 1 -o harbor_out/oracle --no-delete -y
done
```
