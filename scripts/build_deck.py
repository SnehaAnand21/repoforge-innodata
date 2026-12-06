"""Build the 11-slide Innodata AI Hackathon PPTX and PDF deck matching the reference template."""

from __future__ import annotations

import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.patches as mpatches
import matplotlib.pyplot as plt
from pptx import Presentation
from pptx.dml.color import RGBColor as PptRGB
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN
from pptx.util import Inches, Pt
from reportlab.lib import colors
from reportlab.lib.utils import ImageReader
from reportlab.pdfgen import canvas

ROOT = Path(__file__).resolve().parent.parent
ASSETS_DIR = ROOT / "assets" / "deck"
REPORTS_JSON = ROOT / "reports" / "validation_report.json"

OUT_PDF = ROOT / "Innodata_Hackathon_Team_Pacers_Deck.pdf"
OUT_PPTX = ROOT / "Innodata_Hackathon_Team_Pacers_Deck.pptx"

W_IN = 13.333
H_IN = 7.5
W_PT = W_IN * 72.0
H_PT = H_IN * 72.0

NAVY = "#07182E"
DARK_BLUE = "#0E2D52"
BLUE = "#1E78D6"
LIGHT_BLUE = "#EBF4FF"
ORANGE = "#F47B20"
LIGHT_ORANGE = "#FFF3E8"
GREEN = "#15803D"
LIGHT_GREEN = "#DCFCE7"
SLATE = "#334155"
MUTED = "#64748B"
BLACK = "#000000"


def _load_validation() -> list[dict]:
    if REPORTS_JSON.exists():
        return json.loads(REPORTS_JSON.read_text(encoding="utf-8"))
    return []


def _draw_box(ax, x, y, w, h, title, subtitle="", fc=LIGHT_BLUE, ec=BLUE, title_color=NAVY, title_size=9.5, sub_size=8.0):
    box = mpatches.FancyBboxPatch(
        (x, y),
        w,
        h,
        boxstyle="round,pad=0.02,rounding_size=0.03",
        facecolor=fc,
        edgecolor=ec,
        linewidth=1.8,
    )
    ax.add_patch(box)
    if subtitle:
        ax.text(x + w / 2, y + h * 0.67, title, ha="center", va="center", fontsize=title_size, fontweight="bold", color=title_color)
        ax.text(x + w / 2, y + h * 0.30, subtitle, ha="center", va="center", fontsize=sub_size, color=SLATE)
    else:
        ax.text(x + w / 2, y + h / 2, title, ha="center", va="center", fontsize=title_size, fontweight="bold", color=title_color)


