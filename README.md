# LocalBridge

**Local-network file transfer prototype using a laptop-hosted shared inbox.**

LocalBridge runs a FastAPI server on a laptop. A phone or the laptop's own browser can connect to that server over the same Wi-Fi network or phone hotspot. The server acts as a relay and temporary storage location; this is not direct peer-to-peer transport.

## Current status: 0.3.1 (prototype; not a verified bidirectional release)

### Verified
- Phone browser -> laptop host: file upload has been reported working in the developer's device test.
- QR pairing and token-authenticated API requests.
- Chunked upload and server-side SHA-256 calculation.

### Implemented in code, but not yet independently verified end-to-end
- Laptop browser -> laptop-hosted inbox: select a file in the laptop browser and upload it to the local server.
- Phone browser -> shared inbox: browse and download files stored on the laptop.
- Resume an interrupted upload by reselecting the same unchanged file in the same browser profile.

**Important:** Laptop-to-phone is a two-step relay workflow, not a direct "send from laptop to phone" connection: upload the file from the laptop browser to the host inbox, then refresh the phone's inbox and download it. Until this exact workflow is successfully tested on both devices, describe bidirectional transfer as *implemented but unverified*, not as a proven feature.

## Quick start (Ubuntu 24.04)

```bash
sudo apt update
sudo apt install -y python3 python3-venv
git clone https://github.com/kumarxpriyanshu/LocalBridge.git
cd LocalBridge
bash scripts/start.sh
```

Open `http://localhost:8000` on the laptop. Connect the phone to the same Wi-Fi/hotspot and scan the QR code. To test laptop -> phone, upload a small file from the laptop browser, then refresh the shared inbox on the phone and download it.

Default storage: `~/Downloads/LocalBridge`.

## Architecture
This is a LAN/hotspot relay architecture, not Wi-Fi Direct or a native peer-to-peer transport. The laptop is the temporary host and storage relay. Internet access is not needed when both devices can reach the laptop over the local network.

## Security
- Use only on a trusted private Wi-Fi/hotspot.
- The MVP uses HTTP plus a bearer token. Do not port-forward or expose port 8000 to the public internet.
- The QR code contains the pairing token. Treat it like a password.
- Use HTTPS and stronger device/session management before production or untrusted-network use.

## Limitations
- No native Android/iOS app, Wi-Fi Direct/Wi-Fi Aware, automatic transport switching, end-to-end encryption, or multi-user access control.
- No verified independent device-to-device transfer; all files pass through the laptop host.
- Upload resume requires reselecting the same unchanged file in the same browser profile.
- Default maximum file size is 2 GiB.
- Laptop-to-phone workflow has not yet been validated on physical devices.

## Development

```bash
python3 -m venv .venv
. .venv/bin/activate
pip install -r requirements.txt
python -m pytest -q
```

See [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) and [docs/PROTOCOL.md](docs/PROTOCOL.md).
