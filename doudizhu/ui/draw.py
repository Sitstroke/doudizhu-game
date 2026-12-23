"""绘制原语：渐变、暗角、阴影面板、矢量花色/皇冠，全部带缓存。"""
from __future__ import annotations

import math
from functools import lru_cache
from typing import Optional, Tuple

import pygame

from . import assets, theme

Color = Tuple[int, int, int]
RGBA = Tuple[int, int, int, int]


def mix(c1, c2, t: float) -> Tuple[int, ...]:
    t = max(0.0, min(1.0, t))
    return tuple(int(round(a + (b - a) * t)) for a, b in zip(c1, c2))


# ---------------------------------------------------------------------- 背景
@lru_cache(maxsize=8)
def vertical_gradient(w: int, h: int, top: Color, bottom: Color) -> pygame.Surface:
    surf = pygame.Surface((w, h))
    for y in range(h):
        pygame.draw.line(surf, mix(top, bottom, y / max(1, h - 1)), (0, y), (w, y))
    return surf


@lru_cache(maxsize=8)
def radial_vignette(w: int, h: int, strength: int = 170) -> pygame.Surface:
    """低分辨率生成再放大，边缘压暗。"""
    sw, sh = 160, 100
    small = pygame.Surface((sw, sh), pygame.SRCALPHA)
    for yy in range(sh):
        for xx in range(sw):
            dx = (xx + 0.5) / sw * 2 - 1
            dy = (yy + 0.5) / sh * 2 - 1
            dist = math.sqrt(dx * dx + dy * dy) / 1.4142
            alpha = max(0.0, min(1.0, (dist - 0.30) / 0.70)) ** 1.7 * strength
            small.set_at((xx, yy), (0, 0, 0, int(alpha)))
    return pygame.transform.smoothscale(small, (w, h))


@lru_cache(maxsize=4)
def table_background(w: int = theme.W, h: int = theme.H) -> pygame.Surface:
    """墨绿台面：垂直渐变 + ambientCG 绒布贴图（着色平铺） + 暗角。"""
    base = vertical_gradient(theme.W, theme.H, theme.FELT_TOP, theme.FELT_BOTTOM).copy()
    if (w, h) != (theme.W, theme.H):
        base = pygame.transform.smoothscale(base, (w, h))

    felt = assets.felt_texture()
    if felt is not None:
        tile = felt.copy()
        tile.fill((44, 116, 100), special_flags=pygame.BLEND_RGB_MULT)
        tile.set_alpha(84)
        tw, th = tile.get_size()
        for y in range(0, h, th):
            for x in range(0, w, tw):
                base.blit(tile, (x, y))

    base.blit(radial_vignette(w, h, 175), (0, 0))
    return base


def clear_draw_cache() -> None:
    vertical_gradient.cache_clear()
    radial_vignette.cache_clear()
    table_background.cache_clear()
    panel_surface.cache_clear()
    _suit_base.cache_clear()
    _crown_base.cache_clear()
    _chip_base.cache_clear()
    card_shadow.cache_clear()


