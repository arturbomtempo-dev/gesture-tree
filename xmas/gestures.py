"""Turns hand landmarks into gestures: drawing circles, swiping sideways, swiping or pointing down.

Landmarks follow the MediaPipe hand model (21 points, normalized to the camera frame,
already mirrored like a selfie). Internally every distance is measured in units of the
frame height, so circles stay round on a wide camera image.

Real hands are noisy: the detected pose flickers, fast moves blur and the tracker drops
frames. So circles only look at where the fingertip goes (any pose counts) and only long
gaps reset the state.

Swipes are judged as whole movements: from the moment the finger leaves rest until it stops
(or blurs out of the frame). Only a short, fast, straight movement is a swipe or a drop. A
circle never qualifies, however its speed changes along the way, because the movement bends
or runs on for too long, and any movement made while circling is ignored.
"""

from __future__ import annotations

import math
from collections import deque
from dataclasses import dataclass
from enum import Enum

import numpy as np

WRIST = 0
MIDDLE_KNUCKLE = 9
PALM = (0, 5, 9, 13, 17)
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


def headings(points: np.ndarray, segment: float) -> np.ndarray:
    """Directions of travel along the path, unwrapped, ignoring moves shorter than ``segment``."""
    anchor, out = points[0], []

    for point in points[1:]:
        move = point - anchor

        if move @ move >= segment * segment:
            out.append(math.atan2(move[1], move[0]))
            anchor = point

    return np.unwrap(out) if out else np.zeros(0)


def heading_turn(points: np.ndarray, segment: float) -> float:
    """How much the direction of travel turned along the path, ignoring moves shorter than ``segment``."""
    turned = headings(points, segment)

    return float(turned[-1] - turned[0]) if len(turned) >= 3 else 0.0


