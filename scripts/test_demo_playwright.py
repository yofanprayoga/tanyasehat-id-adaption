#!/usr/bin/env python3
"""Playwright demo test for TanyaSehat-ID (QC ronde 9, step 4).
Serves repo on 8901, opens demo/index.html, captures console log,
screenshots, and proves the example selector changes content.
"""
import json
import os
import subprocess
import sys
import time

from playwright.sync_api import sync_playwright

PORT = 8901
BASE = f"http://localhost:{PORT}/demo/index.html"
SHOT = "evaluation/demo_playwright_screenshot.png"
# Use the already-downloaded Chromium (rev 1248) instead of re-downloading
# the revision the fresh playwright package expects.
CHROME = os.path.expanduser(
    "~/.cache/ms-playwright/chromium-1248/chrome-linux64/chrome")


def snippet(t, n=80):
    t = " ".join(t.split())
    return t[:n] + ("..." if len(t) > n else "")


def main():
    srv = subprocess.Popen(
        [sys.executable, "-m", "http.server", str(PORT), "--directory", "."],
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    time.sleep(1.5)
    console = []
    pageerrors = []
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(executable_path=CHROME, args=["--no-sandbox"])
            page = browser.new_page()
            page.on("console", lambda m: console.append(f"{m.type}: {m.text}"))
            page.on("pageerror", lambda e: pageerrors.append(str(e)))
            failed = []
            page.on("response", lambda r: failed.append(f"{r.status} {r.url}") if r.status >= 400 else None)
            page.goto(BASE, wait_until="networkidle")
            page.wait_for_selector("#metrics table", timeout=10000)
            page.wait_for_selector("#q option", timeout=10000, state="attached")
            n_opt = page.locator("#q option").count()
            print(f"OPTIONS: {n_opt}")
            print(f"METRICS_TABLE_ROWS: {page.locator('#metrics table tr').count()}")

            def state():
                return {
                    "q": page.locator("#question").inner_text(),
                    "a": page.locator("#ansA").inner_text(),
                    "b": page.locator("#ansB").inner_text(),
                    "meta": page.locator("#meta").inner_text(),
                }

            s0 = state()
            print("EX0_QUESTION:", snippet(s0["q"]))
            print("EX0_META:", s0["meta"])
            print("EX0_ANSA:", snippet(s0["a"]))
            print("EX0_ANSB:", snippet(s0["b"]))

            page.select_option("#q", "1")
            page.wait_for_timeout(300)
            s1 = state()
            print("EX1_QUESTION:", snippet(s1["q"]))
            print("EX1_META:", s1["meta"])
            print("EX1_ANSA:", snippet(s1["a"]))
            print("EX1_ANSB:", snippet(s1["b"]))
            print("CHANGED_0_TO_1:", s1["q"] != s0["q"] and s1["a"] != s0["a"] and s1["b"] != s0["b"])

            page.select_option("#q", "7")
            page.wait_for_timeout(300)
            s7 = state()
            print("EX7_QUESTION:", snippet(s7["q"]))
            print("EX7_META:", s7["meta"])
            print("EX7_ANSA:", snippet(s7["a"]))
            print("EX7_ANSB:", snippet(s7["b"]))
            print("CHANGED_1_TO_7:", s7["q"] != s1["q"] and s7["a"] != s1["a"] and s7["b"] != s1["b"])

            page.screenshot(path=SHOT, full_page=True)
            print("SCREENSHOT:", SHOT)
            browser.close()
    finally:
        srv.terminate()
    print("CONSOLE_MESSAGES:", len(console))
    for c in console:
        print("  CONSOLE:", c)
    print("PAGE_ERRORS:", len(pageerrors))
    for e in pageerrors:
        print("  PAGEERROR:", e)
    print("FAILED_RESPONSES:", len(failed))
    for f in failed:
        print("  FAILED:", f)


if __name__ == "__main__":
    main()
