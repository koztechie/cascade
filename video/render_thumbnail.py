#!/usr/bin/env python3
"""Render video/thumbnail-devpost.html to video/thumbnail-devpost.png — 1800x1200.

Devpost accepts 3:2; the thumbnail is a concept board (not a product
screenshot), so its numbers are the demo's own: one proposed discontinuation
gives two live-listing findings. Query-row counts deliberately do not appear.

Run from the repository root:  python3 video/render_thumbnail.py
Requires playwright + chromium (same toolchain as video/render_gif.py).
"""
import pathlib

from playwright.sync_api import sync_playwright

HERE = pathlib.Path(__file__).resolve().parent
REPO = HERE.parent
SRC = HERE / "thumbnail-devpost.html"
DST = HERE / "thumbnail-devpost.png"
W, H = 1800, 1200

with sync_playwright() as pw:
    browser = pw.chromium.launch(headless=True)
    page = browser.new_page(viewport={"width": W, "height": H},
                            device_scale_factor=1)
    page.goto(SRC.resolve().as_uri(), wait_until="load")
    page.wait_for_timeout(400)             # system stack: one paint is enough
    page.screenshot(path=str(DST))
    browser.close()

from PIL import Image                       # noqa: E402
with Image.open(DST) as im:
    assert im.size == (W, H), f"expected {W}x{H}, got {im.size}"
print(f"  OK  {DST.relative_to(REPO)}  {W}x{H}  {DST.stat().st_size // 1024} KB")
