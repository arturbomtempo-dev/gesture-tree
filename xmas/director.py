"""Drives the show from the user's hands: opening the hand lets a drop of light fall and plant
the base of the tree, twirling the index finger builds the rest, moving or pointing it down
drops the gifts, stretching both open hands apart or together zooms, and, once
the tree is finished, twirling spins it like a flywheel that keeps some momentum after the hand
stops.

The story has a playhead (what is on screen) and a target (where the gestures asked it to go).
While building, the target grows every frame with the smoothed speed of the twirling finger,
so the tree grows at the pace of the hand and stops right after it. The playhead chases the
target at a limited speed, so the build always looks smooth. Gifts overlap in the air, so
pointing down releases all of them at once instead of pausing midway.

The tree turns like a carousel pushed by the bottom of the finger's loop, which is the side
nearest to the camera when the finger stirs the air: a clockwise loop on screen moves the
front of the tree to the left. A twirl has to keep its new direction for a moment before the
tree follows it, so a misread frame never yanks the tree the other way.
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


class Director:
    BUILD_TURNS = 6.0
    BUILD_OMEGA = 4.0 * math.pi
    BUILD_RATE = 6.0
    MAX_LEAD = 0.4
    ZOOM_STEP = 0.2
    ZOOM_MIN, ZOOM_MAX = 0.6, 1.6
    STRETCH_GAIN = 0.7
    BASE_SPIN = 0.32
    SPIN_GAIN = 0.25
    MAX_SPIN = 2.5
    GRIP_RATE = 3.0
    COAST_RATE = 0.6
    TURN_AROUND = 0.35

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
        self.base_spin = self.BASE_SPIN
        self.yaw_velocity = self.BASE_SPIN
        self.heading = 1.0
        self.seed_x = 0.5
        self.against = 0.0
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

    def update(self, dt: float, controls: Controls) -> None:
        stage = self.stage

        self._advance_target(dt, stage, controls)

        building = stage in (Stage.INTRO, Stage.BUILD) and self.story >= tl.PLANTED
        rate = self.BUILD_RATE if building and not self.autoplay else 1.0
        self.story += min(max(0.0, self.target - self.story), dt * rate)

        if self.stage != stage:
            self.events.append(self.stage.value)

        if controls.zoom != 1.0:
            stretched = self.zoom_target * controls.zoom**self.STRETCH_GAIN
            self.zoom_target = min(self.ZOOM_MAX, max(self.ZOOM_MIN, stretched))

        self.zoom += (self.zoom_target - self.zoom) * (1.0 - math.exp(-dt * 6.0))
        self._spin(dt, controls)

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
            if controls.circling and self.story >= tl.PLANTED:
                gain = min(abs(controls.omega), self.BUILD_OMEGA) * dt * tl.BUILT / (self.BUILD_TURNS * math.tau)
                self.target = min(tl.BUILT, self.story + self.MAX_LEAD, max(self.target, self.story) + gain)
            return

        if controls.pointing_down or controls.drop:
            self.target = self.gifts_done

    def _spin(self, dt: float, controls: Controls) -> None:
        """Turns the finished tree with the twirl and lets it coast afterwards. While building,
        the twirl only sets which way the tree idles."""
        built = self.stage in (Stage.GIFTS, Stage.FINALE)
        turning = controls.circling and controls.omega != 0.0 and self._steady(dt, controls.omega)

        if turning:
            self.base_spin = math.copysign(self.BASE_SPIN, self.heading)

        if built and turning:
            goal = math.copysign(min(self.MAX_SPIN, abs(controls.omega) * self.SPIN_GAIN), self.heading)
            rate = self.GRIP_RATE
        else:
            goal = self.base_spin
            rate = self.COAST_RATE if built else self.GRIP_RATE

        self.yaw_velocity += (goal - self.yaw_velocity) * (1.0 - math.exp(-dt * rate))

    def _steady(self, dt: float, omega: float) -> bool:
        """Whether the twirl goes the way the tree already follows; a new way takes over once it lasts."""
        if math.copysign(1.0, omega) == self.heading:
            self.against = 0.0
            return True

        self.against += dt

        if self.against < self.TURN_AROUND:
            return False

        self.heading, self.against = -self.heading, 0.0

        return True
