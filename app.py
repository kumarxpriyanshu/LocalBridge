"""LocalBridge single-worker LAN prototype."""
import base64
import hashlib
import io
import os
from pathlib import Path
import secrets
import shutil
import socket
import ipaddress
import stat
from contextlib import suppress
from urllib.parse import quote
from fastapi.responses import StreamingResponse
import asyncio
import time

import qrcode
from fastapi import FastAPI, HTTPException, Request, Response
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

ROOT = Path(__file__).resolve().parent
DATA = Path(os.getenv("LOCALBRIDGE_DATA", "~/Downloads/LocalBridge")).expanduser()
DATA.mkdir(parents=True, exist_ok=True)
CHUNK = 1048576
VERSION = "0.5.0-alpha"
app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
host_key = secrets.token_urlsafe()
session = {}
files = {}


def require(condition, status=403, message="Access denied"):
    if not condition:
        raise HTTPException(status, message)


def discard(f):
    with suppress(OSError):
        f["part"].unlink(missing_ok=True)


def reset():
    for f in files.values():
        discard(f)
    files.clear()
    session.clear()


def expire():
    if session.get("until", 0) <= time.monotonic():
        reset()


def host(r):
    return (r.client.host in ("127.0.0.1", "::1")
            and r.url.hostname in ("localhost", "127.0.0.1", "::1"))


def role(r, key=None):
    expire()
    key = key or r.headers.get("X-Bridge", "")
    if host(r) and key == host_key:
        return "host"
    require(key and key == session.get("guest"), 401, "Scan a fresh code on the laptop")
    return "guest"


def connected(r, key=None):
    who = role(r, key)
    require(session.get("approved"), 409, "Waiting for laptop approval")
    return who


@app.middleware("http")
async def headers(request, call_next):
    if request.url.path == "/api/offers" and request.method == "POST":
        length = request.headers.get("content-length", "")
        if not length.isdecimal() or len(length)>5 or int(length)>4096:
            return Response(status_code=413)
    result = await call_next(request)
    result.headers["Cache-Control"] = "no-store"
    result.headers["X-Content-Type-Options"] = "nosniff"
    result.headers["Content-Security-Policy"] = "default-src 'self'; img-src 'self' data:; style-src 'self' 'unsafe-inline'; frame-ancestors 'none'; base-uri 'none'"
    return result


@app.get("/")
async def home():
    return FileResponse(ROOT / "index.html")


@app.get("/client.js")
async def client():
    return FileResponse(ROOT / "client.js")


@app.get("/sha256.js")
async def sha():
    return FileResponse(ROOT / "build/sha256.min.js")


@app.get("/health")
async def health():
    return {"status": "ok", "version": VERSION}


def address():
    candidate = os.getenv("LOCALBRIDGE_IP")
    if candidate:
        try:
            return str(ipaddress.IPv4Address(candidate))
        except ValueError:
            return ""
    import psutil
    addresses = [a.address for group in psutil.net_if_addrs().values() for a in group
                 if a.family == socket.AF_INET and ipaddress.ip_address(a.address).is_private
                 and not ipaddress.ip_address(a.address).is_loopback]
    with suppress(OSError), socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
        sock.connect(("192.0.2.1", 80))
        primary = sock.getsockname()[0]
        if primary in addresses:
            return primary
    return next(iter(addresses), "")


@app.get("/api/host")
async def bootstrap(request: Request):
    require(host(request))
    return {"key": host_key}


@app.post("/api/code")
async def code(request: Request):
    require(role(request) == "host" and not session.get("guest"))
    ip = address()
    require(ip, 503, "Connect to Wi-Fi or set LOCALBRIDGE_IP")
    pin = secrets.token_urlsafe()
    session.update(pin=pin, until=time.monotonic()+120)
    scheme = request.url.scheme
    port = request.url.port or (443 if scheme == "https" else 80)
    url = f"{scheme}://{ip}:{port}/#join={pin}"
    buf = io.BytesIO()
    qrcode.make(url).save(buf, format="PNG")
    return {"url": url, "image": base64.b64encode(buf.getvalue()).decode()}


@app.post("/api/join")
async def join(request: Request):
    expire()
    pin = request.headers.get("X-Join")
    require(pin and pin == session.get("pin"), 403, "Code expired or used. Generate another on the laptop.")
    session.pop("pin")
    session.update(pair_id=secrets.token_hex(12), guest=secrets.token_urlsafe(), ip=request.client.host,
                   until=time.monotonic()+120, approved=False)
    return {"key": session["guest"]}


@app.post("/api/approve")
async def approve(request: Request):
    require(role(request) == "host" and session.get("guest") and not session["approved"])
    require(request.headers.get("X-Pair")==session["pair_id"],409,"Pairing changed")
    session.update(approved=True, until=time.monotonic()+3600)
    return {}


@app.post("/api/disconnect")
async def disconnect(request: Request):
    role(request)
    reset()
    return {}


@app.get("/api/state")
async def state(request: Request):
    who = role(request)
    items = []
    if session.get("approved"):
        for uid, f in files.items():
            items.append(dict(id=uid, outgoing=f["sender"] == who,
                              **{k: f[k] for k in ("name","size","offset","status","sha256")}))
    return dict(pair_id=session.get("pair_id"),peer=session.get("ip"), approved=session.get("approved",False),
                hasCode="pin" in session, files=items)


class Offer(BaseModel):
    name: str = Field(min_length=1, max_length=180)
    size: int = Field(ge=0, le=2**31)
    sha256: str = Field(pattern="^[0-9a-f]{64}$")


