# LocalBridge LAN architecture

The Chrome extension starts the registered native helper through a Native Messaging port. The helper binds an available TCP port and runs Uvicorn until the extension stops it or Chrome closes the pipe. Manual startup remains available. The separate static website in site/ only provides setup instructions.

A single Uvicorn process hosts the FastAPI service and browser assets. Run one worker with proxy headers disabled. The host uses localhost. A guest opens a LAN link containing a random invitation in the URL fragment. The server never needs a cloud service during a transfer.

The laptop approves one guest. Both tabs poll for offers approximately every 900 ms. Each file requires recipient consent before the sender transmits bytes. The receiver can cancel an active upload. Downloads stream through the browser's normal download manager.

The sender computes SHA-256 incrementally before offering a file. The server checks sequential offsets and updates an incremental digest as it writes. At completion it compares hashes, then creates a hard link under an available filename. Existing files are never enumerated for the guest.

All credentials, offsets and file references live in memory. Expiry is checked on access. Disconnect removes incomplete files and invalidates future session access. Abrupt exits may leave partial files. A download already in progress may finish after disconnect.

## Remaining work

Trusted encrypted pairing and transport, restart-safe resume, bounded disk and request handling under load, platform packaging, and testing on physical phones are pending. Do not use this prototype for sensitive data.
