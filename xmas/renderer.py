"""Turns the 3D point cloud into a grid of shaded, colored characters.

Pipeline per frame (all vectorized with numpy):
  animate groups -> rotate -> project -> cull -> z-buffer per cell -> shade -> glyphs
Bright things (bulbs, ornaments, the star) also get an additive glow sprite.

Two clocks drive a frame: ``t`` is story time (what has been built so far) and
``clock`` is wall time (twinkles, flicker and shimmer keep moving while the story waits).
"""

from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np
import pygame

from . import timeline as tl
from .geometry import (
    FOLIAGE_H,
    FOLIAGE_Y0,
    GIFT,
    GROUND_R,
    LIGHT,
    NEEDLE,
    ORNAMENT,
    RIBBON,
    SNOW,
    STAR_Y,
    TINSEL,
    TRUNK,
    Cloud,
    silhouette,
)

CHARS = " .:-=+*#%@01oO~|!"
CI = {c: i for i, c in enumerate(CHARS)}


def _ramp(s: str) -> np.ndarray:
    return np.array([CI[c] for c in s], np.int32)


RAMP_NEEDLE = _ramp(":-=+*#%@")
RAMP_SNOW = _ramp(".:-+*")
RAMP_TRUNK = _ramp(":|!#%")
RAMP_ORNAMENT = _ramp(".:oO0@")
RAMP_GIFT = _ramp(":=+#%")
RAMP_RIBBON = _ramp("=+*#")
BITS = _ramp("01")

LIGHT_DIR = np.array([-0.45, 0.62, -0.64], np.float32)
LIGHT_DIR /= np.linalg.norm(LIGHT_DIR)
HALF_VEC = LIGHT_DIR + np.array([0, 0, -1], np.float32)
HALF_VEC /= np.linalg.norm(HALF_VEC)
FLASH = np.array([0.65, 1.0, 0.85], np.float32)
SEED_COLOR = np.array([1.0, 0.86, 0.55], np.float32)
RIPPLE_COLOR = np.array([0.55, 0.95, 0.85], np.float32)
SEED_HEIGHT = 1.05
SEED_REACH = 0.9
SPLASH = 1.4
SPRAY = 14


