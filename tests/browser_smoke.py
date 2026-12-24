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
                assert "547.65" in page.locator("#dailyNote").inner_text() and "181" in page.locator("#dailyNote").inner_text()
                page.click('#revision a')
                assert page.input_value('#repeatGroup') == 'Service'
                assert 'Public-generated calls' in page.locator('#differences tbody tr').first.inner_text()
                calls = page.locator('#differences tbody tr').filter(has_text='Public-generated calls')
                assert '89,905' in calls.inner_text() and '90,992' in calls.inner_text()
                assert '+1,087' in calls.inner_text()
                assert calls.locator('a').first.get_attribute('href').endswith('/91695#page=3')
                assert calls.locator('a').last.get_attribute('href').endswith('261202bopc1031.pdf#page=4')
                page.select_option('#repeatAgency','RCMP')
                assert '-412' in calls.inner_text()
                page.goto(page.locator('#shareRevisions').get_attribute('href'))
                page.reload()
                page.locator('#explore').wait_for()
                assert '-412' in calls.inner_text()
                assert page.input_value('#first') == 'Combined'
                page.click('#expand')
                assert page.locator('#rank button').count()==27
                page.select_option('#group','Traffic')
                page.select_option('#unit','percent')
                assert '52.3%' in page.locator('#rank button').first.inner_text()
                page.locator('#rank button').first.press('Enter')
                assert '61.3%' in page.locator('#split').inner_text()
                assert page.url.endswith('#detail')
                page.select_option('#basis','rate')
                assert '12.3' in page.inner_text('#placeBars')
                assert '42 vs 53' in page.inner_text('#conflict')
                page.reload()
                page.locator('#explore').wait_for()
                assert page.input_value('#basis')=='rate'
                assert page.input_value('#second')=='Tickets issued'
                assert page.locator("#value2").inner_text() == "11,557"
                page.locator("#chart button").filter(has_text="Jul–Dec 2025 report").click()
                assert page.locator("#value2").inner_text() == "6,827"
                page.reload()
                page.locator("#explore").wait_for()
                assert page.locator("#period").input_value() == "2025-H2"
                page.locator("#period").select_option("2025-H1")
                page.locator("#second").select_option("Public-generated calls")
                assert page.locator('#basis option[value=rate]').evaluate('option => option.disabled')
                assert page.locator("#value2").inner_text() == "89,905"
                page.locator("#first").select_option("RCMP")
                page.locator("#second").select_option("Online reports")
                assert page.locator("#value2").inner_text() == "422"
                assert page.locator("#districts tbody tr").count() == 6
                page.screenshot(path=str(screenshots / "desktop.png"), full_page=True)
                page.set_viewport_size({"width": 390, "height": 844})
                assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
                page.screenshot(path=str(screenshots / "mobile.png"), full_page=True)
                page.set_viewport_size({"width":320,"height":800})
                page.locator('.stories a').last.click()
                assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
                page.locator('.action').click()
                page.locator('#placeBars > div').first.wait_for()
                assert page.input_value('#basis')=='rate'
                assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
                page.goto(f"http://127.0.0.1:{server.server_port}/example-tool/")
                page.locator('a[href="./surrey/"]').click()
                page.locator("#app").wait_for()
                page.select_option("#period","2026-12-13~2026-12-24T07:26:39Z")
                assert "43 of 88" in page.inner_text("#victims")
                assert "48.9%" in page.inner_text("#share")
                assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
                page.select_option("#measure","repeat")
                page.select_option("#view","versions")
                page.locator("#plot button").filter(has_text="2024 · full year").last.click()
                assert page.locator("#strip").is_hidden()
                with page.expect_download() as dl:
                    page.click("#save")
                assert '2026-12-13' in dl.value.path().read_text()
                page.screenshot(path=str(screenshots/"surrey-mobile.png"))
                page.set_viewport_size({"width":1280,"height":940})
                page.select_option("#period","2026-12-13~2026-12-24T07:26:39Z")
                page.evaluate("scrollTo(0,0)")
                page.screenshot(path=str(screenshots/"surrey-desktop.png"))
                assert not errors, errors
                browser.close()
            print("Browser checks passed: project subpath, data, filters and mobile layout")
        finally:
            server.shutdown()


if __name__ == "__main__":
    main()