class CircleTracker:
    """Follows one 2D signal over time and measures how far it went around a circle.

    A circle must fit the recent path, be swept in one direction (only moving steps count),
    follow the fitted circle while it moves and turn its direction of travel along with the
    arc, and keep bending right now: a "rest, then a fast straight move" path can fit a small
    circle, but its latest stretch is straight. That rules out lines, jitter around a resting
    point and swipes that start from rest. A jump
    no finger can make between two frames (a tracking glitch, the hand changing shape) starts a
    fresh trail, so it cannot spoil the next second of circling.
    """

    TRAIL_SECONDS = 1.0
    MAX_RESIDUAL = 0.3
    RATE_WINDOW = 0.15
    CONSISTENCY = 0.7
    HEADING_SHARE = 0.6
    RECENT = 0.3
    RECENT_SHARE = 0.4
    REST_STEPS = 4
    MAIN_SHARE = 0.6

    def __init__(
        self,
        min_radius: float,
        max_radius: float,
        min_step: float,
        heading_segment: float,
        max_turn_rate: float,
        min_arc: float,
        max_speed: float,
    ) -> None:
        self.min_radius, self.max_radius = min_radius, max_radius
        self.min_arc = min_arc
        self.max_speed = max_speed
        self.min_step = min_step
        self.heading_segment = heading_segment
        self.max_turn_rate = max_turn_rate
        self.trail: deque[tuple[float, np.ndarray]] = deque()
        self.arc = 0.0

    def clear(self) -> None:
        self.trail.clear()
        self.arc = 0.0

    def update(self, time: float, point: np.ndarray) -> tuple[float, float | None]:
        """Adds a sample. Returns the angle swept since the last one and the angular speed, when circling."""
        if self.trail:
            last_time, last_point = self.trail[-1]
            jump = float(np.linalg.norm(point - last_point))

            if jump > self.max_speed * max(time - last_time, 1 / 30):
                self.trail.clear()

        self.trail.append((time, point))

        while self.trail and time - self.trail[0][0] > self.TRAIL_SECONDS:
            self.trail.popleft()

        self.arc = 0.0

        if len(self.trail) < 6 or self.trail[-1][0] - self.trail[0][0] < 0.2:
            return 0.0, None

        times, points = self._moving_part()

        if len(points) < 6 or times[-1] - times[0] < 0.2:
            return 0.0, None

        fit = fit_circle(points)

        if fit is None:
            return 0.0, None

        center, radius, residual = fit
        error = np.abs(np.linalg.norm(points - center, axis=1) - radius)
        inliers = error <= max(2.5 * float(np.median(error)), self.min_step * 3)

        if not inliers.all() and inliers.sum() >= 6 and inliers[-2:].all():
            times, points = times[inliers], points[inliers]
            fit = fit_circle(points)

            if fit is None:
                return 0.0, None

            center, radius, residual = fit

        if not (self.min_radius <= radius <= self.max_radius) or residual > self.MAX_RESIDUAL * radius:
            return 0.0, None

        offsets = points - center
        angles = np.unwrap(np.arctan2(offsets[:, 1], offsets[:, 0]))
        moved = np.linalg.norm(np.diff(points, axis=0), axis=1) >= self.min_step

        if moved.sum() < 4:
            return 0.0, None

        turns = np.diff(angles)[moved]
        turn_rates = np.abs(turns) / np.maximum(np.diff(times)[moved], 1e-3)
        travel = float(np.abs(turns).sum())

        if travel <= 0 or abs(float(turns.sum())) < self.CONSISTENCY * travel or turn_rates.max() > self.max_turn_rate:
            return 0.0, None

        path_error = np.abs(np.linalg.norm(offsets[1:][moved], axis=1) - radius)

        if float(np.sqrt(np.mean(path_error**2))) > self.MAX_RESIDUAL * radius:
            return 0.0, None

        swept = float(turns.sum())
        heading = heading_turn(points, min(self.heading_segment, 0.5 * radius))

        if heading * swept <= 0 or abs(heading) < self.HEADING_SHARE * abs(swept):
            return 0.0, None

        if not self._bending(times, points, angles, min(self.heading_segment, 0.5 * radius)):
            return 0.0, None

        if not self._curved_throughout(points, angles, moved):
            return 0.0, None

        self.arc = abs(swept)

        if self.arc < self.min_arc:
            return 0.0, None

        k = int(np.searchsorted(times, times[-1] - self.RATE_WINDOW))
        k = min(k, len(times) - 2)
        rate = float((angles[-1] - angles[k]) / max(1e-3, times[-1] - times[k]))
        step = _wrap(float(angles[-1] - angles[-2]))

        return (step if abs(step) < 1.5 else 0.0), rate

    def _curved_throughout(self, points: np.ndarray, angles: np.ndarray, moved: np.ndarray) -> bool:
        """Whether the stretch holding most of the distance travelled bends as much as it sweeps.
        On a circle it does. A rest followed by a straight move can sweep a wide angle around a
        nearby center while its long, fast part does not turn at all."""
        steps = np.diff(points, axis=0)
        lengths = np.linalg.norm(steps, axis=1)
        total = float(lengths[moved].sum())

        if total <= 0:
            return False

        share = np.cumsum(lengths[::-1])[::-1]
        start = int(np.nonzero(share >= self.MAIN_SHARE * total)[0][-1])
        tail = np.nonzero(moved[start:])[0] + start

        if len(tail) < 3:
            return False

        swept = float(angles[tail[-1] + 1] - angles[tail[0]])
        directions = np.unwrap(np.arctan2(steps[tail, 1], steps[tail, 0]))
        bend = float(directions[-1] - directions[0])

        return abs(swept) < 0.6 or (bend * swept > 0 and abs(bend) >= self.RECENT_SHARE * abs(swept))

    def _moving_part(self) -> tuple[np.ndarray, np.ndarray]:
        """The trail since the fingertip last rested, so the hand's stillness before a circle
        does not blur the start of it."""
        times = np.array([t for t, _ in self.trail])
        points = np.array([p for _, p in self.trail])
        still = np.linalg.norm(np.diff(points, axis=0), axis=1) < self.min_step
        run = 0

        for i in range(len(still) - 1, -1, -1):
            run = run + 1 if still[i] else 0

            if run >= self.REST_STEPS:
                start = i + self.REST_STEPS - 1

                return times[start:], points[start:]

        return times, points

    def _bending(self, times: np.ndarray, points: np.ndarray, angles: np.ndarray, segment: float) -> bool:
        """Whether the latest stretch of the path still turns along with the circle."""
        recent = times >= times[-1] - self.RECENT

        if recent.sum() < 3:
            return True

        turned = headings(points[recent], segment)

        if len(turned) < 3:
            steps = np.linalg.norm(np.diff(points[recent], axis=0), axis=1)

            return float(steps.max()) < 0.5 * float(steps.sum())

        swept = float(angles[-1] - angles[recent][0])
        bend = float(turned[-1] - turned[0])

        return bend * swept > 0 and abs(bend) >= self.RECENT_SHARE * abs(swept)


