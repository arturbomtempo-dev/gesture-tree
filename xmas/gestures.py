"""Turns hand landmarks into gestures: opening the hand, twirling the index finger, pinching the
thumb and index finger together, pointing or moving the finger down, spreading both open hands apart or together, and
moving a closed hand up or down.

Landmarks follow the MediaPipe hand model (21 points per hand, normalized to the camera frame,
already mirrored like a selfie). Internally every distance is measured in units of the frame
height, so shapes stay true on a wide camera image.

Up to two hands are followed, each with its own identity and its own recognizer, so one hand
can twirl while the other rests or comes and goes without disturbing it.

A real finger twirl does not draw a circle on camera: the fingertip goes towards and away from
the lens half of the time, so the camera sees flat, uneven loops. Rotation is therefore
measured around the center of the fingertip's own recent motion, after stretching that motion
back into a round shape. Loops of any shape count, while straight moves, waves and a resting
hand do not, and only a hand that points its index finger can twirl.

Opening the hand is a single moment: the hand turns open (or shows up open) and holds still
for a breath. It fires once and fires again only after the hand closed in between, so a hand
that simply stays open, or waves, never repeats it.

Pinching the tips of the thumb and index finger together, the other fingers up as in an OK
sign, is a single moment too: it fires as soon as the fingertips meet, and again only after they
parted. The fingers left up are what tell it apart from a fist, where the thumb also rests on
the index finger.

Moving a closed hand up or down tilts the view, as if grabbing the scene, at the pace of the
hand once it has clearly moved. Opening or pointing the hand lets go of it at once, so the hand
can come back without undoing the view, and a closed hand never drops the gifts.

A downward movement is judged as a whole, from the moment the finger leaves rest until it
stops (or blurs out of the frame): only a short, straight movement drops the gifts.
"""

from __future__ import annotations

import itertools
import math
from collections import deque
from dataclasses import dataclass
from enum import Enum

import numpy as np

WRIST = 0
THUMB_TIP = 4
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
    """What the hands do at one moment. ``hands`` lists the landmarks of every visible hand,
    the leading one (the one that twirls, or the last one that did) first."""

    time: float
    hand: bool = False
    pose: Pose = Pose.NONE
    cursor: tuple[float, float] | None = None
    spin: float = 0.0
    omega: float = 0.0
    circling: bool = False
    pointing_down: bool = False
    drop: bool = False
    release: tuple[float, float] | None = None
    pinch: bool = False
    zoom: float = 1.0
    zooming: bool = False
    tilt: float = 0.0
    tilting: bool = False
    hands: tuple[np.ndarray, ...] = ()


class OneEuroFilter:
    """Adaptive low-pass filter: steady when the finger rests, responsive when it moves."""

    def __init__(self, min_cutoff: float = 1.5, beta: float = 4.0, d_cutoff: float = 1.0) -> None:
        self.min_cutoff, self.beta, self.d_cutoff = min_cutoff, beta, d_cutoff
        self.reset()

    def reset(self) -> None:
        self.value: np.ndarray | None = None
        self.velocity: np.ndarray | None = None
        self.time = 0.0

    @staticmethod
    def _alpha(dt: float, cutoff: float) -> float:
        tau = 1.0 / (math.tau * cutoff)

        return 1.0 / (1.0 + tau / dt)

    def __call__(self, time: float, x: np.ndarray) -> np.ndarray:
        if self.value is None:
            self.value, self.time = x.astype(float), time
            self.velocity = np.zeros_like(self.value)
            return self.value

        dt = max(1e-3, time - self.time)
        self.time = time
        self.velocity = self.velocity + self._alpha(dt, self.d_cutoff) * ((x - self.value) / dt - self.velocity)
        cutoff = self.min_cutoff + self.beta * float(np.linalg.norm(self.velocity))
        self.value = self.value + self._alpha(dt, cutoff) * (x - self.value)

        return self.value


def finger_extended(points: np.ndarray, mcp: int, pip: int, tip: int) -> bool:
    """Whether a finger is straightened out: its tip well beyond its middle joint and knuckle."""
    wrist = points[WRIST]

    def reach(i: int) -> float:
        return float(np.linalg.norm(points[i] - wrist))

    return reach(tip) > 1.15 * reach(pip) and reach(tip) > 1.25 * reach(mcp)


