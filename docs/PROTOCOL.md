# LocalBridge LAN Protocol (MVP)

All requests use HTTP on the laptop's LAN address, port 8000. Authenticated API requests use `X-LocalBridge-Token: <token>`. The download endpoint also accepts a query token because browsers cannot attach custom headers to ordinary download navigation; keep that URL private.

- `GET /api/info`: version, chunk size, LAN addresses.
- `GET /api/pairing`: QR data URL and pairing URL.
- `POST /api/transfers`: JSON `{filename,size,chunk_size}`; returns transfer ID and chunk count.
- `PUT /api/transfers/{id}/chunks/{index}`: raw chunk bytes.
- `GET /api/transfers/{id}`: received chunk indices for resume.
- `POST /api/transfers/{id}/complete`: assemble, calculate SHA-256, save.
- `GET /api/files`: authenticated shared inbox listing.
- `GET /api/files/{filename}?token=...`: download a stored file.

Chunk size defaults to 1 MiB. Maximum file size is 2 GiB. Server validates each chunk's expected byte length and computes SHA-256 over the assembled file.
