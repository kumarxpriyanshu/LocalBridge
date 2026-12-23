"""Bundled entry point. Only Chrome's native messaging invocation starts sharing."""
import sys

from host import main
from register import register

if __name__ == "__main__":
    if sys.argv[1:2] and sys.argv[1].startswith("chrome-extension://"):
        main()
    else:
        register()
        if sys.stdin.isatty() and len(sys.argv) == 1:
            input("Ready. In chrome://extensions load the extension folder. Press Enter to close.")
