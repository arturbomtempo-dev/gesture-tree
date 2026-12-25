"""Synthetic MediaPipe hands, so gestures can be tested without a camera.

A ``Script`` records what a hand does over time (rest, stroke, circle, twirl the index finger,
leave the frame) and can add the noise of a real tracker: landmark jitter, pose flicker and
dropped frames. ``together`` shows several hands at once.
"""

from __future__ import annotations

import math

import numpy as np

ASPECT = 4 / 3
FPS = 30


def hand(
    tip: tuple[float, float],
    direction: tuple[float, float] = (0.0, -1.0),
    pose: str = "point",
    scale: float = 1.0,
    bend: tuple[float, float] = (0.0, 0.0),
) -> np.ndarray:
    """21 landmarks in normalized image coordinates, index fingertip at ``tip``.

    ``pose`` is point, open, fist, pinch (the index fingertip bent onto the thumb tip, the other
    fingers up as in an OK sign), loose (the same pinch with the little finger curled) or grip (a
    fist with the thumb pressed on the index fingertip).

    ``scale`` shrinks the hand as if it were farther from the camera and ``bend`` moves the
    index fingertip (and its joints, less and less) by that offset in frame height units.
    """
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
    extended = {
        "point": {5},
        "open": {5, 9, 13, 17},
        "fist": set(),
        "pinch": {9, 13, 17},
        "loose": {9, 13},
        "grip": set(),
    }[pose]

    for mcp, offset in knuckles.items():
        base = wrist + d * (0.14 if mcp != 17 else 0.12) + n * offset

        if mcp in extended:
            chain = [base, base + d * 0.06, base + d * 0.1, base + d * 0.135]
        else:
            chain = [base, base + d * 0.04, base + d * 0.02, base - d * 0.01]

        points[mcp : mcp + 4] = chain

    if pose in ("pinch", "loose"):
        meet = wrist + d * 0.19 + n * 0.07
        points[6:9] = [wrist + d * 0.185 + n * 0.035, wrist + d * 0.2 + n * 0.06, meet]
        points[3:5] = [wrist + n * 0.1 + d * 0.13, meet + n * 0.004]

    if pose == "grip":
        points[4] = points[8] + n * 0.004

    points = tip_units + (points - tip_units) * scale
    offset = np.array(bend, float)

    for joint, share in ((6, 0.25), (7, 0.6), (8, 1.0)):
        points[joint] += offset * share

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

    def stroke(self, start: tuple[float, float], end: tuple[float, float], seconds: float, **kwargs) -> Script:
        steps = max(1, round(seconds * FPS))

        for i, t in self._frames(seconds):
            k = ease((i + 1) / steps)
            tip = (start[0] + (end[0] - start[0]) * k, start[1] + (end[1] - start[1]) * k)
            self.samples.append((t, hand(tip, **kwargs)))

        return self

    def circle(
        self,
        seconds: float,
        turns_per_second: float = 1.0,
        radius: float = 0.12,
        clockwise: bool = True,
        center: tuple[float, float] = (0.5, 0.5),
        poses: tuple[str, ...] = ("point",),
        wobble: float = 0.0,
        squash: float = 1.0,
    ) -> Script:
        """A circle drawn with the hand. ``wobble`` varies the speed along the way like a real
        person does and ``squash`` flattens it into an ellipse."""
        sign = 1 if clockwise else -1
        w = math.tau * turns_per_second

        for i, t in self._frames(seconds):
            s = i / FPS
            a = sign * (w * s + wobble * math.sin(w * s))
            tip = (center[0] + radius * math.cos(a) / ASPECT, center[1] + squash * radius * math.sin(a))
            self.samples.append((t, hand(tip, pose=poses[(i // 3) % len(poses)])))

        return self

    def twirl(
        self,
        seconds: float,
        turns_per_second: float = 2.0,
        radius: float = 0.025,
        clockwise: bool = True,
        at: tuple[float, float] = (0.5, 0.45),
        drift: tuple[float, float] = (0.0, 0.0),
        scale: float = 1.0,
        wobble: float = 0.0,
    ) -> Script:
        """The index finger draws a small circle around its knuckle while the hand barely moves."""
        sign = 1 if clockwise else -1
        w = math.tau * turns_per_second

        for i, t in self._frames(seconds):
            s = i / FPS
            a = sign * (w * s + wobble * math.sin(w * s))
            bend = (radius * scale * math.cos(a), radius * scale * math.sin(a))
            tip = (at[0] + drift[0] * s + bend[0] / ASPECT, at[1] + drift[1] * s + bend[1])
            base = (tip[0] - bend[0] / ASPECT, tip[1] - bend[1])
            self.samples.append((t, hand(base, scale=scale, bend=bend)))

        return self

    @staticmethod
    def circle_start(radius: float = 0.12, center: tuple[float, float] = (0.5, 0.5)) -> tuple[float, float]:
        return center[0] + radius / ASPECT, center[1]

    def lost(self, seconds: float) -> Script:
        for _, t in self._frames(seconds):
            self.samples.append((t, None))

        return self

    def real(
        self, jitter: float = 0.003, dropout: int = 0, seed: int = 7, shake: float = 0.0
    ) -> list[tuple[float, np.ndarray | None]]:
        """The samples as a real tracker would deliver them: jittery and with missing frames.

        ``jitter`` moves every landmark on its own, ``shake`` wobbles the whole hand slowly
        like a real tracker (and a real arm) does.
        """
        rng = np.random.default_rng(seed)
        drift = np.zeros(2)
        out = []

        for i, (t, landmarks) in enumerate(self.samples):
            drift = 0.8 * drift + rng.normal(scale=shake, size=2) if shake else drift

            if landmarks is None or (dropout and i % dropout == dropout - 1):
                out.append((t, None))
                continue

            noisy = landmarks.copy()
            noisy[:, :2] += drift + rng.normal(scale=jitter, size=(21, 2))
            out.append((t, noisy))

        return out


def together(*hands: list[tuple[float, np.ndarray | None]]) -> list[tuple[float, list[np.ndarray]]]:
    """Several hands seen at once, as the tracker lists them: every visible hand of each frame."""
    frames = []

    for samples in zip(*hands, strict=False):
        frames.append((samples[0][0], [landmarks for _, landmarks in samples if landmarks is not None]))

    return frames
