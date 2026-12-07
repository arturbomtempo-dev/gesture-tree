"""Synthetic MediaPipe hands, so gestures can be tested without a camera."""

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


def circle(seconds: float, turns_per_second: float = 1.0, radius: float = 0.12, clockwise: bool = True):
    sign = 1 if clockwise else -1

    for i in range(int(seconds * FPS)):
        t = i / FPS
        a = sign * math.tau * turns_per_second * t
        yield t, hand((0.5 + radius * math.cos(a) / ASPECT, 0.5 + radius * math.sin(a)))


def line(start: tuple[float, float], end: tuple[float, float], seconds: float, t0: float = 0.0):
    steps = max(2, int(seconds * FPS))

    for i in range(steps + 1):
        k = i / steps
        yield t0 + k * seconds, hand((start[0] + (end[0] - start[0]) * k, start[1] + (end[1] - start[1]) * k))


def still(at: tuple[float, float], seconds: float, t0: float = 0.0, jitter: float = 0.0, seed: int = 1, **kwargs):
    rng = np.random.default_rng(seed)

    for i in range(int(seconds * FPS)):
        x, y = at + rng.normal(scale=jitter, size=2) if jitter else at
        yield t0 + i / FPS, hand((x, y), **kwargs)