def classify(points: np.ndarray) -> Pose:
    wrist = points[WRIST]

    def reach(i: int) -> float:
        return float(np.linalg.norm(points[i] - wrist))

    def extended(mcp: int, pip: int, tip: int) -> bool:
        return finger_extended(points, mcp, pip, tip)

    mcp, pip, tip = INDEX
    direction = points[tip] - points[mcp]
    direction = direction / max(1e-6, float(np.linalg.norm(direction)))

    if reach(tip) > 1.05 * reach(pip) and direction[1] > 0.55:
        return Pose.POINT_DOWN

    others = sum(extended(*finger) for finger in OTHER_FINGERS)

    if not extended(*INDEX):
        return Pose.FIST if others == 0 else Pose.NONE

    return Pose.OPEN if others >= 2 else Pose.POINT


def palm_center(points: np.ndarray) -> np.ndarray:
    return points[list(PALM)].mean(axis=0)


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


def round_center(shape: np.ndarray) -> np.ndarray:
    """Center of the circle that best fits a roughly round path (least squares), or its mean
    when no sensible circle fits."""
    mean = shape.mean(axis=0)
    p = shape - mean
    a = np.column_stack([p[:, 0], p[:, 1], np.ones(len(p))])
    (d, e, f), *_ = np.linalg.lstsq(a, -(p**2).sum(axis=1), rcond=None)
    center = np.array([-d / 2, -e / 2])
    r2 = float(center @ center - f)

    if r2 <= 0 or not 0.5 <= math.sqrt(r2) <= 4.0 or float(np.linalg.norm(center)) > 2.0 * math.sqrt(r2):
        return mean

    return center + mean


class RotationTracker:
    """How fast a 2D signal turns around the center of its own recent motion.

    Until it turns, only the part of the recent path since the signal left rest counts, so a
    twirl is recognized in its first moments; once it turns, the whole window counts, so a loop
    that slows down at its ends keeps turning. That path is centered and stretched along its two main axes into a
    round shape, so a flat ellipse turns as evenly as a circle, and the angle is read around the
    circle that best fits that shape. It counts as rotation when the path is not a line, is large
    enough, turned mostly one way by a clear amount, and its direction of travel turned along
    with it: a wave reverses instead. Positive is clockwise on screen.

    The way is read on screen on purpose: the depth the hand tracker estimates is too noisy to
    tell which way a flat loop turns, and on real footage it flipped where the screen did not.
    """

    WINDOW = 0.8
    MIN_SPAN = 0.17
    MIN_RATIO = 0.15
    MIN_TURN = 1.6
    CONSISTENCY = 0.45
    RATE_WINDOW = 0.4
    RATE_SEGMENT = 0.25
    STALL = 0.15
    HEADING_SEGMENT = 0.25
    MAX_STEP = 1.4
    HEADING_SHARE = 0.5
    REST = 0.6
    REST_TIME = 0.2
    KEEP_WINDOW = 0.3

    def __init__(self, max_speed: float) -> None:
        self.max_speed = max_speed
        self.trail: deque[tuple[float, np.ndarray]] = deque()
        self.arc = 0.0
        self.size = 0.0
        self.turned_at = -math.inf

    def clear(self) -> None:
        self.trail.clear()
        self.arc = 0.0
        self.size = 0.0
        self.turned_at = -math.inf

    def update(self, time: float, point: np.ndarray, min_spread: float) -> tuple[float, float | None]:
        """Adds a sample. Returns the angle turned since the last one and the angular speed, when turning."""
        if self.trail:
            last_time, last_point = self.trail[-1]

            if float(np.linalg.norm(point - last_point)) > self.max_speed * max(time - last_time, 1 / 30):
                self.trail.clear()

        self.trail.append((time, point))

        while self.trail and time - self.trail[0][0] > self.WINDOW:
            self.trail.popleft()

        self.arc = self.size = 0.0
        times = np.array([t for t, _ in self.trail])
        points = np.array([p for _, p in self.trail], float)
        if time - self.turned_at > self.KEEP_WINDOW:
            moving = self._since_rest(times, points, min_spread)
            times, points = times[moving:], points[moving:]

        if len(points) < 6 or times[-1] - times[0] < self.MIN_SPAN:
            return 0.0, None

        offsets = points - points.mean(axis=0)
        variances, axes = np.linalg.eigh(np.cov(offsets.T))
        spread = np.sqrt(np.maximum(variances, 1e-12))

        if spread[1] < min_spread or spread[0] < self.MIN_RATIO * spread[1]:
            return 0.0, None

        mirror = -1.0 if np.linalg.det(axes) < 0 else 1.0
        shape = offsets @ axes / spread * np.array([1.0, mirror])
        around = shape - round_center(shape)
        angles = np.arctan2(around[:, 1], around[:, 0])
        steps = (np.diff(angles) + math.pi) % math.tau - math.pi
        jumps = np.abs(steps) > self.MAX_STEP
        steps[jumps] = 0.0
        turned = float(steps.sum())
        travel = float(np.abs(steps).sum()) + self.MAX_STEP * float(jumps.sum())

        if travel <= 0 or abs(turned) < self.CONSISTENCY * travel or abs(turned) < self.MIN_TURN:
            return 0.0, None

        bend = heading_turn(shape, self.HEADING_SEGMENT)

        if bend * turned <= 0 or abs(bend) < self.HEADING_SHARE * abs(turned):
            return 0.0, None

        self.arc = abs(turned)
        self.size = float(spread[1])
        self.turned_at = time

        return float(steps[-1]), self._rate(times, shape, turned)

    def _since_rest(self, times: np.ndarray, points: np.ndarray, min_spread: float) -> int:
        """Where the signal last rested: the end of the latest stretch of ``REST_TIME`` that
        stayed within a small reach, or the start of the window when it never rested. A loop
        that only slows down at its ends never rests that long."""
        reach = self.REST * min_spread
        first = int(np.searchsorted(times, times[0] + self.REST_TIME))

        for end in range(len(points) - 1, first - 1, -1):
            begin = int(np.searchsorted(times, times[end] - self.REST_TIME))
            run = points[begin:end]

            if len(run) >= 3 and float(np.linalg.norm(run - points[end], axis=1).max()) <= reach:
                return end

        return 0

    def _rate(self, times: np.ndarray, shape: np.ndarray, turned: float) -> float:
        """Angular speed from how fast the direction of travel turns on the rounded path: along a
        loop it turns once per lap, evenly once the loop is round, and needs no center."""
        anchor, since, marks = shape[0], times[0], []

        for time, point in zip(times[1:], shape[1:], strict=True):
            move = point - anchor

            if move @ move >= self.RATE_SEGMENT**2:
                marks.append((0.5 * (since + time), math.atan2(move[1], move[0])))
                anchor, since = point, time

        recent = [(t, a) for t, a in marks if t >= times[-1] - self.RATE_WINDOW]

        if marks and times[-1] - marks[-1][0] > self.STALL:
            return 0.0

        if len(recent) < 3:
            return turned / max(1e-3, float(times[-1] - times[0]))

        unwrapped = np.unwrap([a for _, a in recent])
        rate = float(unwrapped[-1] - unwrapped[0]) / max(1e-3, recent[-1][0] - recent[0][0])

        return math.copysign(abs(rate), turned)


