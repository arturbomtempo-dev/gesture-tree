from __future__ import annotations

import math

import numpy as np
import pytest
from handmade import ASPECT, Script, hand

from xmas.gestures import GestureRecognizer, Pose, classify, fit_circle


def run(samples):
    recognizer = GestureRecognizer(ASPECT)

    return [recognizer.update(t, landmarks) for t, landmarks in samples]


def points(landmarks: np.ndarray) -> np.ndarray:
    return landmarks[:, :2] * np.array([ASPECT, 1.0])


def swipes(frames) -> list[int]:
    return [f.swipe for f in frames if f.swipe]


def drops(frames) -> int:
    return sum(f.drop for f in frames)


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
    assert classify(points(hand((0.5, 0.5), direction=(1.0, 0.0)))) == Pose.POINT


def test_pointing_down_is_recognized_with_any_hand_shape():
    assert classify(points(hand((0.5, 0.7), direction=(0.0, 1.0)))) == Pose.POINT_DOWN
    assert classify(points(hand((0.5, 0.7), direction=(0.0, 1.0), pose="open"))) == Pose.POINT_DOWN
    assert classify(points(hand((0.5, 0.7), direction=(0.5, 1.0)))) == Pose.POINT_DOWN


def test_clockwise_circles_accumulate_positive_spin():
    frames = run(Script().circle(3.0).real())

    assert sum(f.spin for f in frames) > 0.8 * 2.6 * math.tau
    assert frames[-1].circling


def test_counterclockwise_circles_spin_the_other_way():
    frames = run(Script().circle(3.0, turns_per_second=0.8, clockwise=False).real())

    assert sum(f.spin for f in frames) < -0.8 * 2.0 * math.tau
    assert frames[-1].omega < 0


def test_slow_and_small_circles_still_count():
    frames = run(Script().circle(4.0, turns_per_second=0.5, radius=0.06).real(jitter=0.002))

    assert sum(f.spin for f in frames) > 0.7 * 1.7 * math.tau


def test_circles_survive_pose_flicker_and_dropped_frames():
    script = Script().circle(3.0, poses=("point", "open", "fist", "point", "open"))
    frames = run(script.real(dropout=6))

    assert sum(f.spin for f in frames) > 0.7 * 2.6 * math.tau
    assert frames[-2].circling or frames[-1].circling


def test_angular_speed_follows_the_finger():
    for turns in (0.5, 1.0, 1.6):
        frames = run(Script().circle(2.5, turns_per_second=turns).real())
        expected = math.tau * turns

        assert frames[-1].omega == pytest.approx(expected, rel=0.25)


@pytest.mark.parametrize("turns", [0.5, 0.8, 1.2, 1.8])
@pytest.mark.parametrize("radius", [0.06, 0.12, 0.22])
def test_circles_are_never_mistaken_for_swipes_or_drops(turns, radius):
    for seed, clockwise in enumerate((True, False, True, False)):
        script = (
            Script()
            .still(Script.circle_start(radius), 0.5)
            .circle(3.0, turns, radius, clockwise, poses=("point", "open"))
            .still((0.5, 0.5), 0.6)
        )
        frames = run(script.real(jitter=0.005, dropout=8, seed=seed))

        assert swipes(frames) == []
        assert drops(frames) == 0
        assert abs(sum(f.spin for f in frames)) > 0.8 * math.tau * turns * 3.0


@pytest.mark.parametrize("turns", [1.0, 2.0, 3.0])
@pytest.mark.parametrize("scale", [1.0, 0.6])
def test_small_finger_twirls_build_like_big_circles(turns, scale):
    for seed, clockwise in enumerate((True, False, True)):
        script = (
            Script()
            .still((0.5, 0.45), 0.3, scale=scale)
            .twirl(3.0, turns, 0.025, clockwise, scale=scale, wobble=0.3)
            .still((0.5, 0.45), 0.6, scale=scale)
        )
        frames = run(script.real(jitter=0.003 * scale, dropout=8, seed=seed))
        spin = sum(f.spin for f in frames)

        assert abs(spin) > 0.75 * math.tau * turns * 3.0
        assert (spin > 0) == clockwise
        assert swipes(frames) == []
        assert drops(frames) == 0


