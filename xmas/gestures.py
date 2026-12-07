"""Turns hand landmarks into gestures: drawing circles, pointing down and swiping sideways.

Landmarks follow the MediaPipe hand model (21 points, normalized to the camera frame,
already mirrored like a selfie). Internally every distance is measured in units of the
frame height, so circles stay round on a wide camera image.
"""

from __future__ import annotations

import math
from collections import deque
from dataclasses import dataclass
from enum import Enum

import numpy as np

WRIST = 0
INDEX = (5, 6, 8)
OTHER_FINGERS = ((9, 10, 12), (13, 14, 16), (17, 18, 20))


class Pose(Enum):
    NONE = "none"
    POINT = "point"
    POINT_DOWN = "point_down"
    OPEN = "open"
    FIST = "fist"


@dataclass(frozen=True)
class Gesture:
    time: float
    hand: bool = False
    pose: Pose = Pose.NONE
    cursor: tuple[float, float] | None = None
    spin: float = 0.0
    omega: float = 0.0
    circling: bool = False
    pointing_down: bool = False
    swipe: int = 0
    landmarks: np.ndarray | None = None


class OneEuroFilter:
    """Adaptive low-pass filter: steady when the finger rests, responsive when it moves."""

    def __init__(self, min_cutoff: float = 1.5, beta: float = 4.0, d_cutoff: float = 1.0) -> None:
        self.min_cutoff, self.beta, self.d_cutoff = min_cutoff, beta, d_cutoff
        self.reset()

    def reset(self) -> None:
        self.value: np.ndarray | None = None
        self.velocity = np.zeros(2)
        self.time = 0.0

    @staticmethod
    def _alpha(dt: float, cutoff: float) -> float:
        tau = 1.0 / (math.tau * cutoff)

        return 1.0 / (1.0 + tau / dt)

    def __call__(self, time: float, x: np.ndarray) -> np.ndarray:
        if self.value is None:
            self.value, self.time = x.astype(float), time
            return self.value

        dt = max(1e-3, time - self.time)
        self.time = time
        self.velocity = self.velocity + self._alpha(dt, self.d_cutoff) * ((x - self.value) / dt - self.velocity)
        cutoff = self.min_cutoff + self.beta * float(np.linalg.norm(self.velocity))
        self.value = self.value + self._alpha(dt, cutoff) * (x - self.value)

        return self.value


def fit_circle(points: np.ndarray) -> tuple[np.ndarray, float, float] | None:
    """Least squares circle through the points: center, radius and RMS distance to the circle."""
    mean = points.mean(axis=0)
    p = points - mean
    a = np.column_stack([p[:, 0], p[:, 1], np.ones(len(p))])
    b = -(p**2).sum(axis=1)
    (d, e, f), *_ = np.linalg.lstsq(a, b, rcond=None)
    center = np.array([-d / 2, -e / 2])
    r2 = float(center @ center - f)

    if r2 <= 0:
        return None

    radius = math.sqrt(r2)
    residual = float(np.sqrt(np.mean((np.linalg.norm(p - center, axis=1) - radius) ** 2)))

    return center + mean, radius, residual


def classify(points: np.ndarray) -> Pose:
    wrist = points[WRIST]

    def extended(mcp: int, pip: int, tip: int) -> bool:
        reach = np.linalg.norm(points[tip] - wrist)

        return reach > 1.15 * np.linalg.norm(points[pip] - wrist) and reach > 1.25 * np.linalg.norm(points[mcp] - wrist)

    others = sum(extended(*finger) for finger in OTHER_FINGERS)

    if not extended(*INDEX):
        return Pose.FIST if others == 0 else Pose.NONE

    if others >= 2:
        return Pose.OPEN

    direction = points[INDEX[2]] - points[INDEX[0]]
    direction = direction / max(1e-6, float(np.linalg.norm(direction)))

    return Pose.POINT_DOWN if direction[1] > 0.6 else Pose.POINT


def _wrap(angle: float) -> float:
    return (angle + math.pi) % math.tau - math.pi


