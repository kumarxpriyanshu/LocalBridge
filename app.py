from __future__ import annotations

import hashlib
import io
import json
import os
import secrets
import socket
import time
import uuid
from pathlib import Path
from typing import Optional

import qrcode
from fastapi import FastAPI, Header, HTTPException, Request
from fastapi.responses import FileResponse, HTMLResponse
from pydantic import BaseModel, Field

ROOT = Path(__file__).resolve().parent
DATA_DIR = Path(os.environ.get("LOCALBRIDGE_DATA", str(Path.home() / "Downloads" / "LocalBridge"))).expanduser()
PARTS_DIR = DATA_DIR / ".parts"
DATA_DIR.mkdir(parents=True, exist_ok=True)
PARTS_DIR.mkdir(parents=True, exist_ok=True)
TOKEN_FILE = ROOT / ".access_token"
if TOKEN_FILE.exists():
    TOKEN = TOKEN_FILE.read_text().strip()
else:
    TOKEN = secrets.token_urlsafe(32)
    TOKEN_FILE.write_text(TOKEN)
    TOKEN_FILE.chmod(0o600)

CHUNK_SIZE = 1024 * 1024
MAX_FILE_SIZE = 2 * 1024 * 1024 * 1024
app = FastAPI(title="LocalBridge", version="0.3.0", docs_url=None, redoc_url=None)


class NewTransfer(BaseModel):
    filename: str = Field(min_length=1, max_length=240)
    size: int = Field(gt=0, le=MAX_FILE_SIZE)
    chunk_size: int = Field(default=CHUNK_SIZE, ge=65536, le=CHUNK_SIZE)


def require_token(token: Optional[str]) -> None:
    if not token or not secrets.compare_digest(token, TOKEN):
        raise HTTPException(401, "Missing or invalid access token. Scan the latest QR code.")


def safe_filename(value: str) -> str:
    name = Path(value.replace("\\\\", "/")).name
    name = "".join(c for c in name if c.isprintable() and c not in "/\\\\").strip().strip(".")
    if not name or name in {".", ".."}:
        raise HTTPException(400, "Invalid filename")
    return name[:180]


def transfer_path(transfer_id: str) -> Path:
    try:
        uuid.UUID(transfer_id)
    except ValueError:
        raise HTTPException(400, "Invalid transfer ID")
    return PARTS_DIR / f"{transfer_id}.json"


def load_transfer(transfer_id: str) -> dict:
    path = transfer_path(transfer_id)
    if not path.exists():
        raise HTTPException(404, "Transfer not found")
    return json.loads(path.read_text())


def save_transfer(transfer_id: str, data: dict) -> None:
    path = transfer_path(transfer_id)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(data))
    tmp.replace(path)


def lan_ips() -> list[str]:
    found: set[str] = set()
    try:
        sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        sock.connect(("192.0.2.1", 80))
        found.add(sock.getsockname()[0])
        sock.close()
    except OSError:
        pass
    try:
        for item in socket.getaddrinfo(socket.gethostname(), None, socket.AF_INET):
            ip = item[4][0]
            if not ip.startswith("127."):
                found.add(ip)
    except OSError:
        pass
    return sorted(found)


@app.get("/", response_class=HTMLResponse)
def home() -> str:
    return (ROOT / "index.html").read_text()


@app.get("/health")
def health() -> dict:
    return {"status": "ok", "version": "0.3.0"}


@app.get("/api/info")
def info() -> dict:
    return {"version": "0.3.0", "chunk_size": CHUNK_SIZE, "max_file_size": MAX_FILE_SIZE, "ips": lan_ips()}


@app.get("/api/pairing")
def pairing() -> dict:
    addresses = lan_ips()
    if not addresses:
        raise HTTPException(503, "No LAN address found. Connect the laptop to Wi-Fi or a phone hotspot.")
    url = f"http://{addresses[0]}:8000/?token={TOKEN}"
    image = qrcode.make(url)
    buffer = io.BytesIO()
    image.save(buffer, format="PNG")
    import base64
    return {"url": url, "token": TOKEN, "qr": "data:image/png;base64," + base64.b64encode(buffer.getvalue()).decode(), "ips": addresses}


