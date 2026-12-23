"""界面主题：颜色、字体与常用绘制辅助。"""
from __future__ import annotations

import os
from typing import Dict, Optional, Tuple

import pygame

W, H = 1200, 800

# 配色（沿用原版粉色牌桌）
BG = (255, 182, 193)
BG_DARK = (255, 105, 180)
PANEL_DARK = (55, 52, 66)
PANEL_BORDER = (140, 135, 160)
GOLD = (255, 215, 0)
GOLD_DARK = (150, 100, 0)
TEXT_LIGHT = (245, 245, 250)
TEXT_MUTED = (190, 188, 205)
RED = (210, 30, 30)
BLACK = (25, 25, 25)
PINK_DARK = (120, 40, 80)

BTN_STYLES = {
    "primary": {"fill": (56, 160, 72), "shadow": (32, 100, 44), "text": (255, 255, 255)},
    "danger": {"fill": (196, 62, 62), "shadow": (130, 36, 36), "text": (255, 255, 255)},
    "blue": {"fill": (62, 96, 196), "shadow": (38, 60, 130), "text": (255, 255, 255)},
    "neutral": {"fill": (120, 120, 132), "shadow": (80, 80, 92), "text": (255, 255, 255)},
    "gold": {"fill": (214, 160, 42), "shadow": (140, 100, 22), "text": (40, 30, 10)},
    "disabled": {"fill": (120, 120, 125), "shadow": (88, 88, 94), "text": (188, 188, 196)},
}


def find_cjk_font() -> Optional[str]:
    """找一个能显示中文的字体文件路径。"""
    windir = os.environ.get("WINDIR", r"C:\Windows")
    candidates = [
        os.path.join(windir, "Fonts", "msyh.ttc"),
        os.path.join(windir, "Fonts", "msyhbd.ttc"),
        os.path.join(windir, "Fonts", "simhei.ttf"),
        os.path.join(windir, "Fonts", "simsun.ttc"),
        "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
        "/usr/share/fonts/truetype/wqy/wqy-microhei.ttc",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/System/Library/Fonts/PingFang.ttc",
        "/System/Library/Fonts/STHeiti Light.ttc",
    ]
    for path in candidates:
        if os.path.exists(path):
            return path
    for name in ("microsoftyahei", "simhei", "pingfangsc", "notosanscjksc", "wenquanyimicrohei", "arialunicodems"):
        path = pygame.font.match_font(name)
        if path:
            return path
    return None


class Fonts:
    """字体缓存：避免每帧、每张牌都重新创建 Font 对象。"""

    def __init__(self) -> None:
        self.path = find_cjk_font()
        self._cache: Dict[int, pygame.font.Font] = {}

    def get(self, size: int) -> pygame.font.Font:
        size = max(8, int(size))
        font = self._cache.get(size)
        if font is None:
            font = pygame.font.Font(self.path, size)
            self._cache[size] = font
        return font

    def draw(
        self,
        surface: pygame.Surface,
        text: str,
        size: int,
        color: Tuple[int, int, int],
        center: Optional[Tuple[int, int]] = None,
        topleft: Optional[Tuple[int, int]] = None,
    ) -> pygame.Rect:
        image = self.get(size).render(text, True, color)
        if center is not None:
            rect = image.get_rect(center=center)
        else:
            rect = image.get_rect(topleft=topleft or (0, 0))
        surface.blit(image, rect)
        return rect
