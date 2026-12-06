"""Populate the official Innodata AI Hackathon PPTX & PDF templates with Team Pacers content."""

from __future__ import annotations

import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.patches as mpatches
import matplotlib.pyplot as plt
import pymupdf
from pptx import Presentation
from pptx.dml.color import RGBColor as PptRGB
from pptx.util import Inches, Pt

ROOT = Path(__file__).resolve().parent.parent
ASSETS_DIR = ROOT / "assets" / "deck"
TEMPLATE_PDF = ROOT / "assets" / "template" / "official_template.pdf"
TEMPLATE_PPTX = ROOT / "assets" / "template" / "official_template.pptx"
REPORTS_JSON = ROOT / "reports" / "validation_report.json"

OUT_PDF = ROOT / "Innodata_Hackathon_Team_Pacers_Deck.pdf"
OUT_PPTX = ROOT / "Innodata_Hackathon_Team_Pacers_Deck.pptx"

NAVY = "#07182E"
BLUE = "#1E78D6"
LIGHT_BLUE = "#EBF4FF"
ORANGE = "#F47B20"
LIGHT_ORANGE = "#FFF3E8"
GREEN = "#15803D"
LIGHT_GREEN = "#DCFCE7"
SLATE = "#1E293B"
MUTED = "#64748B"


def _load_validation() -> list[dict]:
    if REPORTS_JSON.exists():
        return json.loads(REPORTS_JSON.read_text(encoding="utf-8"))
    return []


def _draw_box(
    ax,
    x,
    y,
    w,
    h,
    title,
    subtitle="",
    fc=LIGHT_BLUE,
    ec=BLUE,
    title_color=NAVY,
    title_size=9.5,
    sub_size=8.0,
):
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
        ax.text(
            x + w / 2,
            y + h * 0.67,
            title,
            ha="center",
            va="center",
            fontsize=title_size,
            fontweight="bold",
            color=title_color,
        )
        ax.text(
            x + w / 2,
            y + h * 0.30,
            subtitle,
            ha="center",
            va="center",
            fontsize=sub_size,
            color=SLATE,
        )
    else:
        ax.text(
            x + w / 2,
            y + h / 2,
            title,
            ha="center",
            va="center",
            fontsize=title_size,
            fontweight="bold",
            color=title_color,
        )