@dataclass
class Motion:
    """One movement of the fingertip, from leaving rest until it stops."""

    since: float
    points: list[tuple[float, np.ndarray]]
    peak: float
    spoiled: bool = False


@dataclass(frozen=True)
class HandState:
    hand: bool = False
    pose: Pose = Pose.NONE
    tip: np.ndarray | None = None
    palm: np.ndarray | None = None
    spin: float = 0.0
    omega: float = 0.0
    circling: bool = False
    pointing_down: bool = False
    drop: bool = False
    open: bool = False
    release: bool = False
    pinch: bool = False
    pointing: bool = False
    tilt: float = 0.0
    tilting: bool = False


class HandRecognizer:
    """Everything one hand does: twirls, pointing down and dropping movements.

    Two rotation signals run side by side and the stronger one wins: the fingertip in the
    camera frame (circles drawn with the hand) and the fingertip around the palm in units of
    the hand size (the small twirl of the index finger, wherever the hand is and however far
    from the camera).
    """

    LOST_AFTER = 0.35
    CIRCLING_SPEED = 1.2
    KEEP_SPEED = 0.6
    SMOOTHING = 0.12
    STOPPING = 0.05
    STILL_WINDOW = 0.3
    STILL_TIP = 0.025
    STILL_TWIRL = 0.1
    NOW_WINDOW = 0.12
    NOW_TIP = 0.006
    NOW_TWIRL = 0.025
    HOLD = 0.25
    ENTER_TIME = 0.07
    SWEEP_SPREAD = 0.12
    TWIRL_SPREAD = 0.06
    FINGER_SHARE = 0.5
    POSE_SMOOTHING = 0.3
    POINT_GATE = 0.25
    OPEN_GATE = 0.6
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
    DROP_DISTANCE = 0.18
    DROP_RATIO = 1.4
    DROP_TIME = 1.1
    STROKE_SETTLE = 0.15
    BLUR_CONFIRM = 0.12
    DROP_COOLDOWN = 1.0

    POINT_DOWN_HOLD = 0.15
    POINT_DOWN_RELEASE = 0.2

    PINCH_GAP = 0.4
    PINCH_PART = 0.6
    PINCH_HOLD = 0.03
    PINCH_STRAIGHT = 1.1
    PINCH_FINGERS = 2

    GRAB_GATE = 0.55
    GRAB_KEEP = 0.3
    GRAB_GAP = 0.12
    TILT_DEADZONE = 0.06
    TILT_SMOOTHING = 0.5
    TILT_GRACE = 0.4

    RELEASE_GATE = 0.65
    RELEASE_REARM = 0.2
    RELEASE_STILL = 1.5
    RELEASE_WINDOW = 0.2

    def __init__(self, aspect: float = 4 / 3) -> None:
        self.aspect = aspect
        self.filter = OneEuroFilter()
        self.twirl_filter = OneEuroFilter(min_cutoff=2.0, beta=3.0)
        self.sweep = RotationTracker(max_speed=6.0)
        self.twirl = RotationTracker(max_speed=20.0)
        self.reset()

    def reset(self) -> None:
        self.filter.reset()
        self.twirl_filter.reset()
        self.sweep.clear()
        self.twirl.clear()
        self.strokes: deque[tuple[float, np.ndarray]] = deque()
        self.hand_size: float | None = None
        self.point_score = 0.0
        self.open_score = 0.0
        self.omega = 0.0
        self.circling = False
        self.moving = False
        self.last_valid = -math.inf
        self.valid_since: float | None = None
        self.last_rate = -math.inf
        self.last_circle = -math.inf
        self.last_curve = -math.inf
        self.run_spin = 0.0
        self.motion: Motion | None = None
        self.last_time: float | None = None
        self.last_seen = -math.inf
        self.tracked_since: float | None = None
        self.down_score = 0.0
        self.pointing_down = False
        self.last_drop = -math.inf
        self.palms: deque[tuple[float, np.ndarray]] = deque()
        self.armed = True
        self.fist_score = 0.0
        self.tilt_from: float | None = None
        self.tilt_level = 0.0
        self.tilting = False
        self.last_tilt = -math.inf
        self.pinch_since: float | None = None
        self.pinched = False
        self.last_fist = -math.inf

    @property
    def present(self) -> bool:
        return self.tracked_since is not None

    def update(self, time: float, landmarks: np.ndarray | None) -> HandState:
        dt = 0.0 if self.last_time is None else max(0.0, time - self.last_time)
        self.last_time = time

        if landmarks is None:
            spin = self._coast(time, dt)
            self._follow(time, dt, None, self.moving)
            drop = False

            if self.motion is not None and time - self.last_seen >= self.BLUR_CONFIRM:
                drop = self._finish()

            if time - self.last_seen > self.LOST_AFTER:
                self._forget()

            return HandState(spin=spin, omega=self.omega, circling=self.circling, drop=drop)

        self.last_seen = time
        self.tracked_since = self.tracked_since if self.tracked_since is not None else time

        points = landmarks[:, :2].astype(float) * np.array([self.aspect, 1.0])
        pose = classify(points)
        tip = self.filter(time, points[INDEX[2]].astype(float))
        size = float(np.linalg.norm(points[MIDDLE_KNUCKLE] - points[WRIST]))
        self.hand_size = size if self.hand_size is None else self.hand_size + 0.1 * (size - self.hand_size)

        self._update_pose(pose, dt)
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
        palm = palm_center(points)
        tilt = self._tilt(time, float(palm[1]), pose)
        drop = self._strokes(time, tip) and not self._grabbing(time)
        self._remember(self.palms, time, palm, self.RELEASE_WINDOW)

        return HandState(
            hand=True,
            pose=pose,
            tip=tip,
            palm=palm,
            spin=spin,
            omega=self.omega,
            circling=self.circling,
            pointing_down=self.pointing_down,
            drop=drop,
            open=self.open_score >= self.OPEN_GATE,
            release=self._release(),
            pinch=self._pinch(time, points, pose),
            pointing=self.point_score >= self.POINT_GATE,
            tilt=tilt,
            tilting=self.tilting,
        )

    def _grabbing(self, time: float) -> bool:
        """Whether the hand is closed now or tilted the view a moment ago."""
        return self.fist_score >= self.GRAB_KEEP or time - self.last_tilt <= self.TILT_GRACE

    def _tilt(self, time: float, level: float, pose: Pose) -> float:
        """How far the closed hand moved down (positive) or up since the last update, in frame
        heights, once it has clearly moved. Opening or pointing the hand lets go of the view at
        once; a blurred frame or two of a moving fist does not."""
        if pose == Pose.FIST:
            self.last_fist = time

        if self.tilting:
            holding = pose in (Pose.FIST, Pose.NONE) and time - self.last_fist <= self.GRAB_GAP
        else:
            holding = self.fist_score >= self.GRAB_GATE and pose == Pose.FIST

        if not holding or self.circling:
            self.tilt_from, self.tilting = None, False
            return 0.0

        if self.tilt_from is None:
            self.tilt_from = self.tilt_level = level

        previous = self.tilt_level
        self.tilt_level += (level - self.tilt_level) * self.TILT_SMOOTHING

        if not self.tilting:
            self.tilting = abs(self.tilt_level - self.tilt_from) >= self.TILT_DEADZONE

            if not self.tilting:
                return 0.0

        self.last_tilt = time

        return self.tilt_level - previous

    def _pinch(self, time: float, points: np.ndarray, pose: Pose) -> bool:
        """Whether the index fingertip has just met the thumb tip, as in an OK sign: once per pinch.

        A fist also rests the thumb on the index finger, so the pinch needs the index bent towards
        the thumb rather than pointing, two of the other fingers up, and a hand that does not point
        down. Two frames in a row confirm it, so a blurred frame in a moving hand never does.
        """
        size = max(self.hand_size or 0.0, 1e-3)
        gap = float(np.linalg.norm(points[THUMB_TIP] - points[INDEX[2]])) / size

        if gap > self.PINCH_PART:
            self.pinch_since, self.pinched = None, False

        blocked = self.pinched or self.circling or pose == Pose.POINT_DOWN

        if gap > self.PINCH_GAP or blocked or not self._ok_sign(points):
            self.pinch_since = None

            return False

        if self.pinch_since is None:
            self.pinch_since = time

        if time - self.pinch_since < self.PINCH_HOLD:
            return False

        self.pinched = True

        return True

    def _ok_sign(self, points: np.ndarray) -> bool:
        """Whether the index finger is bent while most of the other fingers stand straight."""
        wrist = points[WRIST]

        def reach(i: int) -> float:
            return float(np.linalg.norm(points[i] - wrist))

        up = sum(reach(tip) > self.PINCH_STRAIGHT * reach(pip) for _, pip, tip in OTHER_FINGERS)

        return up >= self.PINCH_FINGERS and not finger_extended(points, *INDEX)

    def _release(self) -> bool:
        """Whether the hand has just opened and holds still: once per opening."""
        if self.open_score <= self.RELEASE_REARM:
            self.armed = True

        if not self.armed or self.open_score < self.RELEASE_GATE or self.circling or len(self.palms) < 3:
            return False

        palms = np.array([palm for _, palm in self.palms])
        travel = float(np.linalg.norm(np.diff(palms, axis=0), axis=1).sum())
        span = self.palms[-1][0] - self.palms[0][0]
        speed = travel / max(span, 1e-3) / max(self.hand_size or 0.0, 1e-3)

        if speed > self.RELEASE_STILL:
            return False

        self.armed = False

        return True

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
        self.point_score = 0.0
        self.open_score = 0.0
        self.omega = 0.0
        self.circling = False
        self.run_spin = 0.0
        self.motion = None
        self.tracked_since = None
        self.down_score = 0.0
        self.pointing_down = False
        self.palms.clear()
        self.armed = True
        self.pinch_since = None
        self.pinched = False
        self.fist_score = 0.0
        self.tilt_from = None
        self.tilting = False

    def _update_pose(self, pose: Pose, dt: float) -> None:
        if pose == Pose.POINT_DOWN:
            self.down_score = min(1.0, self.down_score + dt / self.POINT_DOWN_HOLD)
        else:
            self.down_score = max(0.0, self.down_score - dt / self.POINT_DOWN_RELEASE)

        if self.down_score >= 1.0:
            self.pointing_down = True
        elif self.down_score <= 0.0:
            self.pointing_down = False

        k = 1.0 - math.exp(-dt / self.POSE_SMOOTHING) if dt > 0 else 0.5
        self.point_score += ((pose == Pose.POINT) - self.point_score) * k
        self.open_score += ((pose == Pose.OPEN) - self.open_score) * k
        self.fist_score += ((pose == Pose.FIST) - self.fist_score) * k

    def _circle_step(self, time: float, points: np.ndarray, tip: np.ndarray) -> tuple[float, float | None]:
        """Rotation of the fingertip around the palm (a twirl of the finger) or on screen (a
        circle drawn with the whole hand). Both see a finger twirl, and on a flat loop they can
        disagree on the way: the finger decides it unless the whole hand draws a much larger
        loop, so the way never flickers between them, and the faster one sets the speed."""
        relative = (points[INDEX[2]] - palm_center(points)) / max(self.hand_size, 1e-3)
        twirl = self.twirl.update(time, self.twirl_filter(time, relative), self.TWIRL_SPREAD)
        sweep = self.sweep.update(time, tip, self.SWEEP_SPREAD * self.hand_size)

        if self.point_score < self.POINT_GATE:
            return 0.0, None

        if twirl[1] is None or (twirl[1] == 0.0 and sweep[1] is not None):
            return sweep if sweep[1] is not None else (0.0, None)

        if sweep[1] is None:
            return twirl

        if self.twirl.size * self.hand_size < self.FINGER_SHARE * self.sweep.size:
            return sweep

        if abs(sweep[1]) <= abs(twirl[1]):
            return twirl

        way = math.copysign(1.0, twirl[1])

        return way * abs(sweep[0]), way * abs(sweep[1])

    def _moving(self, time: float) -> bool:
        """Whether the fingertip still moves, in the frame or around the palm: how far it has
        been from where it is now, over a short while and right now. A loop slowing down at its
        ends still counts, while a finger that really stopped settles within a moment."""

        def reach(history: deque, seconds: float) -> float:
            recent = [p for t, p in history if time - t <= seconds]

            if len(recent) < 2:
                return math.inf

            return max(float(np.linalg.norm(p - recent[-1])) for p in recent)

        def moves(history: deque, far: float, near: float) -> bool:
            return reach(history, self.STILL_WINDOW) > far and reach(history, self.NOW_WINDOW) > near

        return moves(self.strokes, self.STILL_TIP, self.NOW_TIP) or moves(
            self.twirl.trail, self.STILL_TWIRL, self.NOW_TWIRL
        )

    def _follow(self, time: float, dt: float, rate: float | None, moving: bool) -> None:
        """Smooths the angular speed. A twirl in progress holds its speed through short
        detection gaps while the finger keeps moving, and needs a clear slowdown to end, so
        building neither stutters nor runs on after the finger stops. A twirl only starts once
        it has been seen for a moment, so a single odd frame never starts one."""
        if rate is not None:
            if self.valid_since is None or time - self.last_rate > self.HOLD:
                self.valid_since = time

            self.last_rate = time
        elif time - self.last_rate > self.HOLD:
            self.valid_since = None

        if rate is not None and moving and rate != 0.0:
            self.last_valid = time
            self.omega += (rate - self.omega) * (1.0 - math.exp(-dt / self.SMOOTHING))
        elif rate is not None:
            self.omega *= math.exp(-dt / self.STOPPING)
        elif not (self.circling and moving and time - self.last_valid <= self.HOLD):
            self.omega *= math.exp(-dt / (0.15 if moving else self.STOPPING))

        if self.circling:
            self.circling = abs(self.omega) > self.KEEP_SPEED
        else:
            steady = self.valid_since is not None and time - self.valid_since >= self.ENTER_TIME
            self.circling = rate is not None and steady and abs(self.omega) > self.CIRCLING_SPEED

    def _coast(self, time: float, dt: float) -> float:
        """Bridges short gaps in a running twirl (a rejected window, a dropped frame) at the last speed."""
        if time - self.last_curve > self.RUN_GAP:
            self.run_spin = 0.0
            return 0.0

        if abs(self.run_spin) < self.CANCEL_TURN or self.pointing_down:
            return 0.0

        return self.omega * dt

    def _speed(self, time: float) -> float:
        recent = [(t, p) for t, p in self.strokes if time - t <= self.SPEED_WINDOW]

        if len(recent) < 2 or recent[-1][0] <= recent[0][0]:
            return math.nan

        return float(np.linalg.norm(recent[-1][1] - recent[0][1])) / (recent[-1][0] - recent[0][0])

    def _strokes(self, time: float, tip: np.ndarray) -> bool:
        speed = self._speed(time)
        blocked = (
            self.pointing_down
            or self.tracked_since is None
            or time - self.tracked_since < self.STROKE_SETTLE
            or time - self.last_circle < self.CIRCLE_GUARD
            or abs(self.run_spin) >= self.CANCEL_TURN
            or self._grabbing(time)
        )

        if self.motion is None:
            if speed >= self.START_SPEED:
                history = list(self.strokes)
                first = next(i for i, (t, _) in enumerate(history) if time - t <= self.ONSET)
                onset = history[max(0, first - 1) :]
                self.motion = Motion(onset[0][0], onset, speed, blocked)

            return False

        motion = self.motion
        motion.points.append((time, tip.copy()))
        motion.spoiled = motion.spoiled or blocked or time - motion.since > self.MAX_MOTION

        if not math.isfinite(speed):
            return False

        motion.peak = max(motion.peak, speed)

        if speed < min(self.STOP_SPEED, self.STOP_FRACTION * motion.peak):
            return self._finish()

        return False

    def _finish(self) -> bool:
        """Judges a movement that just ended: a drop, or nothing."""
        motion, self.motion = self.motion, None

        if motion is None or motion.spoiled or len(motion.points) < 3:
            return False

        times = np.array([t for t, _ in motion.points])
        points = np.array([p for _, p in motion.points])
        dx, dy = (float(v) for v in points[-1] - points[0])
        path = float(np.linalg.norm(np.diff(points, axis=0), axis=1).sum())

        if path <= 0 or math.hypot(dx, dy) < self.STRAIGHTNESS * path:
            return False

        if abs(heading_turn(points, self.CURVE_SEGMENT)) > self.MAX_CURVE:
            return False

        if dy < self.DROP_DISTANCE or dy < self.DROP_RATIO * abs(dx) or times[-1] - times[0] > self.DROP_TIME:
            return False

        if times[-1] - self.last_drop < self.DROP_COOLDOWN:
            return False

        self.last_drop = float(times[-1])
        self.sweep.clear()
        self.twirl.clear()
        self.omega = 0.0
        self.circling = False

        return True


