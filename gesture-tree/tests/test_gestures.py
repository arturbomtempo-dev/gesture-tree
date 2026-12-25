from __future__ import annotations

import math

import numpy as np
import pytest
from handmade import ASPECT, Script, hand, together

from xmas.gestures import GestureRecognizer, HandRecognizer, Pose, RotationTracker, classify


def run(samples):
    recognizer = GestureRecognizer(ASPECT)

    return [recognizer.update(t, landmarks) for t, landmarks in samples]


def points(landmarks: np.ndarray) -> np.ndarray:
    return landmarks[:, :2] * np.array([ASPECT, 1.0])


def drops(frames) -> int:
    return sum(f.drop for f in frames)


def zoom(frames) -> float:
    return float(np.prod([f.zoom for f in frames]))


def test_poses_are_classified():
    assert classify(points(hand((0.5, 0.4)))) == Pose.POINT
    assert classify(points(hand((0.5, 0.4), pose="open"))) == Pose.OPEN
    assert classify(points(hand((0.5, 0.4), pose="fist"))) == Pose.FIST
    assert classify(points(hand((0.5, 0.5), direction=(1.0, 0.0)))) == Pose.POINT


def test_pointing_down_is_recognized_with_any_hand_shape():
    assert classify(points(hand((0.5, 0.7), direction=(0.0, 1.0)))) == Pose.POINT_DOWN
    assert classify(points(hand((0.5, 0.7), direction=(0.0, 1.0), pose="open"))) == Pose.POINT_DOWN
    assert classify(points(hand((0.5, 0.7), direction=(0.5, 1.0)))) == Pose.POINT_DOWN


@pytest.mark.parametrize("squash", [1.0, 0.4, 0.25])
def test_rotation_is_measured_on_flat_loops_too(squash):
    tracker = RotationTracker(max_speed=10.0)
    rates = []

    for i in range(30):
        a = math.tau * i / 30
        point = np.array([0.1 * math.cos(a), squash * 0.1 * math.sin(a)]) + 0.3 * np.array([0.2, 0.1]) * i / 30
        _, rate = tracker.update(i / 30, point, min_spread=0.01)
        rates.append(rate)

    assert rates[-1] == pytest.approx(math.tau, rel=0.35)


def test_a_straight_move_is_not_rotation():
    tracker = RotationTracker(max_speed=10.0)
    rng = np.random.default_rng(1)

    for i in range(30):
        point = np.array([0.02 * i, 0.003 * i]) + rng.normal(scale=0.002, size=2)
        _, rate = tracker.update(i / 30, point, min_spread=0.01)

    assert rate is None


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
    speeds = []

    for turns in (0.5, 1.0, 1.6, 2.4):
        frames = run(Script().circle(2.5, turns_per_second=turns).real())
        speeds.append(frames[-1].omega)

        assert math.tau * turns * 0.75 <= frames[-1].omega <= math.tau * turns * 2.5

    assert speeds == sorted(speeds)


def test_only_a_pointing_finger_twirls():
    frames = run(Script().circle(3.0, poses=("open",)).real())

    assert not any(f.circling for f in frames)
    assert abs(sum(f.spin for f in frames)) < 0.5


@pytest.mark.parametrize("turns", [0.5, 0.8, 1.2, 1.8])
@pytest.mark.parametrize("radius", [0.06, 0.12, 0.22])
def test_circles_are_never_mistaken_for_drops(turns, radius):
    for seed, clockwise in enumerate((True, False, True, False)):
        script = (
            Script()
            .still(Script.circle_start(radius), 0.5)
            .circle(3.0, turns, radius, clockwise, poses=("point", "open"))
            .still((0.5, 0.5), 0.6)
        )
        frames = run(script.real(jitter=0.005, dropout=8, seed=seed))

        assert drops(frames) == 0
        assert abs(sum(f.spin for f in frames)) > 0.75 * math.tau * turns * 3.0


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
        assert drops(frames) == 0


def test_twirls_work_while_the_hand_drifts():
    script = Script().twirl(3.0, 2.0, 0.025, drift=(0.05, 0.02), wobble=0.3)
    frames = run(script.real(jitter=0.003, dropout=8))
    started = next(f.time for f in frames if f.circling)

    assert started < 0.5
    assert all(f.circling for f in frames if f.time >= started)
    assert sum(f.spin for f in frames) > 0.6 * math.tau * 6.0