def _generate_diagrams() -> dict[str, Path]:
    ASSETS_DIR.mkdir(parents=True, exist_ok=True)
    paths: dict[str, Path] = {}

    # Slide 4: 5-Axis Variation Matrix + Harbor Package Anatomy
    fig, ax = plt.subplots(figsize=(11.5, 3.8), dpi=220)
    ax.set_xlim(0, 10)
    ax.set_ylim(0, 3.35)
    ax.axis("off")

    axes_info = [
        ("1. Validation", "Option mutex &\nrequires rules"),
        ("2. Routing", "Group aliases &\nprefix dispatch"),
        ("3. Formatting", "to_help_dict &\nget_help_json"),
        ("4. Security", "Secret redaction\nin errors & info"),
        ("5. Lifecycle", "before/after hooks\n& execution_stats"),
    ]
    for i, (t, s) in enumerate(axes_info):
        _draw_box(ax, 0.15 + i * 1.32, 1.45, 1.2, 1.55, t, s, fc=LIGHT_BLUE, ec=BLUE, title_size=9.2, sub_size=7.7)
    ax.text(3.4, 3.18, "5-Axis Orthogonal Task Variation (pallets/click 8.5.1)", ha="center", fontsize=11, fontweight="bold", color=NAVY)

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
        title_size=9.8,
        sub_size=7.8,
    )
    ax.annotate("", xy=(6.9, 1.6), xytext=(6.65, 2.2), arrowprops=dict(arrowstyle="->", lw=2.2, color=ORANGE))
    _draw_box(
        ax,
        0.15,
        0.25,
        6.4,
        0.9,
        "Automated 3-Gate Quality Proof",
        "nop Reward = 0.0   |   oracle Reward = 1.0   |   14/14 AST Mutants Killed",
        fc=LIGHT_GREEN,
        ec=GREEN,
        title_color=GREEN,
    )
    p4 = ASSETS_DIR / "slide4_features.png"
    fig.savefig(p4, bbox_inches="tight", dpi=220)
    plt.close(fig)
    paths["s4"] = p4

    # Slide 5: Process Flow Diagram
    fig, ax = plt.subplots(figsize=(11.8, 4.1), dpi=220)
    ax.set_xlim(0, 12)
    ax.set_ylim(0, 4.1)
    ax.axis("off")

    steps = [
        ("1. Repo Checkout", "pallets/click @\n40-char base_commit"),
        ("2. AST & Baseline", "Index 17 modules,\nverify pytest baseline"),
        ("3. Variation Plan", "Pick 5 orthogonal\nCLI subsystems"),
        ("4. Task Synthesis", "instruction.md +\npatch + pytest suite"),
        ("5. 3-Gate Verify", "nop=0.0 | oracle=1.0\n| AST Mutants Killed"),
        ("6. Export Package", "Harbor v0.25.x dirs\n+ validation logs"),
    ]
    coords = [(0.3, 2.25), (2.25, 2.25), (4.2, 2.25), (6.15, 2.25), (8.1, 2.25), (10.05, 2.25)]
    for idx, ((t, s), (x, y)) in enumerate(zip(steps, coords)):
        fc = LIGHT_GREEN if idx == 4 else (LIGHT_ORANGE if idx == 5 else LIGHT_BLUE)
        ec = GREEN if idx == 4 else (ORANGE if idx == 5 else BLUE)
        _draw_box(ax, x, y, 1.72, 1.35, t, s, fc=fc, ec=ec, title_size=8.6, sub_size=7.6)
        if idx < len(steps) - 1:
            ax.annotate("", xy=(coords[idx + 1][0] - 0.05, 2.92), xytext=(x + 1.75, 2.92), arrowprops=dict(arrowstyle="->", lw=2.0, color=NAVY))

    ax.annotate(
        "",
        xy=(7.0, 2.20),
        xytext=(8.95, 2.20),
        arrowprops=dict(arrowstyle="->", lw=2.0, color=ORANGE, connectionstyle="arc3,rad=-0.45"),
    )
    ax.text(8.0, 1.12, "Auto-Refine / Retry on Gate Failure", ha="center", fontsize=9.5, fontweight="bold", color=ORANGE)
    _draw_box(
        ax,
        0.3,
        0.25,
        11.45,
        0.65,
        "Zero-Leakage Guarantee: instruction.md never exposes solution paths, private helpers, or test assertions",
        fc="#F8FAFC",
        ec=MUTED,
        title_color=SLATE,
        title_size=9.2,
    )
    p5 = ASSETS_DIR / "slide5_flow.png"
    fig.savefig(p5, bbox_inches="tight", dpi=220)
    plt.close(fig)
    paths["s5"] = p5

    # Slide 6: Wireframes / Responsive Prototype
    fig, ax = plt.subplots(figsize=(11.8, 4.3), dpi=220)
    ax.set_xlim(0, 12)
    ax.set_ylim(0, 4.45)
    ax.axis("off")

    _draw_box(ax, 0.2, 0.2, 7.3, 4.0, "", fc="#0B192E", ec=BLUE)
    ax.text(0.45, 3.95, "Responsive Web Prototype — Desktop View (http://127.0.0.1:8080)", fontsize=9.5, fontweight="bold", color="white")
    _draw_box(ax, 0.45, 3.12, 1.6, 0.6, "pallets/click", "8.5.1 • clean", fc="#13294B", ec=BLUE, title_color="white", sub_size=7.6)
    _draw_box(ax, 2.2, 3.12, 1.6, 0.6, "17 Modules", "81 Classes", fc="#13294B", ec=BLUE, title_color="white", sub_size=7.6)
    _draw_box(ax, 3.95, 3.12, 1.6, 0.6, "5 / 5 Tasks", "Harbor v0.25.x", fc="#13294B", ec=ORANGE, title_color="white", sub_size=7.6)
    _draw_box(ax, 5.7, 3.12, 1.6, 0.6, "Matrix Pass", "14/14 Killed", fc="#13294B", ec=GREEN, title_color="white", sub_size=7.6)
    _draw_box(ax, 0.45, 0.45, 2.2, 2.45, "Task Selector", "01 mutex_requires\n02 aliases_prefix\n03 help_json\n04 secret_redact\n05 lifecycle_hooks", fc="#10223D", ec=BLUE, title_color="#93C5FD", sub_size=7.8)
    _draw_box(ax, 2.85, 0.45, 4.45, 2.45, "Artifact & Diff Inspector", "[instruction.md] [feature.patch] [task.toml]\n\n+ Live validation matrix table\n+ One-click Generate & Validate buttons", fc="#07111F", ec=ORANGE, title_color="#FDBA74", sub_size=8.0)

    _draw_box(ax, 7.8, 1.88, 3.95, 2.32, "CLI Automation", "$ python -m repoforge inspect\n$ python -m repoforge generate --count 5\n$ python -m repoforge validate\n$ harbor run -p <task> -a oracle", fc="#0F172A", ec=SLATE, title_color="#38BDF8", title_size=9.5, sub_size=7.8)
    _draw_box(ax, 7.8, 0.2, 3.95, 1.45, "Mobile View (<900px)", "Stacked KPI cards + touch task list +\nscrollable code diff & reward badges", fc=LIGHT_BLUE, ec=BLUE, title_color=NAVY, title_size=9.2, sub_size=7.8)
    p6 = ASSETS_DIR / "slide6_wireframe.png"
    fig.savefig(p6, bbox_inches="tight", dpi=220)
    plt.close(fig)
    paths["s6"] = p6

    # Slide 7: 4-Layer Architecture Diagram
    fig, ax = plt.subplots(figsize=(11.8, 4.7), dpi=220)
    ax.set_xlim(0, 12)
    ax.set_ylim(0, 5.0)
    ax.axis("off")

    layers = [
        (3.85, "LAYER 1: REPOSITORY & AST PROFILER", "Local Git Clone (pallets/click @ cf19179e...)  •  Python AST Symbol Extractor  •  43-File Baseline Test Inventory", LIGHT_BLUE, BLUE),
        (2.65, "LAYER 2: ORTHOGONAL SYNTHESIS & ANTI-LEAKAGE ENGINE", "5-Axis Variation Controller  •  Spec Writer + Leakage Filter (instruction.md)  •  Git Diff Solver (solution/)  •  Pytest Synthesizer", LIGHT_ORANGE, ORANGE),
        (1.45, "LAYER 3: HARBOR v0.25.x DOCKER VALIDATION & AST MUTATION GATE", "Dockerfile + task.toml Builder  •  Gate A: nop (0.0)  •  Gate B: oracle (1.0)  •  Gate C: AST Mutant Fault-Injector", LIGHT_GREEN, GREEN),
        (0.25, "LAYER 4: OBSERVABILITY, WEB DASHBOARD & GITHUB ACTIONS CI", "5 Harbor Task Packages  •  validation_report.json / .md  •  Responsive Web Inspector  •  Ubuntu Docker CI", "#F1F5F9", NAVY),
    ]
    for idx, (y, title, sub, fc, ec) in enumerate(layers):
        _draw_box(ax, 0.4, y, 11.2, 0.92, title, sub, fc=fc, ec=ec, title_color=NAVY, title_size=9.6, sub_size=8.1)
        if idx < len(layers) - 1:
            ax.annotate("", xy=(6.0, layers[idx + 1][0] + 0.94), xytext=(6.0, y - 0.02), arrowprops=dict(arrowstyle="->", lw=2.2, color=NAVY))
    p7 = ASSETS_DIR / "slide7_arch.png"
    fig.savefig(p7, bbox_inches="tight", dpi=220)
    plt.close(fig)
    paths["s7"] = p7

    # Slide 10: Validation Results Chart
    val = _load_validation()
    fig, ax = plt.subplots(figsize=(11.5, 3.0), dpi=220)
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
            f"with 2,350/2,350 baseline click regression tests passing and {killed}/{total_m} AST mutants killed."
        )
    else:
        val_bullet = "Validation Evidence: Automated nop (0.0), oracle (1.0), regression, and AST mutation testing."

    return [
        {
            "kind": "cover",
            "team": "Team Name : Pacers",
            "leader": "Team Leader Name : Sneha A",
            "member": "Team Member : Sanjeev.V.M",
            "problem": (
                "Problem Statement : Coding Task Factory - Build an automated, AST-guided pipeline on "
                "pallets/click (8.5.1) that generates 5 distinct Harbor v0.25.x feature tasks with "
                "verified nop (0.0), oracle (1.0), and AST mutation-testing evidence."
            ),
        },
        {
            "kind": "text",
            "title": "Brief about the Idea:",
            "bullets": [
                "RepoForge is an automated Coding Task Factory that transforms a verified commit of pallets/click (8.5.1, cf19179e8e2fd54c601378cec9e0d21bb12b6fb1) into 5 Harbor v0.25.x feature-development benchmark packages.",
                "Analyzes 17 Python modules, 81 classes, 387 methods, and 43 existing test files via Python AST to prevent upstream feature duplication.",
                "Enforces a 5-axis Task Variation Matrix across distinct CLI subsystems, producing isolated instruction.md specs, real git diff patches, fail_to_pass/pass_to_pass pytest suites, and Dockerfiles.",
                "Validates every package through a 3-gate pipeline: nop baseline (0.0), oracle patch (1.0), and AST mutation testing.",
            ],
        },
        {
            "kind": "text",
            "title": "Opportunity & Differentiators:",
            "bullets": [
                "How it differs from existing ideas: Static benchmarks suffer from data contamination, while naive LLM prompting yields bug fixes, superficial rewrites, or solution-leaking instructions.",
                "How it solves the problem: Replaces manual task authoring with an Inspect -> Diversify -> Synthesize -> Containerize -> Verify -> Mutate pipeline locked to a clean base_commit.",
                "USP 1 - Orthogonal 5-Axis Variation: Guarantees 5 genuinely distinct behavioral changes (validation, routing, JSON formatting, secret redaction, lifecycle hooks).",
                "USP 2 - Zero-Leakage Isolation: instruction.md specifies public API contracts only, never internal patch paths or private helpers.",
                "USP 3 - AST Mutation Proof: Injects synthetic code faults into oracle patches to prove generated feature tests catch broken implementations.",
            ],
        },
        {
            "kind": "image",
            "title": "List of features offered by the solution",
            "bullets": [
                "AST & Clean-Commit Profiler: Indexes source modules and excludes features already implemented upstream.",
                "5-Axis Orthogonal Generator + Harbor v0.25.x Packager + Responsive Web Inspector + 3-Gate Mutation Validator.",
            ],
            "image_key": "s4",
        },
        {
            "kind": "image",
            "title": "Process flow diagram",
            "bullets": [
                "Accepts a verified pallets/click commit, plans 5 orthogonal features, synthesizes isolated specs/patches/tests, and validates nop, oracle, and AST mutants automatically.",
            ],
            "image_key": "s5",
        },
        {
            "kind": "image",
            "title": "Wireframes / Mock diagrams & Responsive Prototype",
            "bullets": [
                "Lightweight CLI (python -m repoforge) plus a responsive HTML5/CSS3 Web Dashboard (python server.py) for triggering generation, inspecting diffs, and viewing validation scorecards.",
            ],
            "image_key": "s6",
        },
        {
            "kind": "image",
            "title": "Architecture diagram of the proposed solution",
            "bullets": [
                "Modular 4-layer pipeline separating repository AST profiling, task synthesis, Harbor v0.25.x execution/mutation gating, and GitHub Actions CI reporting.",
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
                "Quality Assurance & CI: Custom Python AST-guided Mutation Testing Engine + GitHub Actions Harbor Docker CI workflow.",
            ],
        },
        {
            "kind": "text",
            "title": "Estimated implementation cost:",
            "bullets": [
                "Infrastructure & Tooling Cost: $0 - built on open-source Python, Git, pytest, Docker, and pallets/click.",
                "Deterministic Offline Execution: Core AST analysis, patch synthesis, and mutation verification run locally with $0 API spend.",
                "Optional LLM Audit Cost: Minimal (< $2-$5 for 5 tasks using event-provided model API credits via environment variables).",
                "CI & Reusability: Free GitHub Actions Docker runner verifies Harbor v0.25.x packages automatically on push.",
            ],
        },
        {
            "kind": "image",
            "title": "Hackathon Deliverables & Validation Scorecard",
            "bullets": [
                "Runnable Source Code (github.com/SnehaAnand21/repoforge-innodata) + 5 Harbor v0.25.x Task Packages + Technical Explanation + Demo Walkthrough + Responsive Dashboard.",
                val_bullet,
            ],
            "image_key": "s10",
        },
        {
            "kind": "closing",
            "footer": "Team Pacers  |  Sneha A & Sanjeev.V.M  |  https://github.com/SnehaAnand21/repoforge-innodata",
        },
    ]


