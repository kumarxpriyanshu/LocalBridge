# Architecture

## Topology
The laptop is the temporary host and shared inbox. Both phone and laptop browsers access the same FastAPI service over the local network.

- Upload: browser -> HTTP chunk endpoints -> laptop temporary chunk store -> assembled file in shared inbox.
- Download: browser -> authenticated file endpoint -> browser download destination.
- Pairing: laptop generates a QR URL containing a random bearer token.

This architecture supports both user directions: phone uploads and laptop downloads; laptop uploads and phone downloads. The laptop is a relay/storage host, not a direct peer-to-peer socket between clients.

## Components
- FastAPI server: pairing, auth, upload sessions, chunk storage, assembly, downloads.
- Browser client: file picker, chunk loop, resume metadata, shared inbox listing.
- Storage: `~/Downloads/LocalBridge`; temporary parts in `.parts/`.

## Trust boundaries
The bearer token grants access to the inbox. Anyone who obtains the QR URL can access the service while it is running. Use only on a trusted private hotspot. Production design should add TLS, per-device credentials, expiry/revocation, quotas, audit logging and end-to-end encryption.
