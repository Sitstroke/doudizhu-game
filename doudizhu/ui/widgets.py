"""通用控件：按钮与文本输入框。"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional, Tuple

import pygame

from . import theme


def draw_button(
    surface: pygame.Surface,
    fonts: theme.Fonts,
    rect: pygame.Rect,
    label: str,
    style: str = "primary",
    enabled: bool = True,
    hovered: bool = False,
    font_size: int = 28,
) -> None:
    palette = theme.BTN_STYLES.get(style if enabled else "disabled", theme.BTN_STYLES["primary"])
    fill = palette["fill"]
    if enabled and hovered:
        fill = tuple(min(255, channel + 18) for channel in fill)
    pygame.draw.rect(surface, palette["shadow"], rect.move(3, 4), border_radius=10)
    pygame.draw.rect(surface, fill, rect, border_radius=10)
    image = fonts.get(font_size).render(label, True, palette["text"])
    surface.blit(image, image.get_rect(center=rect.center))


@dataclass
class TextInput:
    key: str
    value: str = ""
    max_len: int = 32
    digits_only: bool = False
    password: bool = False
    placeholder: str = ""
    rect: pygame.Rect = field(default_factory=lambda: pygame.Rect(0, 0, 10, 10))
    allowed_chars: Optional[str] = None

    def accepts(self, char: str) -> bool:
        if len(self.value) >= self.max_len:
            return False
        if not char or not char.isprintable() or char in "\r\n\t":
            return False
        if self.digits_only:
            return char.isdigit()
        if self.allowed_chars is not None:
            return char in self.allowed_chars
        return True

    def type_char(self, char: str) -> None:
        if self.accepts(char):
            self.value += char

    def backspace(self) -> None:
        self.value = self.value[:-1]

    def display_text(self) -> str:
        if self.password:
            return "*" * len(self.value)
        return self.value


def draw_input(
    surface: pygame.Surface,
    fonts: theme.Fonts,
    widget: TextInput,
    focused: bool,
    rect: pygame.Rect,
) -> pygame.Rect:
    widget.rect = pygame.Rect(rect)
    pygame.draw.rect(surface, (255, 255, 255), widget.rect, border_radius=6)
    border = (255, 165, 0) if focused else (120, 120, 130)
    pygame.draw.rect(surface, border, widget.rect, 2 if focused else 1, border_radius=6)

    text = widget.display_text()
    if text:
        image = fonts.get(22).render(text, True, theme.BLACK)
        surface.blit(image, (widget.rect.x + 10, widget.rect.y + (widget.rect.height - image.get_height()) // 2))
    elif widget.placeholder and not focused:
        image = fonts.get(20).render(widget.placeholder, True, (150, 150, 160))
        surface.blit(image, (widget.rect.x + 10, widget.rect.y + (widget.rect.height - image.get_height()) // 2))

    if focused:
        # 简单的光标
        width = fonts.get(22).size(text)[0] if text else 0
        x = widget.rect.x + 12 + width
        y1 = widget.rect.y + 8
        y2 = widget.rect.bottom - 8
        pygame.draw.line(surface, theme.BLACK, (x, y1), (x, y2), 2)
    return widget.rect