def test_twirls_work_while_the_hand_drifts():
    script = Script().twirl(3.0, 2.0, 0.025, drift=(0.05, 0.02), wobble=0.3)
    frames = run(script.real(jitter=0.003, dropout=8))

    assert sum(f.spin for f in frames) > 0.75 * math.tau * 6.0
    assert swipes(frames) == []


@pytest.mark.parametrize("wobble, squash", [(0.4, 0.7), (0.6, 0.5)])
def test_uneven_human_circles_keep_building_without_zooming(wobble, squash):
    for seed, clockwise in enumerate((True, False, True, False)):
        script = (
            Script()
            .still(Script.circle_start(0.1), 0.4)
            .circle(3.0, 1.0, 0.1, clockwise, wobble=wobble, squash=squash, poses=("point", "open"))
            .still((0.5, 0.5), 0.6)
        )
        frames = run(script.real(jitter=0.005, dropout=8, seed=seed))

        assert abs(sum(f.spin for f in frames)) > 0.75 * math.tau * 3.0
        assert swipes(frames) == []
        assert drops(frames) == 0


@pytest.mark.parametrize("turns", [0.7, 1.0, 1.5])
def test_circling_never_stutters_once_started(turns):
    for seed, wobble in enumerate((0.0, 0.4, 0.6)):
        script = Script().still(Script.circle_start(0.12), 0.4).circle(3.0, turns, 0.12, seed % 2 == 0, wobble=wobble)
        frames = run(script.real(jitter=0.003, shake=0.004, dropout=9, seed=seed))
        started = next(f.time for f in frames if f.circling)
        during = [f for f in frames if started <= f.time <= 3.3]

        assert started < 0.4 + 0.5
        assert all(f.circling for f in during)


def test_circling_ends_right_after_the_finger_stops():
    for seed in range(6):
        script = Script().still(Script.circle_start(0.12), 0.4).circle(2.0, 1.0, 0.12, seed % 2 == 0)
        stop = script.t
        tip = script.samples[-1][1][8, :2]
        script.still((float(tip[0]), float(tip[1])), 1.0)
        frames = run(script.real(jitter=0.003, shake=0.004, seed=seed))
        ended = next(f.time for f in frames if f.time > stop and not f.circling)

        assert ended - stop < 0.45


@pytest.mark.parametrize("seed", range(10))
def test_a_swipe_never_counts_as_circling(seed):
    script = Script().still((0.3, 0.5), 0.5).stroke((0.3, 0.5), (0.68, 0.53), 0.3).still((0.68, 0.53), 0.5)
    frames = run(script.real(jitter=0.003, shake=0.004, dropout=9, seed=seed))

    assert swipes(frames) == [1]
    assert not any(f.circling for f in frames)


def test_a_tracking_glitch_does_not_stall_the_circle():
    samples = Script().twirl(3.0, 1.5, 0.025).real(jitter=0.003)
    t, landmarks = samples[40]
    glitch = landmarks.copy()
    glitch[:, :2] += 0.2
    samples[40] = (t, glitch)
    frames = run(samples)

    assert sum(f.spin for f in frames[40:]) > 0.75 * math.tau * 1.5 * (3.0 - 40 / 30)


def test_a_sideways_flick_while_circling_is_not_a_zoom():
    script = (
        Script()
        .still(Script.circle_start(0.12), 0.4)
        .circle(2.0, 1.0, 0.12)
        .stroke(Script.circle_start(0.12), (0.4, 0.5), 0.2)
        .still((0.4, 0.5), 0.5)
    )

    assert swipes(run(script.real())) == []


def test_swipes_work_again_soon_after_circling():
    script = (
        Script()
        .still(Script.circle_start(0.12), 0.4)
        .circle(2.0, 1.0, 0.12)
        .still(Script.circle_start(0.12), 0.8)
        .stroke(Script.circle_start(0.12), (0.25, 0.52), 0.3)
        .still((0.25, 0.52), 0.5)
    )

    assert swipes(run(script.real())) == [-1]