@pytest.mark.parametrize("squash, wobble", [(0.7, 0.5), (0.4, 0.5), (0.25, 0.2)])
def test_flat_uneven_loops_keep_building(squash, wobble):
    for seed, clockwise in enumerate((True, False, True, False)):
        script = (
            Script()
            .still(Script.circle_start(0.1), 0.4)
            .circle(3.0, 1.0, 0.1, clockwise, wobble=wobble, squash=squash, poses=("point", "open"))
            .still((0.5, 0.5), 0.6)
        )
        frames = run(script.real(jitter=0.004, shake=0.003, dropout=8, seed=seed))
        started = next(f.time for f in frames if f.circling)

        assert started < 0.4 + 1.0
        assert all(f.circling for f in frames if started <= f.time <= 3.3)
        assert drops(frames) == 0


@pytest.mark.parametrize("turns", [0.7, 1.0, 1.5])
def test_circling_never_stutters_once_started(turns):
    for seed, wobble in enumerate((0.0, 0.4, 0.6)):
        script = Script().still(Script.circle_start(0.12), 0.4).circle(3.0, turns, 0.12, seed % 2 == 0, wobble=wobble)
        frames = run(script.real(jitter=0.003, shake=0.004, dropout=9, seed=seed))
        started = next(f.time for f in frames if f.circling)

        assert started < 0.4 + 0.6
        assert all(f.circling for f in frames if started <= f.time <= 3.3)


def test_circling_ends_right_after_the_finger_stops():
    for seed in range(6):
        script = Script().still(Script.circle_start(0.12), 0.4).circle(2.0, 1.0, 0.12, seed % 2 == 0)
        stop = script.t
        tip = script.samples[-1][1][8, :2]
        script.still((float(tip[0]), float(tip[1])), 1.0)
        frames = run(script.real(jitter=0.003, shake=0.004, seed=seed))
        ended = next(f.time for f in frames if f.time > stop and not f.circling)

        assert ended - stop < 0.45


@pytest.mark.parametrize("seed", range(6))
def test_sideways_moves_and_waves_never_twirl(seed):
    swipe = Script().still((0.3, 0.5), 0.5).stroke((0.3, 0.5), (0.68, 0.53), 0.3).still((0.68, 0.53), 0.5)
    wave = Script().still((0.4, 0.5), 0.3)

    for _ in range(4):
        wave.stroke((0.4, 0.5), (0.6, 0.52), 0.25).stroke((0.6, 0.52), (0.4, 0.5), 0.25)

    for script in (swipe, wave):
        frames = run(script.real(jitter=0.003, shake=0.004, dropout=9, seed=seed))

        assert not any(f.circling for f in frames)


def test_a_tracking_glitch_does_not_stall_the_circle():
    samples = Script().twirl(3.0, 1.5, 0.025).real(jitter=0.003)
    t, landmarks = samples[40]
    glitch = landmarks.copy()
    glitch[:, :2] += 0.2
    samples[40] = (t, glitch)
    frames = run(samples)

    assert sum(f.spin for f in frames[40:]) > 0.75 * math.tau * 1.5 * (3.0 - 40 / 30)


@pytest.mark.parametrize("seed", range(8))
def test_drops_work_with_a_noisy_tracker(seed):
    down = Script().still((0.5, 0.35), 0.5).stroke((0.5, 0.35), (0.52, 0.62), 0.35).still((0.52, 0.62), 0.4)
    blur = Script().still((0.5, 0.35), 0.5).stroke((0.5, 0.35), (0.5, 0.6), 0.2).lost(0.5)

    assert drops(run(down.real(jitter=0.006, shake=0.003, seed=seed))) == 1
    assert drops(run(blur.real(jitter=0.004, seed=seed))) == 1


def test_moving_the_finger_down_drops_the_gifts():
    quick = Script().still((0.5, 0.35), 0.5).stroke((0.5, 0.35), (0.52, 0.65), 0.3).still((0.52, 0.65), 0.4)
    slow = Script().still((0.5, 0.3), 0.5).stroke((0.5, 0.3), (0.48, 0.58), 0.7).still((0.48, 0.58), 0.4)

    assert drops(run(quick.real())) == 1
    assert drops(run(slow.real())) == 1


