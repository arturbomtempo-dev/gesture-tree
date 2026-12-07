"""On-screen interface: welcome panel, gesture guide, live camera card, finger trail and toasts."""

from __future__ import annotations

import math
from collections import deque
from dataclasses import dataclass

import numpy as np
import pygame

from . import timeline as tl
from .camera import CONNECTIONS, HandTracker, Status
from .director import Director, Stage
from .gestures import Gesture, Pose
from .title import SANS

TEXT = (226, 232, 245)
MUTED = (140, 150, 175)
DIM = (78, 88, 112)
ACCENT = (120, 230, 190)
GOLD = (255, 200, 90)
RED = (240, 90, 105)
AMBER = (250, 185, 80)
CARD = (9, 14, 28, 205)
BORDER = (255, 255, 255, 34)

TRAIL_SECONDS = 0.6

HINT = (
    "Enter  play automatically   ·   C  switch camera   ·   F  fullscreen   ·   S  save image   ·   R  restart"
    "   ·   Q  quit"
)

TOASTS = {
    "build": ("Planted! Now twirl your index finger to grow the tree", ACCENT, 4.0),
    "gifts": ("The tree is ready! Swipe your finger down to drop the gifts", GOLD, 6.0),
    "finale": ("Merry Christmas! Keep circling to spin the tree", RED, 5.0),
}
GUIDANCE = {"build", "gifts", "finale"}


@dataclass(frozen=True)
class Step:
    icon: str
    title: str
    description: str
    state: str
    progress: float | None = None


class Painter:
    """Cached fonts, text and icons, so drawing the interface every frame stays cheap."""

    def __init__(self) -> None:
        self.fonts: dict[tuple[int, bool], pygame.font.Font] = {}
        self.texts: dict[tuple, pygame.Surface] = {}
        self.icons: dict[tuple, pygame.Surface] = {}
        self.masks: dict[tuple, pygame.Surface] = {}

    def font(self, size: int, bold: bool = False) -> pygame.font.Font:
        key = (size, bold)

        if key not in self.fonts:
            self.fonts[key] = pygame.font.SysFont(SANS, size, bold=bold)

        return self.fonts[key]

    def text(self, text: str, size: int, color, bold: bool = False) -> pygame.Surface:
        key = (text, size, tuple(color), bold)
        surf = self.texts.get(key)

        if surf is None:
            if len(self.texts) > 600:
                self.texts.clear()

            surf = self.font(size, bold).render(text, True, color)
            self.texts[key] = surf

        return surf

    def spaced(self, text: str, size: int, color, spacing: float = 0.22) -> pygame.Surface:
        key = ("spaced", text, size, tuple(color))
        surf = self.texts.get(key)

        if surf is None:
            glyphs = [self.font(size, True).render(c, True, color) for c in text]
            gap = round(size * spacing)
            width = sum(g.get_width() for g in glyphs) + gap * (len(glyphs) - 1)
            surf = pygame.Surface((max(1, width), glyphs[0].get_height()), pygame.SRCALPHA)
            x = 0

            for glyph in glyphs:
                surf.blit(glyph, (x, 0))
                x += glyph.get_width() + gap

            self.texts[key] = surf

        return surf

    def wrap(self, text: str, size: int, width: int, bold: bool = False) -> list[str]:
        font = self.font(size, bold)
        lines, line = [], ""

        for word in text.split():
            candidate = f"{line} {word}".strip()

            if line and font.size(candidate)[0] > width:
                lines.append(line)
                line = word
            else:
                line = candidate

        return [*lines, line] if line else lines

    def icon(self, kind: str, size: int, color) -> pygame.Surface:
        key = (kind, size, tuple(color))

        if key not in self.icons:
            self.icons[key] = _draw_icon(kind, size, color)

        return self.icons[key]

    def rounded_mask(self, size: tuple[int, int], radius: int) -> pygame.Surface:
        key = (size, radius)

        if key not in self.masks:
            mask = pygame.Surface(size, pygame.SRCALPHA)
            pygame.draw.rect(mask, (255, 255, 255, 255), mask.get_rect(), border_radius=radius)
            self.masks[key] = mask

        return self.masks[key]


def _arrowhead(surf: pygame.Surface, color, tip, direction, length: float) -> None:
    dx, dy = direction
    norm = math.hypot(dx, dy) or 1.0
    dx, dy = dx / norm, dy / norm
    nx, ny = -dy, dx
    bx, by = tip[0] - dx * length, tip[1] - dy * length
    points = [
        tip,
        (bx + nx * length * 0.62, by + ny * length * 0.62),
        (bx - nx * length * 0.62, by - ny * length * 0.62),
    ]

    pygame.draw.polygon(surf, color, points)


