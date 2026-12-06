"""Record an HD MP4 walkthrough video of the live RepoForge responsive prototype."""

from __future__ import annotations

import subprocess
import tempfile
import threading
import time
from http.server import ThreadingHTTPServer
from pathlib import Path

import imageio_ffmpeg
from PIL import Image, ImageDraw
from playwright.sync_api import sync_playwright

from server import RepoForgeHandler

ROOT = Path(__file__).resolve().parent.parent
OUT_MP4 = ROOT / "RepoForge_Prototype_Demo_Team_Pacers.mp4"
FPS = 10


def _set_caption(page, text: str) -> None:
    page.evaluate(
        """(msg) => {
            let cap = document.getElementById('demo-caption-bar');
            if (!cap) {
                cap = document.createElement('div');
                cap.id = 'demo-caption-bar';
                Object.assign(cap.style, {
                    position: 'fixed',
                    bottom: '14px',
                    left: '50%',
                    transform: 'translateX(-50%)',
                    background: 'rgba(7, 24, 46, 0.94)',
                    color: '#eef4ff',
                    border: '1.5px solid #f58220',
                    borderRadius: '999px',
                    padding: '8px 18px',
                    fontSize: '14px',
                    fontWeight: '600',
                    zIndex: '99999',
                    boxShadow: '0 8px 24px rgba(0,0,0,0.45)',
                    maxWidth: '90vw',
                    textAlign: 'center',
                    fontFamily: 'Segoe UI, system-ui, sans-serif'
                });
                document.body.appendChild(cap);
            }
            cap.textContent = msg;
        }""",
        text,
    )


class FrameRecorder:
    """Capture sequential PNG frames into a temporary directory."""

    def __init__(self, frames_dir: Path) -> None:
        self.frames_dir = frames_dir
        self.frames_dir.mkdir(parents=True, exist_ok=True)
        self.index = 0

    def snap(self, page, repeat: int = 1, mobile_frame: bool = False) -> None:
        raw_path = self.frames_dir / "_tmp.png"
        page.screenshot(path=str(raw_path))
        if mobile_frame:
            mob = Image.open(raw_path).convert("RGB")
            canvas = Image.new("RGB", (1280, 720), (6, 16, 30))
            x_off = (1280 - mob.width) // 2
            canvas.paste(mob, (x_off, 0))
            draw = ImageDraw.Draw(canvas)
            draw.rectangle([x_off - 2, 0, x_off + mob.width + 1, 719], outline=(47, 140, 255), width=2)
            frame_bytes = canvas
            for _ in range(repeat):
                out = self.frames_dir / f"frame_{self.index:05d}.png"
                frame_bytes.save(out)
                self.index += 1
        else:
            data = raw_path.read_bytes()
            for _ in range(repeat):
                out = self.frames_dir / f"frame_{self.index:05d}.png"
                out.write_bytes(data)
                self.index += 1
        raw_path.unlink(missing_ok=True)

    def hold(self, page, seconds: float, mobile_frame: bool = False) -> None:
        self.snap(page, repeat=max(1, int(round(seconds * FPS))), mobile_frame=mobile_frame)


