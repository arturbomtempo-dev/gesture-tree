"""Atmosphere: night sky, twinkling stars, falling snow, bloom and vignette."""

from __future__ import annotations

import math

import numpy as np
import pygame


def sky(width: int, height: int) -> pygame.Surface:
    y = np.linspace(0, 1, height)[None, :, None]
    x = np.linspace(-1, 1, width)[:, None, None]
    top, bottom = np.array([2, 3, 10]), np.array([10, 16, 34])
    img = top + (bottom - top) * y ** 1.3
    haze = np.exp(-((x / 0.55) ** 2) - ((y - 0.45) / 0.35) ** 2)
    img = img + haze * np.array([4, 14, 16])
    
    return pygame.surfarray.make_surface(np.clip(img, 0, 255).astype(np.uint8))


def vignette(width: int, height: int) -> pygame.Surface:
    y, x = np.mgrid[-1:1:height * 1j, -1:1:width * 1j]
    d = np.sqrt((x * 0.9) ** 2 + (y * 1.0) ** 2)
    v = np.clip(1.15 - 0.55 * d ** 2.2, 0.35, 1.0)
    g = (v.T * 255).astype(np.uint8)
    
    return pygame.surfarray.make_surface(np.dstack([g, g, g]))


class Starfield:
    def __init__(self, width: int, height: int, rng: np.random.Generator, count: int = 260) -> None:
        self.x = rng.random(count) * width
        self.y = (rng.random(count) ** 1.4) * height * 0.9
        self.size = np.where(rng.random(count) < 0.12, 2, 1)
        self.phase = rng.random(count) * math.tau
        self.speed = rng.uniform(0.6, 2.2, count)
        self.base = rng.uniform(0.25, 0.9, count)

    def draw(self, screen: pygame.Surface, t: float, fade: float) -> None:
        b = self.base * (0.55 + 0.45 * np.sin(t * self.speed + self.phase)) * fade
        
        for x, y, s, k in zip(self.x.tolist(), self.y.tolist(), self.size.tolist(), b.tolist()):
            c = int(255 * k)

            if c < 8:
                continue

            color = (int(c * 0.85), int(c * 0.9), c)
            
            if s == 1:
                screen.set_at((int(x), int(y)), color)
            else:
                pygame.draw.circle(screen, color, (int(x), int(y)), 1)
                
                if k > 0.6:
                    dim = (c // 3, c // 3, c // 2)
                    pygame.draw.line(screen, dim, (x - 4, y), (x + 4, y))
                    pygame.draw.line(screen, dim, (x, y - 4), (x, y + 4))


class Snowfall:
    def __init__(self, width: int, height: int, rng: np.random.Generator, count: int = 170) -> None:
        self.w, self.h, self.rng = width, height, rng
        self.x = rng.random(count) * width
        self.y = rng.random(count) * height
        self.depth = rng.random(count) ** 1.5
        self.phase = rng.random(count) * math.tau

    def update(self, dt: float, t: float) -> None:
        speed = 18 + 70 * self.depth
        
        self.y += speed * dt
        self.x += np.sin(t * 0.8 + self.phase) * (6 + 14 * self.depth) * dt
        
        wrap = self.y > self.h + 6
        
        self.y[wrap] = -6
        self.x[wrap] = self.rng.random(wrap.sum()) * self.w
        self.x %= self.w

    def draw(self, screen: pygame.Surface, fade: float) -> None:
        for x, y, d in zip(self.x.tolist(), self.y.tolist(), self.depth.tolist()):
            c = int((90 + 150 * d) * fade)
            
            if c < 6:
                continue
            
            r = 0.6 + 2.0 * d
            pygame.draw.circle(screen, (int(c * 0.9), int(c * 0.95), c), (int(x), int(y)), max(1, int(r)))


class Bloom:
    """Cheap bloom: shrink, blur, enlarge and add back on top."""

    def __init__(self, width: int, height: int, factor: int = 4, strength: int = 175) -> None:
        self.small = (max(1, width // factor), max(1, height // factor))
        self.full = (width, height)
        self.strength = strength

    def apply(self, screen: pygame.Surface) -> None:
        small = pygame.transform.smoothscale(screen, self.small)
        small = pygame.transform.box_blur(small, 3)
        small = pygame.transform.box_blur(small, 2)
        
        glow = pygame.transform.smoothscale(small, self.full)
        
        s = self.strength
        
        glow.fill((s, s, s), special_flags=pygame.BLEND_RGB_MULT)
        screen.blit(glow, (0, 0), special_flags=pygame.BLEND_RGB_ADD)