def _draw_icon(kind: str, size: int, color) -> pygame.Surface:
    big = size * 4
    surf = pygame.Surface((big, big), pygame.SRCALPHA)
    width = max(3, round(big * 0.085))
    c = big / 2
    head = big * 0.2

    if kind == "seed":
        drop = [(c, big * 0.1)]
        angles = np.linspace(-0.15 * math.pi, 1.15 * math.pi, 32)
        drop += [(c + big * 0.2 * math.cos(a), big * 0.5 + big * 0.2 * math.sin(a)) for a in angles]
        pygame.draw.polygon(surf, color, drop, width)
        rx, ry, cy = big * 0.38, big * 0.08, big * 0.86
        pygame.draw.ellipse(surf, color, (c - rx, cy - ry, rx * 2, ry * 2), max(2, width // 2))

    elif kind == "circle":
        r = big * 0.3
        start, end = -math.pi / 2 + 0.55, -math.pi / 2 + 0.55 + math.tau * 0.82
        angles = np.linspace(start, end, 48)
        points = [(c + r * math.cos(a), c + r * math.sin(a)) for a in angles]
        pygame.draw.lines(surf, color, False, points, width)
        _arrowhead(surf, color, points[-1], (-math.sin(end), math.cos(end)), head)
        pygame.draw.circle(surf, color, (c, c), big * 0.06)

    elif kind == "down":
        pygame.draw.line(surf, color, (c, big * 0.16), (c, big * 0.7), width)
        _arrowhead(surf, color, (c, big * 0.86), (0, 1), head)
        pygame.draw.line(surf, color, (c - big * 0.22, big * 0.94), (c + big * 0.22, big * 0.94), width // 2)

    elif kind == "zoom":
        pygame.draw.line(surf, color, (big * 0.2, c), (big * 0.8, c), width)
        _arrowhead(surf, color, (big * 0.92, c), (1, 0), head)
        _arrowhead(surf, color, (big * 0.08, c), (-1, 0), head)

    elif kind == "spin":
        tree = [(c, big * 0.12), (c + big * 0.17, big * 0.5), (c - big * 0.17, big * 0.5)]
        pygame.draw.polygon(surf, color, tree)
        rx, ry, cy = big * 0.4, big * 0.13, big * 0.66
        angles = np.linspace(math.pi * 0.08, math.pi * 1.9, 48)
        points = [(c + rx * math.cos(a), cy + ry * math.sin(a)) for a in angles]
        pygame.draw.lines(surf, color, False, points, width)
        end = angles[-1]
        _arrowhead(surf, color, points[-1], (-rx * math.sin(end), ry * math.cos(end)), head)

    elif kind == "check":
        points = [(big * 0.24, big * 0.52), (big * 0.43, big * 0.7), (big * 0.78, big * 0.3)]
        pygame.draw.lines(surf, color, False, points, round(width * 1.3))

    return pygame.transform.smoothscale(surf, (size, size))


class Hud:
    def __init__(self, width: int, height: int) -> None:
        self.paint = Painter()
        self.trail: deque[tuple[float, float, float, tuple]] = deque()
        self.toasts: list[tuple[str, tuple, float, float]] = []
        self.gesture: Gesture | None = None
        self.preview: pygame.Surface | None = None
        self.last_drop = -math.inf
        self.intro = 1.0
        self.resize(width, height)

    def resize(self, width: int, height: int) -> None:
        self.width, self.height = width, height
        self.u = min(height / 100, width / 78)
        self.margin = round(self.u * 2.2)

    def reset(self) -> None:
        self.trail.clear()
        self.toasts.clear()
        self.gesture = None
        self.intro = 1.0

    def _size(self, k: float) -> int:
        return max(10, round(self.u * k))

    def observe(self, gesture: Gesture, preview, clock: float, stage: Stage) -> None:
        self.gesture = gesture

        if preview is not None:
            h, w = preview.shape[:2]
            self.preview = pygame.image.frombytes(preview.tobytes(), (w, h), "RGB")

        if gesture.drop:
            self.last_drop = clock

        if gesture.hand and gesture.cursor is not None:
            built = stage in (Stage.GIFTS, Stage.FINALE)

            if gesture.pointing_down:
                color = (0.95, 0.3, 0.35)
            elif gesture.circling:
                color = (1.0, 0.72, 0.25) if built else (0.3, 0.9, 0.7)
            else:
                color = (0.45, 0.6, 0.9)

            x, y = gesture.cursor
            self.trail.append((clock, x * self.width, y * self.height, color))

    def notify(self, event: str, clock: float, guided: bool) -> None:
        if event not in TOASTS or (event in GUIDANCE and not guided):
            return

        text, color, seconds = TOASTS[event]
        self.toast(text, clock, color, seconds)

    def toast(self, text: str, clock: float, color=TEXT, seconds: float = 2.4) -> None:
        self.toasts = [t for t in self.toasts if t[0] != text][-1:]
        self.toasts.append((text, color, clock, seconds))

    def draw_scene(self, screen: pygame.Surface, glow, clock: float) -> None:
        while self.trail and clock - self.trail[0][0] > TRAIL_SECONDS:
            self.trail.popleft()

        if self.gesture is None or not self.gesture.hand:
            if self.trail and clock - self.trail[-1][0] > 0.15:
                self.trail.clear()

        count = len(self.trail)

        for i, (t, x, y, color) in enumerate(self.trail):
            k = (1.0 - (clock - t) / TRAIL_SECONDS) * (0.35 + 0.65 * (i + 1) / count)
            r = self.u * (0.5 + 1.6 * k)
            glow.draw(screen, x, y, r, r, tuple(c * k * 0.9 for c in color))

        if self.trail and self.gesture is not None and self.gesture.hand:
            _, x, y, color = self.trail[-1]
            pulse = 1.0 + 0.12 * math.sin(clock * 6)
            glow.draw(screen, x, y, self.u * 4.5 * pulse, self.u * 4.5 * pulse, tuple(c * 0.75 for c in color))
            glow.draw(screen, x, y, self.u * 1.4, self.u * 1.4, (1.0, 1.0, 1.0))

    def update(self, dt: float, stage: Stage) -> None:
        target = 1.0 if stage == Stage.INTRO else 0.0
        rate = 5.0 if stage == Stage.INTRO else 10.0
        self.intro += (target - self.intro) * (1.0 - math.exp(-dt * rate))

    def draw(self, screen: pygame.Surface, director: Director, tracker: HandTracker | None, clock: float) -> None:
        steps = self._steps(director, clock)

        if self.intro > 0.02:
            self._draw_welcome(screen, steps, tracker, clock, self.intro, self._camera_rect(tracker))

        if self.intro < 0.98:
            self._draw_guide(screen, steps, clock, 1.0 - self.intro)

        bottom = self._draw_camera(screen, tracker, clock)
        self._draw_toasts(screen, clock, bottom)
        self._draw_hint(screen)

    def draw_paused(self, screen: pygame.Surface) -> None:
        label = self.paint.text("Paused  ·  press Space to resume", self._size(1.6), TEXT, bold=True)
        pad = self._size(1.2)
        rect = pygame.Rect(0, 0, label.get_width() + pad * 3, label.get_height() + pad * 1.6)
        rect.center = (self.width // 2, self.height // 2)
        self._card(screen, rect, 1.0)
        screen.blit(label, label.get_rect(center=rect.center))

    def _steps(self, director: Director, clock: float) -> list[Step]:
        stage = director.stage
        built = stage in (Stage.GIFTS, Stage.FINALE)
        spinning = built and self.gesture is not None and self.gesture.circling
        zooming = self.gesture is not None and self.gesture.zooming

        if stage == Stage.GIFTS:
            down = "active"
        elif stage == Stage.FINALE:
            down = "done"
        else:
            down = "locked"

        planted = director.story >= tl.PLANTED

        if stage == Stage.INTRO:
            twirl = "locked"
        elif built:
            twirl = "done"
        else:
            twirl = "active" if planted else "ready"

        return [
            Step(
                "seed",
                "Open your hand",
                "A drop of light falls and plants the base of the tree",
                "active" if stage == Stage.INTRO else "done",
            ),
            Step(
                "circle",
                "Twirl to grow",
                "Twirl your index finger in small circles to build the tree",
                twirl,
                director.build_progress if planted and not built else None,
            ),
            Step(
                "down",
                "Swipe down",
                "Move your finger down (or point it down) to drop the gifts",
                down,
                director.gift_progress if stage == Stage.GIFTS else None,
            ),
            Step(
                "zoom",
                "Stretch to zoom",
                "Open both hands and move them apart or together, anytime",
                "active" if zooming else "ready",
            ),
            Step(
                "spin",
                "Keep circling",
                "Once the tree is done, circle to spin it either way",
                "active" if spinning else ("ready" if built else "locked"),
            ),
        ]

    def _card(self, screen: pygame.Surface, rect: pygame.Rect, alpha: float) -> None:
        radius = round(self.u * 1.6)
        surf = pygame.Surface(rect.size, pygame.SRCALPHA)
        pygame.draw.rect(surf, CARD, surf.get_rect(), border_radius=radius)
        pygame.draw.rect(surf, BORDER, surf.get_rect(), width=1, border_radius=radius)
        surf.set_alpha(round(255 * alpha))
        screen.blit(surf, rect)

    def _status(self, tracker: HandTracker | None) -> tuple[str, tuple]:
        if tracker is None:
            return "Camera off: press Enter to play the show", MUTED

        if tracker.status == Status.DOWNLOADING:
            return f"Downloading the hand model  {tracker.progress * 100:.0f}%", AMBER

        if tracker.status == Status.STARTING:
            return "Starting the camera...", AMBER

        if tracker.status in (Status.WAITING, Status.FAILED):
            return tracker.detail, RED

        if self.gesture is None or not self.gesture.hand:
            return "Show one hand to the camera", AMBER

        return "Hand detected: open your hand to begin", ACCENT

    def _draw_step(self, surf, step: Step, x: int, y: int, width: int, clock: float, large: bool) -> int:
        u = self.u
        badge = round(u * (4.4 if large else 3.4))
        title_size = self._size(1.75 if large else 1.45)
        desc_size = self._size(1.35 if large else 1.15)
        gap = round(u * 1.4)

        if step.state == "active":
            pulse = 0.5 + 0.5 * math.sin(clock * 4)
            ring, fill, icon_color, title_color, desc_color = (
                ACCENT,
                (*ACCENT, 46 + round(30 * pulse)),
                ACCENT,
                TEXT,
                MUTED,
            )
        elif step.state == "done":
            ring, fill, icon_color, title_color, desc_color = (*ACCENT, 90), (*ACCENT, 22), ACCENT, MUTED, DIM
        elif step.state == "ready":
            ring, fill, icon_color, title_color, desc_color = (*TEXT, 70), (255, 255, 255, 14), TEXT, TEXT, MUTED
        else:
            ring, fill, icon_color, title_color, desc_color = (*DIM, 90), (255, 255, 255, 6), DIM, DIM, DIM

        center = (x + badge // 2, y + badge // 2)
        pygame.draw.circle(surf, fill, center, badge // 2)
        pygame.draw.circle(surf, ring, center, badge // 2, width=max(1, round(u * 0.18)))
        icon = self.paint.icon("check" if step.state == "done" else step.icon, round(badge * 0.62), icon_color)
        surf.blit(icon, icon.get_rect(center=center))

        tx = x + badge + gap
        text_width = width - badge - gap
        title = self.paint.text(step.title, title_size, title_color, bold=True)
        surf.blit(title, (tx, y + round(u * 0.1)))
        ty = y + title.get_height() + round(u * 0.15)

        for line in self.paint.wrap(step.description, desc_size, text_width):
            img = self.paint.text(line, desc_size, desc_color)
            surf.blit(img, (tx, ty))
            ty += img.get_height()

        if step.progress is not None:
            bar_h = max(3, round(u * 0.45))
            ty += round(u * 0.5)
            pygame.draw.rect(surf, (255, 255, 255, 24), (tx, ty, text_width, bar_h), border_radius=bar_h)
            filled = round(text_width * min(1.0, step.progress))

            if filled > 0:
                pygame.draw.rect(surf, ACCENT, (tx, ty, max(bar_h, filled), bar_h), border_radius=bar_h)

            ty += bar_h

        return max(badge, ty - y)

    def _draw_welcome(self, screen, steps: list[Step], tracker, clock: float, alpha: float, camera) -> None:
        u = self.u
        width = min(round(self.width * 0.8), round(u * 62))
        pad = round(u * 3.2)
        inner = width - pad * 2
        surf = pygame.Surface((width, round(self.height * 0.9)), pygame.SRCALPHA)
        y = pad

        kicker = self.paint.spaced("GESTURE TREE", self._size(1.3), ACCENT)
        surf.blit(kicker, (pad, y))
        y += kicker.get_height() + round(u * 1.2)

        for line in self.paint.wrap("Build the Christmas tree with your hand", self._size(3.1), inner, bold=True):
            img = self.paint.text(line, self._size(3.1), TEXT, bold=True)
            surf.blit(img, (pad, y))
            y += img.get_height()

        y += round(u * 0.8)
        body = "Raise one hand and open it to plant the tree. Then your index finger does the rest."

        for line in self.paint.wrap(body, self._size(1.5), inner):
            img = self.paint.text(line, self._size(1.5), MUTED)
            surf.blit(img, (pad, y))
            y += img.get_height()

        y += round(u * 2.4)

        for step in steps:
            y += self._draw_step(surf, step, pad, y, inner, clock, large=True) + round(u * 1.8)

        y += round(u * 0.4)
        pygame.draw.line(surf, (255, 255, 255, 26), (pad, y), (width - pad, y))
        y += round(u * 1.8)

        text, color = self._status(tracker)
        dot = max(4, round(u * 0.55))
        pulse = 0.55 + 0.45 * math.sin(clock * 5)
        lines = self.paint.wrap(text, self._size(1.45), inner - dot * 4, bold=True)
        pygame.draw.circle(surf, (*color, round(255 * pulse)), (pad + dot, y + self._size(1.45) // 2 + 2), dot)

        for line in lines:
            img = self.paint.text(line, self._size(1.45), color, bold=True)
            surf.blit(img, (pad + dot * 4, y))
            y += img.get_height()

        if tracker is not None and tracker.status == Status.DOWNLOADING:
            bar_h = max(3, round(u * 0.45))
            y += round(u * 0.6)
            pygame.draw.rect(surf, (255, 255, 255, 24), (pad, y, inner, bar_h), border_radius=bar_h)
            pygame.draw.rect(
                surf, AMBER, (pad, y, max(bar_h, round(inner * tracker.progress)), bar_h), border_radius=bar_h
            )
            y += bar_h

        y += round(u * 1.1)
        footer = "No camera? Press Enter to play the whole show automatically."
        img = self.paint.text(footer, self._size(1.2), DIM)
        surf.blit(img, (pad, y))
        y += img.get_height() + pad

        height = min(y, surf.get_height())
        rect = pygame.Rect(0, 0, width, height)
        rect.center = (self.width // 2, round(self.height * 0.5 + (1.0 - alpha) * u * 4))

        if camera is not None and rect.right > camera.left and rect.top < camera.bottom + self.margin:
            rect.top = camera.bottom + self.margin
        self._card(screen, rect, alpha)
        surf = surf.subsurface((0, 0, width, height))
        surf.set_alpha(round(255 * alpha))
        screen.blit(surf, rect)

    def _draw_guide(self, screen, steps: list[Step], clock: float, alpha: float) -> None:
        u = self.u
        width = min(max(round(self.width * 0.3), 230), round(u * 34))
        pad = round(u * 1.8)
        inner = width - pad * 2
        surf = pygame.Surface((width, round(self.height * 0.6)), pygame.SRCALPHA)
        y = pad

        kicker = self.paint.spaced("GESTURES", self._size(1.1), ACCENT)
        surf.blit(kicker, (pad, y))
        y += kicker.get_height() + round(u * 1.3)

        for step in steps:
            y += self._draw_step(surf, step, pad, y, inner, clock, large=False) + round(u * 1.3)

        height = y - round(u * 1.3) + pad
        rect = pygame.Rect(self.margin, self.margin, width, height)
        self._card(screen, rect, alpha)
        surf = surf.subsurface((0, 0, width, height))
        surf.set_alpha(round(255 * alpha))
        screen.blit(surf, rect)

    def _gesture_label(self, clock: float) -> tuple[str, tuple]:
        g = self.gesture

        if g is None or not g.hand:
            return "No hand", MUTED

        if g.zooming:
            return "Zooming", TEXT

        if clock - self.last_drop < 0.8:
            return "Swipe down", GOLD

        if g.pointing_down:
            return "Pointing down", GOLD

        if g.circling:
            return "Circling", ACCENT

        labels = {
            Pose.POINT: "Index finger",
            Pose.OPEN: "Open hand",
            Pose.FIST: "Fist",
            Pose.POINT_DOWN: "Pointing down",
        }

        return labels.get(g.pose, "Hand"), TEXT

    def _camera_rect(self, tracker: HandTracker | None) -> pygame.Rect | None:
        if tracker is None:
            return None

        width = min(max(round(self.width * 0.27), 210), round(self.u * 34))
        pad = round(self.u * 1.2)
        view_h = round((width - pad * 2) / max(1.0, tracker.aspect))

        return pygame.Rect(self.width - self.margin - width, self.margin, width, round(self.u * 3.2) + view_h + pad)

    def _draw_camera(self, screen, tracker: HandTracker | None, clock: float) -> int:
        rect = self._camera_rect(tracker)

        if rect is None:
            return self.margin

        u = self.u
        pad = round(u * 1.2)
        header = round(u * 3.2)
        view_w = rect.width - pad * 2
        view_h = rect.height - header - pad
        self._card(screen, rect, 1.0)

        live = tracker.status == Status.RUNNING
        dot_color = (RED if live else AMBER) if tracker.status != Status.FAILED else DIM
        dot = max(3, round(u * 0.5))
        pulse = 0.6 + 0.4 * math.sin(clock * 4) if live else 1.0
        cy = rect.y + header // 2
        pygame.draw.circle(screen, tuple(round(c * pulse) for c in dot_color), (rect.x + pad + dot, cy), dot)
        label = self.paint.spaced("LIVE" if live else "CAMERA", self._size(1.05), TEXT if live else MUTED)
        screen.blit(label, (rect.x + pad + dot * 3, cy - label.get_height() // 2))

        if live:
            text, color = self._gesture_label(clock)
            chip = self.paint.text(text, self._size(1.15), color, bold=True)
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

        surf.blit(self.paint.rounded_mask(view.size, round(u * 1.0)), (0, 0), special_flags=pygame.BLEND_RGBA_MIN)
        screen.blit(surf, view)

        return rect.bottom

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

        tip = tips[0]
        color = GOLD if g.pointing_down else ACCENT
        pygame.draw.circle(surf, color, tip, max(4, round(self.u * 0.7)))
        pygame.draw.circle(surf, color, tip, max(7, round(self.u * 1.3)), width=max(1, round(self.u * 0.2)))

    def _draw_camera_status(self, surf: pygame.Surface, tracker: HandTracker, size: tuple[int, int]) -> None:
        w, h = size
        text, color = self._status(tracker)
        font = self._size(1.2)
        lines = self.paint.wrap(text, font, round(w * 0.86), bold=True)
        total = len(lines) * self.paint.font(font, True).get_linesize()
        y = (h - total) // 2

        for line in lines:
            img = self.paint.text(line, font, color, bold=True)
            surf.blit(img, ((w - img.get_width()) // 2, y))
            y += img.get_height()

        if tracker.status == Status.DOWNLOADING:
            bar_h = max(3, round(self.u * 0.4))
            bar_w = round(w * 0.6)
            x = (w - bar_w) // 2
            y += round(self.u * 0.8)
            pygame.draw.rect(surf, (255, 255, 255, 30), (x, y, bar_w, bar_h), border_radius=bar_h)
            pygame.draw.rect(
                surf, AMBER, (x, y, max(bar_h, round(bar_w * tracker.progress)), bar_h), border_radius=bar_h
            )

    def _draw_toasts(self, screen, clock: float, top: int) -> None:
        self.toasts = [t for t in self.toasts if clock - t[2] < t[3]]
        u = self.u
        width = min(max(round(self.width * 0.27), 210), round(u * 34))
        pad = round(u * 1.2)
        y = top + round(u * 1.2)

        for text, color, born, seconds in reversed(self.toasts):
            age = clock - born
            alpha = min(1.0, age / 0.2, (seconds - age) / 0.4)
            lines = self.paint.wrap(text, self._size(1.35), width - pad * 3, bold=True)
            line_h = self.paint.font(self._size(1.35), True).get_linesize()
            rect = pygame.Rect(self.width - self.margin - width, y, width, line_h * len(lines) + pad * 2)
            rect.x += round((1.0 - min(1.0, age / 0.25)) * u * 3)
            self._card(screen, rect, alpha)
            pygame.draw.rect(screen, color, (rect.x, rect.y + pad, max(2, round(u * 0.3)), rect.height - pad * 2))
            ty = rect.y + pad

            for line in lines:
                img = self.paint.text(line, self._size(1.35), color, bold=True).copy()
                img.set_alpha(round(255 * alpha))
                screen.blit(img, (rect.x + pad * 2, ty))
                ty += line_h

            y = rect.bottom + round(u * 0.8)

    def _draw_hint(self, screen) -> None:
        img = self.paint.text(HINT, self._size(1.05), DIM)
        screen.blit(img, ((self.width - img.get_width()) // 2, self.height - img.get_height() - round(self.u)))
