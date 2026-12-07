from __future__ import annotations

import math

import numpy as np
import pytest

from xmas import timeline as tl
from xmas.director import Controls, Director, Stage

DT = 1 / 60
GIFT_BIRTHS = tl.GIFTS.start + np.arange(7) * 0.34


@pytest.fixture
def fresh() -> Director:
    return Director(GIFT_BIRTHS)


@pytest.fixture
def director(fresh: Director) -> Director:
    """A show whose base is already planted, waiting for the twirl."""
    fresh.update(DT, Controls(release=(0.5, 0.5)))
    run(fresh, tl.PLANTED + 0.5)

    assert fresh.story == pytest.approx(tl.PLANTED)

    return fresh


def run(director: Director, seconds: float, **controls) -> None:
    for _ in range(int(seconds / DT)):
        director.update(DT, Controls(**controls))


def circle(director: Director, seconds: float, turns_per_second: float = 1.0) -> None:
    """Positive turns are clockwise on screen, like the gesture recognizer reports them."""
    omega = math.tau * turns_per_second
    run(director, seconds, omega=omega, circling=abs(omega) > 1.2)


def decorate(director: Director) -> None:
    """Twirls until the tree is decorated and ready for the gifts."""
    circle(director, 12.0)
    run(director, 1.0)

    assert director.decorated


def test_nothing_happens_without_gestures(fresh):
    run(fresh, 5.0)

    assert fresh.stage == Stage.INTRO
    assert fresh.story == 0


def test_twirling_alone_does_not_start_the_tree(fresh):
    circle(fresh, 3.0)

    assert fresh.stage == Stage.INTRO
    assert fresh.story == 0


def test_opening_the_hand_plants_the_base_at_a_natural_pace(fresh):
    fresh.update(DT, Controls(release=(0.2, 0.4)))

    assert fresh.stage == Stage.BUILD
    assert fresh.seed_x == 0.2
    assert "build" in fresh.events

    run(fresh, tl.SEED.end)

    assert fresh.story == pytest.approx(tl.SEED.end + DT, abs=2 * DT)

    run(fresh, 5.0)

    assert fresh.story == pytest.approx(tl.PLANTED)


def test_twirling_never_hurries_the_falling_drop(fresh):
    fresh.update(DT, Controls(release=(0.5, 0.5)))
    circle(fresh, tl.SEED.end - 2 * DT, turns_per_second=2.0)

    assert fresh.story < tl.SEED.end


def test_twirling_right_after_the_drop_lands_builds_without_waiting(fresh):
    fresh.update(DT, Controls(release=(0.5, 0.5)))
    run(fresh, tl.SEED.end + DT)
    landed = fresh.story
    circle(fresh, 1.0, turns_per_second=2.0)

    assert fresh.story > tl.PLANTED
    assert fresh.story - landed > 2.0 * 1.0


def test_twirling_during_the_planting_keeps_growing_steadily(fresh):
    fresh.update(DT, Controls(release=(0.5, 0.5)))
    run(fresh, tl.SEED.end + DT)
    steps = []

    for _ in range(90):
        before = fresh.story
        fresh.update(DT, Controls(omega=math.tau * 2.0, circling=True))
        steps.append(fresh.story - before)

    assert min(steps[5:]) > 0.8 * max(steps[5:])


def test_opening_the_hand_again_later_changes_nothing(director):
    circle(director, 1.0)
    target, seed = director.target, director.seed_x
    director.update(DT, Controls(release=(0.9, 0.5)))

    assert (director.target, director.seed_x) == (target, seed)


def test_circling_builds_the_tree_and_stops_at_the_gifts(director):
    circle(director, 1.0)

    assert director.stage == Stage.BUILD
    assert 0 < director.build_progress < 1

    decorate(director)
    run(director, 1.0)

    assert director.stage == Stage.GIFTS
    assert director.story == pytest.approx(tl.BUILT)
    assert "gifts" in director.events


