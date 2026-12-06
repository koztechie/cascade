#!/usr/bin/env python3
"""Build a local, captioned preview of two real Cascade UI simulations.

Outputs are deliberately separate from the submitted video and its thumbnails.
The simulations use the existing loopback UI, which evaluates each proposal
against a temporary copy and leaves the committed store unchanged.
"""
import hashlib
import importlib.util
import os
import shutil
import subprocess
import sys
import tempfile
import threading
from pathlib import Path
from urllib.parse import urlsplit

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
TEMP_ROOT = Path("/tmp/opencode")
venv_site = next((ROOT / ".venv" / "lib").glob("python*/site-packages"), None)
if venv_site:
    sys.path.insert(0, str(venv_site))
sys.path.insert(0, str(ROOT / "scripts"))

from relate_lib.web import make_server

STORE = ROOT / "store" / "catalog.rl"
VIDEO = ROOT / "video" / "cascade-review-candidate.mp4"
THUMBNAIL = ROOT / "video" / "thumbnail-review-candidate.png"
VIEWPORT = {"width": 1920, "height": 1080}

VIDEO_STYLE = """
  body { font-size: 20px; }
  main { width: min(1280px, 100%); padding: 18px 24px 132px; }
  h1 { font-size: 36px; }
  h2 { font-size: 25px; }
  h3 { margin: 14px 0 6px; font-size: 20px; }
  .panel, form, #result { margin-top: 12px; padding: 14px 18px; }
  label { margin: 8px 0 4px; }
  input, select, button { min-height: 48px; font-size: 20px; }
  .search-results { margin-top: 6px; }
  .demo-caption {
    position: fixed; z-index: 10; inset: auto 0 0; min-height: 96px;
    display: flex; align-items: center; padding: 16px 9%;
    border-top: 2px solid #79c0ff; background: rgba(13, 17, 23, .97);
    color: #e6edf3; font: 600 25px/1.35 system-ui, sans-serif;
  }
  .demo-pointer {
    position: fixed; z-index: 11; top: 0; left: 0; width: 20px; height: 20px;
    border: 3px solid #fff; border-radius: 50%;
    background: rgba(88, 166, 255, .55);
    box-shadow: 0 0 0 4px rgba(88, 166, 255, .3);
    pointer-events: none; transition: transform .18s ease-out;
  }
"""


def source_hash():
    return hashlib.sha256(STORE.read_bytes()).hexdigest()


def add_video_overlay(page):
    page.add_style_tag(content=VIDEO_STYLE)
    page.evaluate(
        """() => {
          const caption = document.createElement("div");
          caption.className = "demo-caption";
          caption.setAttribute("aria-live", "off");
          caption.textContent = "";
          document.body.append(caption);
          const pointer = document.createElement("div");
          pointer.className = "demo-pointer";
          document.body.append(pointer);
        }""")


def set_caption(page, text, hold_ms=1800):
    page.locator(".demo-caption").evaluate(
        "(element, value) => { element.textContent = value; }", text)
    page.wait_for_timeout(hold_ms)


def move_pointer(page, locator):
    locator.scroll_into_view_if_needed()
    box = locator.bounding_box()
    if not box:
        raise RuntimeError("cannot locate the control for the recorded click")
    page.locator(".demo-pointer").evaluate(
        "(element, point) => { element.style.transform = "
        "`translate(${point.x}px, ${point.y}px)`; }",
        {"x": box["x"] + box["width"] / 2, "y": box["y"] + box["height"] / 2})
    page.wait_for_timeout(300)
    locator.click()


def scroll_to(page, selector):
    page.locator(selector).evaluate(
        "element => element.scrollIntoView({block: 'start', behavior: 'instant'})")
    page.wait_for_timeout(250)


