"""Exercise the built starter at a project subpath in Chromium."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import shutil
import tempfile
import threading
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]


class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


def main():
    screenshots = ROOT / "browser-checks"
    screenshots.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory() as temporary:
        shutil.copytree(ROOT / "dist", Path(temporary) / "example-tool")
        server = ThreadingHTTPServer(("127.0.0.1", 0), partial(QuietHandler, directory=temporary))
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            with sync_playwright() as p:
                browser = p.chromium.launch(executable_path=__import__("os").environ.get("CHROMIUM_PATH"))
                page = browser.new_page(viewport={"width": 1280, "height": 1000})
                errors = []
                page.on("pageerror", lambda error: errors.append(str(error)))
                page.goto(f"http://127.0.0.1:{server.server_port}/example-tool/")
                page.locator("#explore").wait_for()
                page.locator("#period").select_option("2026-H1")
                assert page.locator("#value2").inner_text() == "99,125"
                assert "89,905" in page.locator("#revision").inner_text()
                page.locator("#second").select_option("Tickets issued")
                assert page.locator("#value2").inner_text() == "11,557"
                page.locator("#chart button").filter(has_text="Jul–Dec 2025 report").click()
                assert page.locator("#value2").inner_text() == "6,827"
                page.reload()
                page.locator("#explore").wait_for()
                assert page.locator("#period").input_value() == "2025-H2"
                page.locator("#period").select_option("2025-H1")
                page.locator("#second").select_option("Public-generated calls")
                assert page.locator("#value2").inner_text() == "89,905"
                page.locator("#first").select_option("RCMP")
                page.locator("#second").select_option("Online reports")
                assert page.locator("#value2").inner_text() == "422"
                assert page.locator("#districts tbody tr").count() == 6
                page.screenshot(path=str(screenshots / "desktop.png"), full_page=True)
                page.set_viewport_size({"width": 390, "height": 844})
                assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
                page.screenshot(path=str(screenshots / "mobile.png"), full_page=True)
                assert not errors, errors
                browser.close()
            print("Browser checks passed: project subpath, data, filters and mobile layout")
        finally:
            server.shutdown()


if __name__ == "__main__":
    main()
