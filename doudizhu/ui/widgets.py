"""通用控件：按钮、徽章、文本输入框。"""
from __future__ import annotations

import time
from dataclasses import dataclass, field
from typing import Optional, Tuple

import pygame

from . import icons, theme

Color = Tuple[int, int, int]


def draw_button(
    surface: pygame.Surface,
    fonts: theme.Fonts,
    rect: pygame.Rect,
    label: str,
    style: str = "primary",
    enabled: bool = True,
    hovered: bool = False,
    font_size: int = 28,
    icon: Optional[str] = None,
    icon_color: Optional[Color] = None,
    pressed: bool = False,
    title: bool = False,
    radius: Optional[int] = None,
) -> None:
    rect = pygame.Rect(rect)
    palette = theme.BTN_STYLES.get(style if enabled else "disabled", theme.BTN_STYLES["primary"])
    radius = radius if radius is not None else max(8, min(14, rect.height // 2 - 2))
    offset = 2 if (pressed and enabled) else 0
    body = rect.move(0, offset)

    # 底部阴影
    shadow = rect.move(0, 4 if enabled else 2)
    pygame.draw.rect(surface, palette["shadow"], shadow, border_radius=radius)
    # 按钮本体
    if enabled and pressed:
        fill = palette["fill_pressed"]
    elif enabled and hovered:
        fill = palette["fill_hover"]
    else:
        fill = palette["fill"]
    pygame.draw.rect(surface, fill, body, border_radius=radius)

    # 顶部高光细线
    if enabled and rect.height >= 40:
        highlight = pygame.Surface((max(1, body.width - 16), 1), pygame.SRCALPHA)
        highlight.fill((255, 255, 255, 34 if style != "primary" else 90))
        surface.blit(highlight, (body.x + 8, body.y + 2))

    if palette.get("border") is not None:
        edge = pygame.Surface((body.width, body.height), pygame.SRCALPHA)
        pygame.draw.rect(edge, palette["border"], (0, 0, body.width, body.height), 1, border_radius=radius)
        surface.blit(edge, body.topleft)

    # 图标 + 文字
    font = fonts.get(font_size, title=title)
    text_img = font.render(label, True, palette["text"])
    icon_size = max(14, int(font_size * 1.05))
    icon_img = None
    if icon:
        icon_img = icons.get_icon(icon, icon_size, icon_color or palette["icon"])
    gap = 8 if icon_img is not None else 0
    total_w = text_img.get_width() + (icon_img.get_width() + gap if icon_img else 0)
    x = body.centerx - total_w // 2
    if icon_img is not None:
        surface.blit(icon_img, icon_img.get_rect(center=(x + icon_img.get_width() // 2, body.centery)))
        x += icon_img.get_width() + gap
    surface.blit(text_img, (x, body.centery - text_img.get_height() // 2))


def draw_pill(
    surface: pygame.Surface,
    fonts: theme.Fonts,
    center: Tuple[int, int],
    text: str,
    bg: Tuple[int, ...] = (10, 26, 24, 190),
    fg: Color = theme.TEXT,
    font_size: int = 18,
    padding: Tuple[int, int] = (14, 6),
    icon: Optional[str] = None,
    icon_color: Optional[Color] = None,
    border: Optional[Tuple[int, ...]] = None,
    bold: bool = False,
) -> pygame.Rect:
    font = fonts.get(font_size, bold=bold)
    text_img = font.render(text, True, fg)
    icon_size = int(font_size * 1.05)
    icon_img = icons.get_icon(icon, icon_size, icon_color or fg) if icon else None
    gap = 6 if icon_img is not None else 0
    width = text_img.get_width() + (icon_img.get_width() + gap if icon_img else 0) + padding[0] * 2
    height = max(text_img.get_height(), icon_img.get_height() if icon_img else 0) + padding[1] * 2
    rect = pygame.Rect(0, 0, width, height)
    rect.center = center
    if len(bg) == 4:
        layer = pygame.Surface((width, height), pygame.SRCALPHA)
        pygame.draw.rect(layer, bg, layer.get_rect(), border_radius=height // 2)
        if border is not None:
            pygame.draw.rect(layer, border, layer.get_rect(), 1, border_radius=height // 2)
        surface.blit(layer, rect.topleft)
    else:
        pygame.draw.rect(surface, bg, rect, border_radius=height // 2)
        if border is not None:
            pygame.draw.rect(surface, border[:3], rect, 1, border_radius=height // 2)
    x = rect.x + padding[0]
    if icon_img is not None:
        surface.blit(icon_img, icon_img.get_rect(midleft=(x, rect.centery)))
        x += icon_img.get_width() + gap
    surface.blit(text_img, (x, rect.centery - text_img.get_height() // 2))
    return rect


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
    radius = 9
    pygame.draw.rect(surface, (6, 20, 18), widget.rect, border_radius=radius)
    pygame.draw.rect(surface, (14, 36, 32), widget.rect.inflate(-4, -4), border_radius=radius - 2)
    border = (238, 200, 112) if focused else (62, 92, 84)
    pygame.draw.rect(surface, border, widget.rect, 2 if focused else 1, border_radius=radius)

    text = widget.display_text()
    if text:
        image = fonts.get(22).render(text, True, theme.TEXT)
        surface.blit(image, (widget.rect.x + 12, widget.rect.y + (widget.rect.height - image.get_height()) // 2))
    elif widget.placeholder and not focused:
        image = fonts.get(19).render(widget.placeholder, True, theme.TEXT_DIM)
        surface.blit(image, (widget.rect.x + 12, widget.rect.y + (widget.rect.height - image.get_height()) // 2))

    if focused and int(time.monotonic() * 2) % 2 == 0:
        prefix = widget.display_text()
        width = fonts.get(22).size(prefix)[0] if prefix else 0
        x = widget.rect.x + 14 + width
        pygame.draw.line(surface, (238, 200, 112), (x, widget.rect.y + 9), (x, widget.rect.bottom - 9), 2)
    return widget.rect
