"""The on-screen interface, kept to a minimum: a quiet title screen that says how to begin, a soft
glow that follows the fingertip, and a small live camera card in the top right corner that
shows the person and the hands it sees. Nothing else is written once the show starts; how
every gesture works is left to the project's documentation.
"""

from __future__ import annotations

import math
from collections import deque

import numpy as np
import pygame

from .camera import CONNECTIONS, HandTracker, Status
from .director import Stage
from .gestures import Gesture, Pose
from .title import SANS

TITLE = "CHRISTMAS 2026"
GOLD = (236, 200, 130)
TEXT = (205, 214, 232)
MUTED = (130, 142, 168)
SOFT_RED = (235, 130, 140)
ACCENT = (120, 230, 190)
LIVE_RED = (240, 90, 105)
AMBER = (250, 185, 80)
DIM = (78, 88, 112)
CARD = (9, 14, 28, 205)
BORDER = (255, 255, 255, 34)

TRAIL_SECONDS = 0.6
TOAST_SECONDS = 2.0


class Hud:
    def __init__(self, width: int, height: int) -> None:
        self.fonts: dict[int, pygame.font.Font] = {}
        self.texts: dict[tuple, pygame.Surface] = {}
        self.trail: deque[tuple[float, float, float, tuple]] = deque()
        self.gesture: Gesture | None = None
        self.preview: pygame.Surface | None = None
        self.masks: dict[tuple, pygame.Surface] = {}
        self.last_drop = -math.inf
        self.last_pinch = -math.inf
        self.toast_text: str | None = None
        self.toast_at = -math.inf
        self.intro = 1.0
        self.resize(width, height)

    def resize(self, width: int, height: int) -> None:
        self.width, self.height = width, height
        self.u = min(height / 100, width / 78)
        self.margin = round(self.u * 2.2)

    def reset(self) -> None:
        self.trail.clear()
        self.gesture = None
        self.toast_text = None
        self.intro = 1.0

    def observe(self, gesture: Gesture, clock: float, frame: np.ndarray | None = None) -> None:
        self.gesture = gesture

        if frame is not None:
            h, w = frame.shape[:2]
            self.preview = pygame.image.frombytes(frame.tobytes(), (w, h), "RGB")

        if gesture.drop:
            self.last_drop = clock

        if gesture.pinch:
            self.last_pinch = clock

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

        self._draw_camera(screen, tracker, clock)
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

    def _draw_camera(self, screen: pygame.Surface, tracker: HandTracker | None, clock: float) -> None:
        """The live camera card: the mirrored picture with the hands it tracks drawn on top."""
        if tracker is None:
            return

        u = self.u
        width = min(max(round(self.width * 0.27), 210), round(u * 34))
        pad = round(u * 1.2)
        header = round(u * 3.2)
        view_w = width - pad * 2
        view_h = round(view_w / max(1.0, tracker.aspect))
        rect = pygame.Rect(self.width - self.margin - width, self.margin, width, header + view_h + pad)
        radius = round(u * 1.6)
        card = pygame.Surface(rect.size, pygame.SRCALPHA)
        pygame.draw.rect(card, CARD, card.get_rect(), border_radius=radius)
        pygame.draw.rect(card, BORDER, card.get_rect(), width=1, border_radius=radius)
        screen.blit(card, rect)

        live = tracker.status == Status.RUNNING
        dot_color = (LIVE_RED if live else AMBER) if tracker.status != Status.FAILED else DIM
        dot = max(3, round(u * 0.5))
        pulse = 0.6 + 0.4 * math.sin(clock * 4) if live else 1.0
        cy = rect.y + header // 2
        pygame.draw.circle(screen, tuple(round(c * pulse) for c in dot_color), (rect.x + pad + dot, cy), dot)
        label = self._spaced("LIVE" if live else "CAMERA", self._size(1.05), TEXT if live else MUTED, spacing=0.22)
        screen.blit(label, (rect.x + pad + dot * 3, cy - label.get_height() // 2))

        if live:
            text, color = self._gesture_label(clock)
            chip = self._text(text, self._size(1.15), color)
            screen.blit(chip, (rect.right - pad - chip.get_width(), cy - chip.get_height() // 2))

        view = pygame.Rect(rect.x + pad, rect.y + header, view_w, view_h)
        surf = pygame.Surface(view.size, pygame.SRCALPHA)
        surf.fill((4, 7, 15, 255))

        if live and self.preview is not None:
            frame = pygame.transform.smoothscale(self.preview, view.size)
            frame.fill((170, 170, 185), special_flags=pygame.BLEND_RGB_MULT)
            surf.blit(frame, (0, 0))
            self._draw_skeleton(surf, view.size)
        else:
            self._draw_camera_status(surf, tracker, view.size)

        surf.blit(self._rounded_mask(view.size, round(u * 1.0)), (0, 0), special_flags=pygame.BLEND_RGBA_MIN)
        screen.blit(surf, view)

    def _gesture_label(self, clock: float) -> tuple[str, tuple]:
        g = self.gesture

        if g is None or not g.hand:
            return "No hand", MUTED

        if clock - self.last_pinch < 0.8:
            return "Star", GOLD

        if g.tilting:
            return "Tilting", TEXT

        if g.zooming:
            return "Zooming", TEXT

        if clock - self.last_drop < 0.8 or g.pointing_down:
            return "Pointing down", GOLD

        if g.circling:
            return "Twirling", ACCENT

        labels = {Pose.POINT: "Index finger", Pose.OPEN: "Open hand", Pose.FIST: "Fist"}

        return labels.get(g.pose, "Hand"), TEXT

    def _draw_skeleton(self, surf: pygame.Surface, size: tuple[int, int]) -> None:
        g = self.gesture

        if g is None or not g.hands:
            return

        w, h = size
        line = max(1, round(self.u * 0.22))
        tips = []

        for landmarks in g.hands:
            points = [(float(x) * w, float(y) * h) for x, y, _ in landmarks]
            tips.append(points[8])

            for a, b in CONNECTIONS:
                pygame.draw.line(surf, (*ACCENT, 200), points[a], points[b], line)

            for p in points:
                pygame.draw.circle(surf, (255, 255, 255, 230), p, max(2, round(self.u * 0.32)))

        color = GOLD if g.pointing_down else ACCENT
        pygame.draw.circle(surf, color, tips[0], max(4, round(self.u * 0.7)))
        pygame.draw.circle(surf, color, tips[0], max(7, round(self.u * 1.3)), width=max(1, round(self.u * 0.2)))

    def _draw_camera_status(self, surf: pygame.Surface, tracker: HandTracker, size: tuple[int, int]) -> None:
        w, h = size
        texts = {Status.DOWNLOADING: "Preparing", Status.WAITING: "Camera off", Status.FAILED: "Camera off"}
        text = texts.get(tracker.status, "Starting")
        img = self._text(text, self._size(1.2), MUTED)
        surf.blit(img, img.get_rect(center=(w // 2, h // 2)))

        if tracker.status == Status.DOWNLOADING:
            bar_h, bar_w = max(3, round(self.u * 0.4)), round(w * 0.6)
            x, y = (w - bar_w) // 2, h // 2 + img.get_height()
            pygame.draw.rect(surf, (255, 255, 255, 30), (x, y, bar_w, bar_h), border_radius=bar_h)
            pygame.draw.rect(
                surf, AMBER, (x, y, max(bar_h, round(bar_w * tracker.progress)), bar_h), border_radius=bar_h
            )

    def _rounded_mask(self, size: tuple[int, int], radius: int) -> pygame.Surface:
        key = (size, radius)

        if key not in self.masks:
            mask = pygame.Surface(size, pygame.SRCALPHA)
            pygame.draw.rect(mask, (255, 255, 255, 255), mask.get_rect(), border_radius=radius)
            self.masks[key] = mask

        return self.masks[key]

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