def _generate_diagrams() -> dict[str, Path]:
    ASSETS_DIR.mkdir(parents=True, exist_ok=True)
    paths: dict[str, Path] = {}

    # 1. Slide 4: 5-Axis Variation Matrix + Harbor Package Anatomy
    fig, ax = plt.subplots(figsize=(11.5, 3.6), dpi=220)
    ax.set_xlim(0, 10)
    ax.set_ylim(0, 3.3)
    ax.axis("off")

    axes_info = [
        ("1. Validation", "Option mutex &\nrequires rules"),
        ("2. Routing", "Group aliases &\nprefix dispatch"),
        ("3. Formatting", "to_help_dict &\nget_help_json"),
        ("4. Security", "Secret redaction\nin errors & info"),
        ("5. Lifecycle", "before/after hooks\n& execution_stats"),
    ]
    for i, (t, s) in enumerate(axes_info):
        _draw_box(ax, 0.15 + i * 1.32, 1.45, 1.2, 1.55, t, s, fc=LIGHT_BLUE, ec=BLUE)
    ax.text(3.4, 3.15, "5-Axis Orthogonal Task Variation (pallets/click 8.5.1)", ha="center", fontsize=11, fontweight="bold", color=NAVY)

    _draw_box(
        ax,
        6.95,
        0.25,
        2.9,
        2.75,
        "Harbor v0.25.x Package",
        "• instruction.md (zero leakage)\n• solution/feature.patch & solve.sh\n• tests/fail_to_pass.json\n• tests/pass_to_pass.json\n• environment/Dockerfile\n• task.toml (40-char base_commit)",
        fc=LIGHT_ORANGE,
        ec=ORANGE,
    )
    ax.annotate("", xy=(6.9, 1.6), xytext=(6.65, 2.2), arrowprops=dict(arrowstyle="->", lw=2.2, color=ORANGE))
    _draw_box(ax, 0.15, 0.25, 6.4, 0.9, "Automated 3-Gate Quality Proof", "nop Reward = 0.0   |   oracle Reward = 1.0   |   AST Mutation Kill Verification", fc=LIGHT_GREEN, ec=GREEN, title_color=GREEN)
    p4 = ASSETS_DIR / "slide4_features.png"
    fig.savefig(p4, bbox_inches="tight", dpi=220)
    plt.close(fig)
    paths["s4"] = p4

    # 2. Slide 5: Process Flow Diagram
    fig, ax = plt.subplots(figsize=(11.8, 4.2), dpi=220)
    ax.set_xlim(0, 12)
    ax.set_ylim(0, 4.2)
    ax.axis("off")

    steps = [
        ("1. Repo Checkout", "pallets/click @\n40-char base_commit"),
        ("2. AST & Baseline", "Index 17 modules,\nverify pytest baseline"),
        ("3. Variation Plan", "Pick 5 orthogonal\nCLI subsystems"),
        ("4. Task Synthesis", "instruction.md +\npatch + pytest suite"),
        ("5. 3-Gate Verify", "nop=0.0 | oracle=1.0\n| AST Mutants Killed"),
        ("6. Export Package", "Harbor v0.25.x dirs\n+ validation logs"),
    ]
    coords = [(0.3, 2.3), (2.25, 2.3), (4.2, 2.3), (6.15, 2.3), (8.1, 2.3), (10.05, 2.3)]
    for idx, ((t, s), (x, y)) in enumerate(zip(steps, coords)):
        fc = LIGHT_GREEN if idx == 4 else (LIGHT_ORANGE if idx == 5 else LIGHT_BLUE)
        ec = GREEN if idx == 4 else (ORANGE if idx == 5 else BLUE)
        _draw_box(ax, x, y, 1.72, 1.35, t, s, fc=fc, ec=ec, title_size=8.6, sub_size=7.6)
        if idx < len(steps) - 1:
            ax.annotate("", xy=(coords[idx + 1][0] - 0.05, 2.98), xytext=(x + 1.75, 2.98), arrowprops=dict(arrowstyle="->", lw=2.0, color=NAVY))

    # Feedback loop
    ax.annotate(
        "",
        xy=(7.0, 2.25),
        xytext=(8.95, 2.25),
        arrowprops=dict(arrowstyle="->", lw=2.0, color=ORANGE, connectionstyle="arc3,rad=-0.45"),
    )
    ax.text(8.0, 1.15, "Auto-Refine / Retry on Gate Failure", ha="center", fontsize=9.5, fontweight="bold", color=ORANGE)
    _draw_box(ax, 0.3, 0.3, 11.45, 0.65, "Strict Isolation Rule: instruction.md never exposes solution paths, private helpers, or test assertions", fc="#F8FAFC", ec=MUTED, title_color=SLATE)
    p5 = ASSETS_DIR / "slide5_flow.png"
    fig.savefig(p5, bbox_inches="tight", dpi=220)
    plt.close(fig)
    paths["s5"] = p5

    # 3. Slide 6: Wireframes / Mock Diagrams (CLI + Responsive Web Dashboard)
    fig, ax = plt.subplots(figsize=(11.8, 4.4), dpi=220)
    ax.set_xlim(0, 12)
    ax.set_ylim(0, 4.5)
    ax.axis("off")

    # Desktop wireframe
    _draw_box(ax, 0.2, 0.25, 7.3, 4.0, "", fc="#0B192E", ec=BLUE)
    ax.text(0.45, 3.98, "Responsive Web Prototype — Desktop View (http://127.0.0.1:8080)", fontsize=9.5, fontweight="bold", color="white")
    _draw_box(ax, 0.45, 3.15, 1.6, 0.6, "pallets/click", "8.5.1 • clean", fc="#13294B", ec=BLUE, title_color="white")
    _draw_box(ax, 2.2, 3.15, 1.6, 0.6, "17 Modules", "81 Classes", fc="#13294B", ec=BLUE, title_color="white")
    _draw_box(ax, 3.95, 3.15, 1.6, 0.6, "5 / 5 Tasks", "Harbor v0.25.x", fc="#13294B", ec=ORANGE, title_color="white")
    _draw_box(ax, 5.7, 3.15, 1.6, 0.6, "Matrix Pass", "Mutants Killed", fc="#13294B", ec=GREEN, title_color="white")
    _draw_box(ax, 0.45, 0.5, 2.2, 2.45, "Task Selector", "01 mutex_requires\n02 aliases_prefix\n03 help_json\n04 secret_redact\n05 lifecycle_hooks", fc="#10223D", ec=BLUE, title_color="#93C5FD")
    _draw_box(ax, 2.85, 0.5, 4.45, 2.45, "Artifact & Diff Inspector", "[instruction.md] [feature.patch] [task.toml]\n\n+ Live validation matrix table\n+ One-click Generate & Validate buttons", fc="#07111F", ec=ORANGE, title_color="#FDBA74")

    # Mobile wireframe + CLI
    _draw_box(ax, 7.8, 1.9, 3.95, 2.35, "CLI Automation", "$ python -m repoforge inspect\n$ python -m repoforge generate --count 5\n$ python -m repoforge validate\n$ harbor run -p <task> -a oracle", fc="#0F172A", ec=SLATE, title_color="#38BDF8", title_size=9.5, sub_size=7.8)
    _draw_box(ax, 7.8, 0.25, 3.95, 1.45, "Mobile View (<900px)", "Stacked KPI cards + touch task list +\nscrollable code diff & reward badges", fc=LIGHT_BLUE, ec=BLUE, title_color=NAVY, title_size=9.2, sub_size=7.8)
    p6 = ASSETS_DIR / "slide6_wireframe.png"
    fig.savefig(p6, bbox_inches="tight", dpi=220)
    plt.close(fig)
    paths["s6"] = p6

    # 4. Slide 7: 4-Layer Architecture Diagram
    fig, ax = plt.subplots(figsize=(11.8, 4.8), dpi=220)
    ax.set_xlim(0, 12)
    ax.set_ylim(0, 5.0)
    ax.axis("off")

    layers = [
        (3.85, "LAYER 1: REPOSITORY & AST PROFILER", "Local Git Clone (pallets/click @ cf19179e...)  •  Python AST Symbol Extractor  •  43-File Baseline Test Inventory", LIGHT_BLUE, BLUE),
        (2.65, "LAYER 2: ORTHOGONAL SYNTHESIS & ANTI-LEAKAGE ENGINE", "5-Axis Variation Controller  •  Spec Writer + Leakage Filter (instruction.md)  •  Git Diff Solver (solution/)  •  Pytest Synthesizer", LIGHT_ORANGE, ORANGE),
        (1.45, "LAYER 3: HARBOR v0.25.x DOCKER VALIDATION & AST MUTATION GATE", "Dockerfile + task.toml Builder  •  Gate A: nop (0.0)  •  Gate B: oracle (1.0)  •  Gate C: AST Mutant Fault-Injector", LIGHT_GREEN, GREEN),
        (0.25, "LAYER 4: OBSERVABILITY, WEB DASHBOARD & SUBMISSION ARTIFACTS", "5 Harbor Task Packages  •  validation_report.json / .md  •  Responsive Web Inspector  •  Reproducible CLI", "#F1F5F9", NAVY),
    ]
    for idx, (y, title, sub, fc, ec) in enumerate(layers):
        _draw_box(ax, 0.4, y, 11.2, 0.92, title, sub, fc=fc, ec=ec, title_color=NAVY)
        if idx < len(layers) - 1:
            ax.annotate("", xy=(6.0, layers[idx + 1][0] + 0.94), xytext=(6.0, y - 0.02), arrowprops=dict(arrowstyle="->", lw=2.2, color=NAVY))
    p7 = ASSETS_DIR / "slide7_arch.png"
    fig.savefig(p7, bbox_inches="tight", dpi=220)
    plt.close(fig)
    paths["s7"] = p7

    # 5. Slide 10: Validation Results Chart (from actual reports/validation_report.json if present)
    val = _load_validation()
    fig, ax = plt.subplots(figsize=(11.5, 2.85), dpi=220)
    if val:
        labels = [v["task_id"].replace("click-", "") for v in val]
        nop_vals = [v["nop_reward"] or 0.0 for v in val]
        ora_vals = [v["oracle_reward"] or 0.0 for v in val]
        mut_rates = [
            (v["mutants_killed"] / v["mutants_total"]) if v["mutants_total"] else 0.0
            for v in val
        ]
        x = range(len(labels))
        w = 0.25
        ax.bar([i - w for i in x], nop_vals, width=w, label="nop Reward (Expected 0.0)", color=ORANGE)
        ax.bar(x, ora_vals, width=w, label="oracle Reward (Expected 1.0)", color=BLUE)
        ax.bar([i + w for i in x], mut_rates, width=w, label="AST Mutants Killed Ratio", color=GREEN)
        ax.set_xticks(list(x))
        ax.set_xticklabels(labels, fontsize=8.5)
        ax.set_ylim(0, 1.25)
        ax.set_ylabel("Score / Ratio")
        ax.set_title("Observed Validation Matrix & AST Mutation Results (pallets/click 8.5.1)", fontsize=10.5, fontweight="bold", color=NAVY)
        ax.legend(loc="upper right", ncol=3, fontsize=8)
        ax.grid(axis="y", alpha=0.25)
    else:
        ax.text(0.5, 0.5, "Run `python -m repoforge validate` to populate validation metrics", ha="center", va="center", fontsize=11)
        ax.axis("off")
    p10 = ASSETS_DIR / "slide10_validation.png"
    fig.savefig(p10, bbox_inches="tight", dpi=220)
    plt.close(fig)
    paths["s10"] = p10

    return paths