def test_moving_the_hand_aside_or_up_does_nothing():
    aside = Script().still((0.3, 0.5), 0.5).stroke((0.3, 0.5), (0.7, 0.52), 0.3).still((0.7, 0.52), 0.5)
    up = Script().still((0.5, 0.65), 0.5).stroke((0.5, 0.65), (0.5, 0.35), 0.3).still((0.5, 0.35), 0.5)

    for script in (aside, up):
        frames = run(script.real())

        assert drops(frames) == 0
        assert zoom(frames) == 1.0


def test_a_resting_jittery_hand_does_nothing():
    frames = run(Script().still((0.5, 0.5), 2.0).real(jitter=0.004, shake=0.004))

    assert drops(frames) == 0
    assert abs(sum(f.spin for f in frames)) < 0.2
    assert not any(f.circling for f in frames)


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
    assert not lost.circling
    assert recognizer.omega == 0


def test_one_hand_twirls_while_the_other_rests_open():
    twirl = Script().still((0.65, 0.45), 0.3).twirl(3.0, 1.5, 0.025, at=(0.65, 0.45), wobble=0.3)
    palm = Script().still((0.25, 0.4), 3.3, pose="open")
    frames = run(together(twirl.real(jitter=0.003, dropout=9, seed=1), palm.real(jitter=0.003, seed=2)))
    started = next(f.time for f in frames if f.circling)

    assert started < 0.9
    assert all(f.circling for f in frames if started <= f.time <= 3.2)
    assert sum(f.spin for f in frames) > 0.75 * math.tau * 1.5 * 3.0
    assert zoom(frames) == 1.0


def test_the_twirling_hand_keeps_going_when_the_other_hand_comes_and_goes():
    twirl = Script().still((0.65, 0.45), 0.3).twirl(3.0, 1.5, 0.025, at=(0.65, 0.45))
    other = Script().lost(1.0).still((0.25, 0.45), 0.6, pose="open").lost(0.4).still((0.2, 0.5), 0.6, pose="fist")
    other.lost(1.0)
    frames = run(together(twirl.real(seed=3), other.real(seed=4)))
    started = next(f.time for f in frames if f.circling)

    assert all(f.circling for f in frames if started <= f.time <= 3.2)


def test_hands_listed_in_any_order_keep_their_identity():
    twirl = Script().twirl(3.0, 1.5, 0.025, at=(0.65, 0.45)).real(seed=5)
    palm = Script().still((0.25, 0.4), 3.0, pose="open").real(seed=6)
    shuffled = [(t, [a, b] if i % 3 else [b, a]) for i, ((t, a), (_, b)) in enumerate(zip(twirl, palm, strict=True))]
    frames = run(shuffled)
    started = next(f.time for f in frames if f.circling)

    assert all(f.circling for f in frames if started <= f.time <= 2.9)


def test_the_same_hand_reported_twice_counts_once():
    twirl = Script().twirl(2.0, 1.5, 0.025).real(seed=7)
    doubled = [(t, [landmarks, landmarks + 0.002]) for t, landmarks in twirl]
    frames = run(doubled)

    assert frames[-1].circling
    assert len(frames[-1].hands) == 1


def test_spreading_both_open_hands_zooms_in_and_closing_them_zooms_out():
    left = Script().still((0.35, 0.45), 0.4, pose="open").stroke((0.35, 0.45), (0.15, 0.45), 0.5, pose="open")
    right = Script().still((0.65, 0.45), 0.4, pose="open").stroke((0.65, 0.45), (0.85, 0.45), 0.5, pose="open")
    left.still((0.15, 0.45), 0.3, pose="open")
    right.still((0.85, 0.45), 0.3, pose="open")
    spread = run(together(left.real(seed=1), right.real(seed=2)))

    closing = run(
        together(
            Script()
            .still((0.15, 0.45), 0.4, pose="open")
            .stroke((0.15, 0.45), (0.35, 0.45), 0.5, pose="open")
            .real(seed=3),
            Script()
            .still((0.85, 0.45), 0.4, pose="open")
            .stroke((0.85, 0.45), (0.65, 0.45), 0.5, pose="open")
            .real(seed=4),
        )
    )

    assert zoom(spread) > 1.5
    assert any(f.zooming for f in spread)
    assert zoom(closing) < 0.75
    assert not any(f.circling for f in spread + closing)


