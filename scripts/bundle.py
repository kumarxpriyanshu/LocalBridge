"""Build a portable test folder for the current OS."""
import os
from pathlib import Path
import shutil
import subprocess
import sys

root = Path(__file__).resolve().parents[1]
os.chdir(root)
subprocess.run([sys.executable, "-m", "PyInstaller", "--noconfirm", "--onedir",
                "--workpath", "dist/temp", "--specpath", "dist",
                "--name", "LocalBridge", "--paths", str(root),
                "--add-data", str(root/"index.html")+":.",
                "--add-data", str(root/"client.js")+":.",
                "--add-data", str(root/"build/sha256.min.js")+":build",
                "--exclude-module", "playwright", "--exclude-module", "pytest",
                "--collect-submodules", "uvicorn", "native/launcher.py"], check=True)
target = root/"dist/LocalBridge"
shutil.copytree(root/"extension", target/"extension", dirs_exist_ok=True)
shutil.copy("LICENSE", target)
shutil.copy("build/js-sha256.LICENSE", target)
