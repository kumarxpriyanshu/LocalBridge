"""Chrome integration test with an isolated Chrome for Testing profile."""
import os
import io
import zxingcpp
from PIL import Image
from pathlib import Path
import subprocess
import sys
import tempfile
import time
from urllib.request import urlopen

from playwright.sync_api import sync_playwright

EXT = Path(__file__).resolve().parents[1]/"extension"
if os.getenv("LB_BUNDLE"):
    EXT = Path(os.environ["LB_BUNDLE"]).resolve().parent / "extension"
POPUP = "chrome-extension://ejhegmngckhbaccbgndangdmdmlldhcm/popup.html"


def run():
    with tempfile.TemporaryDirectory() as temp, sync_playwright() as pw:
        profile = Path(temp)/"profile"
        if os.name == "nt" and os.getenv("RUNNER_ENVIRONMENT") != "github-hosted":
            raise RuntimeError("Use a disposable GitHub Windows runner for registration")
        setup = [os.environ["LB_BUNDLE"]] if os.getenv("LB_BUNDLE") else [sys.executable, "native/register.py"]
        subprocess.run(setup+["--profile-root",str(profile)],check=True)
        if os.name == "nt":
            # Playwright ships Chromium, whose registry path differs from Chrome.
            subprocess.run(["reg", "copy", r"HKCU\Software\Google\Chrome\NativeMessagingHosts\org.localbridge.host",
                            r"HKCU\Software\Chromium\NativeMessagingHosts\org.localbridge.host", "/f"], check=True)
        context = pw.chromium.launch_persistent_context(
            str(profile),executable_path=os.environ["CHROMIUM"],headless=True,
            args=[f"--disable-extensions-except={EXT}",f"--load-extension={EXT}"],
            env=dict(os.environ,LOCALBRIDGE_DATA=temp,LOCALBRIDGE_IP="127.0.0.2"))
        try:
            panel=context.new_page()
            panel.goto(POPUP)
            with context.expect_page(timeout=12000) as opened:
                panel.click("#start", timeout=5000)
            laptop=opened.value
            laptop.set_default_timeout(6000)
            link=laptop.get_by_text("Copy pairing link").get_attribute("href")
            image = laptop.get_by_alt_text("Pairing QR code").screenshot()
            assert zxingcpp.read_barcode(Image.open(io.BytesIO(image))).text == link
            panel.close()
            guest=context.new_page()
            guest.set_default_timeout(8000)
            guest.goto(link)
            laptop.get_by_text("Approve device").click()
            for sender,receiver,name in [(guest,laptop,"phone.bin"),(laptop,guest,"laptop.bin")]:
                data=os.urandom(1048591)
                sender.set_input_files("#pick",dict(name=name,mimeType="application/octet-stream",buffer=data))
                sender.click("#offer")
                row=receiver.locator("article").filter(has_text=name)
                row.get_by_text("Accept",exact=True).click()
                with receiver.expect_download() as event:
                    row.get_by_text("Download",exact=True).click()
                assert event.value.path().read_bytes()==data
                print("Verified",name)
            panel=context.new_page()
            panel.goto(POPUP)
            url=laptop.url
            panel.click("#stop",timeout=5000)
            for _ in range(40):
                try:
                    urlopen(url+"health",timeout=.5).close()
                except OSError:
                    break
                time.sleep(.1)
            else:
                raise AssertionError("Still running")
            print("Server stopped")
            with context.expect_page(timeout=12000) as restarted:
                panel.click("#start",timeout=5000)
            tab = restarted.value
            assert tab.get_by_text("Copy pairing link").get_attribute("href",timeout=7000) != link
            tab.close()
            panel.get_by_text("Start sharing",exact=True).wait_for(timeout=5000)
            print("Restart and close verified")
        except Exception:
            if not panel.is_closed():
                print(panel.locator("body").inner_text(timeout=2000))
            raise
        finally:
            context.close()


if __name__ == "__main__":
    run()
