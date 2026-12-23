"""Run with Playwright Chromium installed, from the repository root."""
import os
import tempfile
import subprocess
import sys
import time
from urllib.request import urlopen

from playwright.sync_api import sync_playwright


def check(url="http://localhost:18765"):
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=os.getenv("CHROMIUM"))
        laptop = browser.new_page()
        phone = browser.new_page(viewport={"width":390,"height":844},is_mobile=True)
        for page in (laptop, phone):
            page.set_default_timeout(9000)
            page.on("pageerror", lambda e: print(e))
        laptop.goto(url)
        phone.goto(laptop.get_by_text("Copy pairing link").get_attribute("href"))
        laptop.get_by_text("Approve device").click()
        for sender,receiver,name in [(phone,laptop,"phone.bin"),(laptop,phone,"laptop.bin")]:
            data = os.urandom(1048611)
            sender.set_input_files("#pick",dict(name=name,mimeType="application/octet-stream",buffer=data))
            sender.click("#offer")
            row = receiver.locator("article").filter(has_text=name)
            row.get_by_text("Accept",exact=True).click()
            with receiver.expect_download() as event:
                row.get_by_text("Download",exact=True).click()
            assert event.value.path().read_bytes()==data
            print(name,"verified")
        browser.close()


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as folder:
        server = subprocess.Popen([sys.executable,"-m","uvicorn","app:app","--host","127.0.0.1","--port","18765","--no-access-log","--no-proxy-headers"],
            env=dict(os.environ,LOCALBRIDGE_DATA=folder,LOCALBRIDGE_IP="127.0.0.1"))
        try:
            for _ in range(60):
                if server.poll() is not None:
                    raise RuntimeError("Server exited")
                try:
                    urlopen("http://127.0.0.1:18765/health").close()
                    break
                except OSError:
                    time.sleep(.1)
            check()
        finally:
            server.terminate()
            server.wait()
