"""Procedural 3D scene as a point cloud: tree, snow, lights, ornaments and gifts.

Every point carries a position, a normal, a base color, a material kind and a
birth time. Points belong to groups (an ornament, a gift, a light bulb) so that
whole objects can pop in or fall from the sky as a unit.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np

from . import timeline as tl

NEEDLE, TRUNK, SNOW, TINSEL, LIGHT, ORNAMENT, GIFT, RIBBON = range(8)

TIERS = 6
BASE_R = 0.43
FOLIAGE_Y0 = 0.10
FOLIAGE_H = 0.92
TOP_Y = FOLIAGE_Y0 + FOLIAGE_H
STAR_Y = TOP_Y + 0.045
GROUND_R = 0.58
TAU = math.tau

LIGHT_COLORS = np.array(
    [
        (1.00, 0.82, 0.52),
        (1.00, 0.24, 0.26),
        (0.30, 1.00, 0.45),
        (0.30, 0.58, 1.00),
        (1.00, 0.72, 0.18),
        (1.00, 0.38, 0.80),
        (0.35, 0.95, 1.00),
    ]
)
ORNAMENT_COLORS = np.array(
    [
        (0.90, 0.08, 0.14),
        (1.00, 0.70, 0.16),
        (0.14, 0.38, 1.00),
        (0.82, 0.86, 0.96),
        (0.62, 0.22, 0.95),
        (0.95, 0.28, 0.55),
        (0.90, 0.08, 0.14),
    ]
)
GIFT_COLORS = [
    ((0.78, 0.10, 0.16), (1.00, 0.78, 0.25)),
    ((0.12, 0.34, 0.85), (0.95, 0.95, 1.00)),
    ((0.10, 0.55, 0.30), (0.95, 0.20, 0.25)),
    ((0.55, 0.20, 0.85), (1.00, 0.78, 0.25)),
    ((0.95, 0.85, 0.70), (0.85, 0.10, 0.15)),
    ((0.95, 0.45, 0.10), (0.20, 0.70, 0.40)),
    ((0.10, 0.65, 0.75), (1.00, 0.78, 0.25)),
]


def silhouette(h: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Radius at normalized height h (0 = base, 1 = tip) and position inside its tier.

    A tapering cone modulated by a sawtooth gives the classic stacked tiers.
    """
    h = np.clip(h, 0.0, 1.0)
    tier = np.mod(h * TIERS, 1.0)
    taper = (1.0 - h) ** 0.9

    return BASE_R * taper * (0.56 + 0.44 * (1.0 - tier) ** 1.3) + 0.004, tier


def _normalize(v: np.ndarray) -> np.ndarray:
    return v / np.maximum(1e-9, np.linalg.norm(v, axis=-1, keepdims=True))


def _sphere(n: int) -> np.ndarray:
    """Evenly spread unit vectors (Fibonacci sphere)."""
    i = np.arange(n) + 0.5
    phi = np.arccos(1 - 2 * i / n)
    theta = math.pi * (1 + 5**0.5) * i

    return np.stack([np.cos(theta) * np.sin(phi), np.cos(phi), np.sin(theta) * np.sin(phi)], axis=1)


@dataclass
class Cloud:
    local: np.ndarray
    normal: np.ndarray
    color: np.ndarray
    kind: np.ndarray
    group: np.ndarray
    birth: np.ndarray
    seed: np.ndarray
    binary: np.ndarray
    g_center: np.ndarray
    g_birth: np.ndarray
    g_kind: np.ndarray
    g_color: np.ndarray
    g_param: np.ndarray


