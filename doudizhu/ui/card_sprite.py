"""一张牌的绘制对象。"""
from __future__ import annotations

import pygame

from ..cards import Card
from . import theme


class CardSprite:
    def __init__(
        self,
        card: Card,
        x: int,
        y: int,
        selected: bool = False,
        width: int = 60,
        height: int = 85,
        raise_amount: int = 28,
    ):
        self.card = card
        self.x = x
        self.y = y
        self.selected = selected
        self.width = width
        self.height = height
        self.raise_amount = raise_amount
        self.rect = pygame.Rect(x, y, width, height)

        rank, suit, _value = card
        self.color = theme.RED if (suit in ("♥", "♦") or rank == "JOKER") else theme.BLACK
        if rank == "joker":
            self.center_label = "小王"
            self.corner_label = "小"
        elif rank == "JOKER":
            self.center_label = "大王"
            self.corner_label = "大"
        else:
            # 中文字体不一定带 ♠♥♣♦ 字形，用单字“黑/红/梅/方”配颜色表示花色
            self.center_label = {"♠": "黑", "♥": "红", "♣": "梅", "♦": "方"}.get(suit, suit)
            self.corner_label = rank

    def _top(self) -> int:
        return self.y - (self.raise_amount if self.selected else 0)

    def draw(self, surface: pygame.Surface, fonts: theme.Fonts, show_back: bool = False) -> None:
        x = self.x
        y = self._top()
        width = self.width
        height = self.height
        rect = pygame.Rect(x, y, width, height)
        scale = width / 60.0

        if show_back:
            pygame.draw.rect(surface, (44, 86, 150), rect, border_radius=5)
            pygame.draw.rect(surface, (96, 145, 210), rect.inflate(-int(10 * scale), -int(10 * scale)), 2, border_radius=4)
            cx, cy = rect.center
            pygame.draw.polygon(
                surface,
                (150, 190, 235),
                [(cx, y + int(16 * scale)), (x + width - int(12 * scale), cy), (cx, y + height - int(16 * scale)), (x + int(12 * scale), cy)],
                2,
            )
            label = fonts.get(int(20 * scale)).render("斗", True, (180, 210, 240))
            surface.blit(label, label.get_rect(center=rect.center))
            return

        # 牌面
        pygame.draw.rect(surface, (255, 255, 255), rect, border_radius=6)
        border_color = (255, 170, 60) if self.selected else (35, 35, 35)
        pygame.draw.rect(surface, border_color, rect, 3 if self.selected else 2, border_radius=6)

        if self.card.rank in ("joker", "JOKER"):
            center_font = fonts.get(max(11, int(20 * scale)))
            label = center_font.render(self.center_label[:1], True, self.color)
            surface.blit(label, (x + int(6 * scale), y + int(5 * scale)))
            # 竖排两字
            first = fonts.get(max(10, int(17 * scale))).render(self.center_label[0], True, self.color)
            second = fonts.get(max(10, int(17 * scale))).render(self.center_label[1], True, self.color)
            cx = x + width // 2
            surface.blit(first, first.get_rect(center=(cx, y + height // 2 - int(10 * scale))))
            surface.blit(second, second.get_rect(center=(cx, y + height // 2 + int(10 * scale))))
            return

        # 左上角点数
        rank_image = fonts.get(max(12, int(25 * scale))).render(self.corner_label, True, self.color)
        surface.blit(rank_image, (x + int(5 * scale), y + int(2 * scale)))
        # 点数下方的小花色
        suit_small = fonts.get(max(10, int(17 * scale))).render(self.center_label, True, self.color)
        surface.blit(suit_small, (x + int(6 * scale), y + int(2 * scale) + rank_image.get_height() - int(3 * scale)))
        # 中央大花色
        if width >= 54:
            suit_big = fonts.get(max(14, int(32 * scale))).render(self.center_label, True, self.color)
            surface.blit(suit_big, suit_big.get_rect(center=(x + width * 0.56, y + height * 0.58)))

    def is_clicked(self, pos) -> bool:
        top = self._top()
        return self.x <= pos[0] <= self.x + self.width and top <= pos[1] <= top + self.height
