# LocalBridge

**Local-first, bidirectional file transfer over a shared Wi-Fi network or phone hotspot.**

LocalBridge runs a small HTTP server on your laptop. Any paired device on the same LAN can upload files to the laptop, and any paired device can download files from the shared transfer inbox. This provides both directions without cloud storage or internet access during transfer.

## Current release: 0.3.0 (LAN MVP)

### Features
- QR pairing URL with a random bearer token.
- Upload from phone **or** laptop browser to the LocalBridge host.
- Browse and download files from the shared inbox on either device.
- Chunked uploads, server-side SHA-256, safe filenames and duplicate-name protection.
- Resume an interrupted upload by reselecting the same file in the same browser.
- No browser Web Crypto dependency; SHA-256 is calculated by the server.

## Quick start (Ubuntu 24.04)

```bash
sudo apt update
sudo apt install -y python3 python3-venv
git clone https://github.com/kumarxpriyanshu/LocalBridge.git
cd LocalBridge
bash scripts/start.sh
```

Open `http://localhost:8000` on the laptop. Connect your phone to the same Wi-Fi/hotspot, scan the QR code shown on the laptop, then upload from either device. Files appear in the shared inbox and can be downloaded from the other device.

Default storage: `~/Downloads/LocalBridge`.

## Important distinction
This is a **LAN/hotspot relay architecture**, not Wi-Fi Direct or a native peer-to-peer transport. The laptop is the temporary host and storage relay. Internet access is not needed when both devices can reach the laptop over the local network.

## Security
- Use only on a trusted private Wi-Fi/hotspot.
- The MVP uses HTTP plus a bearer token. Do not port-forward or expose port 8000 to the public internet.
- The QR code contains the pairing token. Treat it like a password.
- Use HTTPS and stronger device/session management before production or untrusted-network use.

## Current limitations
- No native Android/iOS app, Wi-Fi Direct/Wi-Fi Aware, automatic transport switching, end-to-end encryption, or multi-user access control.
- Downloads are from the shared host inbox; the receiver chooses where the browser saves them.
- Upload resume requires reselecting the same unchanged file in the same browser profile.
- Default maximum file size is 2 GiB.

## Development
```bash
python3 -m venv .venv
. .venv/bin/activate
pip install -r requirements.txt
python -m pytest -q
```

See [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) and [docs/PROTOCOL.md](docs/PROTOCOL.md).
