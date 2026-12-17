# Architecture

## Current topology

The laptop is the temporary host and shared inbox. Both phone and laptop browsers are intended to access the same FastAPI service over the local network. Files are stored on the laptop; transfers are relayed through this host.

## Transfer flows

### Verified by developer report
- Phone browser -> laptop host: upload succeeds.

### Implemented in the current web client, but not yet verified end-to-end on physical devices
- Laptop browser -> laptop host: select a file in the laptop browser and upload it to the server.
- Phone browser -> laptop host: browse the shared inbox and download a stored file.
- Therefore the intended laptop -> phone workflow is two steps: laptop browser uploads to the host inbox; phone browser refreshes the inbox and downloads the file.

Do not claim that laptop -> phone has been tested until this sequence succeeds on the actual laptop and phone.

## Components
- FastAPI server: pairing, token authentication, upload sessions, chunk storage, assembly, file listing and downloads.
- Browser client: file picker, chunk uploader, resume metadata, shared inbox listing and download action.
- Storage: `~/Downloads/LocalBridge`; temporary chunks in `.parts/`.

## What this is not
- Not direct peer-to-peer transfer between phone and laptop.
- Not Wi-Fi Direct or Wi-Fi Aware.
- Not yet a universal cross-platform native application.
- Not yet a verified production-grade bidirectional product.

## Trust boundaries
The bearer token grants access to the inbox. Anyone who obtains the QR URL/token can access the service while it is running. Use only on a trusted private hotspot. Production design should add TLS, per-device credentials, expiry/revocation, quotas, audit logging and end-to-end encryption.
