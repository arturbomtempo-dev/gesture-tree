"""The finale: MERRY CHRISTMAS drawn as a grid of characters that decodes out of bits."""

from __future__ import annotations

import math

import numpy as np
import pygame

from . import timeline as tl
from .renderer import CI, GlyphAtlas, color_keys

SANS = "avenirnext,helveticaneue,segoeui,arial,dejavusans"


class Title:
    TEXT = "MERRY CHRISTMAS"

    def __init__(self, width: int, height: int, cw: int, ch: int, message: str, signature: str, seed: int = 7) -> None:
        self.cw, self.ch = cw, ch
        rng = np.random.default_rng(seed)

        font = pygame.font.SysFont("avenirnextcondensed,helveticaneue,arialblack,arial", 220, bold=True)
        text = font.render(self.TEXT, True, (255, 255, 255))
        text = text.subsurface(text.get_bounding_rect()).copy()
        cols = int(width * 0.84) // cw
        rows = max(7, int(height * 0.13) // ch)
        aspect = text.get_width() / text.get_height()
        rows = min(rows, int(cols * cw / aspect / ch))
        sampled = pygame.transform.smoothscale(text, (cols, rows))
        alpha = (
            pygame.surfarray.array_alpha(sampled)
            if sampled.get_flags() & pygame.SRCALPHA
            else pygame.surfarray.array3d(sampled)[:, :, 0]
        )
        c, r = np.nonzero(alpha > 110)

        self.col = c + (width // cw - cols) // 2
        self.row = r + int(height * 0.75) // ch
        self.u = c / max(1, cols - 1)
        self.reveal = tl.TITLE + 0.2 + rng.random(len(c)) * 1.1 + self.u * 0.9
        self.bit = rng.integers(0, 2, len(c))
        self.text_bottom = (self.row.max() + 1) * ch if len(c) else int(height * 0.85)

        self.sub_font = pygame.font.SysFont(SANS, max(14, int(height * 0.024)))
        self.sig_font = pygame.font.SysFont(SANS, max(11, int(height * 0.016)))
        self.message, self.signature = message, signature
        self.width, self.height = width, height

    def draw(self, screen: pygame.Surface, atlas: GlyphAtlas, t: float) -> None:
        if t < tl.TITLE:
            return

        el = t - tl.TITLE
        on = t >= self.reveal
        visible = t >= self.reveal - 0.9

        if visible.any():
            u = self.u[visible]
            gold, red = np.array([1.0, 0.76, 0.22]), np.array([0.95, 0.14, 0.22])
            mixk = 0.5 + 0.5 * np.cos(u * math.tau)
            rgb = red * mixk[:, None] + gold * (1 - mixk)[:, None]
            band = np.exp(-(((u - ((el * 0.35) % 1.6 - 0.3)) / 0.06) ** 2))
            rgb = rgb + band[:, None] * 0.55
            resolved = on[visible]
            flash = np.clip(1 - (t - self.reveal[visible]) / 0.35, 0, 1) * resolved
            rgb = rgb + flash[:, None] * 0.7
            scramble = (np.floor(t * 24 + self.u[visible] * 50).astype(np.int32) + self.bit[visible]) & 1
            chars = np.where(
                resolved, np.where(self.bit[visible] == 1, CI["#"], CI["@"]), np.where(scramble == 1, CI["1"], CI["0"])
            )
            rgb = np.where(resolved[:, None], rgb, np.array([0.2, 0.75, 0.5]) * 0.7)
            atlas.draw(screen, color_keys(chars.astype(np.int32), rgb), self.col[visible], self.row[visible])

        y = self.text_bottom + int(self.height * 0.02)

        if t >= tl.SUBTITLE:
            shown = int((t - tl.SUBTITLE) * 34)
            text = self.message[:shown]
            img = self.sub_font.render(text or " ", True, (226, 232, 245))
            x = (self.width - self.sub_font.size(self.message)[0]) // 2
            screen.blit(img, (x, y))

            if shown <= len(self.message) + 20 and int(t * 2.4) % 2 == 0:
                cx = x + img.get_width() + 3
                pygame.draw.rect(
                    screen,
                    (120, 230, 190),
                    (cx, y + 4, max(2, self.sub_font.get_height() // 9), self.sub_font.get_height() - 8),
                )

        if t >= tl.SIGNATURE:
            k = min(1.0, (t - tl.SIGNATURE) / 1.2)
            img = self.sig_font.render(self.signature, True, (int(150 * k), int(160 * k), int(190 * k)))
            screen.blit(
                img, ((self.width - img.get_width()) // 2, y + self.sub_font.get_height() + int(self.height * 0.012))
            )
