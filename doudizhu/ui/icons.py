"""图标注册：优先使用随包的 CC0 图标（Kenney），缺失时回退到自绘矢量图形。"""
from __future__ import annotations

from typing import Optional, Tuple

import pygame

from . import assets, draw, theme

Color = Tuple[int, int, int]

_SUIT_FALLBACK = {
    "suit_spades": "♠",
    "suit_hearts": "♥",
    "suit_clubs": "♣",
    "suit_diamonds": "♦",
}


def get_icon(name: str, size: int, color: Color = theme.TEXT) -> Optional[pygame.Surface]:
    surf = assets.icon(name, size, color)
    if surf is not None:
        return surf
    if name in _SUIT_FALLBACK:
        return draw.suit_surface(_SUIT_FALLBACK[name], size, color)
    if name == "landlord":
        return draw.crown_surface(size, color)
    if name == "score":
        return draw.chip_surface(size, color)
    return None


def blit_icon(
    surface: pygame.Surface,
    name: str,
    center: Tuple[int, int],
    size: int,
    color: Color = theme.TEXT,
) -> bool:
    image = get_icon(name, size, color)
    if image is None:
        return False
    surface.blit(image, image.get_rect(center=center))
    return True