class GestureRecognizer:
    TRAIL_SECONDS = 1.0
    LOST_AFTER = 0.25

    MIN_RADIUS = 0.035
    MAX_RADIUS = 0.5
    MAX_RESIDUAL = 0.22
    MIN_ARC = 1.0
    CIRCLING_SPEED = 1.5

    SWIPE_WINDOW = 0.25
    SWIPE_DISTANCE = 0.28
    SWIPE_STRAIGHTNESS = 0.92
    SWIPE_SETTLE = 0.3
    SWIPE_COOLDOWN = 0.6
    SWIPE_REVERSE_COOLDOWN = 1.1

    POINT_DOWN_HOLD = 0.2
    POINT_DOWN_RELEASE = 0.15

    def __init__(self, aspect: float = 4 / 3) -> None:
        self.aspect = aspect
        self.filter = OneEuroFilter()
        self.reset()

    def reset(self) -> None:
        self.filter.reset()
        self.trail: deque[tuple[float, np.ndarray]] = deque()
        self.omega = 0.0
        self.last_time: float | None = None
        self.last_seen = -math.inf
        self.tracked_since: float | None = None
        self.down_score = 0.0
        self.pointing_down = False
        self.last_swipe = (-math.inf, 0)

    def update(self, time: float, landmarks: np.ndarray | None) -> Gesture:
        dt = 0.0 if self.last_time is None else max(0.0, time - self.last_time)
        self.last_time = time

        if landmarks is None:
            if time - self.last_seen > self.LOST_AFTER:
                self._forget()

            return Gesture(time)

        self.last_seen = time
        self.tracked_since = self.tracked_since if self.tracked_since is not None else time

        points = landmarks[:, :2] * np.array([self.aspect, 1.0])
        pose = classify(points)
        tip = self.filter(time, points[INDEX[2]])
        drawing = pose in (Pose.POINT, Pose.OPEN)

        self._update_pointing_down(pose, dt)

        if drawing:
            self.trail.append((time, tip))

            while self.trail and time - self.trail[0][0] > self.TRAIL_SECONDS:
                self.trail.popleft()
        else:
            self.trail.clear()

        spin = self._circle_step() if drawing else 0.0

        if dt > 0:
            self.omega += (spin / dt - self.omega) * (1.0 - math.exp(-dt / 0.25))

        swipe = self._swipe(time) if drawing else 0

        return Gesture(
            time=time,
            hand=True,
            pose=pose,
            cursor=(float(tip[0] / self.aspect), float(tip[1])),
            spin=spin,
            omega=self.omega,
            circling=abs(self.omega) > self.CIRCLING_SPEED,
            pointing_down=self.pointing_down,
            swipe=swipe,
            landmarks=landmarks,
        )

    def _forget(self) -> None:
        self.filter.reset()
        self.trail.clear()
        self.omega = 0.0
        self.tracked_since = None
        self.down_score = 0.0
        self.pointing_down = False

    def _update_pointing_down(self, pose: Pose, dt: float) -> None:
        if pose == Pose.POINT_DOWN:
            self.down_score = min(1.0, self.down_score + dt / self.POINT_DOWN_HOLD)
        else:
            self.down_score = max(0.0, self.down_score - dt / self.POINT_DOWN_RELEASE)

        if self.down_score >= 1.0:
            self.pointing_down = True
        elif self.down_score <= 0.0:
            self.pointing_down = False

    def _circle_step(self) -> float:
        if len(self.trail) < 8 or self.trail[-1][0] - self.trail[0][0] < 0.3:
            return 0.0

        points = np.array([p for _, p in self.trail])
        fit = fit_circle(points)

        if fit is None:
            return 0.0

        center, radius, residual = fit

        if not (self.MIN_RADIUS <= radius <= self.MAX_RADIUS) or residual > self.MAX_RESIDUAL * radius:
            return 0.0

        offsets = points - center
        angles = np.unwrap(np.arctan2(offsets[:, 1], offsets[:, 0]))

        if abs(angles[-1] - angles[0]) < self.MIN_ARC:
            return 0.0

        step = _wrap(float(angles[-1] - angles[-2]))

        return step if abs(step) < 1.2 else 0.0

    def _swipe(self, time: float) -> int:
        if self.tracked_since is None or time - self.tracked_since < self.SWIPE_SETTLE:
            return 0

        if abs(self.omega) > self.CIRCLING_SPEED:
            return 0

        window = np.array([p for t, p in self.trail if time - t <= self.SWIPE_WINDOW])

        if len(window) < 3:
            return 0

        move = window[-1] - window[0]
        path = float(np.linalg.norm(np.diff(window, axis=0), axis=1).sum())
        dx, dy = float(move[0]), float(move[1])

        if abs(dx) < self.SWIPE_DISTANCE or abs(dx) < 2.0 * abs(dy):
            return 0

        if path <= 0 or math.hypot(dx, dy) / path < self.SWIPE_STRAIGHTNESS:
            return 0

        direction = 1 if dx > 0 else -1
        last_time, last_direction = self.last_swipe
        cooldown = self.SWIPE_COOLDOWN if direction == last_direction else self.SWIPE_REVERSE_COOLDOWN

        if time - last_time < cooldown:
            return 0

        self.last_swipe = (time, direction)
        self.trail.clear()

        return direction
