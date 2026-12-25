"""Opens the Christmas tree in a window: ``python3 main.py``.

On the first run it creates a virtual environment (.venv) and installs the
dependencies from requirements.txt automatically. If a newer version of the
project needs more packages, they are installed into the existing .venv.
"""

import importlib.util
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
VENV = ROOT / ".venv"
VENV_PY = VENV / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
MODULES = ("numpy", "pygame", "cv2", "mediapipe", *(("AVFoundation",) if sys.platform == "darwin" else ()))
RETRY_FLAG = "GESTURE_TREE_BOOTSTRAPPED"


def _deps_ok() -> bool:
    return all(importlib.util.find_spec(name) is not None for name in MODULES)


def _install(python: Path | str) -> None:
    subprocess.check_call([str(python), "-m", "pip", "install", "-q", "-r", str(ROOT / "requirements.txt")])


def _bootstrap() -> None:
    if os.environ.get(RETRY_FLAG):
        sys.exit("Dependencies are still missing. Run: .venv/bin/pip install -r requirements.txt")

    os.environ[RETRY_FLAG] = "1"

    if Path(sys.prefix).resolve() == VENV.resolve():
        print("Installing the new dependencies (this only happens once)...")
        _install(sys.executable)
        os.execv(sys.executable, [sys.executable, str(ROOT / "main.py"), *sys.argv[1:]])

    if not VENV_PY.exists():
        print("Setting up the environment for the first time (this only happens once)...")
        subprocess.check_call([sys.executable, "-m", "venv", str(VENV)])
        _install(VENV_PY)

    os.execv(str(VENV_PY), [str(VENV_PY), str(ROOT / "main.py"), *sys.argv[1:]])


if __name__ == "__main__":
    os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")

    if not _deps_ok():
        _bootstrap()

    sys.path.insert(0, str(ROOT))
    from xmas.app import main

    raise SystemExit(main())
