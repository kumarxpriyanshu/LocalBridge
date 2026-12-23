"""One Chrome native port owns one in-process LocalBridge server."""
import json
import os
from pathlib import Path
import socket
import struct
import sys
import threading
import time

ROOT = Path(__file__).resolve().parents[1]
ORIGIN = "chrome-extension://ejhegmngckhbaccbgndangdmdmlldhcm/"


def reply(payload):
    data = json.dumps(payload).encode()
    sys.stdout.buffer.write(struct.pack("=I", len(data)) + data)
    sys.stdout.buffer.flush()


def receive():
    header = sys.stdin.buffer.read(4)
    if len(header) != 4:
        return None
    size, = struct.unpack("=I", header)
    if not 0 < size <= 1024:
        return None
    data = sys.stdin.buffer.read(size)
    return json.loads(data) if len(data) == size else None


def main():
    if sys.argv[1:2] != [ORIGIN] or receive() != {"command": "start"}:
        return
    sys.path.insert(0, str(ROOT))
    import app
    import uvicorn
    with socket.socket() as sock:
        if os.name == "nt":
            sock.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
        sock.bind(("0.0.0.0", 0))
        port = sock.getsockname()[1]
        cert = os.getenv("LOCALBRIDGE_CERT")
        key = os.getenv("LOCALBRIDGE_KEY")
        if bool(cert) != bool(key):
            raise RuntimeError("Configure both LOCALBRIDGE_CERT and LOCALBRIDGE_KEY")
        config = uvicorn.Config(app.app, proxy_headers=False, access_log=False,
                                ssl_certfile=cert, ssl_keyfile=key,
                                log_level="error", timeout_graceful_shutdown=2)
        server = uvicorn.Server(config)
        thread = threading.Thread(target=server.run, kwargs={"sockets": [sock]}, daemon=True)
        thread.start()
        try:
            deadline = time.monotonic()+10
            while not server.started:
                if not thread.is_alive() or time.monotonic()>deadline:
                    raise RuntimeError("Startup failed")
                time.sleep(.03)
            reply({"port":port, "tls":bool(cert)})
            receive()  # Stop on explicit request, browser shutdown or closed pipe.
        finally:
            server.should_exit = True
            thread.join(4)
            if not thread.is_alive():
                app.reset()


if __name__ == "__main__":
    main()