class SceneBuilder:
    def __init__(self, seed: int | None = None) -> None:
        self.rng = np.random.default_rng(seed)
        self.parts: list[dict[str, np.ndarray]] = []
        self.groups: list[tuple[np.ndarray, float, int, np.ndarray, float]] = [(np.zeros(3), 0.0, -1, np.zeros(3), 0.0)]

    def _group(self, center, birth: float, kind: int, color=(0, 0, 0), param: float = 0.0) -> int:
        self.groups.append((np.asarray(center, float), birth, kind, np.asarray(color, float), param))
        return len(self.groups) - 1

    def _add(self, local, normal, color, kind: int, birth, group: int = 0, binary=None) -> None:
        n = len(local)

        self.parts.append(
            {
                "local": np.asarray(local, np.float32),
                "normal": _normalize(np.asarray(normal, np.float32)),
                "color": np.broadcast_to(np.asarray(color, np.float32), (n, 3)).copy(),
                "kind": np.full(n, kind, np.int8),
                "group": np.full(n, group, np.int32),
                "birth": np.broadcast_to(np.asarray(birth, np.float32), (n,)).copy(),
                "seed": self.rng.random(n).astype(np.float32),
                "binary": np.zeros(n, bool) if binary is None else binary,
            }
        )

    def snowbed(self, n: int = 9000) -> None:
        r = GROUND_R * np.sqrt(self.rng.random(n))
        a = self.rng.random(n) * TAU
        keep = r > 0.05
        r, a = r[keep], a[keep]
        bump = 0.006 * np.sin(a * 7 + r * 31) + 0.004 * self.rng.random(len(r))
        local = np.stack([r * np.cos(a), bump, r * np.sin(a)], axis=1)
        normal = np.stack(
            [0.25 * self.rng.normal(size=len(r)), np.ones(len(r)), 0.25 * self.rng.normal(size=len(r))], axis=1
        )
        tone = 0.72 + 0.28 * self.rng.random(len(r))
        edge = np.clip((r - GROUND_R * 0.82) / (GROUND_R * 0.18), 0, 1)
        color = np.array([0.80, 0.87, 1.0]) * (tone * (1 - 0.45 * edge))[:, None]
        birth = tl.SNOWBED.start + (tl.SNOWBED.end - tl.SNOWBED.start) * r / GROUND_R

        self._add(local, normal, color, SNOW, birth)

    def trunk(self, n: int = 2400) -> None:
        y = self.rng.random(n) * (FOLIAGE_Y0 + 0.06)
        a = self.rng.random(n) * TAU

        r = 0.055 + 0.02 * (1 - y / (FOLIAGE_Y0 + 0.06)) ** 3

        local = np.stack([r * np.cos(a), y, r * np.sin(a)], axis=1)
        normal = np.stack([np.cos(a), np.zeros(n), np.sin(a)], axis=1)
        color = np.array([0.42, 0.25, 0.13]) * (0.7 + 0.3 * self.rng.random(n))[:, None]
        birth = tl.TRUNK.start + (tl.TRUNK.end - tl.TRUNK.start) * y / (FOLIAGE_Y0 + 0.06)

        self._add(local, normal, color, TRUNK, birth)

    def needles(self, n: int = 30000) -> None:
        h = self.rng.random(n * 3)
        radius, _ = silhouette(h)
        h = h[self.rng.random(n * 3) < radius / BASE_R][:n]
        n = len(h)
        h = np.minimum(h, 0.985)
        a = self.rng.random(n) * TAU
        radius, tier = silhouette(h)

        bump = 1 + 0.08 * np.sin(a * 11 + h * 41) * np.cos(a * 5 - h * 23) + self.rng.uniform(-0.05, 0.05, n)
        inner = self.rng.random(n) < 0.12
        bump[inner] *= self.rng.uniform(0.6, 0.9, inner.sum())
        r = radius * bump
        y = FOLIAGE_Y0 + h * FOLIAGE_H - 0.035 * (1 - tier) ** 4
        local = np.stack([r * np.cos(a), y, r * np.sin(a)], axis=1)

        up = 0.30 + 0.35 * (1 - tier)
        jitter = self.rng.normal(scale=0.28, size=(n, 3))
        normal = np.stack([np.cos(a), up, np.sin(a)], axis=1) + jitter

        tone = self.rng.random(n)
        green = np.array([0.05, 0.30, 0.13]) + np.outer(tone, [0.16, 0.50, 0.18])
        occlusion = 1.0 - 0.55 * tier**2 - 0.35 * inner
        color = green * occlusion[:, None]
        snowy = (tier < 0.06) & (self.rng.random(n) < 0.35) & ~inner
        color[snowy] = np.array([0.62, 0.74, 0.88]) * self.rng.uniform(0.6, 0.85, (snowy.sum(), 1))

        birth = tl.NEEDLES.start + (tl.NEEDLES.end - tl.NEEDLES.start) * np.clip(
            h + self.rng.uniform(-0.012, 0.012, n), 0, 1
        )
        binary = (self.rng.random(n) < 0.3) & ~snowy

        self._add(local, normal, color, NEEDLE, birth, binary=binary)

    def tinsel(self, n: int = 2600, turns: float = 3.2) -> None:
        s = np.sort(self.rng.random(n))
        h = 0.05 + 0.86 * s
        a = s * turns * TAU + 0.8
        radius, _ = silhouette(h)
        sag = 0.022 * np.sin(np.pi * np.mod(s * turns * 5, 1.0))
        r = radius * 1.05 + 0.006 * self.rng.normal(size=n)
        y = FOLIAGE_Y0 + h * FOLIAGE_H - sag + 0.005 * self.rng.normal(size=n)
        local = np.stack([r * np.cos(a), y, r * np.sin(a)], axis=1)
        normal = np.stack([np.cos(a), np.full(n, 0.4), np.sin(a)], axis=1) + self.rng.normal(scale=0.4, size=(n, 3))
        color = np.array([1.0, 0.76, 0.28]) * (0.75 + 0.25 * self.rng.random(n))[:, None]
        birth = tl.TINSEL.start + (tl.TINSEL.end - tl.TINSEL.start) * s
        self._add(local, normal, color, TINSEL, birth)

    def lights(self, count: int = 150, turns: float = 5.5) -> None:
        span = tl.LIGHTS.end - tl.LIGHTS.start
        bulb = _sphere(10) * 0.012

        for i in range(count):
            s = (i + self.rng.random() * 0.6) / count
            h = 0.03 + 0.92 * s
            a = s * turns * TAU + self.rng.normal(scale=0.12)
            radius, _ = silhouette(np.array([h]))
            r = float(radius[0]) * 1.04
            center = (r * math.cos(a), FOLIAGE_Y0 + h * FOLIAGE_H, r * math.sin(a))
            color = LIGHT_COLORS[self.rng.integers(len(LIGHT_COLORS))]
            birth = tl.LIGHTS.start + span * s
            g = self._group(center, birth, LIGHT, color, s)
            self._add(bulb, bulb, color, LIGHT, birth, g)

    def ornaments(self, count: int = 40, spacing: float = 0.1) -> None:
        spots: list[np.ndarray] = []
        tries = 0

        while len(spots) < count and tries < 6000:
            tries += 1
            h = 0.04 + 0.84 * (1 - math.sqrt(self.rng.random()))
            a = self.rng.random() * TAU
            size = self.rng.uniform(0.028, 0.042) * (1.0 - 0.35 * h)
            radius, tier = silhouette(np.array([h]))
            r = float(radius[0]) * 0.98 + size * 0.4
            p = np.array([r * math.cos(a), FOLIAGE_Y0 + h * FOLIAGE_H - size * 0.6, r * math.sin(a), size])

            if all(np.linalg.norm(p[:3] - q[:3]) > spacing for q in spots):
                spots.append(p)

        spots.sort(key=lambda p: p[1])
        span = tl.ORNAMENTS.end - tl.ORNAMENTS.start - 0.4

        for i, p in enumerate(spots):
            size = float(p[3])
            pts = _sphere(int(260 * (size / 0.035) ** 2))
            color = ORNAMENT_COLORS[self.rng.integers(len(ORNAMENT_COLORS))]
            birth = tl.ORNAMENTS.start + span * i / max(1, len(spots) - 1)
            g = self._group(p[:3], birth, ORNAMENT, color)

            self._add(pts * size, pts, color, ORNAMENT, birth, g)

            cap = np.array([[0, size * 1.05, 0]]) + _sphere(14) * size * 0.22

            self._add(cap, _sphere(14), (0.85, 0.75, 0.45), RIBBON, birth, g)

    def gifts(self, count: int = 7) -> None:
        step = (tl.GIFTS.end - tl.GIFTS.start - 0.6) / count
        order = self.rng.permutation(count)

        for i in range(count):
            angle = i / count * TAU + self.rng.uniform(-0.2, 0.2)
            dist = self.rng.uniform(0.38, 0.47)
            w, d, hgt = self.rng.uniform(0.09, 0.15), self.rng.uniform(0.09, 0.14), self.rng.uniform(0.07, 0.13)
            spin = self.rng.uniform(0, TAU)
            box, ribbon = GIFT_COLORS[i % len(GIFT_COLORS)]
            local, normal, is_ribbon = _box(w, hgt, d, self.rng)
            c, s = math.cos(spin), math.sin(spin)
            rot = np.array([[c, 0, -s], [0, 1, 0], [s, 0, c]])
            local, normal = local @ rot.T, normal @ rot.T
            center = (dist * math.cos(angle), 0.0, dist * math.sin(angle))
            birth = tl.GIFTS.start + step * int(order[i])
            g = self._group(center, birth, GIFT, box)
            colors = np.where(is_ribbon[:, None], np.array(ribbon), np.array(box))
            kinds = np.where(is_ribbon, RIBBON, GIFT)

            for k in (GIFT, RIBBON):
                m = kinds == k
                self._add(local[m], normal[m], colors[m], k, birth, g)

            bow = np.vstack(
                [_sphere(40) * 0.018 + (-0.016, hgt + 0.012, 0), _sphere(40) * 0.018 + (0.016, hgt + 0.012, 0)]
            )
            self._add(bow @ rot.T, np.vstack([_sphere(40), _sphere(40)]) @ rot.T, ribbon, RIBBON, birth, g)

    def build(self) -> Cloud:
        cat = {k: np.concatenate([p[k] for p in self.parts]) for k in self.parts[0]}
        order = np.argsort(cat["birth"], kind="stable")
        cat = {k: v[order] for k, v in cat.items()}
        centers, births, kinds, colors, params = zip(*self.groups, strict=True)

        return Cloud(
            **cat,
            g_center=np.array(centers, np.float32),
            g_birth=np.array(births, np.float32),
            g_kind=np.array(kinds, np.int8),
            g_color=np.array(colors, np.float32),
            g_param=np.array(params, np.float32),
        )