def test_two_open_hands_held_still_do_not_zoom():
    left = Script().still((0.3, 0.45), 2.0, pose="open").real(jitter=0.004, shake=0.004, seed=1)
    right = Script().still((0.7, 0.45), 2.0, pose="open").real(jitter=0.004, shake=0.004, seed=2)
    frames = run(together(left, right))

    assert zoom(frames) == 1.0
    assert not any(f.zooming for f in frames)


def releases(frames) -> list[float]:
    return [f.time for f in frames if f.release is not None]


def test_opening_the_hand_releases_once_where_the_palm_is():
    script = Script().still((0.3, 0.5), 0.6, pose="fist").still((0.3, 0.5), 1.5, pose="open")
    frames = run(script.real())
    times = releases(frames)

    assert len(times) == 1
    assert 0.6 < times[0] < 0.6 + 0.45

    x, y = next(f.release for f in frames if f.release is not None)

    assert abs(x - 0.3) < 0.08
    assert 0.5 < y < 0.8


def test_a_hand_that_shows_up_open_releases_too():
    frames = run(Script().lost(0.3).still((0.6, 0.5), 1.5, pose="open").real())

    assert len(releases(frames)) == 1


def test_closing_and_opening_again_releases_again():
    script = (
        Script()
        .still((0.5, 0.5), 1.0, pose="open")
        .still((0.5, 0.5), 0.8, pose="fist")
        .still((0.5, 0.5), 1.0, pose="open")
    )

    assert len(releases(run(script.real()))) == 2


def test_waving_an_open_hand_does_not_release():
    script = Script().lost(0.2)

    for _ in range(4):
        script.stroke((0.3, 0.5), (0.7, 0.5), 0.25, pose="open").stroke((0.7, 0.5), (0.3, 0.5), 0.25, pose="open")

    assert releases(run(script.real())) == []


def test_twirling_and_pointing_do_not_release():
    frames = run(Script().still((0.5, 0.45), 0.5).twirl(3.0).real())

    assert releases(frames) == []


@pytest.mark.parametrize("clockwise", [True, False])
def test_a_twirl_right_after_rest_is_recognized_within_a_third_of_a_second(clockwise):
    script = Script().still((0.5, 0.45), 0.6)
    began = script.t
    frames = run(script.twirl(1.5, 2.0, clockwise=clockwise).samples)
    started = next(f.time for f in frames if f.circling) - began

    assert started < 0.36
    assert all((f.omega > 0) == clockwise for f in frames if f.circling)


def pinches(frames) -> list[float]:
    return [f.time for f in frames if f.pinch]


def test_pinching_the_thumb_and_index_finger_fires_once_right_away():
    script = Script().still((0.5, 0.5), 0.5, pose="open")
    began = script.t
    frames = run(script.still((0.5, 0.5), 1.0, pose="pinch").real(jitter=0.002))
    times = pinches(frames)

    assert len(times) == 1
    assert began < times[0] < began + 0.1
    assert drops(frames) == 0
    assert not any(f.circling or f.tilting for f in frames)


def test_pinching_again_fires_again_after_the_fingers_part():
    script = Script().still((0.5, 0.5), 0.6, pose="pinch").still((0.5, 0.5), 0.5, pose="open")

    assert len(pinches(run(script.still((0.5, 0.5), 0.6, pose="pinch").real(jitter=0.002)))) == 2


def test_a_pinch_counts_with_the_little_finger_relaxed():
    script = Script().still((0.5, 0.5), 0.5, pose="open")
    began = script.t
    times = pinches(run(script.still((0.5, 0.5), 0.5, pose="loose").real(jitter=0.002)))

    assert len(times) == 1
    assert times[0] < began + 0.1


def test_every_quick_pinch_fires():
    script = Script().still((0.5, 0.5), 0.4, pose="open")

    for _ in range(4):
        script.still((0.5, 0.5), 0.1, pose="pinch").still((0.5, 0.5), 0.15, pose="open")

    frames = run(script.real(jitter=0.002))

    assert len(pinches(frames)) == 4
    assert drops(frames) == 0


def test_pinching_right_after_pointing_fires():
    script = Script().still((0.5, 0.5), 0.6, pose="point")
    began = script.t
    times = pinches(run(script.still((0.5, 0.5), 0.5, pose="pinch").real(jitter=0.002)))

    assert len(times) == 1
    assert times[0] < began + 0.1


