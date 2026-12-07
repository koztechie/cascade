#!/usr/bin/env python3
"""Regenerate video/viewer.gif from the committed viewer.html.

The old GIF dated 27 Nov showed a store state the repository no longer had and
had no builder, so it could not be reproduced or corrected. This script makes
the artifact a function of the product:

  1. read the node/edge counts out of viewer.html itself,
  2. open that exact file in headless Chromium, assert the rendered graph has
     the same counts (the capture cannot silently show other data),
  3. hold the full graph, click the focus node for real, hold the result,
  4. write video/viewer.gif and a current still for gallery replacement.

Requires: python3 -m playwright install chromium  (see requirements-assets.txt)

Run:  python3 video/render_gif.py
"""
import json
import pathlib
import re
import shutil
import subprocess
import sys
import time

from playwright.sync_api import sync_playwright

REPO = pathlib.Path(__file__).resolve().parent.parent
SRC = REPO / "viewer.html"
OUT_FRAMES = pathlib.Path("/tmp/opencode/gifframes")
GIF = REPO / "video" / "viewer.gif"
STILL = REPO / "video" / "viewer-current.png"
VIEWPORT = {"width": 1280, "height": 760}
FRAME_MS = 250          # matches the -delay 25 (1/100 s) used below
HOLD_FULL_S = 1.5
HOLD_FOCUS_S = 3.0


def die(msg):
    raise SystemExit(f"FATAL: {msg}")


def main():
    if not shutil.which("magick"):
        die("ImageMagick (`magick`) is required to assemble the GIF")

    html = SRC.read_text(encoding="utf-8")
    match = re.search(r"const G = (\{.*?\});", html, re.S)
    if not match:
        die("could not find the inline graph in viewer.html")
    graph = json.loads(match.group(1))
    want_nodes, want_edges = len(graph["nodes"]), len(graph["edges"])
    focus = next((n["id"] for n in graph["nodes"] if n.get("focus")), None)
    if not focus:
        die("no focus node in the graph data")

    shutil.rmtree(OUT_FRAMES, ignore_errors=True)
    OUT_FRAMES.mkdir(parents=True)

    captured = 0
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page(viewport=VIEWPORT, device_scale_factor=1)
        page.goto(SRC.resolve().as_uri(), wait_until="load")
        page.wait_for_function("typeof cy !== 'undefined' && cy.nodes().length > 0")
        page.wait_for_timeout(2000)          # let cose layout settle

        got = page.evaluate(
            "() => ({n: cy.nodes().length, e: cy.edges().length})")
        if (got["n"], got["e"]) != (want_nodes, want_edges):
            die(f"rendered graph {got['n']}/{got['e']} != source "
                f"{want_nodes}/{want_edges}")

        def snap():
            nonlocal captured
            page.screenshot(path=str(OUT_FRAMES / f"f{captured:04d}.png"))
            captured += 1

        end = time.time() + HOLD_FULL_S
        while time.time() < end:
            snap()
            page.wait_for_timeout(FRAME_MS)

        geo = page.evaluate(
            """(id) => {
                 const c = document.querySelector('canvas');
                 const r = c.getBoundingClientRect();
                 const rp = cy.getElementById(id).renderedPosition();
                 return {x: r.left + rp.x, y: r.top + rp.y};
               }""", focus)
        page.mouse.move(geo["x"], geo["y"])
        page.wait_for_timeout(300)
        page.mouse.click(geo["x"], geo["y"])
        page.wait_for_timeout(500)

        state = page.evaluate(
            """() => ({
                 title: document.getElementById('p-title').textContent,
                 shown: getComputedStyle(document.getElementById('panel')).display,
                 // cytoscape keeps classes out of the DOM — ask the graph
                 highlighted: cy.$('.highlight').length,
                 faded: cy.$('.faded').length,
               })""")
        if state["shown"] == "none" or not state["title"]:
            die(f"click did not open the panel: {state}")
        if state["highlighted"] == 0:
            die("click opened the panel but highlighted no neighbourhood")
        if state["faded"] == 0:
            die("click left the rest of the graph unfaded")

        still_taken = False
        end = time.time() + HOLD_FOCUS_S
        while time.time() < end:
            snap()
            if not still_taken:
                page.screenshot(path=str(STILL))
                still_taken = True
            page.wait_for_timeout(FRAME_MS)
        browser.close()

    frames = sorted(str(p) for p in OUT_FRAMES.glob("f*.png"))
    if len(frames) != captured:
        die(f"expected {captured} frames on disk, found {len(frames)}")
    subprocess.run(
        ["magick", "-delay", str(FRAME_MS // 10), "-loop", "0", *frames,
         "-layers", "Optimize", str(GIF)],
        check=True)
    size = GIF.stat().st_size
    print(f"nodes={want_nodes} edges={want_edges} frames={captured} "
          f"panel={state['title']!r} highlighted={state['highlighted']}")
    print(f"wrote {GIF.relative_to(REPO)} ({size / 1024:.0f} KiB)")
    print(f"wrote {STILL.relative_to(REPO)}")
    if size > 4 * 1024 * 1024:
        print("WARNING: GIF is over 4 MiB — consider fewer frames", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