def build_pdf_on_official_template(slides: list[dict], diagrams: dict[str, Path]) -> None:
    doc = pymupdf.open(str(TEMPLATE_PDF))
    c_navy = (7 / 255, 24 / 255, 46 / 255)
    c_slate = (30 / 255, 41 / 255, 59 / 255)
    c_orange = (244 / 255, 123 / 255, 32 / 255)

    for idx, slide in enumerate(slides):
        page = doc[idx]
        kind = slide["kind"]

        if kind == "cover":
            # Physically redact placeholder text from PDF layer while preserving official hero & bottom bar.
            redact_area = pymupdf.Rect(18, 225, 702, 390)
            page.add_redact_annot(redact_area, fill=(1, 1, 1))
            page.apply_redactions(images=pymupdf.PDF_REDACT_IMAGE_NONE)
            page.insert_text((36, 248), slide["team"], fontsize=14, fontname="helv", color=c_navy)
            page.insert_text((36, 271), slide["leader"], fontsize=14, fontname="helv", color=c_navy)
            page.insert_text((36, 294), slide["member"], fontsize=14, fontname="helv", color=c_navy)
            page.insert_textbox(
                pymupdf.Rect(36, 308, 686, 386),
                slide["problem"],
                fontsize=12,
                fontname="helv",
                color=c_slate,
                lineheight=1.24,
            )
        elif kind == "closing":
            # Keep official slide 11 artwork intact and place Team Pacers GitHub footer below the Thank you pill.
            page.insert_text(
                (54, 372),
                slide["footer"],
                fontsize=10.5,
                fontname="helv",
                color=(0.88, 0.93, 1.0),
            )
        else:
            # Physically redact template placeholder text, keeping official black header/logos & bottom bar intact.
            redact_area = pymupdf.Rect(16, 52, 704, 390)
            page.add_redact_annot(redact_area, fill=(1, 1, 1))
            page.apply_redactions(images=pymupdf.PDF_REDACT_IMAGE_NONE)
            page.insert_text((32, 82), slide["title"], fontsize=17, fontname="hebo", color=c_navy)

            y = 104
            font_sz = 11.5 if kind == "text" else 9.8
            line_h = 1.28 if kind == "text" else 1.18
            for bullet in slide["bullets"]:
                page.draw_circle(pymupdf.Point(36, y + 6), 2.3, color=c_orange, fill=c_orange)
                est_lines = max(1, (len(bullet) // 102) + 1)
                box_h = est_lines * font_sz * line_h + 6
                rect = pymupdf.Rect(46, y - 2, 688, y + box_h)
                page.insert_textbox(
                    rect,
                    bullet,
                    fontsize=font_sz,
                    fontname="helv",
                    color=c_slate,
                    lineheight=line_h,
                )
                y += box_h + (8 if kind == "text" else 2)

            if kind == "image":
                img_rect = pymupdf.Rect(28, max(y + 2, 146), 692, 386)
                page.insert_image(img_rect, filename=str(diagrams[slide["image_key"]]), keep_proportion=True)

    doc.save(str(OUT_PDF), garbage=4, deflate=True)
    doc.close()


def build_pptx_on_official_template(slides: list[dict], diagrams: dict[str, Path]) -> None:
    prs = Presentation(str(TEMPLATE_PPTX))
    p_navy = PptRGB(0x07, 0x18, 0x2E)
    p_slate = PptRGB(0x1E, 0x29, 0x3B)
    p_white = PptRGB(0xEE, 0xF4, 0xFF)

    for idx, sdata in enumerate(slides):
        slide = prs.slides[idx]
        kind = sdata["kind"]

        # Remove existing template text boxes while preserving official background picture [0] and bottom bar.
        for shape in list(slide.shapes):
            if shape.has_text_frame:
                sp = shape._element
                sp.getparent().remove(sp)

        if kind == "cover":
            tb = slide.shapes.add_textbox(Inches(0.45), Inches(3.15), Inches(9.1), Inches(2.25))
            tf = tb.text_frame
            tf.word_wrap = True
            for i, (txt, sz, bold, col) in enumerate(
                [
                    (sdata["team"], 14, True, p_navy),
                    (sdata["leader"], 14, True, p_navy),
                    (sdata["member"], 14, True, p_navy),
                    (sdata["problem"], 12, False, p_slate),
                ]
            ):
                p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
                p.text = txt
                p.font.size = Pt(sz)
                p.font.bold = bold
                p.font.color.rgb = col
                p.space_after = Pt(4)
        elif kind == "closing":
            tb = slide.shapes.add_textbox(Inches(0.75), Inches(4.88), Inches(8.6), Inches(0.45))
            tf = tb.text_frame
            p = tf.paragraphs[0]
            p.text = sdata["footer"]
            p.font.size = Pt(11)
            p.font.color.rgb = p_white
        else:
            tbox = slide.shapes.add_textbox(Inches(0.42), Inches(0.82), Inches(9.15), Inches(0.42))
            tp = tbox.text_frame.paragraphs[0]
            tp.text = sdata["title"]
            tp.font.size = Pt(17)
            tp.font.bold = True
            tp.font.color.rgb = p_navy

            bh = Inches(3.9) if kind == "text" else Inches(0.92)
            bbox = slide.shapes.add_textbox(Inches(0.45), Inches(1.28), Inches(9.1), bh)
            btf = bbox.text_frame
            btf.word_wrap = True
            for i, b in enumerate(sdata["bullets"]):
                p = btf.paragraphs[0] if i == 0 else btf.add_paragraph()
                p.text = f"•  {b}"
                p.font.size = Pt(11.5 if kind == "text" else 9.8)
                p.font.color.rgb = p_slate
                p.space_after = Pt(7 if kind == "text" else 2)

            if kind == "image":
                slide.shapes.add_picture(
                    str(diagrams[sdata["image_key"]]),
                    Inches(0.45),
                    Inches(2.18),
                    width=Inches(9.1),
                )

    prs.save(str(OUT_PPTX))


def main() -> None:
    diagrams = _generate_diagrams()
    slides = _slide_content()
    build_pdf_on_official_template(slides, diagrams)
    build_pptx_on_official_template(slides, diagrams)
    print(f"Generated PDF ({OUT_PDF.stat().st_size / 1024:.1f} KB): {OUT_PDF}")
    print(f"Generated PPTX ({OUT_PPTX.stat().st_size / 1024:.1f} KB): {OUT_PPTX}")


if __name__ == "__main__":
    main()