@dataclass
class Motion:
    """One movement of the fingertip, from leaving rest until it stops."""

    since: float
    points: list[tuple[float, np.ndarray]]
    peak: float
    spoiled: bool = False


class GestureRecognizer:
    """Two circle signals run side by side and the stronger one wins:

    * sweep: the fingertip in the camera frame, for circles drawn with the whole hand or arm;
    * twirl: the fingertip around the palm, in units of the hand size, for the small
      natural twirl of the index finger. It ignores where the hand is and how far it is from
      the camera, so a tiny twirl works as well as a big one.
    """

    LOST_AFTER = 0.35
    CIRCLING_SPEED = 1.2
    KEEP_SPEED = 0.6
    SMOOTHING = 0.12
    STOPPING = 0.05
    STILL_TIP = 0.15
    STILL_TWIRL = 0.6
    HOLD = 0.25
    CIRCLE_GUARD = 0.6
    CANCEL_TURN = 1.0
    GUARD_TURN = 3.0
    RUN_GAP = 0.2

    START_SPEED = 0.5
    STOP_SPEED = 0.6
    STOP_FRACTION = 0.35
    SPEED_WINDOW = 0.1
    ONSET = 0.15
    HISTORY = 0.6
    CURVE_SEGMENT = 0.04
    MAX_MOTION = 1.2
    STRAIGHTNESS = 0.8
    MAX_CURVE = 0.9
    SWIPE_DISTANCE = 0.22
    SWIPE_RATIO = 1.8
    SWIPE_SPEED = 1.3
    SWIPE_TIME = 0.7
    DROP_DISTANCE = 0.18
    DROP_RATIO = 1.4
    DROP_TIME = 1.1
    STROKE_SETTLE = 0.15
    BLUR_CONFIRM = 0.12
    SWIPE_COOLDOWN = 0.5
    SWIPE_REVERSE_COOLDOWN = 0.9
    DROP_COOLDOWN = 1.0

    POINT_DOWN_HOLD = 0.15
    POINT_DOWN_RELEASE = 0.2

    def __init__(self, aspect: float = 4 / 3) -> None:
        self.aspect = aspect
        self.filter = OneEuroFilter()
        self.twirl_filter = OneEuroFilter(min_cutoff=2.0, beta=3.0)
        self.sweep = CircleTracker(
            min_radius=0.025,
            max_radius=0.5,
            min_step=0.003,
            heading_segment=0.015,
            max_turn_rate=40.0,
            min_arc=1.2,
            max_speed=6.0,
        )
        self.twirl = CircleTracker(
            min_radius=0.08,
            max_radius=1.5,
            min_step=0.015,
            heading_segment=0.05,
            max_turn_rate=60.0,
            min_arc=1.2,
            max_speed=20.0,
        )
        self.reset()

    def reset(self) -> None:
        self.filter.reset()
        self.twirl_filter.reset()
        self.sweep.clear()
        self.twirl.clear()
        self.strokes: deque[tuple[float, np.ndarray]] = deque()
        self.hand_size: float | None = None
        self.omega = 0.0
        self.circling = False
        self.moving = False
        self.last_valid = -math.inf
        self.last_circle = -math.inf
        self.last_curve = -math.inf
        self.run_spin = 0.0
        self.motion: Motion | None = None
        self.last_time: float | None = None
        self.last_seen = -math.inf
        self.tracked_since: float | None = None
        self.down_score = 0.0
        self.pointing_down = False
        self.last_swipe = (-math.inf, 0)
        self.last_drop = -math.inf

    @property
    def trail(self) -> deque[tuple[float, np.ndarray]]:
        return self.sweep.trail

    @property
    def arc(self) -> float:
        return max(self.sweep.arc, self.twirl.arc)

    def update(self, time: float, landmarks: np.ndarray | None) -> Gesture:
        dt = 0.0 if self.last_time is None else max(0.0, time - self.last_time)
        self.last_time = time

        if landmarks is None:
            spin = self._coast(time, dt)
            self._follow(time, dt, None, self.moving)
            swipe, drop = 0, False

            if self.motion is not None and time - self.last_seen >= self.BLUR_CONFIRM:
                swipe, drop = self._finish()

            if time - self.last_seen > self.LOST_AFTER:
                self._forget()

            return Gesture(time, spin=spin, omega=self.omega, circling=self.circling, swipe=swipe, drop=drop)

        self.last_seen = time
        self.tracked_since = self.tracked_since if self.tracked_since is not None else time

        points = landmarks[:, :2] * np.array([self.aspect, 1.0])
        pose = classify(points)
        tip = self.filter(time, points[INDEX[2]].astype(float))

        self._update_pointing_down(pose, dt)
        self._remember(self.strokes, time, tip.copy(), self.HISTORY)

        if self.pointing_down:
            self.sweep.clear()
            self.twirl.clear()
            spin, rate = 0.0, None
        else:
            spin, rate = self._circle_step(time, points, tip)

        if rate is not None and abs(rate) >= self.CIRCLING_SPEED:
            self.last_curve = time
            self.run_spin += spin

            if abs(self.run_spin) >= self.GUARD_TURN:
                self.last_circle = time
        elif rate is None:
            spin = self._coast(time, dt)

        self.moving = self._moving(time)
        self._follow(time, dt, rate, self.moving)

        swipe, drop = self._strokes(time, tip)

        return Gesture(
            time=time,
            hand=True,
            pose=pose,
            cursor=(float(tip[0] / self.aspect), float(tip[1])),
            spin=spin,
            omega=self.omega,
            circling=self.circling,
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
        self.twirl_filter.reset()
        self.sweep.clear()
        self.twirl.clear()
        self.strokes.clear()
        self.hand_size = None
        self.omega = 0.0
        self.circling = False
        self.run_spin = 0.0
        self.motion = None
        self.tracked_since = None
        self.down_score = 0.0
        self.pointing_down = False

    def _moving(self, time: float) -> bool:
        """Whether the fingertip still moves, in the frame or around the palm."""
        tip = self._speed(time)
        recent = [(t, p) for t, p in self.twirl.trail if time - t <= self.SPEED_WINDOW]

        if len(recent) >= 2 and recent[-1][0] > recent[0][0]:
            twirl = float(np.linalg.norm(recent[-1][1] - recent[0][1])) / (recent[-1][0] - recent[0][0])
        else:
            twirl = 0.0

        return not tip <= self.STILL_TIP or twirl > self.STILL_TWIRL

    def _follow(self, time: float, dt: float, rate: float | None, moving: bool) -> None:
        """Smooths the angular speed. A circle in progress holds its speed through short
        detection gaps while the finger keeps moving, and needs a clear slowdown to end, so
        building neither stutters nor runs on after the finger stops."""
        if rate is not None:
            self.last_valid = time
            settle = self.SMOOTHING if moving else self.STOPPING
            self.omega += (rate - self.omega) * (1.0 - math.exp(-dt / settle))
        elif not (self.circling and moving and time - self.last_valid <= self.HOLD):
            self.omega *= math.exp(-dt / (0.15 if moving else self.STOPPING))

        if self.circling:
            self.circling = abs(self.omega) > self.KEEP_SPEED
        else:
            self.circling = rate is not None and abs(self.omega) > self.CIRCLING_SPEED

    def _coast(self, time: float, dt: float) -> float:
        """Bridges short gaps in a running circle (a rejected fit, a dropped frame) at the last speed."""
        if time - self.last_curve > self.RUN_GAP:
            self.run_spin = 0.0
            return 0.0

        if abs(self.run_spin) < self.CANCEL_TURN or self.pointing_down:
            return 0.0

        return self.omega * dt

    def _update_pointing_down(self, pose: Pose, dt: float) -> None:
        if pose == Pose.POINT_DOWN:
            self.down_score = min(1.0, self.down_score + dt / self.POINT_DOWN_HOLD)
        else:
            self.down_score = max(0.0, self.down_score - dt / self.POINT_DOWN_RELEASE)

        if self.down_score >= 1.0:
            self.pointing_down = True
        elif self.down_score <= 0.0:
            self.pointing_down = False

    def _circle_step(self, time: float, points: np.ndarray, tip: np.ndarray) -> tuple[float, float | None]:
        size = float(np.linalg.norm(points[MIDDLE_KNUCKLE] - points[WRIST]))
        self.hand_size = size if self.hand_size is None else self.hand_size + 0.1 * (size - self.hand_size)
        relative = (points[INDEX[2]] - points[list(PALM)].mean(axis=0)) / max(self.hand_size, 1e-3)
        twirl = self.twirl_filter(time, relative.astype(float))

        results = [self.sweep.update(time, tip), self.twirl.update(time, twirl)]
        valid = [(step, rate) for step, rate in results if rate is not None]

        if not valid:
            return 0.0, None

        return max(valid, key=lambda result: abs(result[1]))

    def _speed(self, time: float) -> float:
        recent = [(t, p) for t, p in self.strokes if time - t <= self.SPEED_WINDOW]

        if len(recent) < 2 or recent[-1][0] <= recent[0][0]:
            return math.nan

        return float(np.linalg.norm(recent[-1][1] - recent[0][1])) / (recent[-1][0] - recent[0][0])

    def _strokes(self, time: float, tip: np.ndarray) -> tuple[int, bool]:
        speed = self._speed(time)
        blocked = (
            self.pointing_down
            or self.tracked_since is None
            or time - self.tracked_since < self.STROKE_SETTLE
            or time - self.last_circle < self.CIRCLE_GUARD
            or abs(self.run_spin) >= self.CANCEL_TURN
        )

        if self.motion is None:
            if speed >= self.START_SPEED:
                history = list(self.strokes)
                first = next(i for i, (t, _) in enumerate(history) if time - t <= self.ONSET)
                onset = history[max(0, first - 1) :]
                self.motion = Motion(onset[0][0], onset, speed, blocked)

            return 0, False

        motion = self.motion
        motion.points.append((time, tip.copy()))
        motion.spoiled = motion.spoiled or blocked or time - motion.since > self.MAX_MOTION

        if not math.isfinite(speed):
            return 0, False

        motion.peak = max(motion.peak, speed)

        if speed < min(self.STOP_SPEED, self.STOP_FRACTION * motion.peak):
            return self._finish()

        return 0, False

    def _finish(self) -> tuple[int, bool]:
        """Classifies a movement that just ended: a swipe, a drop or nothing."""
        motion, self.motion = self.motion, None

        if motion is None or motion.spoiled or len(motion.points) < 3:
            return 0, False

        times = np.array([t for t, _ in motion.points])
        points = np.array([p for _, p in motion.points])
        dx, dy = (float(v) for v in points[-1] - points[0])
        path = float(np.linalg.norm(np.diff(points, axis=0), axis=1).sum())
        duration = float(times[-1] - times[0])

        if path <= 0 or math.hypot(dx, dy) < self.STRAIGHTNESS * path:
            return 0, False

        if abs(heading_turn(points, self.CURVE_SEGMENT)) > self.MAX_CURVE:
            return 0, False

        if (
            abs(dx) >= self.SWIPE_DISTANCE
            and abs(dx) >= self.SWIPE_RATIO * abs(dy)
            and motion.peak >= self.SWIPE_SPEED
            and duration <= self.SWIPE_TIME
        ):
            return self._accept(times[-1], swipe=1 if dx > 0 else -1)

        if dy >= self.DROP_DISTANCE and dy >= self.DROP_RATIO * abs(dx) and duration <= self.DROP_TIME:
            return self._accept(times[-1], drop=True)

        return 0, False

    def _accept(self, time: float, swipe: int = 0, drop: bool = False) -> tuple[int, bool]:
        if drop:
            if time - self.last_drop < self.DROP_COOLDOWN:
                return 0, False

            self.last_drop = time
            self._clear_motion()

            return 0, True

        last_time, last_direction = self.last_swipe
        cooldown = self.SWIPE_COOLDOWN if swipe == last_direction else self.SWIPE_REVERSE_COOLDOWN

        if time - last_time < cooldown:
            return 0, False

        self.last_swipe = (time, swipe)
        self._clear_motion()

        return swipe, False

    def _clear_motion(self) -> None:
        self.motion = None
        self.sweep.clear()
        self.twirl.clear()
        self.omega = 0.0
        self.circling = False
