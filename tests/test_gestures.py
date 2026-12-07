from __future__ import annotations

import math
from itertools import chain

import numpy as np
from handmade import ASPECT, circle, hand, line, still

from xmas.gestures import GestureRecognizer, Pose, classify, fit_circle


def run(samples):
    recognizer = GestureRecognizer(ASPECT)

    return [recognizer.update(t, landmarks) for t, landmarks in samples]


def points(landmarks: np.ndarray) -> np.ndarray:
    return landmarks[:, :2] * np.array([ASPECT, 1.0])


def test_fit_circle_recovers_center_and_radius():
    a = np.linspace(0, 2.0, 30)
    pts = np.column_stack([0.4 + 0.1 * np.cos(a), 0.6 + 0.1 * np.sin(a)])
    center, radius, residual = fit_circle(pts)

    assert np.allclose(center, [0.4, 0.6], atol=1e-6)
    assert math.isclose(radius, 0.1, rel_tol=1e-6)
    assert residual < 1e-6


def test_poses_are_classified():
    assert classify(points(hand((0.5, 0.4)))) == Pose.POINT
    assert classify(points(hand((0.5, 0.4), pose="open"))) == Pose.OPEN
    assert classify(points(hand((0.5, 0.4), pose="fist"))) == Pose.FIST
    assert classify(points(hand((0.5, 0.7), direction=(0.0, 1.0)))) == Pose.POINT_DOWN
    assert classify(points(hand((0.5, 0.5), direction=(1.0, 0.0)))) == Pose.POINT


def test_clockwise_circles_accumulate_positive_spin():
    frames = run(circle(3.0, turns_per_second=1.0))
    total = sum(f.spin for f in frames)

    assert total > 0.8 * 2.6 * math.tau
    assert frames[-1].circling
    assert not any(f.swipe for f in frames)


def test_counterclockwise_circles_spin_the_other_way():
    frames = run(circle(3.0, turns_per_second=0.8, clockwise=False))

    assert sum(f.spin for f in frames) < -0.8 * 2.0 * math.tau
    assert frames[-1].omega < 0


def test_slow_and_small_circles_still_count():
    frames = run(circle(4.0, turns_per_second=0.5, radius=0.06))

    assert sum(f.spin for f in frames) > 0.7 * 1.7 * math.tau


def test_quick_swipes_zoom_in_and_out():
    right = chain(still((0.25, 0.5), 0.5), line((0.25, 0.5), (0.75, 0.52), 0.18, t0=0.5))
    left = chain(still((0.75, 0.5), 0.5), line((0.75, 0.5), (0.25, 0.49), 0.18, t0=0.5))

    assert [f.swipe for f in run(right) if f.swipe] == [1]
    assert [f.swipe for f in run(left) if f.swipe] == [-1]


def test_slow_drift_is_not_a_swipe_or_a_circle():
    frames = run(line((0.2, 0.5), (0.8, 0.5), 3.0))

    assert not any(f.swipe for f in frames)
    assert abs(sum(f.spin for f in frames)) < 0.3


def test_a_resting_jittery_hand_does_nothing():
    frames = run(still((0.5, 0.5), 2.0, jitter=0.003))

    assert not any(f.swipe for f in frames)
    assert abs(sum(f.spin for f in frames)) < 0.2
    assert not frames[-1].circling


def test_swiping_back_right_away_is_ignored():
    samples = chain(
        still((0.25, 0.5), 0.5),
        line((0.25, 0.5), (0.75, 0.5), 0.18, t0=0.5),
        line((0.75, 0.5), (0.25, 0.5), 0.25, t0=0.75),
    )

    assert [f.swipe for f in run(samples) if f.swipe] == [1]


def test_pointing_down_needs_a_short_hold():
    frames = run(still((0.5, 0.7), 0.6, direction=(0.0, 1.0)))

    assert not frames[2].pointing_down
    assert frames[-1].pointing_down
    assert frames[-1].spin == 0


def test_losing_the_hand_resets_the_state():
    recognizer = GestureRecognizer(ASPECT)

    for t, landmarks in circle(2.0):
        recognizer.update(t, landmarks)

    assert recognizer.omega != 0
    recognizer.update(2.1, None)
    lost = recognizer.update(2.5, None)

    assert not lost.hand
    assert recognizer.omega == 0
    assert not recognizer.trail