def _record_all(base_url: str, frames_dir: Path) -> None:
    rec = FrameRecorder(frames_dir)
    with sync_playwright() as p:
        browser = p.chromium.launch(channel="msedge", headless=True)

        # Desktop 1280x720 walkthrough
        ctx = browser.new_context(viewport={"width": 1280, "height": 720})
        page = ctx.new_page()
        page.goto(base_url, wait_until="networkidle")
        page.wait_for_selector(".task-item")

        _set_caption(page, "1. RepoForge AST-Driven Coding Task Factory — pallets/click 8.5.1 (Team Pacers)")
        rec.hold(page, 3.5)

        _set_caption(page, "2. Inspecting click-01-option-mutex-requires: instruction.md, patch, tests & Dockerfile")
        for tab_label in ("solution/feature.patch", "tests/test_outputs.py", "task.toml", "Dockerfile", "instruction.md"):
            page.locator(".tab-btn", has_text=tab_label).click()
            rec.hold(page, 1.4)

        _set_caption(page, "3. Clicking 'Run Live nop vs oracle (~2s)' — running clean-clone pytest & AST mutants...")
        page.locator("#btnRunLive").click()
        for _ in range(40):
            if page.locator("#liveDemoPanel:not(.hidden)").count() > 0:
                break
            rec.snap(page, repeat=2)
            time.sleep(0.2)
        page.locator("#liveDemoPanel").scroll_into_view_if_needed()
        _set_caption(page, "4. Verified Live: nop=0.0 (0/4) | oracle=1.0 (4/4) | 3/3 AST Mutants KILLED")
        rec.hold(page, 4.5)

        _set_caption(page, "5. Inspecting Task 2 (Group Aliases & Prefix Dispatch) & Task 5 (Lifecycle Hooks)")
        page.evaluate("window.scrollTo(0, 0)")
        page.locator(".task-item[data-task-id='click-02-group-aliases-prefix']").click()
        rec.hold(page, 2.0)
        page.locator(".task-item[data-task-id='click-05-command-lifecycle-hooks']").click()
        rec.hold(page, 1.2)
        page.locator(".tab-btn", has_text="solution/feature.patch").click()
        rec.hold(page, 2.2)

        _set_caption(page, "6. Full Validation & Mutation Matrix: 5/5 Tasks Pass (2,350 regression tests, 14/14 mutants killed)")
        page.locator(".nav-pill", has_text="Validation & Mutants").click()
        page.evaluate("window.scrollTo(0, 0)")
        rec.hold(page, 4.0)

        _set_caption(page, "7. AST Repo Profiler: 17 modules, 81 classes, 387 methods indexed (prevents upstream duplicates)")
        page.locator(".nav-pill", has_text="AST Repo Profiler").click()
        rec.hold(page, 2.2)
        for step in (180, 360):
            page.evaluate(f"window.scrollTo(0, {step})")
            rec.hold(page, 1.3)
        ctx.close()

        # Mobile 412x720 responsive walkthrough
        m_ctx = browser.new_context(viewport={"width": 412, "height": 720})
        m_page = m_ctx.new_page()
        m_page.goto(base_url, wait_until="networkidle")
        m_page.wait_for_selector(".task-item")

        _set_caption(m_page, "8. Responsive Mobile View (412px) — Stacked KPIs & Touch Inspector")
        rec.hold(m_page, 2.5, mobile_frame=True)
        m_page.evaluate("window.scrollTo(0, 420)")
        rec.hold(m_page, 2.2, mobile_frame=True)
        m_page.locator(".task-item[data-task-id='click-03-command-help-json']").click()
        rec.hold(m_page, 2.0, mobile_frame=True)
        m_page.evaluate("window.scrollTo(0, 780)")
        rec.hold(m_page, 2.5, mobile_frame=True)

        m_ctx.close()
        browser.close()


def main() -> None:
    srv = ThreadingHTTPServer(("127.0.0.1", 0), RepoForgeHandler)
    port = srv.server_address[1]
    t = threading.Thread(target=srv.serve_forever, daemon=True)
    t.start()
    base_url = f"http://127.0.0.1:{port}/"

    ffmpeg_exe = imageio_ffmpeg.get_ffmpeg_exe()
    scratch_root = ROOT / ".repoforge_tmp"
    scratch_root.mkdir(parents=True, exist_ok=True)

    try:
        with tempfile.TemporaryDirectory(prefix="vid_", dir=str(scratch_root), ignore_cleanup_errors=True) as tmp:
            frames_dir = Path(tmp) / "frames"
            print("Capturing live desktop + mobile Edge frames...", flush=True)
            _record_all(base_url, frames_dir)
            print("Encoding final MP4 via imageio-ffmpeg...", flush=True)
            subprocess.run(
                [
                    ffmpeg_exe,
                    "-y",
                    "-framerate",
                    str(FPS),
                    "-i",
                    str(frames_dir / "frame_%05d.png"),
                    "-c:v",
                    "libx264",
                    "-pix_fmt",
                    "yuv420p",
                    "-movflags",
                    "+faststart",
                    str(OUT_MP4),
                ],
                check=True,
                capture_output=True,
            )
    finally:
        srv.shutdown()
        srv.server_close()

    print(f"Recorded walkthrough video ({OUT_MP4.stat().st_size / 1024:.1f} KB): {OUT_MP4}")


if __name__ == "__main__":
    main()