def wait_for_result(page, baseline_count, proposed_count, added, removed):
    page.locator("#result").wait_for(state="visible")
    comparison = page.locator("#comparison").inner_text()
    expected = [f"Modeled findings: {baseline_count}",
                f"Modeled findings: {proposed_count}"]
    if any(value not in comparison for value in expected):
        raise RuntimeError(f"unexpected before/after result: {comparison}")
    added_count = page.locator(
        "#finding-diff section:nth-of-type(1) ul li").count()
    removed_count = page.locator(
        "#finding-diff section:nth-of-type(2) ul li").count()
    if (added_count, removed_count) != (added, removed):
        raise RuntimeError(
            f"unexpected finding diff: added={added_count}, removed={removed_count}")
    rollback = page.locator("#rollback-status").inner_text()
    if "Rollback completed: yes" not in rollback:
        raise RuntimeError(f"simulation rollback was not confirmed: {rollback}")
    if "Source store unchanged: yes" not in rollback:
        raise RuntimeError(f"source preservation was not confirmed: {rollback}")


def record_simulations(recording_dir, port):
    browser = None
    recording = None
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch()
        context = browser.new_context(
            viewport=VIEWPORT,
            device_scale_factor=1,
            record_video_dir=str(recording_dir),
            record_video_size=VIEWPORT)
        page = context.new_page()
        recording = page.video
        base_url = f"http://127.0.0.1:{port}"

        def allow_loopback(route):
            if urlsplit(route.request.url).hostname in {"127.0.0.1", "localhost"}:
                route.continue_()
            else:
                route.abort()

        page.route("**/*", allow_loopback)
        page.goto(base_url, wait_until="networkidle")
        add_video_overlay(page)
        page.wait_for_selector("#store-details:not([hidden])")
        page.wait_for_timeout(900)

        set_caption(page, "Cascade · review a proposed catalog change")
        search = page.locator("#product-search")
        move_pointer(page, search)
        search.fill("PU-1004")
        page.locator("#product-results button").filter(
            has_text="PU-1004").first.wait_for(state="visible")
        move_pointer(page, page.locator(
            "#product-results button").filter(has_text="PU-1004").first)
        set_caption(page, "1 · PU-1004 — propose discontinuation; no live system is changed.")
        analyze = page.locator("#analyze")
        analyze.scroll_into_view_if_needed()
        move_pointer(page, analyze)
        wait_for_result(page, baseline_count=0, proposed_count=2, added=2, removed=0)
        scroll_to(page, "#comparison")
        set_caption(
            page,
            "0 → 2 model findings · both are live listings; no feed outcome is simulated.",
            hold_ms=2600)
        scroll_to(page, "#finding-diff")
        page.wait_for_timeout(2100)
        scroll_to(page, "#path-scroll")
        set_caption(page, "The linked page remains CONTEXT under its stored lifecycle policy.")
        scroll_to(page, "#rollback-status")
        page.wait_for_timeout(1400)

        page.evaluate("window.scrollTo({top: 0, behavior: 'instant'})")
        set_caption(
            page,
            "2 · Search a second SKU and propose a different field change.",
            hold_ms=900)
        search = page.locator("#product-search")
        move_pointer(page, search)
        search.fill("BR-1343")
        second_product = page.locator(
            "#product-results button").filter(has_text="BR-1343").first
        second_product.wait_for(state="visible")
        move_pointer(page, second_product)
        operation = page.locator("#operation")
        move_pointer(page, operation)
        operation.select_option("gtin")
        value = page.locator("#change-value")
        move_pointer(page, value)
        value.fill("DEMO-GTIN-0011")
        set_caption(
            page,
            "BR-1343 · set a clearly synthetic GTIN value; still only a proposal.")
        analyze = page.locator("#analyze")
        move_pointer(page, analyze)
        wait_for_result(page, baseline_count=2, proposed_count=0, added=0, removed=2)
        scroll_to(page, "#comparison")
        set_caption(
            page,
            "2 → 0 model findings · the placeholder is not a validated GTIN.",
            hold_ms=2600)
        scroll_to(page, "#finding-diff")
        page.wait_for_timeout(2400)
        scroll_to(page, "#rollback-status")
        set_caption(
            page,
            "Both simulations rolled back. The source store is unchanged.",
            hold_ms=2600)
        page.wait_for_timeout(500)

        context.close()
        recording_path = Path(recording.path())

        # The cover is rendered from the revised source without touching any
        # previously generated or submitted thumbnail.
        cover = browser.new_page(viewport=VIEWPORT, device_scale_factor=1)
        cover.goto((ROOT / "thumbnail.html").as_uri(), wait_until="load")
        cover.wait_for_function(
            "document.querySelector('.right img').complete && "
            "document.querySelector('.right img').naturalWidth > 0")
        cover.screenshot(path=str(recording_dir / "thumbnail.png"))
        cover.close()
        browser.close()

    return recording_path


