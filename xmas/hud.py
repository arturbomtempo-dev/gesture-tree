"""The on-screen interface, kept to a minimum: a quiet title screen that says how to begin, a soft
glow that follows the fingertip, and nothing written once the show starts. How every gesture
works is left to the project's documentation.
"""

from __future__ import annotations

import math
from collections import deque

import pygame

from .camera import HandTracker, Status
from .director import Stage
from .gestures import Gesture
from .title import SANS

TITLE = "CHRISTMAS 2026"
GOLD = (236, 200, 130)
TEXT = (205, 214, 232)
MUTED = (130, 142, 168)
SOFT_RED = (235, 130, 140)

TRAIL_SECONDS = 0.6
TOAST_SECONDS = 2.0


class Hud:
    def __init__(self, width: int, height: int) -> None:
        self.fonts: dict[int, pygame.font.Font] = {}
        self.texts: dict[tuple, pygame.Surface] = {}
        self.trail: deque[tuple[float, float, float, tuple]] = deque()
        self.gesture: Gesture | None = None
        self.toast_text: str | None = None
        self.toast_at = -math.inf
        self.intro = 1.0
        self.resize(width, height)

    def resize(self, width: int, height: int) -> None:
        self.width, self.height = width, height
        self.u = min(height / 100, width / 78)

    def reset(self) -> None:
        self.trail.clear()
        self.gesture = None
        self.toast_text = None
        self.intro = 1.0

    def observe(self, gesture: Gesture, clock: float) -> None:
        self.gesture = gesture

        if not gesture.hand or gesture.cursor is None:
            return

        if gesture.pointing_down:
            color = (0.95, 0.75, 0.35)
        elif gesture.circling:
            color = (0.3, 0.9, 0.7)
        else:
            color = (0.45, 0.6, 0.9)

        x, y = gesture.cursor
        self.trail.append((clock, x * self.width, y * self.height, color))

    def toast(self, text: str, clock: float) -> None:
        """A short note for something done on the keyboard, such as switching cameras."""
        self.toast_text, self.toast_at = text, clock

    def update(self, dt: float, stage: Stage) -> None:
        target = 1.0 if stage == Stage.INTRO else 0.0
        rate = 5.0 if stage == Stage.INTRO else 8.0
        self.intro += (target - self.intro) * (1.0 - math.exp(-dt * rate))

    def draw_scene(self, screen: pygame.Surface, glow, clock: float) -> None:
        """The fingertip glow, drawn inside the scene so the bloom softens it."""
        while self.trail and clock - self.trail[0][0] > TRAIL_SECONDS:
            self.trail.popleft()

        hand = self.gesture is not None and self.gesture.hand

        if not hand and self.trail and clock - self.trail[-1][0] > 0.15:
            self.trail.clear()

        count = len(self.trail)

        for i, (t, x, y, color) in enumerate(self.trail):
            k = (1.0 - (clock - t) / TRAIL_SECONDS) * (0.35 + 0.65 * (i + 1) / count)
            r = self.u * (0.5 + 1.6 * k)
            glow.draw(screen, x, y, r, r, tuple(c * k * 0.9 for c in color))

        if self.trail and hand:
            _, x, y, color = self.trail[-1]
            pulse = 1.0 + 0.12 * math.sin(clock * 6)
            glow.draw(screen, x, y, self.u * 4.5 * pulse, self.u * 4.5 * pulse, tuple(c * 0.75 for c in color))
            glow.draw(screen, x, y, self.u * 1.4, self.u * 1.4, (1.0, 1.0, 1.0))

    def draw(self, screen: pygame.Surface, tracker: HandTracker | None, clock: float) -> None:
        if self.intro > 0.02:
            self._draw_intro(screen, tracker, clock, self.intro)

        self._draw_toast(screen, clock)

    def draw_paused(self, screen: pygame.Surface) -> None:
        label = self._spaced("PAUSED", self._size(1.3), MUTED)
        screen.blit(label, label.get_rect(center=(self.width // 2, self.height // 2)))

    def _draw_intro(self, screen: pygame.Surface, tracker: HandTracker | None, clock: float, alpha: float) -> None:
        alpha *= min(1.0, clock / 1.2)
        cx = self.width // 2
        cy = round(self.height * 0.42 - (1.0 - alpha) * self.u * 2)

        title = self._spaced(TITLE, self._size(3.2), GOLD, spacing=0.42)
        self._blit(screen, title, title.get_rect(center=(cx, cy)), alpha)

        y = cy + title.get_height() // 2 + round(self.u * 2.2)
        rule = pygame.Surface((round(self.u * 12), max(1, round(self.u * 0.12))), pygame.SRCALPHA)
        rule.fill((*GOLD, 90))
        self._blit(screen, rule, rule.get_rect(center=(cx, y)), alpha)

        text, color = self._status(tracker)
        breathe = 0.65 + 0.35 * math.sin(clock * 2.2)
        hint = self._text(text, self._size(1.45), color)
        self._blit(screen, hint, hint.get_rect(center=(cx, y + round(self.u * 3.2))), alpha * breathe)

        if tracker is not None and tracker.status == Status.DOWNLOADING:
            width, height = round(self.u * 16), max(2, round(self.u * 0.25))
            bar = pygame.Surface((width, height), pygame.SRCALPHA)
            bar.fill((255, 255, 255, 30))
            pygame.draw.rect(bar, (*GOLD, 200), (0, 0, max(height, round(width * tracker.progress)), height))
            self._blit(screen, bar, bar.get_rect(midtop=(cx, y + round(self.u * 5.4))), alpha)

    def _status(self, tracker: HandTracker | None) -> tuple[str, tuple]:
        if tracker is None:
            return "Press Enter to begin", MUTED

        if tracker.status == Status.DOWNLOADING:
            return f"Preparing the camera  {tracker.progress * 100:.0f}%", MUTED

        if tracker.status == Status.STARTING:
            return "Starting the camera", MUTED

        if tracker.status in (Status.WAITING, Status.FAILED):
            return tracker.detail, SOFT_RED

        if self.gesture is None or not self.gesture.hand:
            return "Show your hand and open it to begin", TEXT

        return "Now open your hand", TEXT

    def _draw_toast(self, screen: pygame.Surface, clock: float) -> None:
        age = clock - self.toast_at

        if self.toast_text is None or age > TOAST_SECONDS:
            return

        alpha = min(1.0, age / 0.2, (TOAST_SECONDS - age) / 0.5)
        img = self._text(self.toast_text, self._size(1.2), MUTED)
        self._blit(screen, img, img.get_rect(midbottom=(self.width // 2, self.height - round(self.u * 3))), alpha)

    def _size(self, k: float) -> int:
        return max(10, round(self.u * k))

    def _font(self, size: int) -> pygame.font.Font:
        if size not in self.fonts:
            self.fonts[size] = pygame.font.SysFont(SANS, size)

        return self.fonts[size]

    def _text(self, text: str, size: int, color) -> pygame.Surface:
        key = (text, size, tuple(color))
        surf = self.texts.get(key)

        if surf is None:
            if len(self.texts) > 200:
                self.texts.clear()

            surf = self._font(size).render(text, True, color)
            self.texts[key] = surf

        return surf

    def _spaced(self, text: str, size: int, color, spacing: float = 0.3) -> pygame.Surface:
        key = ("spaced", text, size, tuple(color), spacing)
        surf = self.texts.get(key)

        if surf is None:
            glyphs = [self._font(size).render(c, True, color) for c in text]
            gap = round(size * spacing)
            width = sum(g.get_width() for g in glyphs) + gap * (len(glyphs) - 1)
            surf = pygame.Surface((max(1, width), glyphs[0].get_height()), pygame.SRCALPHA)
            x = 0

            for glyph in glyphs:
                surf.blit(glyph, (x, 0))
                x += glyph.get_width() + gap

            self.texts[key] = surf

        return surf

    @staticmethod
    def _blit(screen: pygame.Surface, surf: pygame.Surface, rect: pygame.Rect, alpha: float) -> None:
        if alpha <= 0.01:
            return

        if alpha < 0.99:
            surf = surf.copy()
            surf.set_alpha(round(255 * alpha))

        screen.blit(surf, rect)
