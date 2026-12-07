"""Window, main loop and controls."""

from __future__ import annotations

import argparse
import math
import os
import time
from pathlib import Path

import numpy as np
import pygame

from . import timeline as tl
from .effects import Bloom, Snowfall, Starfield, sky, vignette
from .geometry import build_scene
from .renderer import Renderer, View
from .title import SANS, Title

MESSAGE = "May 2027 be full of light, peace and achievements."
SIGNATURE = "Artur Bomtempo  ·  arturbomtempo.dev"
HINT = "drag to rotate   ·   mouse wheel: zoom   ·   F fullscreen   ·   S save image   ·   R restart"


class App:
    def __init__(self, size: tuple[int, int], message: str, signature: str, seed: int | None, fullscreen: bool = False) -> None:
        self.message, self.signature = message, signature
        self.rng = np.random.default_rng(seed)
        self.renderer = Renderer(build_scene(seed))
        self.fullscreen = fullscreen
        self.windowed_size = size
        self.zoom = 1.0
        self.restart()
        self._open(size)

    def restart(self) -> None:
        self.t = 0.0
        self.yaw = -0.4
        self.pitch = 0.24
        self.spin = 0.32
        self.paused = False
        self.dragging = False

    def _open(self, size: tuple[int, int]) -> None:
        flags = pygame.FULLSCREEN if self.fullscreen else pygame.RESIZABLE
        self.screen = pygame.display.set_mode((0, 0) if self.fullscreen else size, flags)
        self._layout()

    def _layout(self) -> None:
        w, h = self.screen.get_size()
        self.view = View.fit(w, h, self.zoom)
        self.renderer.set_view(self.view)
        self.sky = sky(w, h)
        self.vignette = vignette(w, h)
        self.stars = Starfield(w, h, self.rng)
        self.snow = Snowfall(w, h, self.rng)
        self.bloom = Bloom(w, h)
        self.title = Title(w, h, self.view.cw, self.view.ch, self.message, self.signature)
        self.hint_font = pygame.font.SysFont(SANS, max(10, h // 80))

    def step(self, dt: float) -> None:
        if self.paused:
            return
        
        self.t += dt

        if not self.dragging:
            self.yaw += dt * self.spin

        self.snow.update(dt, self.t)

    def render(self, surface: pygame.Surface | None = None) -> pygame.Surface:
        screen = surface or self.screen
        t = self.t
        screen.blit(self.sky, (0, 0))

        self.stars.draw(screen, t, min(1.0, t / 1.5))
        self.renderer.draw(screen, t, self.yaw, self.pitch)
        self.renderer.draw_star(screen, t, self.yaw, self.pitch)
        self.title.draw(screen, self.renderer.atlas, t)
        self.bloom.apply(screen)

        self.snow.draw(screen, min(1.0, t / 2.0))
        screen.blit(self.vignette, (0, 0), special_flags=pygame.BLEND_RGB_MULT)
        
        if t > tl.HINT:
            k = min(1.0, (t - tl.HINT) / 2.0) * 0.55
            img = self.hint_font.render(HINT, True, (int(140 * k), int(150 * k), int(175 * k)))
            screen.blit(img, ((screen.get_width() - img.get_width()) // 2, screen.get_height() - img.get_height() - 10))
        
        return screen

    def handle(self, event: pygame.event.Event) -> bool:
        if event.type == pygame.QUIT:
            return False
        
        if event.type == pygame.KEYDOWN:
            key = event.key

            if key in (pygame.K_ESCAPE, pygame.K_q):
                if self.fullscreen and key == pygame.K_ESCAPE:
                    self._toggle_fullscreen()
                else:
                    return False
            elif key == pygame.K_SPACE:
                self.paused = not self.paused
            elif key == pygame.K_r:
                self.restart()
            elif key == pygame.K_f:
                self._toggle_fullscreen()
            elif key == pygame.K_s:
                self._screenshot()
            elif key in (pygame.K_PLUS, pygame.K_EQUALS, pygame.K_KP_PLUS):
                self.spin = min(2.0, self.spin + 0.15)
            elif key in (pygame.K_MINUS, pygame.K_KP_MINUS):
                self.spin = max(-2.0, self.spin - 0.15)
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            self.dragging = True
        elif event.type == pygame.MOUSEBUTTONUP and event.button == 1:
            self.dragging = False
        elif event.type == pygame.MOUSEMOTION and self.dragging:
            dx, dy = event.rel
            self.yaw += dx * 0.008
            self.pitch = min(0.6, max(0.02, self.pitch + dy * 0.004))
        elif event.type == pygame.MOUSEWHEEL:
            self.zoom = min(1.5, max(0.6, self.zoom + event.y * 0.05))
            self.view = View.fit(*self.screen.get_size(), self.zoom)
            self.renderer.set_view(self.view)
        elif event.type == pygame.VIDEORESIZE and not self.fullscreen:
            self.windowed_size = (max(420, event.w), max(520, event.h))
            self._open(self.windowed_size)
        return True

    def _toggle_fullscreen(self) -> None:
        self.fullscreen = not self.fullscreen
        self._open(self.windowed_size)

    def _screenshot(self) -> None:
        folder = Path.home() / "Desktop"
        path = (folder if folder.exists() else Path.cwd()) / f"merry-christmas-{time.strftime('%H%M%S')}.png"
        pygame.image.save(self.screen, str(path))

        print(f"image saved to {path}")

    def run(self) -> None:
        clock = pygame.time.Clock()

        while True:
            for event in pygame.event.get():
                if not self.handle(event):
                    return
                
            dt = min(clock.tick(60) / 1000.0, 0.05)
            
            self.step(dt)
            self.render()

            pygame.display.flip()


def default_size() -> tuple[int, int]:
    try:
        sizes = pygame.display.get_desktop_sizes()
        h = int(sizes[0][1] * 0.86)
    except (pygame.error, IndexError):
        h = 900
    return int(h * 0.80), h


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="xmas", description="3D Christmas tree made of characters.")
    p.add_argument("--message", default=MESSAGE, help="message shown below MERRY CHRISTMAS")
    p.add_argument("--signature", default=SIGNATURE, help="signature shown in the footer")
    p.add_argument("--fullscreen", action="store_true", help="start in fullscreen")
    p.add_argument("--size", metavar="WxH", help="window size, e.g. 800x1000")
    p.add_argument("--seed", type=int, default=2026, help="tree random seed (default: %(default)s)")
    p.add_argument("--screenshot", nargs=2, metavar=("SECONDS", "FILE"), help="save the frame at SECONDS to FILE and exit")

    args = p.parse_args(argv)

    if args.screenshot:
        os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
    
    pygame.init()
    pygame.display.set_caption("Merry Christmas")
    
    size = tuple(int(v) for v in args.size.lower().split("x")) if args.size else default_size()
    
    app = App(size, args.message, args.signature, args.seed, args.fullscreen)

    if args.screenshot:
        t_end, out = float(args.screenshot[0]), args.screenshot[1]
        
        while app.t < t_end:
            app.step(min(1 / 30, t_end - app.t))
        
        pygame.image.save(app.render(), out)
        print(f"frame t={t_end}s saved to {out}")
    else:
        app.run()
    pygame.quit()
    return 0
