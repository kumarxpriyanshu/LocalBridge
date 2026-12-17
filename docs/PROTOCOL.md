# LocalBridge LAN Protocol (MVP)

All requests use HTTP on the laptop's LAN address, port 8000. Authenticated API requests use the `X-LocalBridge-Token: <token>` header.

- `GET /api/info`: version, chunk size and LAN addresses.
- `GET /api/pairing`: QR data URL, pairing URL and token for the local host UI.
- `POST /api/transfers`: JSON `{filename,size,chunk_size}`; creates an upload session.
- `PUT /api/transfers/{id}/chunks/{index}`: sends raw chunk bytes.
- `GET /api/transfers/{id}`: returns received chunk indices for resume.
- `POST /api/transfers/{id}/complete`: assembles chunks, calculates SHA-256 and saves the file.
- `GET /api/files`: authenticated shared inbox listing.
- `GET /api/files/{filename}`: authenticated file download; requires the token header.

## Transfer direction semantics

Both browser clients communicate with the laptop-hosted server. A laptop-to-phone transfer is not a direct push: upload the file from the laptop browser to the shared inbox, then download it from the phone browser. This workflow is implemented in the web interface but has not yet been validated end-to-end on physical devices.

Chunk size defaults to 1 MiB. Maximum file size is 2 GiB. The server validates expected chunk lengths and computes SHA-256 over the assembled file.
