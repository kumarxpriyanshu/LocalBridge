"""Register LocalBridge for the current user. Run with the project venv."""
import argparse
import json
import os
from pathlib import Path
import shlex
import sys

from host import ORIGIN, ROOT

NAME = "org.localbridge.host"


def register():
    parser = argparse.ArgumentParser()
    parser.add_argument("--remove", action="store_true")
    parser.add_argument("--profile-root", type=Path, help="Linux Chrome user-data directory")
    args = parser.parse_args()
    windows = sys.platform == "win32"
    if windows:
        import winreg
        location = Path(os.environ["LOCALAPPDATA"]) / "LocalBridge"
        registry = "Software\\Google\\Chrome\\NativeMessagingHosts\\" + NAME
    elif sys.platform.startswith("linux"):
        base = Path(os.environ.get("XDG_CONFIG_HOME", Path.home()/".config"))
        location = (args.profile_root or base/"google-chrome") / "NativeMessagingHosts"
    else:
        parser.error("Supported hosts are Ubuntu and Windows")
    location = location.absolute()
    manifest = location/(NAME+".json")
    launcher = location/(NAME+(".cmd" if windows else ".sh"))
    if args.remove:
        if windows:
            try:
                with winreg.OpenKey(winreg.HKEY_CURRENT_USER,registry) as key:
                    current = winreg.QueryValueEx(key,"")[0]
                if current == str(manifest):
                    winreg.DeleteKey(winreg.HKEY_CURRENT_USER,registry)
            except FileNotFoundError:
                pass
        manifest.unlink(missing_ok=True)
        launcher.unlink(missing_ok=True)
        return
    bundled = getattr(sys,"frozen",False)
    if not bundled and sys.prefix == sys.base_prefix:
        parser.error("Run with the project's .venv Python interpreter")
    location.mkdir(parents=True,exist_ok=True)
    python = sys.executable
    script = str(ROOT/"native"/"host.py")
    if bundled:
        command = None
    elif windows:
        if "%" in python+script:
            parser.error("Move the project to a path without percent signs")
        command = f'@echo off\n"{python}" -I "{script}" %*\n'
    else:
        command = f'#!/bin/sh\nexec {shlex.quote(python)} -I {shlex.quote(script)} "$@"\n'
    if command:
        launcher.write_text(command)
        launcher.chmod(0o700)
    manifest.write_text(json.dumps(dict(name=NAME, description="LocalBridge LAN helper",
        path=python if bundled else str(launcher), type="stdio", allowed_origins=[ORIGIN]),indent=2))
    if windows:
        with winreg.CreateKey(winreg.HKEY_CURRENT_USER, registry) as key:
            winreg.SetValueEx(key,"",0,winreg.REG_SZ,str(manifest))
    print("Registered",manifest)


if __name__ == "__main__":
    register()