def test_the_tree_grows_steadily_with_the_finger(director):
    steps = []

    for _ in range(60):
        before = director.story
        director.update(DT, Controls(omega=math.tau, circling=True))
        steps.append(director.story - before)

    assert min(steps[10:]) == pytest.approx(max(steps[10:]), rel=0.05)
    assert sum(steps) == pytest.approx(tl.BUILT / Director.BUILD_TURNS, rel=0.15)


def test_the_tree_stops_right_after_the_finger(director):
    circle(director, 2.0)
    stopped_at = director.story
    run(director, 1.0)

    assert director.story - stopped_at <= Director.MAX_LEAD + 1e-9


def test_building_pauses_when_the_finger_stops(director):
    circle(director, 2.0)
    run(director, 2.0)
    paused_at = director.story
    run(director, 2.0)

    assert director.story == paused_at
    assert director.stage == Stage.BUILD


def test_gifts_wait_for_the_finger_to_point_down(director):
    decorate(director)
    run(director, 5.0)

    assert director.stage == Stage.GIFTS
    assert director.gift_progress == 0


def test_pointing_down_drops_the_gifts_then_the_finale_plays(director):
    decorate(director)
    run(director, 0.25, pointing_down=True)
    run(director, 1.0)

    assert director.stage == Stage.GIFTS
    assert 0 < director.gift_progress < 1

    run(director, 3.0)

    assert director.stage == Stage.FINALE

    before = director.story
    run(director, 2.0)

    assert director.story == pytest.approx(before + 2.0, abs=DT)


def test_a_downward_swipe_drops_the_gifts(director):
    decorate(director)
    director.update(DT, Controls(drop=True))
    run(director, 4.0)

    assert director.stage == Stage.FINALE


def test_a_downward_swipe_does_nothing_before_the_tree_is_ready(director):
    circle(director, 1.0)
    before = director.target
    director.update(DT, Controls(drop=True))

    assert director.target == before
    assert director.stage == Stage.BUILD


def test_stretching_the_hands_zooms_within_limits(director):
    director.update(DT, Controls(zoom=1.2))

    assert director.zoom_target == pytest.approx(1.2**Director.STRETCH_GAIN)

    for _ in range(40):
        director.update(DT, Controls(zoom=0.9))

    assert director.zoom_target == Director.ZOOM_MIN
    run(director, 2.0)
    assert director.zoom == pytest.approx(Director.ZOOM_MIN, abs=1e-3)

    for _ in range(40):
        director.update(DT, Controls(zoom=1.1))

    assert director.zoom_target == Director.ZOOM_MAX


def test_the_mouse_wheel_still_zooms(director):
    director.zoom_by(1)

    assert director.zoom_target == pytest.approx(1.0 + Director.ZOOM_STEP)


def test_the_tree_turns_gently_with_the_finger_while_building(director):
    circle(director, 2.0, turns_per_second=2.0)

    assert director.stage == Stage.BUILD
    assert director.yaw_velocity == pytest.approx(Director.MAX_BUILD_SPIN, abs=0.02)

    run(director, 3.0)

    assert director.yaw_velocity == pytest.approx(Director.BASE_SPIN, abs=0.01)


def test_a_new_twirl_turns_the_tree_its_way_at_once(director):
    circle(director, 0.5, turns_per_second=-1.0)

    assert director.yaw_velocity < 0

    run(director, 3.0)

    assert director.yaw_velocity == pytest.approx(-Director.BASE_SPIN, abs=0.01)

    circle(director, 0.5, turns_per_second=1.0)

    assert director.yaw_velocity > 0


def test_building_takes_several_twirls_however_fast(director):
    circle(director, 1.0, turns_per_second=4.0)

    assert director.stage == Stage.BUILD
    assert director.story - tl.PLANTED < 0.5 * (tl.BUILT - tl.PLANTED)


def finish(director: Director) -> None:
    decorate(director)
    run(director, 5.0)

    assert director.stage == Stage.GIFTS


def test_a_clockwise_twirl_turns_the_front_of_the_tree_left(director):
    finish(director)
    circle(director, 1.5, turns_per_second=2.0)

    assert director.yaw_velocity > 2.0