@app.post("/api/transfers")
def create_transfer(body: NewTransfer, x_localbridge_token: Optional[str] = Header(default=None)) -> dict:
    require_token(x_localbridge_token)
    transfer_id = str(uuid.uuid4())
    total = (body.size + body.chunk_size - 1) // body.chunk_size
    metadata = {"id": transfer_id, "filename": safe_filename(body.filename), "size": body.size,
                "chunk_size": body.chunk_size, "total": total, "received": [], "created": time.time(),
                "status": "uploading"}
    (PARTS_DIR / transfer_id).mkdir(mode=0o700, exist_ok=True)
    save_transfer(transfer_id, metadata)
    return {"transfer_id": transfer_id, "total_chunks": total, "chunk_size": body.chunk_size}


@app.put("/api/transfers/{transfer_id}/chunks/{index}")
async def put_chunk(transfer_id: str, index: int, request: Request,
                    x_localbridge_token: Optional[str] = Header(default=None)) -> dict:
    require_token(x_localbridge_token)
    meta = load_transfer(transfer_id)
    if meta["status"] != "uploading":
        raise HTTPException(409, "Transfer is not accepting chunks")
    if index < 0 or index >= meta["total"]:
        raise HTTPException(400, "Invalid chunk index")
    expected = min(meta["chunk_size"], meta["size"] - index * meta["chunk_size"])
    data = await request.body()
    if len(data) != expected:
        raise HTTPException(400, f"Expected {expected} bytes, received {len(data)}")
    folder = PARTS_DIR / transfer_id
    temp = folder / f"{index}.tmp"
    temp.write_bytes(data)
    temp.replace(folder / f"{index}.bin")
    if index not in meta["received"]:
        meta["received"].append(index)
        meta["received"].sort()
        save_transfer(transfer_id, meta)
    return {"received": index, "received_count": len(meta["received"]), "total_chunks": meta["total"]}


@app.get("/api/transfers/{transfer_id}")
def transfer_status(transfer_id: str, x_localbridge_token: Optional[str] = Header(default=None)) -> dict:
    require_token(x_localbridge_token)
    meta = load_transfer(transfer_id)
    return {"transfer_id": transfer_id, "filename": meta["filename"], "size": meta["size"],
            "received": meta["received"], "total_chunks": meta["total"], "status": meta["status"]}


@app.post("/api/transfers/{transfer_id}/complete")
def complete_transfer(transfer_id: str, x_localbridge_token: Optional[str] = Header(default=None)) -> dict:
    require_token(x_localbridge_token)
    meta = load_transfer(transfer_id)
    if meta["status"] == "complete":
        return {"status": "complete", "filename": meta["saved_as"], "sha256": meta["sha256"]}
    if len(meta["received"]) != meta["total"]:
        raise HTTPException(409, "Some chunks are missing")
    folder = PARTS_DIR / transfer_id
    temp_output = folder / "assembled.tmp"
    digest = hashlib.sha256()
    with temp_output.open("wb") as output:
        for index in range(meta["total"]):
            part = folder / f"{index}.bin"
            if not part.exists():
                raise HTTPException(409, f"Chunk {index} is missing")
            block = part.read_bytes()
            digest.update(block)
            output.write(block)
    destination = DATA_DIR / meta["filename"]
    stem, suffix, count = destination.stem, destination.suffix, 1
    while destination.exists():
        destination = DATA_DIR / f"{stem} ({count}){suffix}"
        count += 1
    temp_output.replace(destination)
    meta.update(status="complete", saved_as=destination.name, sha256=digest.hexdigest(), completed=time.time())
    save_transfer(transfer_id, meta)
    for part in folder.glob("*.bin"):
        part.unlink(missing_ok=True)
    return {"status": "complete", "filename": destination.name, "sha256": digest.hexdigest()}


@app.get("/api/files")
def list_files(x_localbridge_token: Optional[str] = Header(default=None)) -> dict:
    require_token(x_localbridge_token)
    items = []
    for path in sorted(DATA_DIR.iterdir(), key=lambda p: p.stat().st_mtime, reverse=True):
        if path.is_file() and not path.name.startswith("."):
            stat = path.stat()
            items.append({"name": path.name, "size": stat.st_size, "modified": stat.st_mtime})
    return {"files": items}


@app.get("/api/files/{filename}")
def download_file(filename: str, x_localbridge_token: Optional[str] = Header(default=None)):
    require_token(x_localbridge_token)
    name = safe_filename(filename)
    path = (DATA_DIR / name).resolve()
    if path.parent != DATA_DIR.resolve() or not path.is_file():
        raise HTTPException(404, "File not found")
    return FileResponse(path, filename=path.name, media_type="application/octet-stream")
