"""牌面/牌背渲染与 CardSprite 绘制对象（带 Surface 缓存与选中/悬停/高亮效果）。"""
from __future__ import annotations

from typing import Dict, Optional, Tuple

import pygame

from ..cards import Card
from . import draw, theme

_face_cache: Dict[Tuple[str, str, int, int, int], pygame.Surface] = {}
_back_cache: Dict[Tuple[int, int], pygame.Surface] = {}
_RED_SUITS = ("♥", "♦")


def clear_card_cache() -> None:
    _face_cache.clear()
    _back_cache.clear()


def _suit_kind(suit: str) -> str:
    return suit if suit in ("♠", "♥", "♣", "♦") else "♠"


def _face_surface(card: Card, w: int, h: int, fonts: theme.Fonts) -> pygame.Surface:
    key = (card.rank, card.suit, card.value, w, h)
    cached = _face_cache.get(key)
    if cached is not None:
        return cached

    surf = pygame.Surface((w, h), pygame.SRCALPHA)
    radius = max(5, int(round(w * 0.12)))
    # 象牙白牌面 + 底部淡淡阴影
    pygame.draw.rect(surf, theme.IVORY, (0, 0, w, h), border_radius=radius)
    shade_h = max(3, int(h * 0.07))
    pygame.draw.rect(
        surf,
        theme.IVORY_SHADE,
        (0, h - shade_h, w, shade_h),
        border_bottom_left_radius=radius,
        border_bottom_right_radius=radius,
    )
    # 细边框
    border_w = max(1, int(round(w / 40)))
    pygame.draw.rect(surf, (200, 188, 166), (0, 0, w, h), border_w, border_radius=radius)

    is_red = card.suit in _RED_SUITS or card.rank == "JOKER"
    ink = theme.CARD_RED if is_red else theme.CARD_BLACK

    if card.rank in ("joker", "JOKER"):
        small = "小" if card.rank == "joker" else "大"
        corner_size = max(10, int(h * 0.20))
        fonts.draw(surf, small, corner_size, ink, topleft=(int(w * 0.09), int(h * 0.05)), bold=True)
        size = max(11, int(h * 0.205))
        cx = int(w * 0.50)
        fonts.draw(surf, small, size, ink, center=(cx, int(h * 0.45)), bold=True)
        fonts.draw(surf, "王", size, ink, center=(cx, int(h * 0.66)), bold=True)
        # 小王/大王的装饰点
        pygame.draw.circle(surf, ink, (int(w * 0.50), int(h * 0.82)), max(1, int(w * 0.035)))
    else:
        rank_size = max(12, int(h * 0.26))
        rank_rect = fonts.draw(
            surf, card.rank, rank_size, ink, topleft=(int(w * 0.08), int(h * 0.035)), bold=True
        )
        suit_size = max(8, int(h * 0.155))
        suit_img = draw.suit_surface(_suit_kind(card.suit), suit_size, ink)
        surf.blit(suit_img, (int(w * 0.10), rank_rect.bottom - int(h * 0.045)))

        center_size = max(12, int(h * 0.36))
        center_img = draw.suit_surface(_suit_kind(card.suit), center_size, ink)
        surf.blit(center_img, center_img.get_rect(center=(int(w * 0.60), int(h * 0.61))))

    _face_cache[key] = surf
    return surf


def _back_surface(w: int, h: int, fonts: theme.Fonts) -> pygame.Surface:
    key = (w, h)
    cached = _back_cache.get(key)
    if cached is not None:
        return cached

    surf = pygame.Surface((w, h), pygame.SRCALPHA)
    radius = max(5, int(round(w * 0.12)))
    pygame.draw.rect(surf, (17, 60, 66), (0, 0, w, h), border_radius=radius)
    border_w = max(2, int(round(w / 26)))
    pygame.draw.rect(surf, (206, 170, 96), (0, 0, w, h), border_w, border_radius=radius)

    inset = max(3, int(w * 0.075))
    inner = pygame.Rect(inset, inset, w - inset * 2, h - inset * 2)
    pygame.draw.rect(surf, (11, 45, 50), inner, border_radius=max(3, radius - 2))
    pygame.draw.rect(surf, (44, 104, 100), inner, 1, border_radius=max(3, radius - 2))

    cx, cy = w // 2, h // 2
    for factor in (0.36, 0.26):
        rw = int(w * factor)
        rh = int(h * factor * 0.92)
        pygame.draw.polygon(
            surf,
            (46, 104, 98),
            [(cx, cy - rh), (cx + rw, cy), (cx, cy + rh), (cx - rw, cy)],
            1,
        )
    # 四角小菱形
    for px, py in ((inset + 4, inset + 4), (w - inset - 5, inset + 4), (inset + 4, h - inset - 5), (w - inset - 5, h - inset - 5)):
        pygame.draw.polygon(surf, (60, 118, 108), [(px, py - 2), (px + 2, py), (px, py + 2), (px - 2, py)])

    # 中央“斗”字
    font = fonts.get(max(12, int(h * 0.24)), title=True)
    glyph = font.render("斗", True, (231, 199, 128))
    surf.blit(glyph, glyph.get_rect(center=(cx, cy)))

    _back_cache[key] = surf
    return surf