@app.post("/api/offers")
async def offer(body: Offer, request: Request):
    who = connected(request)
    require(request.headers.get("X-Pair")==session["pair_id"],409,"Pairing changed")
    require(len(files)<100, 429, "Reconnect to start a new session")
    name = body.name
    require(name.isprintable() and not name.startswith(".") and "/" not in name
            and chr(92) not in name and len(name.encode()) <= 200, 400, "Rename the file")
    reserved = {"CON", "PRN", "AUX", "NUL", "CONIN$", "CONOUT$"}
    reserved.update(prefix+n for prefix in ("COM","LPT") for n in "0123456789¹²³")
    require(not any(c in name for c in '<>:"|?*') and not name.endswith((" ", "."))
            and name.split(".")[0].rstrip().upper() not in reserved, 400, "Rename the file")
    uid = secrets.token_hex(16)
    files[uid] = dict(**body.model_dump(), sender=who, offset=0, status="pending",
                      part=DATA / (".lb-"+uid), digest=hashlib.sha256())
    return {"id": uid}


def lookup(uid):
    require(uid in files, 404, "Unknown transfer")
    return files[uid]


@app.post("/api/offers/{uid}/{action}")
async def decide(uid: str, action: str, request: Request):
    who = connected(request)
    f = lookup(uid)
    require(f["status"] in ("pending", "sending"), 409)
    if action == "cancel":
        discard(f)
        f["status"] = "cancelled"
    else:
        require(who != f["sender"] and f["status"] == "pending")
        require(action in ("accept","decline"), 400)
        if action == "accept":
            reserved = sum(x["size"]-x["offset"] for x in files.values() if x["status"]=="sending")
            require(shutil.disk_usage(DATA).free > reserved+f["size"], 507, "Insufficient disk space")
            try:
                f["part"].touch(mode=0o600, exist_ok=False)
            except OSError:
                raise HTTPException(507, "Cannot write to the laptop's download folder")
            f["status"] = "sending"
        else:
            f["status"] = "declined"
    return {}


def identity(info):
    return info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns, info.st_ctime_ns


def publish(f):
    if f["digest"].hexdigest() != f["sha256"]:
        f["status"] = "corrupt"
        f["part"].unlink()
        raise HTTPException(422, "Checksum mismatch")
    target = DATA / f["name"]
    for n in range(10000):
        dest = target if not n else DATA / f"{target.stem} ({n}){target.suffix}"
        try:
            os.link(f["part"], dest)
        except FileExistsError:
            continue
        discard(f)
        # Windows path stats and handle stats can report different file IDs.
        with dest.open("rb") as saved:
            f.update(path=dest, name=dest.name, status="ready", version=identity(dest.lstat()),
                     handle_version=identity(os.fstat(saved.fileno())))
        return
    raise OSError("Too many duplicate filenames")


@app.put("/api/offers/{uid}")
async def upload(uid: str, offset: int, request: Request):
    who = connected(request)
    f = lookup(uid)
    require(who == f["sender"])
    expected = min(CHUNK, f["size"]-offset)
    require(0 <= offset <= f["size"] and request.headers.get("content-length")==str(expected), 400)
    data = bytearray()
    async for block in request.stream():
        require(len(data)+len(block)<=expected, 413)
        data.extend(block)
    # Recheck after the last await. State changes run on one event loop.
    require(connected(request)==who and lookup(uid) is f)
    require(f["status"]=="sending" and offset==f["offset"] and len(data)==expected, 409)
    try:
        with f["part"].open("r+b") as out:
            out.seek(offset)
            out.write(data)
        f["digest"].update(data)
        f["offset"] += expected
        if f["offset"] == f["size"]:
            publish(f)
    except OSError:
        f["status"] = "failed"
        discard(f)
        raise HTTPException(507, "Could not save the file. Check laptop storage and send again.")
    return {"offset": f["offset"], "status": f["status"]}


@app.post("/api/download/{uid}")
async def download_cookie(uid: str, request: Request, response: Response):
    who = connected(request)
    f = lookup(uid)
    require(f["status"] == "ready", 409)
    ticket = secrets.token_urlsafe()
    f.setdefault("tickets", {})[who] = (ticket, time.monotonic() + 60)
    response.set_cookie("lb_download", ticket, httponly=True, secure=request.url.scheme=="https",
                        samesite="strict", path=f"/download/{uid}", max_age=60)
    return {}


@app.get("/download/{uid}")
async def download(uid: str, request: Request):
    expire()
    f = lookup(uid)
    if request.headers.get("X-Bridge"):
        connected(request)
    else:
        ticket = request.cookies.get("lb_download")
        tickets = f.get("tickets", {})
        who = next((role for role, (value, until) in tickets.items()
                    if value == ticket and until > time.monotonic()), None)
        require(who is not None, 401, "Request a new download")
        del tickets[who]
    require(f["status"]=="ready",409)
    p = f["path"]
    # Only serve the exact file version approved for this session.
    try:
        info = p.lstat()
        require(stat.S_ISREG(info.st_mode) and identity(info) == f["version"], 404)
        source = p.open("rb")
    except OSError:
        raise HTTPException(404, "File unavailable")
    if identity(os.fstat(source.fileno())) != f["handle_version"]:
        source.close()
        raise HTTPException(404, "File changed")

    async def chunks():
        with source:
            while True:
                block = await asyncio.to_thread(source.read, 256 * 1024)
                if not block:
                    break
                if identity(os.fstat(source.fileno())) != f["handle_version"]:
                    break
                yield block

    return StreamingResponse(chunks(), media_type="application/octet-stream", headers={
        "Content-Length": str(f["size"]),
        "Content-Disposition": "attachment; filename*=UTF-8''" + quote(p.name, safe=""),
    })
