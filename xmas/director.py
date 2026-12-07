"""Drives the show from the user's hands: opening the hand lets a drop of light fall and plant
the base of the tree, twirling the index finger builds and decorates it, snapping the fingers
lights the star on top, moving or pointing the finger down drops the gifts, moving both hands
down or up together tilts the view to see the tree from above or below, stretching both open
hands apart or together zooms, and, once the tree is finished, twirling spins it like a
flywheel that keeps some momentum after the hand stops.

The story has a playhead (what is on screen) and a target (where the gestures asked it to go).
While building, the target grows every frame with the smoothed speed of the twirling finger,
so the tree grows at the pace of the hand and stops right after it. The playhead chases the
target at a limited speed, so the build always looks smooth. Gifts overlap in the air, so
pointing down releases all of them at once instead of pausing midway.

The tree turns with the twirl like a carousel pushed by the bottom of the finger's loop: a
clockwise loop on screen moves the front of the tree to the left. It follows the finger while
it is being built (gently, so the build stays readable) and after (faster, with momentum). A
new twirl sets the way at once; reversing in the middle of a twirl has to last a moment
before the tree follows, so a misread frame never yanks the tree the other way.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from enum import Enum

import numpy as np

from . import timeline as tl


class Stage(Enum):
    INTRO = "intro"
    BUILD = "build"
    GIFTS = "gifts"
    FINALE = "finale"


@dataclass
class Controls:
    omega: float = 0.0
    circling: bool = False
    pointing_down: bool = False
    zoom: float = 1.0
    drop: bool = False
    release: tuple[float, float] | None = None
    snap: bool = False
    tilt: float = 0.0


class Director:
    BUILD_TURNS = 6.0
    BUILD_OMEGA = 4.0 * math.pi
    BUILD_RATE = 6.0
    MAX_LEAD = 0.4
    ZOOM_STEP = 0.2
    ZOOM_MIN, ZOOM_MAX = 0.6, 1.6
    STRETCH_GAIN = 0.7
    PITCH = 0.24
    PITCH_MIN, PITCH_MAX = -0.55, 1.3
    TILT_GAIN = 4.0
    TILT_RATE = 10.0
    BASE_SPIN = 0.32
    SPIN_GAIN = 0.25
    MAX_SPIN = 2.5
    GRIP_RATE = 3.0
    COAST_RATE = 0.6
    TURN_AROUND = 0.35
    BUILD_SPIN_GAIN = 0.08
    MAX_BUILD_SPIN = 0.9
    NEW_TWIRL = 0.5

    def __init__(self, gift_births: np.ndarray) -> None:
        self.gift_births = np.sort(np.asarray(gift_births, float))
        self.gift_landings = self.gift_births + tl.GIFT_FALL
        self.gifts_done = float(self.gift_landings.max()) if len(self.gift_landings) else tl.GIFTS.end
        self.reset()

    def reset(self) -> None:
        self.story = 0.0
        self.target = 0.0
        self.autoplay = False
        self.zoom = self.zoom_target = 1.0
        self.pitch = self.pitch_target = self.PITCH
        self.base_spin = self.BASE_SPIN
        self.yaw_velocity = self.BASE_SPIN
        self.heading = 1.0
        self.seed_x = 0.5
        self.against = 0.0
        self.untwirled = math.inf
        self.events: list[str] = []

    @property
    def stage(self) -> Stage:
        if self.story >= self.gifts_done:
            return Stage.FINALE

        if self.story >= tl.BUILT:
            return Stage.GIFTS

        if self.story > 0 or self.target > 0:
            return Stage.BUILD

        return Stage.INTRO

    @property
    def build_progress(self) -> float:
        return min(1.0, self.story / tl.BUILT)

    @property
    def gift_progress(self) -> float:
        return min(1.0, max(0.0, (self.story - tl.BUILT) / (self.gifts_done - tl.BUILT)))

    def play(self) -> None:
        self.autoplay = True

    def zoom_by(self, steps: float) -> None:
        self.zoom_target = min(self.ZOOM_MAX, max(self.ZOOM_MIN, self.zoom_target + steps * self.ZOOM_STEP))

    def tilt_by(self, radians: float) -> None:
        """Turns the view up (positive, looking from above) or down, within limits."""
        self.pitch_target = min(self.PITCH_MAX, max(self.PITCH_MIN, self.pitch_target + radians))

    @property
    def decorated(self) -> bool:
        """Whether the tree is decorated and waits for the snap that lights the star."""
        return tl.DECORATED - 1e-6 <= self.story < tl.BUILT and not self.autoplay

    def update(self, dt: float, controls: Controls) -> None:
        stage = self.stage

        self._advance_target(dt, stage, controls)
        self.story += min(max(0.0, self.target - self.story), dt * self._pace(stage, controls))

        if self.stage != stage:
            self.events.append(self.stage.value)

        if controls.zoom != 1.0:
            stretched = self.zoom_target * controls.zoom**self.STRETCH_GAIN
            self.zoom_target = min(self.ZOOM_MAX, max(self.ZOOM_MIN, stretched))

        self.zoom += (self.zoom_target - self.zoom) * (1.0 - math.exp(-dt * 6.0))

        if controls.tilt:
            self.tilt_by(controls.tilt * self.TILT_GAIN)

        self.pitch += (self.pitch_target - self.pitch) * (1.0 - math.exp(-dt * self.TILT_RATE))
        self._spin(dt, controls)

    def _twirl_pace(self, controls: Controls) -> float:
        """How fast the twirl asks the story to move, in story seconds per second."""
        if not controls.circling:
            return 0.0

        return min(abs(controls.omega), self.BUILD_OMEGA) * tl.BUILT / (self.BUILD_TURNS * math.tau)

    def _pace(self, stage: Stage, controls: Controls) -> float:
        """How fast the playhead may chase the target. The base grows at its own natural pace,
        or as fast as the twirl once the drop has landed, so twirling right away never waits."""
        if self.autoplay or stage not in (Stage.INTRO, Stage.BUILD):
            return 1.0

        if self.story >= tl.DECORATED - 1e-6:
            return 1.0

        if self.story >= tl.PLANTED:
            return self.BUILD_RATE

        if self.story < tl.SEED.end:
            return 1.0

        return min(self.BUILD_RATE, max(1.0, self._twirl_pace(controls)))

    def _advance_target(self, dt: float, stage: Stage, controls: Controls) -> None:
        if self.autoplay or stage == Stage.FINALE:
            self.target = math.inf
            return

        if stage == Stage.INTRO:
            if controls.release is not None:
                self.seed_x = controls.release[0]
                self.target = tl.PLANTED
            return

        if stage == Stage.BUILD:
            if controls.snap and self.decorated:
                self.target = tl.BUILT
                return

            if controls.circling and self.story >= tl.SEED.end and self.target < tl.DECORATED:
                gain = self._twirl_pace(controls) * dt
                reach = min(tl.DECORATED, self.story + self.MAX_LEAD, max(self.target, self.story) + gain)
                self.target = max(self.target, reach)
            return

        if controls.pointing_down or controls.drop:
            self.target = self.gifts_done

    def _spin(self, dt: float, controls: Controls) -> None:
        """Turns the tree with the twirl: gently while it is being built, faster once it is
        finished, and lets it coast back to its idle spin, the same way, afterwards."""
        built = self.stage in (Stage.GIFTS, Stage.FINALE)
        twirling = controls.circling and controls.omega != 0.0
        turning = twirling and self._steady(dt, controls.omega)
        self.untwirled = 0.0 if twirling else self.untwirled + dt

        if turning:
            self.base_spin = math.copysign(self.BASE_SPIN, self.heading)
            gain, cap = (self.SPIN_GAIN, self.MAX_SPIN) if built else (self.BUILD_SPIN_GAIN, self.MAX_BUILD_SPIN)
            speed = max(self.BASE_SPIN, min(cap, abs(controls.omega) * gain))
            goal = math.copysign(speed, self.heading)
            rate = self.GRIP_RATE
        else:
            goal = self.base_spin
            rate = self.COAST_RATE if built else self.GRIP_RATE

        self.yaw_velocity += (goal - self.yaw_velocity) * (1.0 - math.exp(-dt * rate))

    def _steady(self, dt: float, omega: float) -> bool:
        """Whether the tree should follow the twirl now. A new twirl sets the way at once; in the
        middle of a twirl, a new way takes over only once it lasts."""
        way = math.copysign(1.0, omega)

        if self.untwirled >= self.NEW_TWIRL:
            self.heading, self.against = way, 0.0

        if way == self.heading:
            self.against = 0.0
            return True

        self.against += dt

        if self.against < self.TURN_AROUND:
            return False

        self.heading, self.against = way, 0.0

        return True
