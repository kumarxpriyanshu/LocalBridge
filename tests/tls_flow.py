"""Test a native helper with a disposable certificate and verified HTTPS."""
import http.client
import json
import os
from pathlib import Path
import ssl
import struct
import subprocess
import sys
import tempfile


def run():
    with tempfile.TemporaryDirectory() as temp:
        cert = Path(temp)/"cert.pem"
        key = Path(temp)/"key.pem"
        subprocess.run(["openssl", "req", "-x509", "-newkey", "rsa:2048", "-nodes",
                        "-keyout", str(key), "-out", str(cert), "-days", "1",
                        "-subj", "/CN=localhost", "-addext", "subjectAltName=IP:127.0.0.1"],
                       stderr=subprocess.DEVNULL, check=True)
        subprocess.run([sys.executable,"native/register.py","--profile-root",temp],check=True)
        manifest = json.loads((Path(temp)/"NativeMessagingHosts/org.localbridge.host.json").read_text())
        proc = subprocess.Popen([manifest["path"],manifest["allowed_origins"][0]],
            stdin=subprocess.PIPE, stdout=subprocess.PIPE, env=dict(os.environ,LOCALBRIDGE_IP="127.0.0.1",
            LOCALBRIDGE_DATA=temp, LOCALBRIDGE_CERT=str(cert), LOCALBRIDGE_KEY=str(key)))
        try:
            msg = b'{"command":"start"}'
            proc.stdin.write(struct.pack("=I",len(msg))+msg)
            proc.stdin.flush()
            size, = struct.unpack("=I",proc.stdout.read(4))
            result = json.loads(proc.stdout.read(size))
            assert result["tls"]
            conn = http.client.HTTPSConnection("127.0.0.1", result["port"], timeout=5,
                                              context=ssl.create_default_context(cafile=str(cert)))
            conn.request("GET","/api/host")
            auth = json.load(conn.getresponse())["key"]
            conn.request("POST","/api/code",headers={"X-Bridge":auth})
            assert json.load(conn.getresponse())["url"].startswith("https://127.0.0.1:")
            conn.close()
        finally:
            proc.stdin.close()
            assert proc.wait(timeout=10)==0
        print("HTTPS and pairing URL verified")


if __name__ == "__main__":
    run()