class GestureRecognizer:
    """Follows up to two hands and combines what they do.

    Detections are matched to hands by the position of the palm, so each hand keeps its own
    history even when the tracker lists them in another order, misses one for a moment or
    reports the same hand twice. Spreading both open hands apart zooms in, bringing them
    together zooms out, like stretching the scene.
    """

    HANDS = 2
    SAME_HAND = 0.5
    NEW_HAND = 0.35
    REPLACE = 1.5
    UNMATCHED = 10.0
    ZOOM_DEADZONE = 0.08
    ZOOM_HOLD = 0.15
    ZOOM_SMOOTHING = 0.5

    def __init__(self, aspect: float = 4 / 3) -> None:
        self._aspect = aspect
        self.slots = [HandRecognizer(aspect) for _ in range(self.HANDS)]
        self.reset()

    @property
    def aspect(self) -> float:
        return self._aspect

    @aspect.setter
    def aspect(self, value: float) -> None:
        self._aspect = value

        for slot in self.slots:
            slot.aspect = value

    def reset(self) -> None:
        for slot in self.slots:
            slot.reset()

        self.palms: list[np.ndarray | None] = [None] * self.HANDS
        self.lead = 0
        self.zoom_since: float | None = None
        self.spread: float | None = None
        self.anchor = 0.0
        self.zooming = False

    @property
    def omega(self) -> float:
        return self.slots[self.lead].omega

    def update(self, time: float, hands: np.ndarray | list[np.ndarray] | None) -> Gesture:
        detections = self._detections(hands)
        assigned = self._assign(detections)
        states = [slot.update(time, landmarks) for slot, landmarks in zip(self.slots, assigned, strict=True)]

        for k, slot in enumerate(self.slots):
            if not slot.present:
                self.palms[k] = None

        self._choose_lead(states)
        zoom = self._zoom(time, states)
        grabbing = [s for s in states if s.tilting]
        tilt = sum(s.tilt for s in grabbing) / len(grabbing) if grabbing else 0.0
        lead = states[self.lead]
        opened = [s for s in states if s.release]
        release = None

        if opened:
            palm = opened[0].palm
            release = (float(palm[0] / self._aspect), float(palm[1]))

        visible = [k for k in [self.lead, *range(self.HANDS)] if assigned[k] is not None]
        order = list(dict.fromkeys(visible))
        cursor = None

        if lead.tip is not None:
            cursor = (float(lead.tip[0] / self._aspect), float(lead.tip[1]))

        return Gesture(
            time=time,
            hand=bool(order),
            pose=lead.pose,
            cursor=cursor,
            spin=lead.spin,
            omega=lead.omega,
            circling=lead.circling,
            pointing_down=any(s.pointing_down for s in states),
            drop=any(s.drop for s in states),
            release=release,
            pinch=any(s.pinch for s in states),
            zoom=zoom,
            zooming=self.zooming,
            tilt=tilt,
            tilting=bool(grabbing),
            hands=tuple(assigned[k] for k in order),
        )

    def _detections(self, hands) -> list[np.ndarray]:
        if hands is None:
            return []

        if isinstance(hands, np.ndarray) and hands.ndim == 2:
            hands = [hands]

        unique: list[np.ndarray] = []

        for landmarks in hands:
            points = landmarks[:, :2] * np.array([self._aspect, 1.0])
            size = float(np.linalg.norm(points[MIDDLE_KNUCKLE] - points[WRIST]))
            center = palm_center(points)
            twin = any(
                float(np.linalg.norm(center - palm_center(o[:, :2] * np.array([self._aspect, 1.0])))) < 0.5 * size
                for o in unique
            )

            if not twin:
                unique.append(landmarks)

        return unique[: self.HANDS]

    def _assign(self, detections: list[np.ndarray]) -> list[np.ndarray | None]:
        """Matches detections to hands, keeping each hand where it was last seen. A detection far
        from every known hand is a new hand: it takes a free place, or replaces a hand that is
        no longer there, with a fresh history."""
        centers = [palm_center(d[:, :2] * np.array([self._aspect, 1.0])) for d in detections]

        def cost(k: int, center: np.ndarray) -> float:
            last = self.palms[k]

            if last is None:
                return self.NEW_HAND

            distance = float(np.linalg.norm(center - last))

            return distance if distance < self.SAME_HAND else self.REPLACE

        best: tuple[float, tuple[int | None, ...]] = (math.inf, ())

        for choice in itertools.product([*range(self.HANDS), None], repeat=len(detections)):
            taken = [k for k in choice if k is not None]

            if len(taken) != len(set(taken)):
                continue

            total = sum(self.UNMATCHED if k is None else cost(k, centers[i]) for i, k in enumerate(choice))

            if total < best[0]:
                best = (total, choice)

        out: list[np.ndarray | None] = [None] * self.HANDS

        for i, k in enumerate(best[1]):
            if k is None:
                continue

            last = self.palms[k]

            if last is not None and float(np.linalg.norm(centers[i] - last)) >= self.SAME_HAND:
                self.slots[k].reset()

            out[k] = detections[i]
            self.palms[k] = centers[i]

        return out

    def _choose_lead(self, states: list[HandState]) -> None:
        circling = [k for k, s in enumerate(states) if s.circling]

        if circling:
            self.lead = max(circling, key=lambda k: abs(states[k].omega))
        elif not states[self.lead].hand and not self.slots[self.lead].circling:
            seen = [k for k, s in enumerate(states) if s.hand]

            if seen:
                self.lead = seen[0]

    def _zoom(self, time: float, states: list[HandState]) -> float:
        """Zoom factor since the last update while both open hands stretch the scene."""
        ready = all(s.hand and s.open and not s.circling for s in states)

        if not ready:
            self.zoom_since, self.spread, self.zooming = None, None, False
            return 1.0

        distance = float(np.linalg.norm(states[0].palm - states[1].palm))

        if self.zoom_since is None:
            self.zoom_since, self.spread, self.anchor = time, distance, distance

        previous = self.spread
        self.spread += (distance - self.spread) * self.ZOOM_SMOOTHING

        if not self.zooming:
            stretched = abs(self.spread / max(self.anchor, 1e-3) - 1.0) >= self.ZOOM_DEADZONE
            self.zooming = time - self.zoom_since >= self.ZOOM_HOLD and stretched

            return 1.0

        return self.spread / max(previous, 1e-3)