def test_a_single_blurred_frame_is_not_a_pinch():
    script = Script().still((0.5, 0.5), 0.5, pose="open").still((0.5, 0.5), 1 / 30, pose="pinch")

    assert pinches(run(script.still((0.5, 0.5), 0.5, pose="open").samples)) == []


def test_a_fist_with_the_thumb_on_the_index_finger_never_pinches():
    assert pinches(run(Script().still((0.5, 0.5), 1.0, pose="grip").real())) == []


def test_pointing_fists_twirls_and_open_hands_never_pinch():
    for script in (
        Script().still((0.5, 0.5), 1.0, pose="point"),
        Script().still((0.5, 0.5), 1.0, pose="fist"),
        Script().still((0.5, 0.45), 0.5).twirl(2.0),
        Script().still((0.5, 0.5), 1.0, pose="open"),
    ):
        assert pinches(run(script.real())) == []


def two_hands(left: Script, right: Script) -> list:
    return together(left.real(seed=3), right.real(seed=4))


def tilt_of(frames) -> float:
    return sum(f.tilt for f in frames)


def test_moving_a_closed_hand_down_tilts_the_view_down_at_its_pace():
    script = Script().still((0.5, 0.3), 0.5, pose="fist").stroke((0.5, 0.3), (0.5, 0.6), 0.5, pose="fist")
    frames = run(script.still((0.5, 0.6), 0.5, pose="fist").real())

    assert 0.3 - 2 * HandRecognizer.TILT_DEADZONE < tilt_of(frames) < 0.3 + 0.02
    assert any(f.tilting for f in frames)
    assert drops(frames) == 0


def test_moving_a_closed_hand_up_tilts_the_view_up():
    script = Script().still((0.5, 0.7), 0.5, pose="fist").stroke((0.5, 0.7), (0.5, 0.4), 0.6, pose="fist")

    assert tilt_of(run(script.real())) < -0.2


def test_a_closed_hand_that_barely_moves_does_not_tilt():
    script = Script().still((0.5, 0.5), 0.5, pose="fist").stroke((0.5, 0.5), (0.5, 0.53), 0.4, pose="fist")

    assert not any(f.tilting for f in run(script.real()))


def test_open_or_pointing_hands_moving_down_never_tilt():
    for pose in ("open", "point"):
        script = Script().still((0.5, 0.3), 0.5, pose=pose).stroke((0.5, 0.3), (0.5, 0.6), 0.4, pose=pose)

        assert not any(f.tilting for f in run(script.real()))


def test_the_view_stays_when_the_open_hand_goes_back():
    script = Script().still((0.5, 0.3), 0.5, pose="fist").stroke((0.5, 0.3), (0.5, 0.6), 0.4, pose="fist")
    script.still((0.5, 0.6), 2 / 30, pose="open").stroke((0.5, 0.6), (0.5, 0.3), 0.3, pose="open")
    frames = run(script.real())
    pulled = tilt_of(frames)

    assert pulled > 0.15
    assert tilt_of([f for f in frames if f.time > 0.9 + 2 / 30]) == pytest.approx(0.0, abs=0.01)


def test_opening_the_hand_lets_go_of_the_view():
    script = Script().still((0.5, 0.3), 0.5, pose="fist").stroke((0.5, 0.3), (0.5, 0.5), 0.4, pose="fist")
    script.still((0.5, 0.5), 0.6, pose="open").stroke((0.5, 0.5), (0.5, 0.3), 0.4, pose="open")
    frames = run(script.real())
    held = [f for f in frames if f.time > 1.6]

    assert not any(f.tilting for f in held)
    assert tilt_of(held) == 0.0


def test_two_open_hands_moving_together_do_not_tilt():
    left = Script().still((0.3, 0.35), 0.5, pose="open").stroke((0.3, 0.35), (0.3, 0.65), 0.5, pose="open")
    right = Script().still((0.7, 0.35), 0.5, pose="open").stroke((0.7, 0.35), (0.7, 0.65), 0.5, pose="open")

    assert not any(f.tilting for f in run(two_hands(left, right)))


def test_a_twirl_never_tilts():
    assert not any(f.tilting for f in run(Script().still((0.5, 0.45), 0.5).twirl(2.0).real()))
