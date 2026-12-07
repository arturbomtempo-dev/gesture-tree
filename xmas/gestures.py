"""Turns hand landmarks into gestures: drawing circles, swiping sideways, swiping or pointing down.

Landmarks follow the MediaPipe hand model (21 points, normalized to the camera frame,
already mirrored like a selfie). Internally every distance is measured in units of the
frame height, so circles stay round on a wide camera image.

Real hands are noisy: the detected pose flickers, fast moves blur and the tracker drops
frames. So circles only look at where the fingertip goes (any pose counts), strokes are
measured on the raw fingertip over a time window that survives short dropouts, and only
long gaps reset the state. A straight stroke is only a candidate until the hand stops or
leaves the frame: a swipe ends, while a circle keeps curving and cancels it.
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
    drop: bool = False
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

    def reach(i: int) -> float:
        return float(np.linalg.norm(points[i] - wrist))

    def extended(mcp: int, pip: int, tip: int) -> bool:
        return reach(tip) > 1.15 * reach(pip) and reach(tip) > 1.25 * reach(mcp)

    mcp, pip, tip = INDEX
    direction = points[tip] - points[mcp]
    direction = direction / max(1e-6, float(np.linalg.norm(direction)))

    if reach(tip) > 1.05 * reach(pip) and direction[1] > 0.55:
        return Pose.POINT_DOWN

    others = sum(extended(*finger) for finger in OTHER_FINGERS)

    if not extended(*INDEX):
        return Pose.FIST if others == 0 else Pose.NONE

    return Pose.OPEN if others >= 2 else Pose.POINT


def _wrap(angle: float) -> float:
    return (angle + math.pi) % math.tau - math.pi


def heading_turn(points: np.ndarray, segment: float) -> float:
    """How much the direction of travel turned along the path, ignoring moves shorter than ``segment``."""
    anchor, headings = points[0], []

    for point in points[1:]:
        move = point - anchor

        if move @ move >= segment * segment:
            headings.append(math.atan2(move[1], move[0]))
            anchor = point

    if len(headings) < 3:
        return 0.0

    unwrapped = np.unwrap(headings)

    return float(unwrapped[-1] - unwrapped[0])


@dataclass(frozen=True)
class Stroke:
    dx: float
    dy: float
    straightness: float


@dataclass
class Candidate:
    swipe: int
    drop: bool
    since: float
    peak: float


class GestureRecognizer:
    TRAIL_SECONDS = 1.0
    LOST_AFTER = 0.35

    MIN_RADIUS = 0.03
    MAX_RADIUS = 0.5
    MAX_RESIDUAL = 0.3
    MIN_ARC = 1.2
    RATE_WINDOW = 0.2
    MIN_STEP = 0.003
    CONSISTENCY = 0.7
    MAX_TURN_RATE = 25.0
    HEADING_SEGMENT = 0.015
    HEADING_SHARE = 0.6
    CIRCLING_SPEED = 1.2
    CIRCLING_ARC = 2.0

    SWIPE_WINDOW = 0.4
    SWIPE_DISTANCE = 0.2
    SWIPE_RATIO = 1.6
    SWIPE_SPEED = 0.9
    DROP_WINDOW = 0.7
    DROP_DISTANCE = 0.18
    DROP_RATIO = 1.4
    STRAIGHTNESS = 0.8
    STROKE_SETTLE = 0.15
    STOP_SPEED = 0.6
    STOP_FRACTION = 0.4
    STOP_WINDOW = 0.1
    CONFIRM_TIMEOUT = 0.4
    BLUR_CONFIRM = 0.12
    SWIPE_COOLDOWN = 0.5
    SWIPE_REVERSE_COOLDOWN = 0.9
    DROP_COOLDOWN = 1.0

    POINT_DOWN_HOLD = 0.15
    POINT_DOWN_RELEASE = 0.2

    def __init__(self, aspect: float = 4 / 3) -> None:
        self.aspect = aspect
        self.filter = OneEuroFilter()
        self.reset()

    def reset(self) -> None:
        self.filter.reset()
        self.trail: deque[tuple[float, np.ndarray]] = deque()
        self.strokes: deque[tuple[float, np.ndarray]] = deque()
        self.omega = 0.0
        self.arc = 0.0
        self.candidate: Candidate | None = None
        self.last_time: float | None = None
        self.last_seen = -math.inf
        self.tracked_since: float | None = None
        self.down_score = 0.0
        self.pointing_down = False
        self.last_swipe = (-math.inf, 0)
        self.last_drop = -math.inf

    def update(self, time: float, landmarks: np.ndarray | None) -> Gesture:
        dt = 0.0 if self.last_time is None else max(0.0, time - self.last_time)
        self.last_time = time

        if landmarks is None:
            self.omega *= math.exp(-dt / 0.25)
            swipe, drop = 0, False

            if self.candidate is not None and time - self.last_seen >= self.BLUR_CONFIRM:
                swipe, drop = self._confirm(time)

            if time - self.last_seen > self.LOST_AFTER:
                self._forget()

            return Gesture(time, omega=self.omega, swipe=swipe, drop=drop)

        self.last_seen = time
        self.tracked_since = self.tracked_since if self.tracked_since is not None else time

        points = landmarks[:, :2] * np.array([self.aspect, 1.0])
        pose = classify(points)
        tip = self.filter(time, points[INDEX[2]].astype(float))

        self._update_pointing_down(pose, dt)
        self._remember(self.strokes, time, tip.copy(), max(self.SWIPE_WINDOW, self.DROP_WINDOW))

        if self.pointing_down:
            self.trail.clear()
        else:
            self._remember(self.trail, time, tip, self.TRAIL_SECONDS)

        spin, rate = self._circle_step()

        if rate is not None:
            self.omega += (rate - self.omega) * (1.0 - math.exp(-dt / 0.08))
        else:
            self.omega *= math.exp(-dt / 0.25)

        swipe, drop = self._strokes(time)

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
            drop=drop,
            landmarks=landmarks,
        )

    @staticmethod
    def _remember(history: deque, time: float, point: np.ndarray, seconds: float) -> None:
        history.append((time, point))

        while history and time - history[0][0] > seconds:
            history.popleft()

    def _forget(self) -> None:
        self.filter.reset()
        self.trail.clear()
        self.strokes.clear()
        self.omega = 0.0
        self.arc = 0.0
        self.candidate = None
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

    def _circle_step(self) -> tuple[float, float | None]:
        self.arc = 0.0

        if len(self.trail) < 6 or self.trail[-1][0] - self.trail[0][0] < 0.25:
            return 0.0, None

        times = np.array([t for t, _ in self.trail])
        points = np.array([p for _, p in self.trail])
        fit = fit_circle(points)

        if fit is None:
            return 0.0, None

        center, radius, residual = fit
        error = np.abs(np.linalg.norm(points - center, axis=1) - radius)
        inliers = error <= max(2.5 * float(np.median(error)), 0.01)

        if not inliers.all() and inliers.sum() >= 6 and inliers[-2:].all():
            times, points = times[inliers], points[inliers]
            fit = fit_circle(points)

            if fit is None:
                return 0.0, None

            center, radius, residual = fit

        if not (self.MIN_RADIUS <= radius <= self.MAX_RADIUS) or residual > self.MAX_RESIDUAL * radius:
            return 0.0, None

        offsets = points - center
        angles = np.unwrap(np.arctan2(offsets[:, 1], offsets[:, 0]))
        moved = np.linalg.norm(np.diff(points, axis=0), axis=1) >= self.MIN_STEP
        turns = np.diff(angles)[moved]
        turn_rates = np.abs(turns) / np.maximum(np.diff(times)[moved], 1e-3)
        travel = float(np.abs(turns).sum())

        if travel <= 0 or abs(float(turns.sum())) < self.CONSISTENCY * travel or turn_rates.max() > self.MAX_TURN_RATE:
            return 0.0, None

        path_error = np.abs(np.linalg.norm(offsets[1:][moved], axis=1) - radius)

        if float(np.sqrt(np.mean(path_error**2))) > self.MAX_RESIDUAL * radius:
            return 0.0, None

        swept = float(turns.sum())
        heading = heading_turn(points, self.HEADING_SEGMENT)

        if heading * swept <= 0 or abs(heading) < self.HEADING_SHARE * abs(swept):
            return 0.0, None

        self.arc = abs(swept)

        if self.arc < self.MIN_ARC:
            return 0.0, None

        k = int(np.searchsorted(times, times[-1] - self.RATE_WINDOW))
        k = min(k, len(times) - 2)
        rate = float((angles[-1] - angles[k]) / max(1e-3, times[-1] - times[k]))
        step = _wrap(float(angles[-1] - angles[-2]))

        return (step if abs(step) < 1.5 else 0.0), rate

    def _stroke(self, time: float, window: float) -> Stroke | None:
        points = np.array([p for t, p in self.strokes if time - t <= window])

        if len(points) < 3:
            return None

        move = points[-1] - points[0]
        path = float(np.linalg.norm(np.diff(points, axis=0), axis=1).sum())

        if path <= 0:
            return None

        return Stroke(float(move[0]), float(move[1]), float(np.linalg.norm(move)) / path)

    def _speed(self, time: float) -> float:
        recent = [(t, p) for t, p in self.strokes if time - t <= self.STOP_WINDOW]

        if len(recent) < 2 or recent[-1][0] <= recent[0][0]:
            return math.inf

        return float(np.linalg.norm(recent[-1][1] - recent[0][1])) / (recent[-1][0] - recent[0][0])

    def _strokes(self, time: float) -> tuple[int, bool]:
        if self.pointing_down or self.tracked_since is None or time - self.tracked_since < self.STROKE_SETTLE:
            self.candidate = None
            return 0, False

        if self.arc > self.CIRCLING_ARC:
            self.candidate = None
            return 0, False

        if self.candidate is not None:
            speed = self._speed(time)

            if math.isfinite(speed):
                self.candidate.peak = max(self.candidate.peak, speed)

            if speed < min(self.STOP_SPEED, self.STOP_FRACTION * self.candidate.peak):
                return self._confirm(time)

            if time - self.candidate.since > self.CONFIRM_TIMEOUT:
                return self._confirm(time, still_straight=True)

            return 0, False

        swipe = self._stroke(time, self.SWIPE_WINDOW)

        if (
            swipe is not None
            and abs(swipe.dx) >= self.SWIPE_DISTANCE
            and abs(swipe.dx) >= self.SWIPE_RATIO * abs(swipe.dy)
            and swipe.straightness >= self.STRAIGHTNESS
            and self._speed(time) >= self.SWIPE_SPEED
        ):
            self.candidate = Candidate(1 if swipe.dx > 0 else -1, False, time, self._speed(time))
            return 0, False

        drop = self._stroke(time, self.DROP_WINDOW)

        if (
            drop is not None
            and drop.dy >= self.DROP_DISTANCE
            and drop.dy >= self.DROP_RATIO * abs(drop.dx)
            and drop.straightness >= self.STRAIGHTNESS
        ):
            speed = self._speed(time)
            self.candidate = Candidate(0, True, time, speed if math.isfinite(speed) else 0.0)

        return 0, False

    def _confirm(self, time: float, still_straight: bool = False) -> tuple[int, bool]:
        candidate, self.candidate = self.candidate, None

        if candidate is None:
            return 0, False

        if still_straight:
            window = time - candidate.since + (self.DROP_WINDOW if candidate.drop else self.SWIPE_WINDOW)
            stroke = self._stroke(time, window)

            if stroke is None or stroke.straightness < self.STRAIGHTNESS:
                return 0, False

        if candidate.drop:
            if time - self.last_drop < self.DROP_COOLDOWN:
                return 0, False

            self.last_drop = time
            self._clear_motion()
            return 0, True

        last_time, last_direction = self.last_swipe
        cooldown = self.SWIPE_COOLDOWN if candidate.swipe == last_direction else self.SWIPE_REVERSE_COOLDOWN

        if time - last_time < cooldown:
            return 0, False

        self.last_swipe = (time, candidate.swipe)
        self._clear_motion()

        return candidate.swipe, False

    def _clear_motion(self) -> None:
        self.candidate = None
        self.strokes.clear()
        self.trail.clear()
        self.omega = 0.0