def build_music(path, seconds):
    # Reuse the repository's existing deterministic local score generator.
    spec = importlib.util.spec_from_file_location(
        "cascade_existing_video_build", ROOT / "video" / "build_video.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    module.build_score(path, seconds=seconds)


def build_video(webm, output, work_dir):
    details = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration",
         "-of", "default=noprint_wrappers=1:nokey=1", str(webm)],
        check=True, capture_output=True, text=True)
    duration = float(details.stdout.strip())
    music = work_dir / "candidate-score.wav"
    build_music(music, duration + 0.2)
    subprocess.run(
        ["ffmpeg", "-y", "-v", "error", "-i", str(webm), "-i", str(music),
         "-vf", "fps=30,format=yuv420p", "-map", "0:v:0", "-map", "1:a:0",
         "-t", f"{duration:.3f}", "-c:v", "libx264", "-crf", "19",
         "-preset", "fast", "-c:a", "aac", "-b:a", "160k",
         "-movflags", "+faststart", str(output)],
        check=True)


def stage_copy(source, destination):
    descriptor, name = tempfile.mkstemp(
        prefix=f".{destination.name}.", suffix=".tmp", dir=destination.parent)
    staged = Path(name)
    try:
        with os.fdopen(descriptor, "wb") as output, source.open("rb") as input_file:
            shutil.copyfileobj(input_file, output)
            output.flush()
            os.fsync(output.fileno())
    except Exception:
        staged.unlink(missing_ok=True)
        raise
    return staged


def main():
    for path in (VIDEO, THUMBNAIL):
        if path.exists():
            raise SystemExit(f"refusing to overwrite existing candidate: {path}")
    if not STORE.is_file():
        raise SystemExit(f"missing committed demo store: {STORE}")
    if not (ROOT / "thumb-graph.png").is_file():
        raise SystemExit("thumbnail.html needs the existing thumb-graph.png")
    if not TEMP_ROOT.is_dir():
        raise SystemExit(f"approved temporary directory is unavailable: {TEMP_ROOT}")

    before = source_hash()
    server = make_server(str(STORE), 0)
    server_thread = threading.Thread(target=server.serve_forever, daemon=True)
    server_thread.start()
    try:
        with tempfile.TemporaryDirectory(
                prefix="cascade-review-candidate-", dir=TEMP_ROOT) as tmp:
            work_dir = Path(tmp)
            recording_dir = work_dir / "recording"
            recording_dir.mkdir()
            webm = record_simulations(recording_dir, server.server_port)
            candidate = work_dir / "cascade-review-candidate.mp4"
            build_video(webm, candidate, work_dir)
            cover = recording_dir / "thumbnail.png"
            if source_hash() != before:
                raise RuntimeError("the demo store changed while recording")
            if not candidate.is_file() or not cover.is_file():
                raise RuntimeError("video or thumbnail candidate was not created")
            staged_outputs = []
            installed_outputs = []
            try:
                staged_outputs = [
                    (stage_copy(candidate, VIDEO), VIDEO),
                    (stage_copy(cover, THUMBNAIL), THUMBNAIL),
                ]
                for staged, destination in staged_outputs:
                    # Hard-link creation is atomic and refuses to overwrite an
                    # output if another run creates it after the initial check.
                    os.link(staged, destination)
                    installed_outputs.append(destination)
            except Exception:
                for destination in installed_outputs:
                    destination.unlink(missing_ok=True)
                raise
            finally:
                for staged, _ in staged_outputs:
                    staged.unlink(missing_ok=True)
    finally:
        server.shutdown()
        server.server_close()
        server_thread.join(timeout=2)

    print(f"Created local video candidate: {VIDEO}")
    print(f"Created local cover candidate: {THUMBNAIL}")
    print("No external pages or video accounts were changed.")


if __name__ == "__main__":
    main()