@dataclass
class View:
    width: int
    height: int
    cw: int
    ch: int
    cols: int
    rows: int
    scale: float
    cx: float
    cy: float
    pivot: float = 0.52
    dist: float = 3.2

    @classmethod
    def fit(cls, width: int, height: int, zoom: float = 1.0) -> View:
        ch = max(7, round(height / 92))
        cw = max(4, round(ch * 0.6))
        top, bottom = height * 0.045, height * 0.70
        scale = (bottom - top) / 1.30 * zoom
        scale = min(scale, width * 0.92 / 1.45)
        cy = top + 0.62 * (bottom - top) / 1.30 + (bottom - top) * (1 - zoom) * 0.35

        return cls(width, height, cw, ch, width // cw + 1, height // ch + 1, scale, width / 2, cy)


class GlyphAtlas:
    """Caches one rendered surface per (character, quantized color)."""

    def __init__(self, cw: int, ch: int) -> None:
        names = "menlo,sfmono,monaco,consolas,dejavusansmono,liberationmono,couriernew"

        self.font = pygame.font.SysFont(names, max(8, int(ch * 1.18)), bold=True)
        self.cw, self.ch = cw, ch
        self.cache: dict[int, tuple[pygame.Surface, int, int]] = {}

    def get(self, key: int) -> tuple[pygame.Surface, int, int]:
        hit = self.cache.get(key)

        if hit is None:
            ci, q = divmod(key, 4096)
            color = ((q >> 8) * 17, ((q >> 4) & 15) * 17, (q & 15) * 17)
            surf = self.font.render(CHARS[ci], True, color)
            hit = (surf, (self.cw - surf.get_width()) // 2, (self.ch - surf.get_height()) // 2)
            self.cache[key] = hit

        return hit

    def draw(self, screen: pygame.Surface, keys: np.ndarray, cols: np.ndarray, rows: np.ndarray) -> None:
        get, cw, ch = self.get, self.cw, self.ch
        seq = []

        for key, c, r in zip(keys.tolist(), cols.tolist(), rows.tolist(), strict=True):
            surf, ox, oy = get(key)
            seq.append((surf, (c * cw + ox, r * ch + oy)))

        screen.fblits(seq)


def color_keys(chars: np.ndarray, rgb: np.ndarray) -> np.ndarray:
    q = (np.clip(rgb, 0.0, 1.0) * 15 + 0.5).astype(np.int32)
    return chars * 4096 + (q[:, 0] << 8 | q[:, 1] << 4 | q[:, 2])


class Glow:
    """Soft additive light blobs, tinted and cached."""

    def __init__(self, size: int = 96) -> None:
        y, x = np.mgrid[-1 : 1 : size * 1j, -1 : 1 : size * 1j]
        d = np.sqrt(x * x + y * y)
        falloff = np.clip(1 - d, 0, 1) ** 2.2 * 0.85 + np.exp(-((d * 5.5) ** 2)) * 0.6
        v = (np.clip(falloff, 0, 1) * 255).astype(np.uint8)

        self.base = pygame.surfarray.make_surface(np.dstack([v, v, v]))
        self.cache: dict[tuple, pygame.Surface] = {}

    def sprite(self, w: int, h: int, color: tuple[float, float, float]) -> pygame.Surface:
        q = tuple(int(min(1.0, max(0.0, c)) * 31) for c in color)
        key = (w, h, q)
        surf = self.cache.get(key)

        if surf is None:
            if len(self.cache) > 4000:
                self.cache.clear()

            surf = pygame.transform.smoothscale(self.base, (max(2, w), max(2, h)))
            surf.fill(tuple(c * 255 // 31 for c in q), special_flags=pygame.BLEND_RGB_MULT)
            self.cache[key] = surf
        return surf

    def draw(self, screen: pygame.Surface, x: float, y: float, rx: float, ry: float, color) -> None:
        w, h = int(rx * 2), int(ry * 2)

        if w < 2 or h < 2:
            return

        screen.blit(self.sprite(w, h, color), (int(x - w / 2), int(y - h / 2)), special_flags=pygame.BLEND_RGB_ADD)


def _np_back(t: np.ndarray, k: float = 1.9) -> np.ndarray:
    t = np.clip(t, 0.0, 1.0) - 1.0
    return 1.0 + t * t * ((k + 1.0) * t + k)


def _np_bounce(t: np.ndarray) -> np.ndarray:
    return np.vectorize(tl.ease_out_bounce, otypes=[np.float32])(t)


class Renderer:
    def __init__(self, cloud: Cloud) -> None:
        self.c = cloud

        g = np.arange(len(cloud.g_birth))

        self.g_seed = np.mod(np.sin(g * 12.9898) * 43758.5453, 1.0).astype(np.float32)
        self.atlas: GlyphAtlas | None = None
        self.glow = Glow()
        self.view: View | None = None

    def set_view(self, view: View) -> None:
        if self.view is None or (view.cw, view.ch) != (self.view.cw, self.view.ch):
            self.atlas = GlyphAtlas(view.cw, view.ch)

        self.view = view

    def _camera(self, yaw: float, pitch: float):
        return math.cos(yaw), math.sin(yaw), math.cos(pitch), math.sin(pitch)

    def project(self, p: np.ndarray, cam) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
        ca, sa, cp, sp = cam
        v = self.view
        x = p[:, 0] * ca + p[:, 2] * sa
        z = -p[:, 0] * sa + p[:, 2] * ca
        yy = p[:, 1] - v.pivot
        py = yy * cp + z * sp
        pz = z * cp - yy * sp
        f = v.dist / (v.dist + pz)

        return v.cx + x * f * v.scale, v.cy - py * f * v.scale, pz

    @staticmethod
    def rotate_normals(n: np.ndarray, cam) -> np.ndarray:
        ca, sa, cp, sp = cam

        x = n[:, 0] * ca + n[:, 2] * sa
        z = -n[:, 0] * sa + n[:, 2] * ca
        y = n[:, 1] * cp + z * sp
        z2 = z * cp - n[:, 1] * sp

        return np.stack([x, y, z2], axis=1)

    def group_state(self, t: float, clock: float) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
        """Per-object animation: pop-in scale, falling offset and bulb brightness."""
        c = self.c
        age = t - c.g_birth
        scale = np.ones_like(age)
        dy = np.zeros_like(age)
        pops = (c.g_kind == ORNAMENT) | (c.g_kind == LIGHT)
        scale[pops] = np.maximum(0.0, _np_back(age[pops] / np.where(c.g_kind[pops] == LIGHT, 0.25, 0.45)))
        gifts = c.g_kind == GIFT
        dy[gifts] = (1.0 - _np_bounce(age[gifts] / tl.GIFT_FALL)) * 0.95
        twinkle = 0.58 + 0.42 * np.sin(clock * 2.4 + self.g_seed * math.tau)
        chase = np.mod(c.g_param * 7.0 - clock * 0.8, 1.0) < 0.1
        bright = np.where(chase, 1.25, twinkle)
        bright = np.where(age < 0.35, 1.6, bright)

        return scale.astype(np.float32), dy.astype(np.float32), bright.astype(np.float32)

    def draw(self, screen: pygame.Surface, t: float, clock: float, yaw: float, pitch: float) -> None:
        c, v = self.c, self.view
        cam = self._camera(yaw, pitch)
        alive = int(np.searchsorted(c.birth, t, side="right"))

        if alive == 0:
            return

        g_scale, g_dy, g_bright = self.group_state(t, clock)

        grp = c.group[:alive]
        pos = c.g_center[grp] + c.local[:alive] * g_scale[grp, None]
        pos[:, 1] += g_dy[grp]
        sx, sy, pz = self.project(pos, cam)
        nrm = self.rotate_normals(c.normal[:alive], cam)

        col = (sx // v.cw).astype(np.int32)
        row = (sy // v.ch).astype(np.int32)
        keep = (
            ((nrm[:, 2] < 0.35) | (c.kind[:alive] == LIGHT)) & (col >= 0) & (col < v.cols) & (row >= 0) & (row < v.rows)
        )
        idx = np.nonzero(keep)[0]

        if idx.size == 0:
            return

        cell = row[idx] * v.cols + col[idx]

        order = np.argsort(-pz[idx], kind="stable")
        grid = np.full(v.cols * v.rows, -1, np.int64)
        grid[cell[order]] = idx[order]
        hit_cells = np.nonzero(grid >= 0)[0]
        w = grid[hit_cells]

        chars, rgb = self._shade(w, nrm[w], t, clock, g_bright)

        self.atlas.draw(screen, color_keys(chars, rgb), hit_cells % v.cols, hit_cells // v.cols)
        self._draw_glows(screen, t, cam, w, g_scale, g_dy, g_bright)

    def _shade(self, w: np.ndarray, n: np.ndarray, t: float, clock: float, g_bright: np.ndarray):
        c = self.c
        kind = c.kind[w]
        base = c.color[w]
        seed = c.seed[w]
        diff = np.clip(n @ LIGHT_DIR, 0.0, 1.0)
        spec = np.clip(n @ HALF_VEC, 0.0, 1.0) ** 28
        lum = 0.16 + 0.84 * diff
        chars = np.zeros(len(w), np.int32)
        rgb = np.zeros((len(w), 3), np.float32)

        def pick(ramp: np.ndarray, x: np.ndarray) -> np.ndarray:
            return ramp[np.clip((x * len(ramp)).astype(np.int32), 0, len(ramp) - 1)]

        m = kind == NEEDLE

        if m.any():
            level = (0.12 + lum[m]) * (0.8 + 0.3 * seed[m])
            twinkle = np.mod(seed[m] * 97.0 + clock * 0.15, 1.0) > 0.996
            rgb[m] = base[m] * (level * 1.35)[:, None] + twinkle[:, None] * 0.5
            ch = pick(RAMP_NEEDLE, level)
            flip = (np.floor(clock * (0.3 + seed[m] * 1.2) + seed[m] * 9).astype(np.int32)) & 1
            chars[m] = np.where(c.binary[w][m], BITS[flip], ch)

        for k, ramp in ((TRUNK, RAMP_TRUNK), (GIFT, RAMP_GIFT), (RIBBON, RAMP_RIBBON)):
            m = kind == k

            if m.any():
                level = 0.25 + 0.75 * diff[m]
                rgb[m] = base[m] * (level * 1.2)[:, None] + spec[m, None] * (0.35 if k == RIBBON else 0.1)
                chars[m] = pick(ramp, level)

        m = kind == SNOW

        if m.any():
            level = (0.55 + 0.45 * diff[m]) * (0.8 + 0.2 * seed[m])
            sparkle = np.mod(seed[m] * 131.0 + clock * 0.35, 1.0) > 0.985
            rgb[m] = base[m] * level[:, None] + sparkle[:, None] * 0.6
            chars[m] = np.where(sparkle, CI["*"], pick(RAMP_SNOW, level * seed[m] + 0.2))

        m = kind == TINSEL

        if m.any():
            shimmer = 0.75 + 0.35 * np.sin(clock * 5 + seed[m] * 40)
            rgb[m] = base[m] * ((0.35 + 0.9 * diff[m]) * shimmer)[:, None] + spec[m, None] * 0.6
            chars[m] = CI["~"]

        m = kind == ORNAMENT

        if m.any():
            level = 0.12 + 0.88 * diff[m]
            rgb[m] = base[m] * (level * 1.15)[:, None] + spec[m, None] * 0.95
            chars[m] = np.where(spec[m] > 0.45, CI["@"], pick(RAMP_ORNAMENT, level))

        m = kind == LIGHT

        if m.any():
            b = g_bright[c.group[w][m]]
            rgb[m] = base[m] * (0.35 + b)[:, None] + (b > 1.0)[:, None] * 0.35
            chars[m] = np.where(b > 0.8, CI["@"], CI["o"])

        age = t - c.birth[w]
        fresh = (age < 0.45) & (kind != LIGHT) & (kind != SNOW)

        if fresh.any():
            k = (1 - age[fresh] / 0.45)[:, None]
            rgb[fresh] = rgb[fresh] * (1 - k) + FLASH * k * 1.1
            glitch = fresh & (age < 0.2)
            chars[glitch] = BITS[(np.floor(clock * 30 + seed[glitch] * 10).astype(np.int32)) & 1]

        return chars, rgb

    def _draw_glows(self, screen, t, cam, w, g_scale, g_dy, g_bright) -> None:
        c, v = self.c, self.view
        groups = np.unique(c.group[w])
        groups = groups[groups > 0]
        kinds = c.g_kind[groups]
        lit = groups[(kinds == LIGHT) | (kinds == ORNAMENT)]

        if lit.size:
            centers = c.g_center[lit].copy()
            centers[:, 1] += g_dy[lit]
            sx, sy, _ = self.project(centers, cam)

            for g, x, y in zip(lit.tolist(), sx.tolist(), sy.tolist(), strict=True):
                col = c.g_color[g]

                if c.g_kind[g] == LIGHT:
                    b = float(g_bright[g]) * float(g_scale[g])
                    r = v.cw * (2.6 + 1.2 * b)
                    self.glow.draw(screen, x, y, r, r, col * 0.55 * b)
                else:
                    r = v.scale * 0.075
                    self.glow.draw(screen, x, y, r, r, col * 0.22)

        p = tl.NEEDLES.progress(t)

        if 0.0 < p < 1.0:
            y = FOLIAGE_Y0 + p * FOLIAGE_H
            radius = float(silhouette(np.array([p]))[0][0])
            sx, sy, _ = self.project(np.array([[0.0, y, 0.0]]), cam)
            rx = radius * v.scale * 1.6 + v.cw * 4

            self.glow.draw(screen, sx[0], sy[0], rx, rx * 0.22, (0.25, 0.75, 0.6))

    def draw_star(self, screen: pygame.Surface, age: float | None, clock: float, yaw: float, pitch: float) -> None:
        """The star on top, ``age`` seconds after it was lit (None while it is not)."""
        if age is None or age < 0:
            return

        v = self.view
        cam = self._camera(yaw, pitch)
        sx, sy, _ = self.project(np.array([[0.0, STAR_Y, 0.0]]), cam)
        x0, y0 = float(sx[0]), float(sy[0])
        grow = tl.ease_out_back(age / 0.9)
        pulse = 1.0 + 0.06 * math.sin(clock * 3.0)
        R = v.scale * 0.085 * grow * pulse
        flash = max(0.0, 1.0 - age / 1.2) ** 2

        self.glow.draw(screen, x0, y0, R * 4.5, R * 4.5, (0.55 + flash, 0.40 + flash, 0.12 + flash))
        self.glow.draw(screen, x0, y0, R * 1.8, R * 1.8, (0.7, 0.55, 0.25))

        for k in range(4):
            a = clock * 0.25 + k * math.pi / 4
            L = R * (3.2 if k % 2 == 0 else 2.2)
            dx, dy = math.cos(a) * L, math.sin(a) * L
            pygame.draw.line(screen, (60, 48, 20), (x0 - dx, y0 - dy), (x0 + dx, y0 + dy), 1)

        if R < 1:
            return

        squash = max(0.35, abs(math.cos(clock * 0.7)))
        c0, c1 = int((x0 - R) // v.cw), int((x0 + R) // v.cw) + 1
        r0, r1 = int((y0 - R) // v.ch), int((y0 + R) // v.ch) + 1
        cs, rs = np.meshgrid(np.arange(c0, c1 + 1), np.arange(r0, r1 + 1))
        px = ((cs + 0.5) * v.cw - x0) / squash
        py = (rs + 0.5) * v.ch - y0
        d = np.hypot(px, py)
        k = np.mod(np.arctan2(px, -py) / math.tau * 5 + 1, 1.0)
        edge = R * 0.42 + R * 0.58 * np.abs(1 - 2 * k) ** 2.2
        inside = (d < edge) & (cs >= 0) & (rs >= 0)

        if not inside.any():
            return

        rel = (d / edge)[inside]
        chars = np.select([rel < 0.3, rel < 0.6, rel < 0.85], [CI["@"], CI["#"], CI["*"]], CI["+"])
        gold = np.array([1.0, 0.78, 0.25])
        rgb = gold[None, :] * (1.25 - 0.5 * rel[:, None]) + (0.6 * (1 - rel) + flash)[:, None]

        self.atlas.draw(screen, color_keys(chars.astype(np.int32), rgb), cs[inside], rs[inside])

    def draw_seed(
        self, screen: pygame.Surface, t: float, clock: float, yaw: float, pitch: float, origin: float
    ) -> None:
        """The drop of light that plants the tree: it falls from above the open hand, leaving a
        trail of bits, and splashes on the ground in rings that open the bed of snow."""
        if t <= 0.0 or t > tl.SEED.end + SPLASH:
            return

        cam = self._camera(yaw, pitch)
        start = (min(1.0, max(0.0, origin)) - 0.5) * 2.0 * SEED_REACH

        if t <= tl.SEED.end:
            self._draw_fall(screen, t, clock, cam, start)
        else:
            self._draw_splash(screen, t - tl.SEED.end, clock, cam)

    def _seed_at(self, k: np.ndarray, start: float) -> np.ndarray:
        x = start * (1.0 - k) ** 2
        y = SEED_HEIGHT * (1.0 - k * k)

        return np.stack([x, y, np.zeros_like(k)], axis=1)

    def _draw_fall(self, screen: pygame.Surface, t: float, clock: float, cam, start: float) -> None:
        v = self.view
        k = t / tl.SEED.end
        trail = np.clip(k - np.arange(1, 16) * 0.035, 0.0, None)
        sx, sy, _ = self.project(self._seed_at(np.concatenate([[k], trail]), start), cam)
        cols = (sx // v.cw).astype(np.int32)
        rows = (sy // v.ch).astype(np.int32)
        fade = np.linspace(1.0, 0.15, len(trail))
        bits = BITS[(np.floor(clock * 24 + np.arange(len(trail)) * 3.7).astype(np.int32)) & 1]
        rgb = RIPPLE_COLOR[None, :] * fade[:, None]
        self.atlas.draw(screen, color_keys(bits, rgb), cols[1:], rows[1:])

        x0, y0 = float(sx[0]), float(sy[0])
        stretch = 1.0 + 1.6 * k
        R = v.scale * 0.03

        self.glow.draw(screen, x0, y0, R * 5, R * 5 * stretch, SEED_COLOR * 0.7)
        self.glow.draw(screen, x0, y0, R * 1.6, R * 1.6 * stretch, (1.0, 1.0, 1.0))

        c0, c1 = int((x0 - R) // v.cw), int((x0 + R) // v.cw) + 1
        r0, r1 = int((y0 - R * 2.4 * stretch) // v.ch), int((y0 + R) // v.ch) + 1
        cs, rs = np.meshgrid(np.arange(c0, c1 + 1), np.arange(r0, r1 + 1))
        px = (cs + 0.5) * v.cw - x0
        py = (rs + 0.5) * v.ch - y0
        width = np.where(py > 0, R * np.sqrt(np.clip(1 - (py / R) ** 2, 0, 1)), R * (1 + py / (R * 2.4 * stretch)))
        inside = (np.abs(px) <= np.maximum(width, v.cw * 0.5)) & (py <= R) & (py >= -R * 2.4 * stretch)

        if inside.any():
            rel = np.hypot(px, np.maximum(py, 0))[inside] / R
            chars = np.select([rel < 0.45, rel < 0.8], [CI["@"], CI["O"]], CI["o"]).astype(np.int32)
            rgb = SEED_COLOR[None, :] * (1.3 - 0.4 * rel[:, None]) + 0.25
            self.atlas.draw(screen, color_keys(chars, rgb), cs[inside], rs[inside])

    def _draw_splash(self, screen: pygame.Surface, age: float, clock: float, cam) -> None:
        v = self.view
        ground = self.project(np.zeros((1, 3)), cam)
        flash = max(0.0, 1.0 - age / 0.45) ** 2

        if flash > 0:
            r = v.scale * (0.12 + 0.25 * age)
            self.glow.draw(screen, float(ground[0][0]), float(ground[1][0]), r * 2.2, r * 0.7, SEED_COLOR * flash)

        snow = tl.SNOWBED.progress(tl.SEED.end + age)
        rings = (
            (GROUND_R * 1.04 * snow, (1.0 - snow) ** 0.6, CI["o"]),
            (GROUND_R * 1.25 * tl.ease_out_back(age / 0.7, 1.2), max(0.0, 1.0 - age / 0.8), CI["*"]),
        )

        for radius, strength, char in rings:
            if radius <= 0.01 or strength <= 0.02:
                continue

            a = np.linspace(0.0, math.tau, max(24, int(radius * 220)), endpoint=False) + clock * 0.4
            ring = np.stack([radius * np.cos(a), np.full_like(a, 0.012), radius * np.sin(a)], axis=1)
            self._draw_points(screen, ring, cam, np.full(len(a), char, np.int32), RIPPLE_COLOR * strength * 1.2)

        if age < 0.6:
            i = np.arange(SPRAY)
            angle = i / SPRAY * math.tau + np.sin(i * 12.9898) * 0.4
            reach = (0.10 + 0.08 * np.mod(i * 0.618, 1.0)) * age / 0.6
            lift = (0.9 + 0.5 * np.mod(i * 0.414, 1.0)) * age - 4.0 * age * age
            spray = np.stack([reach * np.cos(angle), np.maximum(lift, 0.0), reach * np.sin(angle)], axis=1)
            chars = np.where(lift > 0.03, CI[":"], CI["."]).astype(np.int32)
            self._draw_points(screen, spray, cam, chars, SEED_COLOR * (1.0 - age / 0.6) * 1.2)

    def _draw_points(self, screen: pygame.Surface, points: np.ndarray, cam, chars: np.ndarray, color) -> None:
        v = self.view
        sx, sy, _ = self.project(points, cam)
        cols = (sx // v.cw).astype(np.int32)
        rows = (sy // v.ch).astype(np.int32)
        keep = (cols >= 0) & (cols < v.cols) & (rows >= 0) & (rows < v.rows)
        rgb = np.broadcast_to(np.asarray(color, np.float32), (int(keep.sum()), 3))
        self.atlas.draw(screen, color_keys(chars[keep], rgb), cols[keep], rows[keep])
