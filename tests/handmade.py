"""Synthetic MediaPipe hands, so gestures can be tested without a camera.

A ``Script`` records what a hand does over time (rest, stroke, circle, leave the frame) and
can add the noise of a real tracker: landmark jitter, pose flicker and dropped frames.
"""

from __future__ import annotations

import math

import numpy as np

ASPECT = 4 / 3
FPS = 30


def hand(tip: tuple[float, float], direction: tuple[float, float] = (0.0, -1.0), pose: str = "point") -> np.ndarray:
    """21 landmarks in normalized image coordinates, index fingertip at ``tip``."""
    d = np.array(direction, float)
    d /= np.linalg.norm(d)
    n = np.array([-d[1], d[0]])
    tip_units = np.array([tip[0] * ASPECT, tip[1]])
    wrist = tip_units - d * 0.275 - n * 0.03
    points = np.zeros((21, 2))
    points[0] = wrist

    for i, k in enumerate(range(1, 5)):
        points[k] = wrist + n * (0.05 + 0.02 * i) + d * (0.03 + 0.03 * i)

    knuckles = {5: 0.03, 9: 0.0, 13: -0.03, 17: -0.055}
    extended = {"point": {5}, "open": {5, 9, 13, 17}, "fist": set()}[pose]

    for mcp, offset in knuckles.items():
        base = wrist + d * (0.14 if mcp != 17 else 0.12) + n * offset

        if mcp in extended:
            chain = [base, base + d * 0.06, base + d * 0.1, base + d * 0.135]
        else:
            chain = [base, base + d * 0.04, base + d * 0.02, base - d * 0.01]

        points[mcp : mcp + 4] = chain

    out = np.zeros((21, 3), np.float32)
    out[:, 0] = points[:, 0] / ASPECT
    out[:, 1] = points[:, 1]

    return out


def ease(k: float) -> float:
    return 0.5 - 0.5 * math.cos(math.pi * min(1.0, max(0.0, k)))


class Script:
    def __init__(self) -> None:
        self.t = 0.0
        self.samples: list[tuple[float, np.ndarray | None]] = []

    def _frames(self, seconds: float):
        for i in range(max(1, round(seconds * FPS))):
            yield i, self.t + i / FPS

        self.t += max(1, round(seconds * FPS)) / FPS

    def still(self, at: tuple[float, float], seconds: float, **kwargs) -> Script:
        for _, t in self._frames(seconds):
            self.samples.append((t, hand(at, **kwargs)))

        return self

    def stroke(self, start: tuple[float, float], end: tuple[float, float], seconds: float) -> Script:
        steps = max(1, round(seconds * FPS))

        for i, t in self._frames(seconds):
            k = ease((i + 1) / steps)
            self.samples.append((t, hand((start[0] + (end[0] - start[0]) * k, start[1] + (end[1] - start[1]) * k))))

        return self

    def circle(
        self,
        seconds: float,
        turns_per_second: float = 1.0,
        radius: float = 0.12,
        clockwise: bool = True,
        center: tuple[float, float] = (0.5, 0.5),
        poses: tuple[str, ...] = ("point",),
    ) -> Script:
        sign = 1 if clockwise else -1

        for i, t in self._frames(seconds):
            a = sign * math.tau * turns_per_second * (i / FPS)
            tip = (center[0] + radius * math.cos(a) / ASPECT, center[1] + radius * math.sin(a))
            self.samples.append((t, hand(tip, pose=poses[(i // 3) % len(poses)])))

        return self

    @staticmethod
    def circle_start(radius: float = 0.12, center: tuple[float, float] = (0.5, 0.5)) -> tuple[float, float]:
        return center[0] + radius / ASPECT, center[1]

    def lost(self, seconds: float) -> Script:
        for _, t in self._frames(seconds):
            self.samples.append((t, None))

        return self

    def real(self, jitter: float = 0.003, dropout: int = 0, seed: int = 7) -> list[tuple[float, np.ndarray | None]]:
        """The samples as a real tracker would deliver them: jittery and with missing frames."""
        rng = np.random.default_rng(seed)
        out = []

        for i, (t, landmarks) in enumerate(self.samples):
            if landmarks is None or (dropout and i % dropout == dropout - 1):
                out.append((t, None))
                continue

            noisy = landmarks.copy()
            noisy[:, :2] += rng.normal(scale=jitter, size=(21, 2))
            out.append((t, noisy))

        return out