def _box(w: float, h: float, d: float, rng: np.random.Generator, step: float = 0.0065):
    """Points on the 5 visible faces of a gift box, plus a ribbon cross mask."""
    pts, nrm = [], []
    xs = np.arange(-w / 2, w / 2 + 1e-9, step)
    zs = np.arange(-d / 2, d / 2 + 1e-9, step)
    ys = np.arange(0, h + 1e-9, step)
    X, Z = np.meshgrid(xs, zs)
    pts.append(np.stack([X.ravel(), np.full(X.size, h), Z.ravel()], 1))
    nrm.append(np.tile([0, 1, 0], (X.size, 1)))

    for sign in (-1, 1):
        X, Y = np.meshgrid(xs, ys)
        pts.append(np.stack([X.ravel(), Y.ravel(), np.full(X.size, sign * d / 2)], 1))
        nrm.append(np.tile([0, 0, sign], (X.size, 1)))
        Z, Y = np.meshgrid(zs, ys)
        pts.append(np.stack([np.full(Z.size, sign * w / 2), Y.ravel(), Z.ravel()], 1))
        nrm.append(np.tile([sign, 0, 0], (Z.size, 1)))

    local = np.vstack(pts) + rng.normal(scale=0.0008, size=(sum(len(p) for p in pts), 3))
    normal = np.vstack(nrm).astype(float)
    band = 0.011
    is_ribbon = (np.abs(local[:, 0]) < band) | (np.abs(local[:, 2]) < band)

    return local, normal, is_ribbon


def build_scene(seed: int | None = None) -> Cloud:
    b = SceneBuilder(seed)
    b.snowbed()
    b.trunk()
    b.needles()
    b.tinsel()
    b.lights()
    b.ornaments()
    b.gifts()

    return b.build()
