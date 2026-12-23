# LocalBridge Chrome pilot

Install the extension and helper once on the laptop. The guest needs a browser on the same private hotspot. Use standard desktop Google Chrome, Python 3.11+ and an internet connection for dependency installation. Keep the project folder in a permanent location.

**Private alpha.** Use nonsensitive test files. HTTP is unencrypted. The helper listens on every IPv4 interface while active. Avoid public networks and port forwarding. Files stay in Downloads/LocalBridge. Local processes with loopback access can control the session.

## Register the helper from the project root

### Ubuntu

```bash
bash scripts/install.sh
.venv/bin/python native/register.py
```

For custom Chrome profiles add `--profile-root /absolute/path/to/user-data` to registration and removal. Use the directory containing Default.

### Windows PowerShell (experimental)

```powershell
py -3 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe native\register.py
```

This writes the per-user Chrome host registration under HKCU and creates launcher files in LocalAppData. Windows testing is pending.

## Chrome setup and use

1. Open `chrome://extensions`, enable Developer mode and choose **Load unpacked**. Select only the **extension** folder.
2. Verify ID `ejhegmngckhbaccbgndangdmdmlldhcm`. Pin LocalBridge from the Extensions menu.
3. Connect both devices to the same private network. Click **LocalBridge → Start sharing**. Keep the new tab open.
4. Scan the QR within two minutes and approve the guest on the laptop. Send and accept files. Tap **Download** to save a copy on the phone.
5. Click **Stop sharing** in the extension or close the sharing tab. Disconnect ends the guest session while leaving the server running.

The port is chosen automatically. If the wrong address appears, check VPN and network settings. If Chrome cannot find the helper, check the extension ID and registration path and restart Chrome. Moving the project requires recreating the venv and registration. Manual launch is documented in README.md.

To uninstall, stop sharing, repeat the registration command with `--remove` appended and remove the extension in Chrome. Completed files are preserved.

## Linux tests

Use Node.js and install Playwright into the project venv. The first test simulates Chrome events. The second runs the registered host directly. The last requires a full Chrome for Testing binary supporting extensions.

```bash
node tests/worker.test.cjs
CHROMIUM=/path/to/chromium .venv/bin/python tests/native_flow.py
CHROMIUM=/path/to/chrome-for-testing .venv/bin/python tests/extension_flow.py
```

Before distribution, test real toolbar clicks, camera scans, Chrome restart, shutdown and downloads on physical devices. Add authenticated encryption and signed installers. Package only extension/ for the Web Store. Align the Chrome Web Store ID with the helper allowlist, development public key and tests before releasing.