def test_circling_spins_the_finished_tree_gently_and_keeps_the_direction(director):
    finish(director)
    circle(director, 1.5, turns_per_second=-2.0)

    assert -Director.MAX_SPIN - 1e-9 <= director.yaw_velocity < -2.0

    run(director, 1.0)

    assert director.yaw_velocity < -1.0

    run(director, 10.0)

    assert director.yaw_velocity == pytest.approx(-Director.BASE_SPIN, abs=0.05)

    circle(director, 1.0, turns_per_second=1.0)
    run(director, 10.0)

    assert director.yaw_velocity == pytest.approx(Director.BASE_SPIN, abs=0.05)


def test_a_misread_moment_never_turns_the_tree_around(director):
    finish(director)
    circle(director, 1.0, turns_per_second=2.0)
    before = director.yaw_velocity

    for _ in range(6):
        circle(director, 0.2, turns_per_second=-2.0)
        circle(director, 0.5, turns_per_second=2.0)

        assert director.yaw_velocity > 0.6 * before

    circle(director, 1.0, turns_per_second=-2.0)

    assert director.yaw_velocity < 0


def test_autoplay_runs_the_whole_show(director):
    director.play()
    run(director, tl.SIGNATURE + 1.0)

    assert director.stage == Stage.FINALE


def test_twirling_decorates_the_tree_but_never_lights_the_star(director):
    circle(director, 20.0, turns_per_second=2.0)

    assert director.stage == Stage.GIFTS
    assert director.star_age is None


def test_a_touch_lights_the_star_once_the_tree_is_decorated(director):
    circle(director, 12.0)
    director.update(DT, Controls(touch=True))
    run(director, 1.0)

    assert director.star_age == pytest.approx(1.0, abs=2 * DT)
    assert "star" in director.events


def test_a_touch_before_the_tree_is_decorated_does_nothing(director):
    circle(director, 1.0)
    director.update(DT, Controls(touch=True))

    assert director.star_age is None


def test_the_gifts_can_drop_before_the_star(director):
    decorate(director)
    director.update(DT, Controls(drop=True))
    run(director, 4.0)

    assert director.stage == Stage.FINALE
    assert director.star_age is None

    director.update(DT, Controls(touch=True))

    assert director.star_age is not None


def test_the_star_lights_by_itself_when_the_show_plays_alone(fresh):
    fresh.play()
    run(fresh, tl.STAR + 0.5)

    assert fresh.star_age == pytest.approx(0.5, abs=0.05)


def test_a_twirl_spins_the_tree_from_above_and_below_the_way_it_looks(director):
    decorate(director)

    for pitch in (Director.PITCH_MAX, Director.PITCH_MIN):
        director.tilt_by(pitch - director.pitch_target)
        run(director, 1.0)
        circle(director, 1.5, turns_per_second=2.0)
        expected = 1.0 if pitch > 0 else -1.0

        assert director.yaw_velocity * expected > 2.0
        assert director.pitch == pytest.approx(pitch, abs=1e-3)

        run(director, 12.0)


def test_the_view_stays_where_it_was_left(director):
    director.tilt_by(Director.PITCH_MIN - Director.PITCH)
    run(director, 1.0)
    circle(director, 3.0)
    run(director, 5.0)

    assert director.pitch == pytest.approx(Director.PITCH_MIN, abs=1e-3)


def test_tilting_the_view_stays_within_limits(fresh):
    fresh.update(DT, Controls(tilt=0.1))
    run(fresh, 1.0)

    assert fresh.pitch == pytest.approx(Director.PITCH + 0.1 * Director.TILT_GAIN, abs=1e-3)

    for _ in range(30):
        fresh.update(DT, Controls(tilt=0.1))

    run(fresh, 1.0)

    assert fresh.pitch == pytest.approx(Director.PITCH_MAX, abs=1e-3)

    for _ in range(60):
        fresh.update(DT, Controls(tilt=-0.1))

    run(fresh, 1.0)

    assert fresh.pitch == pytest.approx(Director.PITCH_MIN, abs=1e-3)


def test_the_view_follows_the_hands_closely(fresh):
    fresh.update(DT, Controls(tilt=0.05))
    run(fresh, 0.25)

    assert fresh.pitch - Director.PITCH > 0.9 * 0.05 * Director.TILT_GAIN
