"""Exercise the registered executable and browser flows without the Chrome UI."""
import json
import os
from pathlib import Path
import struct
import subprocess
import sys
import tempfile
from urllib.request import urlopen

from browser_flow import check


def send(process, command):
    data=json.dumps({"command":command}).encode()
    process.stdin.write(struct.pack("=I",len(data))+data)
    process.stdin.flush()


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as temp:
        setup = [os.environ["LB_BUNDLE"]] if os.getenv("LB_BUNDLE") else [sys.executable,"native/register.py"]
        args=setup+["--profile-root",temp]
        subprocess.run(args,check=True)
        path=Path(temp)/"NativeMessagingHosts/org.localbridge.host.json"
        manifest=json.loads(path.read_text())
        host=manifest["path"]
        origin,=manifest["allowed_origins"]
        assert not subprocess.check_output([host,"chrome-extension://invalid/"],input=b"")
        proc=subprocess.Popen([host,origin],stdin=subprocess.PIPE,stdout=subprocess.PIPE,
            env=dict(os.environ,LOCALBRIDGE_IP="127.0.0.1",LOCALBRIDGE_DATA=temp))
        try:
            send(proc,"start")
            size,=struct.unpack("=I",proc.stdout.read(4))
            port=json.loads(proc.stdout.read(size))["port"]
            url=f"http://127.0.0.1:{port}"
            assert urlopen(url+"/health",timeout=3).status==200
            check(url)
            send(proc,"stop")
            assert proc.wait(timeout=8)==0
        finally:
            proc.stdin.close()
            proc.wait(timeout=8)
        subprocess.run(args+["--remove"],check=True)
        assert not path.exists()
        assert Path(host).exists() == bool(os.getenv("LB_BUNDLE"))
        print("Native startup, shutdown and removal verified")