# ---------------------------------------------------------------------- 面板 / 阴影
@lru_cache(maxsize=256)
def panel_surface(
    w: int,
    h: int,
    radius: int,
    fill: RGBA,
    border: Optional[RGBA],
    border_width: int,
    shadow: bool,
    shadow_spread: int,
    shadow_alpha: int,
) -> pygame.Surface:
    margin = (shadow_spread + 4) if shadow else 0
    offset_y = 4 if shadow else 0
    surf = pygame.Surface((w + margin * 2, h + margin * 2 + offset_y), pygame.SRCALPHA)
    if shadow and shadow_alpha > 0:
        for grow, alpha in (
            (shadow_spread, max(8, shadow_alpha // 5)),
            (max(1, int(shadow_spread * 0.62)), max(8, shadow_alpha // 4)),
            (max(1, int(shadow_spread * 0.30)), max(8, shadow_alpha // 3)),
        ):
            rect = pygame.Rect(margin - grow, margin - grow + offset_y, w + grow * 2, h + grow * 2)
            pygame.draw.rect(surf, (0, 0, 0, alpha), rect, border_radius=radius + grow)
    body = pygame.Rect(margin, margin, w, h)
    pygame.draw.rect(surf, fill, body, border_radius=radius)
    if border is not None and border_width > 0:
        pygame.draw.rect(surf, border, body, border_width, border_radius=radius)
    return surf


def draw_panel(
    surface: pygame.Surface,
    rect,
    radius: int = 16,
    fill: RGBA = theme.GLASS,
    border: Optional[RGBA] = theme.GLASS_BORDER,
    border_width: int = 1,
    shadow: bool = True,
    shadow_spread: int = 12,
    shadow_alpha: int = 120,
) -> pygame.Rect:
    rect = pygame.Rect(rect)
    surf = panel_surface(
        rect.w,
        rect.h,
        radius,
        tuple(fill),
        tuple(border) if border is not None else None,
        border_width,
        shadow,
        shadow_spread,
        shadow_alpha,
    )
    margin = (shadow_spread + 4) if shadow else 0
    surface.blit(surf, (rect.x - margin, rect.y - margin))
    return rect


@lru_cache(maxsize=64)
def card_shadow(w: int, h: int, radius: int = 8, spread: int = 8, alpha: int = 90) -> pygame.Surface:
    surf = pygame.Surface((w + spread * 2, h + spread * 2 + 4), pygame.SRCALPHA)
    for grow, a in ((spread, max(6, alpha // 3)), (max(1, spread // 2), max(6, alpha // 2))):
        rect = pygame.Rect(spread - grow, spread - grow + 3, w + grow * 2, h + grow * 2)
        pygame.draw.rect(surf, (0, 0, 0, a), rect, border_radius=radius + grow)
    return surf


def draw_divider(surface: pygame.Surface, x1: int, x2: int, y: int, color: Color = theme.GOLD_DARK, alpha: int = 120, diamond: bool = True) -> None:
    if x2 <= x1:
        return
    line = pygame.Surface((x2 - x1, 1), pygame.SRCALPHA)
    line.fill((*color, alpha))
    surface.blit(line, (x1, y))
    if diamond:
        cx = (x1 + x2) // 2
        pygame.draw.polygon(surface, (*color, min(255, alpha + 60)), [(cx, y - 4), (cx + 6, y), (cx, y + 4), (cx - 6, y)])


# ---------------------------------------------------------------------- 矢量花色
def _draw_suit_shape(surf: pygame.Surface, kind: str, color: Color) -> None:
    w, h = surf.get_size()
    cx, cy = w / 2, h / 2
    r = min(w, h) * 0.30
    if kind == "♦":
        pygame.draw.polygon(
            surf,
            color,
            [(cx, cy - r * 1.42), (cx + r, cy), (cx, cy + r * 1.42), (cx - r, cy)],
        )
        return
    if kind == "♥":
        pygame.draw.circle(surf, color, (int(cx - r * 0.52), int(cy - r * 0.28)), int(r * 0.68))
        pygame.draw.circle(surf, color, (int(cx + r * 0.52), int(cy - r * 0.28)), int(r * 0.68))
        pygame.draw.polygon(
            surf,
            color,
            [
                (cx - r * 1.14, cy + r * 0.02),
                (cx + r * 1.14, cy + r * 0.02),
                (cx, cy + r * 1.36),
            ],
        )
        return
    if kind == "♠":
        pygame.draw.circle(surf, color, (int(cx - r * 0.50), int(cy + r * 0.22)), int(r * 0.62))
        pygame.draw.circle(surf, color, (int(cx + r * 0.50), int(cy + r * 0.22)), int(r * 0.62))
        pygame.draw.polygon(
            surf,
            color,
            [
                (cx, cy - r * 1.42),
                (cx - r * 1.06, cy + r * 0.44),
                (cx + r * 1.06, cy + r * 0.44),
            ],
        )
        pygame.draw.polygon(
            surf,
            color,
            [
                (cx - r * 0.16, cy + r * 0.50),
                (cx + r * 0.16, cy + r * 0.50),
                (cx + r * 0.46, cy + r * 1.36),
                (cx - r * 0.46, cy + r * 1.36),
            ],
        )
        return
    # ♣
    pygame.draw.circle(surf, color, (int(cx), int(cy - r * 0.62)), int(r * 0.56))
    pygame.draw.circle(surf, color, (int(cx - r * 0.66), int(cy + r * 0.24)), int(r * 0.56))
    pygame.draw.circle(surf, color, (int(cx + r * 0.66), int(cy + r * 0.24)), int(r * 0.56))
    pygame.draw.circle(surf, color, (int(cx), int(cy + r * 0.08)), int(r * 0.40))
    pygame.draw.polygon(
        surf,
        color,
        [
            (cx - r * 0.16, cy + r * 0.50),
            (cx + r * 0.16, cy + r * 0.50),
            (cx + r * 0.46, cy + r * 1.36),
            (cx - r * 0.46, cy + r * 1.36),
        ],
    )


@lru_cache(maxsize=96)
def _suit_base(kind: str, size: int, color: Color) -> pygame.Surface:
    big = max(8, size * 4)
    surface = pygame.Surface((big, big), pygame.SRCALPHA)
    _draw_suit_shape(surface, kind, color)
    return pygame.transform.smoothscale(surface, (max(1, size), max(1, size)))


def suit_surface(kind: str, size: int, color: Color) -> pygame.Surface:
    return _suit_base(kind, max(4, int(size)), tuple(color))


@lru_cache(maxsize=48)
def _crown_base(size: int, color: Color) -> pygame.Surface:
    big = max(8, size * 4)
    s = pygame.Surface((big, big), pygame.SRCALPHA)
    w = h = big
    pts = [
        (w * 0.12, h * 0.74),
        (w * 0.08, h * 0.30),
        (w * 0.30, h * 0.50),
        (w * 0.50, h * 0.16),
        (w * 0.70, h * 0.50),
        (w * 0.92, h * 0.30),
        (w * 0.88, h * 0.74),
    ]
    pygame.draw.polygon(s, color, pts)
    pygame.draw.rect(s, color, (w * 0.14, h * 0.76, w * 0.72, h * 0.10), border_radius=int(h * 0.04))
    for px, py in ((w * 0.08, h * 0.28), (w * 0.50, h * 0.14), (w * 0.92, h * 0.28)):
        pygame.draw.circle(s, color, (int(px), int(py)), int(w * 0.05))
    return pygame.transform.smoothscale(s, (size, size))


def crown_surface(size: int, color: Color = theme.GOLD) -> pygame.Surface:
    return _crown_base(int(size), tuple(color))


@lru_cache(maxsize=48)
def _chip_base(size: int, color: Color) -> pygame.Surface:
    big = max(8, size * 4)
    s = pygame.Surface((big, big), pygame.SRCALPHA)
    pygame.draw.circle(s, color, (big // 2, big // 2), int(big * 0.44))
    pygame.draw.circle(s, (0, 0, 0, 0), (big // 2, big // 2), int(big * 0.33))
    pygame.draw.circle(s, color, (big // 2, big // 2), int(big * 0.31), int(big * 0.05))
    for i in range(6):
        angle = i * math.pi / 3
        cx = big / 2 + math.cos(angle) * big * 0.38
        cy = big / 2 + math.sin(angle) * big * 0.38
        pygame.draw.circle(s, (0, 0, 0, 0), (int(cx), int(cy)), int(big * 0.045))
    return pygame.transform.smoothscale(s, (max(1, size), max(1, size)))


def chip_surface(size: int, color: Color = theme.GOLD) -> pygame.Surface:
    return _chip_base(int(size), tuple(color))