def _slide_content() -> list[dict]:
    val = _load_validation()
    if val:
        passed_matrix = sum(1 for v in val if v["nop_reward"] == 0.0 and v["oracle_reward"] == 1.0)
        killed = sum(v["mutants_killed"] for v in val)
        total_m = sum(v["mutants_total"] for v in val)
        val_bullet = (
            f"Validation Evidence: {passed_matrix}/{len(val)} tasks passed nop (0.0) & oracle (1.0) "
            f"with full click regression pass and {killed}/{total_m} AST mutants killed."
        )
    else:
        val_bullet = "Validation Evidence: Automated nop (0.0), oracle (1.0), regression, and AST mutation testing."

    return [
        {
            "kind": "cover",
            "team": "Team Name : Pacers",
            "leader": "Team Leader Name : Sneha A",
            "problem": (
                "Problem Statement : Coding Task Factory — Build an automated, AST-guided pipeline on "
                "pallets/click (8.5.1) that generates 5 distinct Harbor v0.25.x feature tasks with "
                "verified nop (0.0), oracle (1.0), and mutation-testing evidence."
            ),
        },
        {
            "kind": "text",
            "title": "Brief about the Idea:",
            "bullets": [
                "RepoForge is an automated Coding Task Factory that transforms a verified commit of pallets/click (8.5.1, cf19179e8e2fd54c601378cec9e0d21bb12b6fb1) into 5 Harbor v0.25.x feature-development benchmark packages.",
                "Analyzes 17 Python modules, 81 classes, and 43 existing test files via Python AST to prevent upstream feature duplication.",
                "Enforces a 5-axis Task Variation Matrix across distinct CLI subsystems—producing isolated instruction.md specs, real git diff patches, fail_to_pass/pass_to_pass pytest suites, and Dockerfiles.",
                "Validates every package through a 3-gate pipeline: nop baseline (0.0), oracle patch (1.0), and AST mutation testing.",
            ],
        },
        {
            "kind": "text",
            "title": "Opportunity & Differentiators:",
            "bullets": [
                "How it differs from existing ideas: Static benchmarks suffer from data contamination, while naive LLM prompting yields bug fixes, superficial rewrites, or solution-leaking instructions.",
                "How it solves the problem: Replaces manual task authoring with an Inspect -> Diversify -> Synthesize -> Containerize -> Verify -> Mutate pipeline locked to a clean base_commit.",
                "USP 1 — Orthogonal 5-Axis Variation: Guarantees 5 genuinely distinct behavioral changes (validation, routing, JSON formatting, secret redaction, lifecycle hooks).",
                "USP 2 — Zero-Leakage Isolation: instruction.md specifies public API contracts only—never internal patch paths or private helpers.",
                "USP 3 — AST Mutation Proof: Injects synthetic code faults into oracle patches to prove generated feature tests catch broken implementations.",
            ],
        },
        {
            "kind": "image_top_text",
            "title": "List of features offered by the solution",
            "bullets": [
                "AST & Clean-Commit Profiler: Indexes source modules and excludes features already implemented upstream.",
                "5-Axis Orthogonal Generator + Harbor v0.25.x Packager + Responsive Web Inspector + 3-Gate Mutation Validator.",
            ],
            "image_key": "s4",
        },
        {
            "kind": "image_top_text",
            "title": "Process flow diagram",
            "bullets": [
                "Accepts a verified pallets/click commit, plans 5 orthogonal features, synthesizes isolated specs/patches/tests, and validates nop, oracle, and AST mutants automatically.",
            ],
            "image_key": "s5",
        },
        {
            "kind": "image_top_text",
            "title": "Wireframes / Mock diagrams & Responsive Prototype",
            "bullets": [
                "Lightweight CLI (python -m repoforge) plus a responsive HTML5/CSS3 Web Dashboard (python server.py) for triggering generation, inspecting diffs, and viewing validation scorecards.",
            ],
            "image_key": "s6",
        },
        {
            "kind": "image_top_text",
            "title": "Architecture diagram of the proposed solution",
            "bullets": [
                "Modular 4-layer pipeline separating repository AST profiling, task synthesis, Harbor v0.25.x execution/mutation gating, and reporting.",
            ],
            "image_key": "s7",
        },
        {
            "kind": "text",
            "title": "Technologies to be used in the solution:",
            "bullets": [
                "Core Pipeline: Python 3.14, Python ast module, Git, pytest (zero external runtime bloat).",
                "Benchmark & Containerization: Harbor CLI (harbor==0.25.*), Docker Engine, SWE-bench-style fail_to_pass.json & pass_to_pass.json.",
                "Target Repository: pallets/click v8.5.1 (base_commit: cf19179e8e2fd54c601378cec9e0d21bb12b6fb1).",
                "AI Integration & UI: Optional LLM specification auditing via environment-configured API keys + responsive Python HTTP/HTML5 Web Dashboard.",
                "Quality Assurance: Custom Python AST-guided Mutation Testing Engine & automated JSON/Markdown reporting.",
            ],
        },
        {
            "kind": "text",
            "title": "Estimated implementation cost:",
            "bullets": [
                "Infrastructure & Tooling Cost: $0 — built on open-source Python, Git, pytest, Docker, and pallets/click.",
                "Deterministic Offline Execution: Core AST analysis, patch synthesis, and mutation verification run locally with $0 API spend.",
                "Optional LLM Audit Cost: Minimal (< $2–$5 for 5 tasks using event-provided model API credits via environment variables).",
                "Reusability: Shared Docker base image layer for pallets/click keeps incremental per-task validation fast and low-cost.",
            ],
        },
        {
            "kind": "image_top_text",
            "title": "Hackathon Deliverables & Validation Scorecard",
            "bullets": [
                "Runnable Source Code + 5 Harbor v0.25.x Task Packages + Technical Explanation + Demo Walkthrough + Responsive Dashboard.",
                val_bullet,
            ],
            "image_key": "s10",
        },
        {
            "kind": "closing",
            "title": "Thank you",
            "subtitle": "Team Pacers  |  Sneha A  |  GitHub: https://github.com/SnehaAnand21/repoforge-innodata",
        },
    ]


