"""Webcam capture and hand landmark detection (MediaPipe Hand Landmarker) on a background thread.

The heavy imports, the model download and the camera itself all live in the worker thread,
so the window opens instantly and keeps running at full speed while the camera warms up.

OpenCV only knows cameras by number. On macOS it numbers them sorted by their unique id, so
an iPhone connected through Continuity Camera can easily take index 0. The device list is read
from AVFoundation in that same order, so the built-in camera can be picked by default.
"""

from __future__ import annotations

import contextlib
import os
import sys
import threading
import time
import urllib.request
from collections import deque
from dataclasses import dataclass
from enum import Enum
from pathlib import Path

import numpy as np

MODEL_URL = "https://storage.googleapis.com/mediapipe-models/hand_landmarker/hand_landmarker/float16/latest/hand_landmarker.task"
PREVIEW_WIDTH = 320
RETRY_SECONDS = 2.0

HAND_CHAINS = ((0, 1, 2, 3, 4), (0, 5, 6, 7, 8), (5, 9, 10, 11, 12), (9, 13, 14, 15, 16), (13, 17), (0, 17, 18, 19, 20))
CONNECTIONS = tuple(pair for chain in HAND_CHAINS for pair in zip(chain, chain[1:], strict=False))


def model_path() -> Path:
    cache = Path(os.environ.get("XDG_CACHE_HOME") or Path.home() / ".cache")

    return cache / "gesture-tree" / "hand_landmarker.task"


@contextlib.contextmanager
def quiet_stderr():
    """Silences native libraries that write straight to file descriptor 2."""
    sys.stderr.flush()
    saved = os.dup(2)
    devnull = os.open(os.devnull, os.O_WRONLY)
    os.dup2(devnull, 2)

    try:
        yield
    finally:
        os.dup2(saved, 2)
        os.close(saved)
        os.close(devnull)


class Status(Enum):
    STARTING = "starting"
    DOWNLOADING = "downloading"
    WAITING = "waiting"
    RUNNING = "running"
    FAILED = "failed"


@dataclass(frozen=True)
class CameraInfo:
    index: int
    name: str
    builtin: bool


def list_cameras() -> list[CameraInfo]:
    """Video devices in the order OpenCV numbers them. Empty when the names are unknown."""
    if sys.platform != "darwin":
        return []

    try:
        import AVFoundation as av
    except ImportError:
        return []

    builtin = av.AVCaptureDeviceTypeBuiltInWideAngleCamera
    external = getattr(av, "AVCaptureDeviceTypeExternal", None) or av.AVCaptureDeviceTypeExternalUnknown
    session = av.AVCaptureDeviceDiscoverySession.discoverySessionWithDeviceTypes_mediaType_position_(
        [builtin, external], av.AVMediaTypeVideo, av.AVCaptureDevicePositionUnspecified
    )
    devices = sorted(session.devices(), key=lambda device: str(device.uniqueID()))

    return [
        CameraInfo(index, str(device.localizedName()), device.deviceType() == builtin)
        for index, device in enumerate(devices)
    ]


def preferred_camera(cameras: list[CameraInfo]) -> int:
    return next((camera.index for camera in cameras if camera.builtin), 0)


@dataclass(frozen=True)
class HandSample:
    time: float
    landmarks: np.ndarray | None
    frame: np.ndarray


