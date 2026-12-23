# LocalBridge 0.5.0-alpha

Exchange files between a laptop and one guest browser over a private hotspot or Wi-Fi. The laptop hosts the session and saves every completed file. The phone can send files or accept offers and tap Download.

**Private testing only.** By default HTTP exposes file contents and credentials to anyone able to intercept traffic. Use a trusted network and nonsensitive test data. Never expose this service to the internet or run it behind a proxy. Anyone with local access to the host service over loopback can control it.

## Chrome extension

See [portable pilot builds](docs/PILOT.md) for installation without a separate Python setup.

See [Chrome setup](docs/CHROME.md) for one-time registration on Ubuntu or Windows. After setup, click **Start sharing** in the extension. Chrome starts the server on an available port.

## Repository guide

| Path | Purpose |
| --- | --- |
| [extension](extension) | Chrome toolbar and background worker |
| [native](native) | Per-user registration and helper lifecycle |
| [app.py](app.py), [index.html](index.html), [client.js](client.js) | Local transfer API and browser interface |
| [site](site) | Setup page for new users. |
| [tests](tests) | API, worker, native host and browser checks |

## Manual Ubuntu setup

Stop older LocalBridge servers with Ctrl+C first. Install Git, Python 3.11+ and venv. From this checkout, run once with internet access

```bash
bash scripts/install.sh
```

For subsequent offline starts

```bash
bash scripts/start.sh
```

1. Open http://localhost:8000 on the laptop. Join the same network on your phone.
2. Scan the QR within two minutes. Check the guest IP and approve on the laptop. If the wrong device appears, reject it and generate a new QR.
3. Choose one or more files on either device and click **Send**. Accept each incoming offer on the other device.
4. For laptop → phone, keep the laptop tab open until **Saved on laptop** appears, then tap **Download** on the phone. For phone → laptop, find the completed file in `~/Downloads/LocalBridge`.
5. Disconnect to revoke future requests. Completed files stay on the laptop. Stop the server with Ctrl+C.

If the QR picks a VPN or another interface, check `hostname -I` and run `LOCALBRIDGE_IP=192.168.1.20 PORT=8001 bash scripts/start.sh` with your laptop's actual Wi-Fi address. Open localhost on the chosen port. Set `LOCALBRIDGE_DATA` to change storage.

## Limits

- One guest, one hour per approved session, 100 offers per session, 2 GiB per file. Use a local filesystem supporting hard links.
- Keep tabs active. On interruption, reconnect within the same session and reselect the original file if prompted. A server restart loses transfer state and may leave hidden .lb- partial files. Remove abandoned parts only after stopping the server.
- The sender and laptop compare SHA-256. The browser's Download action saves a separate copy. There is no automatic confirmation of the final phone save.
- This alpha replaces the previous API. Older clients and transfer manifests are incompatible. Files already on disk remain private to the laptop unless offered again.

## Tests

After Ubuntu setup, run `bash scripts/check.sh` with Node.js installed for API and JavaScript checks. See [Chrome tests](docs/CHROME.md#linux-tests) for the helper and extension workflows.

```bash
.venv/bin/python -m pytest -q tests/test_app.py
.venv/bin/python -m pip install playwright
.venv/bin/python -m playwright install chromium
.venv/bin/python tests/browser_flow.py
```

The browser test uses a temporary directory, loopback port 18765 and two isolated Chromium contexts. It follows the pairing URL programmatically. Camera scanning and Android download behavior still require physical testing.

See [Architecture](docs/ARCHITECTURE.md) and [Protocol](docs/PROTOCOL.md). The locally bundled [js-sha256 0.11.1](https://github.com/emn178/js-sha256) includes its [MIT license](build/js-sha256.LICENSE).