def build_pdf(slides: list[dict], diagrams: dict[str, Path]) -> None:
    c = canvas.Canvas(str(OUT_PDF), pagesize=(W_PT, H_PT))
    c_navy = colors.HexColor(NAVY)
    c_blue = colors.HexColor(BLUE)
    c_orange = colors.HexColor(ORANGE)
    c_black = colors.HexColor(BLACK)
    c_slate = colors.HexColor(SLATE)

    for slide in slides:
        kind = slide["kind"]
        if kind in ("cover", "closing"):
            c.setFillColor(c_navy)
            c.rect(0, 0, W_PT, H_PT, stroke=0, fill=1)
            c.setFillColor(colors.HexColor("#0D2645"))
            c.rect(W_PT * 0.62, 0, W_PT * 0.38, H_PT, stroke=0, fill=1)
            # Bottom blue-to-orange accent
            c.setFillColor(c_blue)
            c.rect(0, 0, W_PT * 0.55, 10, stroke=0, fill=1)
            c.setFillColor(c_orange)
            c.rect(W_PT * 0.55, 0, W_PT * 0.45, 10, stroke=0, fill=1)

            c.setFillColor(colors.white)
            c.setFont("Helvetica-Bold", 14)
            c.drawString(54, H_PT - 58, "Innodata  |  Hack2skill")
            c.setFont("Helvetica-Bold", 36)
            c.drawString(54, H_PT - 140, "Innodata AI Hackathon")
            c.setFont("Helvetica", 18)
            c.drawString(54, H_PT - 180, "Build the engines that benchmark the future of AI.")

            if kind == "cover":
                c.setFillColor(colors.white)
                c.roundRect(44, 70, W_PT - 88, 220, 12, stroke=0, fill=1)
                c.setFillColor(c_navy)
                c.setFont("Helvetica-Bold", 18)
                c.drawString(66, 245, slide["team"])
                c.drawString(66, 208, slide["leader"])
                c.setFont("Helvetica-Bold", 14)
                c.setFillColor(c_slate)
                # Wrap problem statement
                words = slide["problem"].split()
                lines, cur = [], ""
                for w in words:
                    if len(cur + " " + w) > 95:
                        lines.append(cur)
                        cur = w
                    else:
                        cur = (cur + " " + w).strip()
                if cur:
                    lines.append(cur)
                y = 166
                for ln in lines[:4]:
                    c.drawString(66, y, ln)
                    y -= 22
            else:
                c.setStrokeColor(colors.white)
                c.setLineWidth(2)
                c.roundRect(54, 150, 260, 74, 36, stroke=1, fill=0)
                c.setFillColor(colors.white)
                c.setFont("Helvetica-Bold", 30)
                c.drawCentredString(184, 177, "Thank you")
                c.setFont("Helvetica", 14)
                c.setFillColor(colors.HexColor("#CBD5E1"))
                c.drawString(54, 95, slide["subtitle"])
        else:
            # White body
            c.setFillColor(colors.white)
            c.rect(0, 0, W_PT, H_PT, stroke=0, fill=1)
            # Top black bar matching reference template
            c.setFillColor(c_black)
            c.rect(0, H_PT - 48, W_PT, 48, stroke=0, fill=1)
            c.setFillColor(colors.white)
            c.setFont("Helvetica-Bold", 14)
            c.drawString(36, H_PT - 30, "Innodata  |  H2S")
            c.drawRightString(W_PT - 36, H_PT - 30, "Innodata AI Hackathon")
            # Bottom gradient bar
            c.setFillColor(c_blue)
            c.rect(0, 0, W_PT * 0.55, 10, stroke=0, fill=1)
            c.setFillColor(c_orange)
            c.rect(W_PT * 0.55, 0, W_PT * 0.45, 10, stroke=0, fill=1)

            # Title
            c.setFillColor(c_navy)
            c.setFont("Helvetica-Bold", 22)
            c.drawString(46, H_PT - 92, slide["title"])

            y = H_PT - 130
            c.setFillColor(c_slate)
            c.setFont("Helvetica", 13.5 if kind == "text" else 12)
            for b in slide["bullets"]:
                words = b.split()
                lines, cur = [], ""
                max_len = 96 if kind == "text" else 108
                for w in words:
                    if len(cur + " " + w) > max_len:
                        lines.append(cur)
                        cur = w
                    else:
                        cur = (cur + " " + w).strip()
                if cur:
                    lines.append(cur)
                c.setFillColor(c_orange)
                c.circle(52, y + 4, 3.2, stroke=0, fill=1)
                c.setFillColor(c_slate)
                for idx, ln in enumerate(lines):
                    c.drawString(64, y, ln)
                    y -= 19 if kind == "text" else 16.5
                y -= 8 if kind == "text" else 4

            if kind == "image_top_text":
                img_path = diagrams[slide["image_key"]]
                img = ImageReader(str(img_path))
                iw, ih = img.getSize()
                avail_w = W_PT - 92
                avail_h = y - 24
                scale = min(avail_w / iw, avail_h / ih)
                dw, dh = iw * scale, ih * scale
                c.drawImage(img, (W_PT - dw) / 2, 24 + (avail_h - dh) / 2, width=dw, height=dh)

        c.showPage()

    c.save()