@pytest.mark.parametrize("seed", range(8))
def test_strokes_work_with_a_noisy_tracker(seed):
    right = Script().still((0.3, 0.5), 0.5).stroke((0.3, 0.5), (0.7, 0.52), 0.3).still((0.7, 0.52), 0.5)
    blur = Script().still((0.3, 0.5), 0.5).stroke((0.3, 0.5), (0.6, 0.5), 0.15).lost(0.5)
    down = Script().still((0.5, 0.35), 0.5).stroke((0.5, 0.35), (0.52, 0.62), 0.35).still((0.52, 0.62), 0.4)

    assert swipes(run(right.real(jitter=0.006, seed=seed))) == [1]
    assert swipes(run(blur.real(jitter=0.006, seed=seed))) == [1]
    assert drops(run(down.real(jitter=0.006, seed=seed))) == 1


def test_quick_swipes_zoom_in_and_out():
    right = Script().still((0.3, 0.5), 0.5).stroke((0.3, 0.5), (0.72, 0.53), 0.3).still((0.72, 0.53), 0.5)
    left = Script().still((0.7, 0.5), 0.5).stroke((0.7, 0.5), (0.28, 0.47), 0.3).still((0.28, 0.47), 0.5)

    assert swipes(run(right.real())) == [1]
    assert swipes(run(left.real())) == [-1]


def test_a_swipe_still_counts_when_the_hand_blurs_out_of_the_frame():
    script = Script().still((0.3, 0.5), 0.5).stroke((0.3, 0.5), (0.6, 0.5), 0.15).lost(0.5)

    assert swipes(run(script.real())) == [1]


def test_moving_the_hand_to_another_spot_is_not_a_swipe():
    script = Script().still((0.3, 0.5), 0.5).stroke((0.3, 0.5), (0.55, 0.5), 0.9).still((0.55, 0.5), 0.5)

    assert swipes(run(script.real())) == []


def test_slow_drift_is_not_a_swipe_or_a_circle():
    frames = run(Script().stroke((0.2, 0.5), (0.8, 0.5), 3.0).real())

    assert swipes(frames) == []
    assert abs(sum(f.spin for f in frames)) < 0.3


def test_a_resting_jittery_hand_does_nothing():
    frames = run(Script().still((0.5, 0.5), 2.0).real(jitter=0.004))

    assert swipes(frames) == []
    assert drops(frames) == 0
    assert abs(sum(f.spin for f in frames)) < 0.2
    assert not frames[-1].circling


def test_swiping_back_right_away_is_ignored():
    script = (
        Script()
        .still((0.3, 0.5), 0.5)
        .stroke((0.3, 0.5), (0.72, 0.5), 0.25)
        .still((0.72, 0.5), 0.1)
        .stroke((0.72, 0.5), (0.3, 0.5), 0.3)
        .still((0.3, 0.5), 0.3)
    )

    assert swipes(run(script.real())) == [1]


def test_moving_the_finger_down_drops_the_gifts():
    quick = Script().still((0.5, 0.35), 0.5).stroke((0.5, 0.35), (0.52, 0.65), 0.3).still((0.52, 0.65), 0.4)
    slow = Script().still((0.5, 0.3), 0.5).stroke((0.5, 0.3), (0.48, 0.58), 0.7).still((0.48, 0.58), 0.4)

    assert drops(run(quick.real())) == 1
    assert drops(run(slow.real())) == 1
    assert swipes(run(quick.real())) == []


def test_pointing_down_needs_a_short_hold():
    frames = run(Script().still((0.5, 0.7), 0.6, direction=(0.0, 1.0)).real())

    assert not frames[1].pointing_down
    assert frames[-1].pointing_down
    assert frames[-1].spin == 0


def test_losing_the_hand_resets_the_state():
    recognizer = GestureRecognizer(ASPECT)

    for t, landmarks in Script().circle(2.0).samples:
        recognizer.update(t, landmarks)

    assert recognizer.omega != 0
    recognizer.update(2.1, None)
    lost = recognizer.update(2.6, None)

    assert not lost.hand
    assert recognizer.omega == 0
    assert not recognizer.trail