class CardSprite:
    def __init__(
        self,
        card: Card,
        x: int,
        y: int,
        selected: bool = False,
        width: int = 64,
        height: int = 92,
        raise_amount: int = 26,
        lift: Optional[float] = None,
    ):
        self.card = card
        self.x = int(x)
        self.y = int(y)
        self.selected = selected
        self.width = int(width)
        self.height = int(height)
        self.raise_amount = int(raise_amount)
        self.lift = float(1 if selected else 0) if lift is None else max(0.0, min(1.0, float(lift)))
        self.rect = pygame.Rect(self.x, self.y, self.width, self.height)

    def _top(self) -> int:
        return int(round(self.y - self.raise_amount * self.lift))

    def draw(
        self,
        surface: pygame.Surface,
        fonts: theme.Fonts,
        show_back: bool = False,
        dim: bool = False,
        highlight: float = 0.0,
        hover: bool = False,
        lift: Optional[float] = None,
        scale: float = 1.0,
        alpha: int = 255,
    ) -> None:
        lift_value = self.lift if lift is None else max(0.0, min(1.0, float(lift)))
        x = self.x
        y = int(round(self.y - self.raise_amount * lift_value))
        w, h = self.width, self.height
        radius = max(5, int(round(w * 0.12)))

        image = _back_surface(w, h, fonts) if show_back else _face_surface(self.card, w, h, fonts)
        if dim:
            image = image.copy()
            shade = pygame.Surface((w, h), pygame.SRCALPHA)
            pygame.draw.rect(shade, (4, 10, 8, 110), (0, 0, w, h), border_radius=radius)
            image.blit(shade, (0, 0))

        # 阴影（抬起的牌阴影更远）
        shadow = draw.card_shadow(w, h, radius=radius, spread=8, alpha=95)
        surface.blit(shadow, (x - 8, y - 8 + int(lift_value * 8)))

        if scale != 1.0:
            frame = pygame.Surface((w, h), pygame.SRCALPHA)
            frame.blit(image, (0, 0))
            _draw_card_edges(frame, theme, 0, 0, w, h, radius, self.selected, hover, highlight)
            if alpha < 255:
                frame.set_alpha(max(0, alpha))
            scaled = pygame.transform.smoothscale(frame, (max(1, int(w * scale)), max(1, int(h * scale))))
            surface.blit(scaled, scaled.get_rect(center=(x + w // 2, y + h // 2)))
            return

        if alpha < 255:
            image = image.copy()
            image.set_alpha(max(0, alpha))
        surface.blit(image, (x, y))
        _draw_card_edges(surface, theme, x, y, w, h, radius, self.selected, hover, highlight)

    def is_clicked(self, pos) -> bool:
        top = self._top()
        return self.x <= pos[0] <= self.x + self.width and top <= pos[1] <= top + self.height


def _draw_card_edges(
    surface: pygame.Surface,
    theme_module,
    x: int,
    y: int,
    w: int,
    h: int,
    radius: int,
    selected: bool,
    hover: bool,
    highlight: float,
) -> None:
    if selected:
        pygame.draw.rect(surface, (255, 176, 64), (x, y, w, h), 3, border_radius=radius)
        pygame.draw.rect(surface, (255, 214, 128), (x + 2, y + 2, w - 4, h - 4), 1, border_radius=max(2, radius - 1))
    elif hover:
        pygame.draw.rect(surface, (236, 208, 138), (x, y, w, h), 2, border_radius=radius)
    if highlight > 0:
        glow = pygame.Surface((w + 10, h + 10), pygame.SRCALPHA)
        alpha = int(150 * max(0.0, min(1.0, highlight)))
        pygame.draw.rect(glow, (248, 222, 150, alpha), (0, 0, w + 10, h + 10), 3, border_radius=radius + 5)
        surface.blit(glow, (x - 5, y - 5))
