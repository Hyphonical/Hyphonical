"""Card.py — Render a single 1080p PNG from Profile.html."""

from __future__ import annotations

import functools
import http.server
import os
import socketserver
import threading
import urllib.parse
from pathlib import Path

from playwright.sync_api import sync_playwright

# ── Configuration ────────────────────────────────────────────────────────────
HTML_FILE = Path("Profile.html")
OUTPUT_PATH = Path("Profile.png")

WIDTH, HEIGHT = 2160, 1080


# ── Headless UI Capture ──────────────────────────────────────────────────────
def capture_png(html_path: Path, token: str, out_path: Path) -> None:
    directory = str(html_path.resolve().parent)
    handler = functools.partial(
        http.server.SimpleHTTPRequestHandler,
        directory=directory,
    )
    # Silence HTTP server logs
    handler.log_message = lambda *args, **kwargs: None  # type: ignore[method-assign]

    with socketserver.TCPServer(("127.0.0.1", 0), handler) as httpd:
        port = httpd.server_address[1]
        thread = threading.Thread(target=httpd.serve_forever, daemon=True)
        thread.start()

        query = urllib.parse.urlencode({"token": token} if token else {})
        url = f"http://127.0.0.1:{port}/{html_path.name}?{query}"

        with sync_playwright() as p:
            browser = p.chromium.launch()
            # 1600x800 CSS viewport * 1.35 scale = exact 2160x1080 native pixels
            page = browser.new_page(
                viewport={"width": 1600, "height": 800},
                device_scale_factor=WIDTH / 1600,
            )
            page.goto(url, wait_until="networkidle")
            page.wait_for_selector("[data-ready='true']", timeout=15_000)
            page.evaluate("document.fonts.ready")
            page.screenshot(path=str(out_path.resolve()))
            browser.close()

        httpd.shutdown()

    size_mb = out_path.stat().st_size / (1024 * 1024)
    print(f"Done: {out_path} ({WIDTH}x{HEIGHT}, {size_mb:.2f} MB)")


def main() -> None:
    if not HTML_FILE.exists():
        raise FileNotFoundError(f"Missing {HTML_FILE}")

    token = os.environ.get("GITHUB_TOKEN", "")
    capture_png(HTML_FILE, token, OUTPUT_PATH)


if __name__ == "__main__":
    main()
