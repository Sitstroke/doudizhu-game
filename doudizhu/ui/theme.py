"""界面主题：颜色、字体与设计 token。

设计方向：墨绿绒布牌桌 + 暖金点缀 + 象牙白牌面。
"""
from __future__ import annotations

import os
from typing import Dict, Optional, Tuple

import pygame

W, H = 1280, 800
MIN_W, MIN_H = 960, 600

# ------------------------------------------------------------------ 背景 / 台面
FELT_TOP = (30, 92, 76)
FELT_MID = (15, 58, 48)
FELT_BOTTOM = (7, 30, 27)
FELT_DEEP = (8, 34, 30)
FELT_LIGHT = (24, 80, 64)

# ------------------------------------------------------------------ 强调色
GOLD = (232, 194, 106)
GOLD_BRIGHT = (248, 222, 150)
GOLD_DARK = (140, 104, 42)
GOLD_DEEP = (92, 66, 26)
SUCCESS = (104, 196, 132)
SUCCESS_DIM = (62, 122, 82)
DANGER = (184, 72, 62)
DANGER_DARK = (112, 38, 32)

# ------------------------------------------------------------------ 文字 / 牌面
TEXT = (240, 244, 238)
TEXT_MUTED = (168, 188, 178)
TEXT_DIM = (118, 140, 132)
INK = (28, 30, 32)
INK_SOFT = (92, 88, 82)
IVORY = (250, 246, 238)
IVORY_SHADE = (226, 218, 205)
CARD_RED = (196, 44, 44)
CARD_BLACK = (26, 28, 32)

# ------------------------------------------------------------------ 玻璃面板（RGBA）
GLASS = (9, 26, 24, 196)
GLASS_STRONG = (8, 22, 20, 226)
GLASS_LIGHT = (24, 52, 46, 200)
GLASS_BORDER = (232, 194, 106, 78)
GLASS_BORDER_SOFT = (255, 255, 255, 30)

# ------------------------------------------------------------------ 圆角 / 间距
RADIUS_SM = 8
RADIUS_MD = 12
RADIUS_LG = 16
RADIUS_XL = 20

# ------------------------------------------------------------------ 按钮配色
BTN_STYLES = {
    "primary": {
        "fill": (232, 194, 106),
        "fill_hover": (246, 214, 136),
        "fill_pressed": (198, 162, 82),
        "shadow": (88, 60, 18),
        "text": (40, 30, 10),
        "border": None,
        "icon": (52, 38, 12),
    },
    "secondary": {
        "fill": (26, 62, 54),
        "fill_hover": (38, 86, 74),
        "fill_pressed": (18, 46, 40),
        "shadow": (3, 14, 12),
        "text": TEXT,
        "border": (232, 194, 106, 90),
        "icon": GOLD,
    },
    "teal": {
        "fill": (34, 108, 94),
        "fill_hover": (46, 132, 116),
        "fill_pressed": (24, 84, 72),
        "shadow": (6, 26, 22),
        "text": TEXT,
        "border": (150, 220, 200, 80),
        "icon": (226, 246, 236),
    },
    "danger": {
        "fill": (172, 66, 58),
        "fill_hover": (196, 82, 72),
        "fill_pressed": (136, 48, 42),
        "shadow": (60, 20, 16),
        "text": (255, 238, 234),
        "border": (255, 180, 170, 70),
        "icon": (255, 238, 234),
    },
    "neutral": {
        "fill": (30, 52, 48),
        "fill_hover": (44, 72, 66),
        "fill_pressed": (22, 40, 37),
        "shadow": (3, 12, 10),
        "text": TEXT,
        "border": (255, 255, 255, 36),
        "icon": TEXT_MUTED,
    },
    "disabled": {
        "fill": (58, 74, 70),
        "fill_hover": (58, 74, 70),
        "fill_pressed": (58, 74, 70),
        "shadow": (24, 32, 30),
        "text": (132, 148, 140),
        "border": None,
        "icon": (100, 116, 108),
    },
}


def find_cjk_font() -> Optional[str]:
    """找一个能显示中文的正文字体文件路径。"""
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
    """字体缓存：正文用系统中文字体，标题优先用随包的得意黑（缺失时回退系统粗体）。"""

    def __init__(self) -> None:
        self.path = find_cjk_font()
        try:
            from .assets import title_font_path

            self.title_path = title_font_path()
        except Exception:
            self.title_path = None
        self._cache: Dict[Tuple[int, bool, bool], pygame.font.Font] = {}

    def get(self, size: int, bold: bool = False, title: bool = False) -> pygame.font.Font:
        size = max(8, int(size))
        key = (size, bold, title)
        font = self._cache.get(key)
        if font is None:
            path = self.title_path if (title and self.title_path) else self.path
            font = pygame.font.Font(path, size)
            if bold or (title and not self.title_path):
                font.set_bold(True)
            self._cache[key] = font
        return font

    def draw(
        self,
        surface: pygame.Surface,
        text: str,
        size: int,
        color: Tuple[int, int, int],
        center: Optional[Tuple[int, int]] = None,
        topleft: Optional[Tuple[int, int]] = None,
        midtop: Optional[Tuple[int, int]] = None,
        midleft: Optional[Tuple[int, int]] = None,
        midright: Optional[Tuple[int, int]] = None,
        bold: bool = False,
        title: bool = False,
        shadow: Optional[Tuple[int, int, int]] = None,
        shadow_offset: Tuple[int, int] = (2, 3),
    ) -> pygame.Rect:
        font = self.get(size, bold=bold, title=title)
        image = font.render(text, True, color)
        rect = image.get_rect()
        if center is not None:
            rect.center = center
        elif topleft is not None:
            rect.topleft = topleft
        elif midtop is not None:
            rect.midtop = midtop
        elif midleft is not None:
            rect.midleft = midleft
        elif midright is not None:
            rect.midright = midright
        if shadow is not None:
            shadow_image = font.render(text, True, shadow)
            surface.blit(shadow_image, (rect.x + shadow_offset[0], rect.y + shadow_offset[1]))
        surface.blit(image, rect)
        return rect
