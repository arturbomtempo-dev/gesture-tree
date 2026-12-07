"""Opens the Christmas tree in a window: ``python3 main.py``.

On the first run it creates a virtual environment (.venv) and installs
the dependencies (pygame-ce and numpy) automatically.
"""

import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
VENV = ROOT / ".venv"
VENV_PY = VENV / ("Scripts/python.exe" if os.name == "nt" else "bin/python")


def _deps_ok() -> bool:
    try:
        import numpy
        import pygame
    except ImportError:
        return False
    return True


def _bootstrap() -> None:
    if Path(sys.prefix).resolve() == VENV.resolve():
        sys.exit("Missing dependencies in .venv. Run: .venv/bin/pip install -r requirements.txt")
    
    if not VENV_PY.exists():
        print("Setting up the environment for the first time (this only happens once)...")
        subprocess.check_call([sys.executable, "-m", "venv", str(VENV)])
        subprocess.check_call([str(VENV_PY), "-m", "pip", "install", "-q", "-r", str(ROOT / "requirements.txt")])
    
    os.execv(str(VENV_PY), [str(VENV_PY), str(ROOT / "main.py"), *sys.argv[1:]])


if __name__ == "__main__":
    os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")
    
    if not _deps_ok():
        _bootstrap()
    
    sys.path.insert(0, str(ROOT))
    from xmas.app import main

    raise SystemExit(main())