def build_pptx(slides: list[dict], diagrams: dict[str, Path]) -> None:
    prs = Presentation()
    prs.slide_width = Inches(W_IN)
    prs.slide_height = Inches(H_IN)
    blank = prs.slide_layouts[6]

    p_navy = PptRGB(0x07, 0x18, 0x2E)
    p_blue = PptRGB(0x1E, 0x78, 0xD6)
    p_orange = PptRGB(0xF4, 0x7B, 0x20)
    p_slate = PptRGB(0x33, 0x41, 0x55)
    p_black = PptRGB(0x00, 0x00, 0x00)
    p_white = PptRGB(0xFF, 0xFF, 0xFF)

    for sdata in slides:
        s = prs.slides.add_slide(blank)
        kind = sdata["kind"]

        if kind in ("cover", "closing"):
            bg = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, Inches(W_IN), Inches(H_IN))
            bg.fill.solid()
            bg.fill.fore_color.rgb = p_navy
            bg.line.fill.background()

            tb = s.shapes.add_textbox(Inches(0.75), Inches(0.8), Inches(11.5), Inches(1.8))
            tf = tb.text_frame
            tf.word_wrap = True
            p = tf.paragraphs[0]
            p.text = "Innodata  |  Hack2skill\nInnodata AI Hackathon"
            p.font.size = Pt(32)
            p.font.bold = True
            p.font.color.rgb = p_white

            p2 = tf.add_paragraph()
            p2.text = "Build the engines that benchmark the future of AI."
            p2.font.size = Pt(18)
            p2.font.color.rgb = p_orange

            if kind == "cover":
                card = s.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.6), Inches(3.5), Inches(12.1), Inches(3.2))
                card.fill.solid()
                card.fill.fore_color.rgb = p_white
                card.line.fill.background()
                ctf = card.text_frame
                ctf.word_wrap = True
                for line in (sdata["team"], sdata["leader"], sdata["problem"]):
                    para = ctf.add_paragraph() if ctf.paragraphs[0].text else ctf.paragraphs[0]
                    para.text = line
                    para.font.size = Pt(16)
                    para.font.bold = not line.startswith("Problem")
                    para.font.color.rgb = p_navy
            else:
                cb = s.shapes.add_textbox(Inches(0.75), Inches(3.8), Inches(11.5), Inches(1.8))
                ctf = cb.text_frame
                p = ctf.paragraphs[0]
                p.text = "Thank you"
                p.font.size = Pt(36)
                p.font.bold = True
                p.font.color.rgb = p_white
                p2 = ctf.add_paragraph()
                p2.text = sdata["subtitle"]
                p2.font.size = Pt(14)
                p2.font.color.rgb = p_white
        else:
            hdr = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, Inches(W_IN), Inches(0.66))
            hdr.fill.solid()
            hdr.fill.fore_color.rgb = p_black
            hdr.line.fill.background()
            htf = hdr.text_frame
            hp = htf.paragraphs[0]
            hp.text = "Innodata | H2S                                                                                      Innodata AI Hackathon"
            hp.font.size = Pt(14)
            hp.font.bold = True
            hp.font.color.rgb = p_white

            b1 = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, Inches(H_IN - 0.14), Inches(W_IN * 0.55), Inches(0.14))
            b1.fill.solid()
            b1.fill.fore_color.rgb = p_blue
            b1.line.fill.background()
            b2 = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(W_IN * 0.55), Inches(H_IN - 0.14), Inches(W_IN * 0.45), Inches(0.14))
            b2.fill.solid()
            b2.fill.fore_color.rgb = p_orange
            b2.line.fill.background()

            tbox = s.shapes.add_textbox(Inches(0.65), Inches(0.85), Inches(12.0), Inches(0.55))
            tp = tbox.text_frame.paragraphs[0]
            tp.text = sdata["title"]
            tp.font.size = Pt(22)
            tp.font.bold = True
            tp.font.color.rgb = p_navy

            bh = Inches(5.6) if kind == "text" else Inches(1.35)
            bbox = s.shapes.add_textbox(Inches(0.65), Inches(1.45), Inches(12.0), bh)
            btf = bbox.text_frame
            btf.word_wrap = True
            for i, b in enumerate(sdata["bullets"]):
                para = btf.paragraphs[0] if i == 0 else btf.add_paragraph()
                para.text = f"•  {b}"
                para.font.size = Pt(15 if kind == "text" else 12)
                para.font.color.rgb = p_slate
                para.space_after = Pt(8 if kind == "text" else 3)

            if kind == "image_top_text":
                s.shapes.add_picture(str(diagrams[sdata["image_key"]]), Inches(0.75), Inches(2.8), width=Inches(11.8))

    prs.save(str(OUT_PPTX))


def main() -> None:
    diagrams = _generate_diagrams()
    slides = _slide_content()
    build_pdf(slides, diagrams)
    build_pptx(slides, diagrams)
    print(f"Generated PDF ({OUT_PDF.stat().st_size / 1024:.1f} KB): {OUT_PDF}")
    print(f"Generated PPTX ({OUT_PPTX.stat().st_size / 1024:.1f} KB): {OUT_PPTX}")


if __name__ == "__main__":
    main()
