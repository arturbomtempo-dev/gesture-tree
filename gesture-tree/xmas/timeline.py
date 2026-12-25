"""When each part of the show happens, in seconds of story time."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Span:
    start: float
    end: float

    def progress(self, t: float) -> float:
        return min(1.0, max(0.0, (t - self.start) / (self.end - self.start)))


SEED = Span(0.0, 0.5)
SNOWBED = Span(0.5, 2.2)
TRUNK = Span(1.6, 2.7)
PLANTED = TRUNK.end
NEEDLES = Span(2.5, 10.5)
TINSEL = Span(10.0, 12.6)
LIGHTS = Span(11.0, 14.2)
ORNAMENTS = Span(13.2, 16.6)
DECORATED = 16.7
STAR = 16.8
BUILT = 18.2
GIFTS = Span(18.4, 21.4)
GIFT_FALL = 0.85
TITLE = 22.0
SUBTITLE = 24.6
SIGNATURE = 27.6


def ease_out_back(t: float, k: float = 1.9) -> float:
    t = min(1.0, max(0.0, t)) - 1.0
    return 1.0 + t * t * ((k + 1.0) * t + k)


def ease_out_bounce(t: float) -> float:
    t = min(1.0, max(0.0, t))
    n, d = 7.5625, 2.75

    if t < 1 / d:
        return n * t * t

    if t < 2 / d:
        t -= 1.5 / d
        return n * t * t + 0.75

    if t < 2.5 / d:
        t -= 2.25 / d
        return n * t * t + 0.9375

    t -= 2.625 / d

    return n * t * t + 0.984375
