import hashlib

import pytest
from fastapi.testclient import TestClient

import app


@pytest.fixture(autouse=True)
def isolated(tmp_path, monkeypatch):
    monkeypatch.setattr(app, "DATA", tmp_path)
    monkeypatch.setenv("LOCALBRIDGE_IP", "192.168.1.9")
    yield
    app.reset()


def clients():
    host = TestClient(app.app, base_url="http://localhost", client=("127.0.0.1",1234))
    guest = TestClient(app.app, base_url="http://192.168.1.9", client=("192.168.1.8",1234))
    host.headers["X-Bridge"] = host.get("/api/host").json()["key"]
    pin = host.post("/api/code").json()["url"].split("#join=")[1]
    header = {"X-Join": pin}
    guest.headers["X-Bridge"] = guest.post("/api/join", headers=header).json()["key"]
    assert guest.post("/api/join",headers=header).status_code == 403
    assert guest.post("/api/approve").status_code == 403
    assert guest.post("/api/download/absent").status_code == 409
    host.headers["X-Pair"] = guest.headers["X-Pair"] = host.get("/api/state").json()["pair_id"]
    host.post("/api/approve").raise_for_status()
    return host,guest


def test_host_only():
    remote = TestClient(app.app,base_url="http://localhost",client=("192.168.1.3",4567))
    assert remote.get("/health").status_code==200
    assert remote.get("/api/pairing").status_code==404
    assert remote.get("/api/host", headers={"X-Forwarded-For":"127.0.0.1"}).status_code==403
    assert remote.get("/api/state").status_code==401


def offer(sender,data,name="a.bin"):
    result = sender.post("/api/offers",json=dict(name=name,size=len(data),sha256=hashlib.sha256(data).hexdigest()))
    result.raise_for_status()
    return "/api/offers/"+result.json()["id"]


@pytest.mark.parametrize("reverse",[True,False])
def test_transfer(reverse):
    host,guest = clients()
    sender,receiver = (guest,host) if reverse else (host,guest)
    data = b"x"*app.CHUNK+b"tail"
    old = app.DATA/"a.bin"
    old.write_bytes(b"existing")
    url = offer(sender,data)
    assert sender.post(url+"/accept").status_code==403
    put = lambda: sender.put(url+"?offset=0",content=data[:app.CHUNK])
    assert put().status_code==409
    receiver.post(url+"/accept").raise_for_status()
    put().raise_for_status()
    assert put().status_code==409
    offset = sender.get("/api/state").json()["files"][0]["offset"]
    assert offset == app.CHUNK
    sender.put(url+f"?offset={offset}",content=data[offset:]).raise_for_status()
    assert old.read_bytes()==b"existing"
    download = url.replace("/api/offers","/download")
    receiver.post("/api"+download).raise_for_status()
    assert receiver.get(download).content==data
    host.post("/api/disconnect").raise_for_status()
    assert guest.get("/api/state").status_code==401
    assert receiver.get(download).status_code!=200


def test_decline_corruption_and_expiry():
    h,g=clients()
    url=offer(h,b"abc")
    g.post(url+"/decline").raise_for_status()
    assert h.put(url+"?offset=0",content=b"abc").status_code==409
    url=offer(g,b"abc")
    h.post(url+"/accept").raise_for_status()
    assert g.put(url+"?offset=0",content=b"xyz").status_code==422
    assert not list(app.DATA.iterdir())
    app.session["until"]=0
    assert g.get("/api/state").status_code==401


def test_modified_file_is_no_longer_shared():
    laptop, phone = clients()
    url = offer(laptop, b"abc")
    phone.post(url + "/accept").raise_for_status()
    laptop.put(url + "?offset=0", content=b"abc").raise_for_status()
    (app.DATA / "a.bin").write_bytes(b"new private contents")
    assert phone.get(url.replace("/api/offers", "/download")).status_code == 404


@pytest.mark.parametrize("name", ["CON.txt", "a:b", "file.", "foo ", "a?.txt"])
def test_portable_names(name):
    laptop, _ = clients()
    result = laptop.post("/api/offers", json={"name": name, "size": 0, "sha256": "0"*64})
    assert result.status_code == 400


def test_empty_file():
    laptop, phone = clients()
    url = offer(phone, b"")
    laptop.post(url + "/accept").raise_for_status()
    phone.put(url + "?offset=0", content=b"").raise_for_status()
    assert (app.DATA / "a.bin").read_bytes() == b""


def test_upload_write_failure(monkeypatch):
    laptop, phone = clients()
    url = offer(phone, b"test")
    laptop.post(url + "/accept").raise_for_status()
    def fail(*args):
        raise OSError("storage error")
    monkeypatch.setattr(app.os, "link", fail)
    assert phone.put(url + "?offset=0", content=b"test").status_code == 507
    assert not list(app.DATA.iterdir())
    assert laptop.get("/api/state").json()["files"][0]["status"] == "failed"


def test_download_ticket_is_single_use():
    laptop, phone = clients()
    url = offer(laptop, b"abc")
    phone.post(url + "/accept").raise_for_status()
    laptop.put(url + "?offset=0", content=b"abc").raise_for_status()
    path = url.replace("/api/offers", "/download")
    phone.post("/api"+path).raise_for_status()
    assert phone.cookies["lb_download"] != phone.headers.pop("X-Bridge")
    assert phone.get(path).content == b"abc"
    assert phone.get(path).status_code == 401


def test_secure_pairing_url():
    host = TestClient(app.app, base_url="https://127.0.0.1:9234", client=("127.0.0.1", 1234))
    host.headers["X-Bridge"] = host.get("/api/host").json()["key"]
    assert host.post("/api/code").json()["url"].startswith("https://192.168.1.9:9234/#join=")