class HandTracker:
    def __init__(self, camera: int | None = None, width: int = 640, height: int = 480) -> None:
        self.requested = camera
        self.camera = camera if camera is not None else 0
        self.cameras: list[CameraInfo] = []
        self.size = (width, height)
        self.aspect = width / height
        self.status = Status.STARTING
        self.detail = "Starting the camera"
        self.progress = 0.0
        self._samples: deque[HandSample] = deque(maxlen=8)
        self._start = time.perf_counter()
        self._last_ms = -1
        self._lock = threading.Lock()
        self._stop = threading.Event()
        self._switch = threading.Event()
        self._thread = threading.Thread(target=self._run, name="hand-tracker", daemon=True)

    def start(self) -> HandTracker:
        self._thread.start()

        return self

    def stop(self) -> None:
        self._stop.set()
        self._thread.join(timeout=3.0)

    @property
    def camera_name(self) -> str:
        return next((c.name for c in self.cameras if c.index == self.camera), f"Camera {self.camera}")

    def next_camera(self) -> bool:
        if len(self.cameras) < 2:
            return False

        self.camera = (self.camera + 1) % len(self.cameras)
        self._switch.set()

        return True

    def drain(self) -> list[HandSample]:
        with self._lock:
            samples = list(self._samples)
            self._samples.clear()

        return samples

    def _set(self, status: Status, detail: str) -> None:
        self.status, self.detail = status, detail

    def _run(self) -> None:
        try:
            self._loop()
        except Exception as error:
            self._set(Status.FAILED, f"Hand tracking stopped: {error}")

    def _loop(self) -> None:
        path = self._ensure_model()

        if path is None:
            return

        with quiet_stderr():
            import cv2
            import mediapipe as mp
            from mediapipe.tasks.python import vision
            from mediapipe.tasks.python.core.base_options import BaseOptions

        self.cameras = list_cameras()

        if self.requested is None:
            self.camera = preferred_camera(self.cameras)

        options = vision.HandLandmarkerOptions(
            base_options=BaseOptions(model_asset_path=str(path)),
            running_mode=vision.RunningMode.VIDEO,
            num_hands=1,
            min_hand_detection_confidence=0.6,
            min_hand_presence_confidence=0.5,
            min_tracking_confidence=0.5,
        )

        with quiet_stderr():
            landmarker = vision.HandLandmarker.create_from_options(options)

        try:
            while not self._stop.is_set():
                capture = self._open_camera(cv2)

                if capture is None:
                    return

                try:
                    self._track(cv2, mp, capture, landmarker)
                finally:
                    capture.release()

                if self._switch.is_set():
                    self._switch.clear()
                    continue

                if not self._stop.is_set():
                    self._set(Status.WAITING, "The camera stopped sending frames. Is another app using it?")
                    self._stop.wait(RETRY_SECONDS)
        finally:
            with quiet_stderr():
                landmarker.close()

    def _ensure_model(self) -> Path | None:
        path = model_path()

        if path.exists() and path.stat().st_size > 1_000_000:
            return path

        self._set(Status.DOWNLOADING, "Downloading the hand tracking model")
        path.parent.mkdir(parents=True, exist_ok=True)
        partial = path.with_suffix(".part")

        try:
            with urllib.request.urlopen(MODEL_URL, timeout=30, context=_ssl_context()) as response:
                total = int(response.headers.get("Content-Length") or 0)
                done = 0

                with partial.open("wb") as out:
                    while chunk := response.read(1 << 16):
                        if self._stop.is_set():
                            return None

                        out.write(chunk)
                        done += len(chunk)
                        self.progress = done / total if total else 0.0
        except OSError as error:
            partial.unlink(missing_ok=True)
            self._set(Status.FAILED, f"Could not download the hand model ({error}). Check your internet connection.")
            return None

        partial.replace(path)

        return path

    def _open_camera(self, cv2):
        while not self._stop.is_set():
            self._set(Status.STARTING, "Starting the camera")

            backend = cv2.CAP_AVFOUNDATION if sys.platform == "darwin" else cv2.CAP_ANY

            with quiet_stderr():
                capture = cv2.VideoCapture(self.camera, backend)

            if capture.isOpened():
                capture.set(cv2.CAP_PROP_FRAME_WIDTH, self.size[0])
                capture.set(cv2.CAP_PROP_FRAME_HEIGHT, self.size[1])
                return capture

            capture.release()
            self._set(
                Status.WAITING,
                "Allow camera access for this terminal in System Settings > Privacy & Security > Camera",
            )
            self._stop.wait(RETRY_SECONDS)

        return None

    def _track(self, cv2, mp, capture, landmarker) -> None:
        failures = 0
        first = True

        while not self._stop.is_set() and not self._switch.is_set():
            ok, frame = capture.read()

            if not ok:
                failures += 1

                if failures > 90:
                    return

                time.sleep(0.01)
                continue

            failures = 0
            frame = cv2.flip(frame, 1)
            rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            height, width = rgb.shape[:2]
            now = time.perf_counter()
            self._last_ms = max(self._last_ms + 1, int((now - self._start) * 1000))
            image = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb)

            if first:
                with quiet_stderr():
                    result = landmarker.detect_for_video(image, self._last_ms)
                first = False
            else:
                result = landmarker.detect_for_video(image, self._last_ms)

            landmarks = None

            if result.hand_landmarks:
                landmarks = np.array([(p.x, p.y, p.z) for p in result.hand_landmarks[0]], np.float32)

            preview = cv2.resize(
                rgb, (PREVIEW_WIDTH, round(PREVIEW_WIDTH * height / width)), interpolation=cv2.INTER_AREA
            )

            self.aspect = width / height

            if self.status != Status.RUNNING:
                self._set(Status.RUNNING, "Tracking")

            with self._lock:
                self._samples.append(HandSample(now, landmarks, preview))


def _ssl_context():
    try:
        import ssl

        import certifi
    except ImportError:
        return None

    return ssl.create_default_context(cafile=certifi.where())
