# LAN API 0.5 alpha

Each browser sends its own X-Bridge header. The host must also use a loopback address and localhost or a loopback Host header. All paths below are relative to /api except /download and /health.

- GET /health returns the version. GET /api/host initializes the laptop key.
- POST code returns a QR and URL valid for 120 seconds. POST join takes X-Join from the fragment and issues one pending guest key.
- GET state returns pair_id, peer, approval state and offers. POST approve requires the host key and X-Pair matching pair_id. POST disconnect clears the session.
- POST offers takes X-Pair and JSON fields name, size in bytes and lowercase hex sha256. It returns id.
- POST offers/{id}/accept or decline requires the recipient. Either side may POST offers/{id}/cancel before completion.
- PUT offers/{id}?offset=N takes raw bytes at the current offset. Send 1 MiB per request except the last. For an empty file send an empty body. Resume from the offset in state. A digest mismatch returns 422 and discards the partial file.
- POST download/{id} issues a single-use, 60-second HttpOnly SameSite=Strict cookie scoped to that file. GET /download/{id} streams a ready file in the current approved session. The API also accepts the corresponding X-Bridge credential.

Ready indicates that the laptop saved the file. It does not confirm the guest's browser saved a copy.
