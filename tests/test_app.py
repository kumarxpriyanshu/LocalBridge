import os
from pathlib import Path

os.environ["LOCALBRIDGE_DATA"] = "/tmp/localbridge-test-data"

from fastapi.testclient import TestClient
import app


def test_health():
    response = TestClient(app.app).get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_auth_required():
    response = TestClient(app.app).get("/api/files")
    assert response.status_code == 401


def test_bidirectional_shared_inbox_upload_and_download(tmp_path, monkeypatch):
    monkeypatch.setattr(app, "DATA_DIR", tmp_path)
    monkeypatch.setattr(app, "PARTS_DIR", tmp_path / ".parts")
    app.PARTS_DIR.mkdir(exist_ok=True)
    client = TestClient(app.app)
    headers = {"X-LocalBridge-Token": app.TOKEN}
    payload = b"LocalBridge test payload"
    created = client.post("/api/transfers", headers=headers,
                          json={"filename": "hello.txt", "size": len(payload), "chunk_size": 65536})
    assert created.status_code == 200
    transfer_id = created.json()["transfer_id"]
    uploaded = client.put(f"/api/transfers/{transfer_id}/chunks/0", headers=headers, content=payload)
    assert uploaded.status_code == 200
    completed = client.post(f"/api/transfers/{transfer_id}/complete", headers=headers)
    assert completed.status_code == 200
    listing = client.get("/api/files", headers=headers)
    assert listing.status_code == 200
    assert listing.json()["files"][0]["name"] == "hello.txt"
    downloaded = client.get("/api/files/hello.txt", headers=headers)
    assert downloaded.status_code == 200
    assert downloaded.content == payload
