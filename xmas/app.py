"""Window, main loop and controls.

By default the camera opens next to the empty scene and the user's hand drives the show.
With ``--auto`` (or when saving a screenshot) the original timed animation plays instead.
"""

from __future__ import annotations

import argparse
import os
import time
from pathlib import Path

import numpy as np
import pygame

from . import timeline as tl
from .camera import HandTracker, Status, list_cameras
from .director import Controls, Director
from .effects import Bloom, Snowfall, Starfield, sky, vignette
from .geometry import GIFT, build_scene
from .gestures import Gesture, GestureRecognizer
from .hud import Hud
from .renderer import Renderer, View
from .title import SANS, Title

MESSAGE = "May 2027 be full of light, peace and achievements."
SIGNATURE = "Artur Bomtempo  ·  arturbomtempo.dev"
AUTO_HINT = "drag to rotate   ·   mouse wheel: zoom   ·   F fullscreen   ·   S save image   ·   R restart"
STALE_GESTURE = 0.3


class App:
    def __init__(
        self,
        size: tuple[int, int],
        message: str,
        signature: str,
        seed: int | None,
        fullscreen: bool = False,
        camera: int | None = None,
        auto: bool = False,
    ) -> None:
        self.message, self.signature = message, signature
        self.rng = np.random.default_rng(seed)
        cloud = build_scene(seed)
        self.renderer = Renderer(cloud)
        self.director = Director(cloud.g_birth[cloud.g_kind == GIFT])
        self.auto = auto
        self.tracker = None if auto else HandTracker(camera).start()
        self.recognizer = GestureRecognizer()
        self.gesture: Gesture | None = None
        self.hud: Hud | None = None
        self.fullscreen = fullscreen
        self.windowed_size = size
        self.clock = 0.0
        self.restart()
        self._open(size)

    def restart(self) -> None:
        self.yaw = -0.4
        self.paused = False
        self.dragging = False
        self.gesture = None
        self.director.reset()
        self.recognizer.reset()

        if self.auto:
            self.director.play()

        if self.hud is not None:
            self.hud.reset()

    def close(self) -> None:
        if self.tracker is not None:
            self.tracker.stop()

    def _open(self, size: tuple[int, int]) -> None:
        flags = pygame.FULLSCREEN if self.fullscreen else pygame.RESIZABLE
        self.screen = pygame.display.set_mode((0, 0) if self.fullscreen else size, flags)
        self._layout()

    def _layout(self) -> None:
        w, h = self.screen.get_size()
        self.view = View.fit(w, h, self.director.zoom)
        self.renderer.set_view(self.view)
        self.sky = sky(w, h)
        self.vignette = vignette(w, h)
        self.stars = Starfield(w, h, self.rng)
        self.snow = Snowfall(w, h, self.rng)
        self.bloom = Bloom(w, h)
        self.title = Title(w, h, self.view.cw, self.view.ch, self.message, self.signature)
        self.hint_font = pygame.font.SysFont(SANS, max(10, h // 80))

        if not self.auto:
            if self.hud is None:
                self.hud = Hud(w, h)
            else:
                self.hud.resize(w, h)

    @property
    def story(self) -> float:
        return self.director.story

    @property
    def pitch(self) -> float:
        return self.director.pitch

    def step(self, dt: float) -> None:
        if self.paused:
            return

        self.clock += dt
        self.director.update(dt, self._read_hand())

        self.director.events.clear()

        if self.hud is not None:
            self.hud.update(dt, self.director.stage)

        if not self.dragging:
            self.yaw += dt * self.director.yaw_velocity

        view = View.fit(*self.screen.get_size(), self.director.zoom)

        if abs(view.scale - self.view.scale) > 0.5 or abs(view.cy - self.view.cy) > 0.5:
            self.view = view
            self.renderer.set_view(view)

        self.snow.update(dt, self.clock)

    def _read_hand(self) -> Controls:
        controls = Controls()

        if self.tracker is None:
            return controls

        zoom = 1.0
        tilt = 0.0
        drop = False
        pinch = False
        release = None

        for sample in self.tracker.drain():
            self.recognizer.aspect = self.tracker.aspect
            self.gesture = self.recognizer.update(sample.time, sample.hands)
            zoom *= self.gesture.zoom
            tilt += self.gesture.tilt
            pinch = pinch or self.gesture.pinch
            drop = drop or self.gesture.drop
            release = release or self.gesture.release

            if self.hud is not None:
                self.hud.observe(self.gesture, self.clock, sample.frame)

        g = self.gesture

        if g is not None and time.perf_counter() - g.time < STALE_GESTURE:
            controls.omega = g.omega
            controls.circling = g.circling
            controls.pointing_down = g.pointing_down

        controls.zoom = zoom
        controls.drop = drop
        controls.release = release
        controls.pinch = pinch
        controls.tilt = tilt

        return controls

    def render(self, surface: pygame.Surface | None = None) -> pygame.Surface:
        screen = surface or self.screen
        t, clock = self.story, self.clock

        screen.blit(self.sky, (0, 0))
        self.stars.draw(screen, clock, min(1.0, clock / 1.5))
        self.renderer.draw(screen, t, clock, self.yaw, self.pitch)
        self.renderer.draw_star(screen, self.director.star_age, clock, self.yaw, self.pitch)
        self.renderer.draw_seed(screen, t, clock, self.yaw, self.pitch, self.director.seed_x)
        self.title.draw(screen, self.renderer.atlas, t, clock)

        if self.hud is not None:
            self.hud.draw_scene(screen, self.renderer.glow, clock)

        self.bloom.apply(screen)
        self.snow.draw(screen, min(1.0, clock / 2.0))
        screen.blit(self.vignette, (0, 0), special_flags=pygame.BLEND_RGB_MULT)

        if self.hud is not None:
            self.hud.draw(screen, self.tracker, clock)

            if self.paused:
                self.hud.draw_paused(screen)
        elif t > tl.SIGNATURE + 2.4:
            k = min(1.0, (t - tl.SIGNATURE - 2.4) / 2.0) * 0.55
            img = self.hint_font.render(AUTO_HINT, True, (int(140 * k), int(150 * k), int(175 * k)))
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
            elif key in (pygame.K_RETURN, pygame.K_KP_ENTER):
                self.director.play()
            elif key == pygame.K_c:
                self._switch_camera()
            elif key == pygame.K_r:
                self.restart()
            elif key == pygame.K_f:
                self._toggle_fullscreen()
            elif key == pygame.K_s:
                self._screenshot()
            elif key in (pygame.K_PLUS, pygame.K_EQUALS, pygame.K_KP_PLUS):
                self.director.base_spin = min(2.0, self.director.base_spin + 0.15)
            elif key in (pygame.K_MINUS, pygame.K_KP_MINUS):
                self.director.base_spin = max(-2.0, self.director.base_spin - 0.15)
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            self.dragging = True
        elif event.type == pygame.MOUSEBUTTONUP and event.button == 1:
            self.dragging = False
        elif event.type == pygame.MOUSEMOTION and self.dragging:
            dx, dy = event.rel
            self.yaw += dx * 0.008
            self.director.tilt_by(dy * 0.004)
        elif event.type == pygame.MOUSEWHEEL:
            self.director.zoom_by(event.y * 0.28)
        elif event.type == pygame.VIDEORESIZE and not self.fullscreen:
            self.windowed_size = (max(520, event.w), max(520, event.h))
            self._open(self.windowed_size)

        return True

    def _switch_camera(self) -> None:
        if self.tracker is None or self.hud is None:
            return

        if self.tracker.next_camera():
            self.gesture = None
            self.recognizer.reset()
            self.hud.toast(f"Camera: {self.tracker.camera_name}", self.clock)
        elif self.tracker.status == Status.RUNNING:
            self.hud.toast("No other camera found", self.clock)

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
        w, h = pygame.display.get_desktop_sizes()[0]
    except (pygame.error, IndexError):
        w, h = 1440, 900

    height = int(h * 0.86)

    return min(int(w * 0.92), int(height * 1.3)), height


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="xmas", description="3D Christmas tree made of characters, built with your hand.")
    p.add_argument("--message", default=MESSAGE, help="message shown below MERRY CHRISTMAS")
    p.add_argument("--signature", default=SIGNATURE, help="signature shown in the footer")
    p.add_argument("--fullscreen", action="store_true", help="start in fullscreen")
    p.add_argument("--size", metavar="WxH", help="window size, e.g. 1200x900")
    p.add_argument("--seed", type=int, default=2026, help="tree random seed (default: %(default)s)")
    p.add_argument("--camera", type=int, metavar="INDEX", help="camera to use (default: the built-in camera)")
    p.add_argument("--list-cameras", action="store_true", help="list the available cameras and exit")
    p.add_argument("--auto", action="store_true", help="play the timed show without the camera")
    p.add_argument(
        "--screenshot", nargs=2, metavar=("SECONDS", "FILE"), help="save the frame at SECONDS to FILE and exit"
    )

    args = p.parse_args(argv)

    if args.list_cameras:
        cameras = list_cameras()

        for camera in cameras:
            print(f"{camera.index}  {camera.name}{'  (built-in)' if camera.builtin else ''}")

        if not cameras:
            print("Camera names are only available on macOS. Try --camera 0, 1, 2...")

        return 0

    if args.screenshot:
        os.environ.setdefault("SDL_VIDEODRIVER", "dummy")

    pygame.init()
    pygame.display.set_caption("Gesture Tree")

    size = tuple(int(v) for v in args.size.lower().split("x")) if args.size else default_size()
    auto = bool(args.auto or args.screenshot)

    app = App(size, args.message, args.signature, args.seed, args.fullscreen, args.camera, auto)

    try:
        if args.screenshot:
            t_end, out = float(args.screenshot[0]), args.screenshot[1]

            while app.story < t_end:
                app.step(min(1 / 30, t_end - app.story))

            pygame.image.save(app.render(), out)
            print(f"frame t={t_end}s saved to {out}")
        else:
            app.run()
    finally:
        app.close()
        pygame.quit()

    return 0
