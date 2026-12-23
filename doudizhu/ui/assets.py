"""素材加载：定位 assets/，缓存图片与字体；素材缺失时返回 None 由绘制层回退。"""
from __future__ import annotations

import os
import sys
from typing import Dict, Optional, Tuple

import pygame

Color = Tuple[int, int, int]

# 语义名 -> assets/icons 下的原始文件名（Kenney Board Game Icons, CC0）
ICON_FILES = {
    "landlord": "crown_a.png",
    "suit_spades": "suit_spades.png",
    "suit_hearts": "suit_hearts.png",
    "suit_clubs": "suit_clubs.png",
    "suit_diamonds": "suit_diamonds.png",
    "single": "cards_fan.png",
    "create_room": "card_add.png",
    "join": "pawns.png",
    "exit": "arrow_right.png",
    "play": "cards_fan.png",
    "pass": "hand_cross.png",
    "hint": "cards_order.png",
    "leave": "cards_return.png",
    "restart": "arrow_clockwise.png",
    "admin": "lock_closed.png",
    "award": "award.png",
    "score": "pouch.png",
    "waiting": "hourglass.png",
    "player": "character.png",
    "card": "card.png",
}

_images: Dict[str, Optional[pygame.Surface]] = {}
_icons: Dict[Tuple[str, int, Optional[Color]], Optional[pygame.Surface]] = {}
_title_font_checked = False
_title_font_path: Optional[str] = None


def project_root() -> str:
    return os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def assets_dir() -> str:
    override = os.environ.get("DOUDIZHU_ASSETS_DIR")
    if override:
        return override
    bundle = getattr(sys, "_MEIPASS", None)
    if bundle:
        bundled = os.path.join(bundle, "assets")
        if os.path.isdir(bundled):
            return bundled
    return os.path.join(project_root(), "assets")


def asset_path(*parts: str) -> str:
    return os.path.join(assets_dir(), *parts)


def load_image(relative_path: str) -> Optional[pygame.Surface]:
    """加载 assets 下的图片，失败返回 None。"""
    if relative_path not in _images:
        path = asset_path(*relative_path.split("/"))
        image: Optional[pygame.Surface] = None
        if os.path.exists(path):
            try:
                image = pygame.image.load(path)
                if pygame.display.get_surface() is not None:
                    image = image.convert_alpha()
            except pygame.error:
                image = None
        _images[relative_path] = image
    return _images[relative_path]


def tint_surface(surface: pygame.Surface, color: Color) -> pygame.Surface:
    tinted = surface.copy()
    tinted.fill((*color, 255), special_flags=pygame.BLEND_RGBA_MULT)
    return tinted


def icon(name: str, size: int, color: Optional[Color] = None) -> Optional[pygame.Surface]:
    """返回着色、缩放后的图标；素材缺失返回 None。"""
    filename = ICON_FILES.get(name, name)
    key = (name, int(size), color)
    if key in _icons:
        return _icons[key]
    raw = load_image(f"icons/{filename}")
    result: Optional[pygame.Surface] = None
    if raw is not None:
        try:
            result = pygame.transform.smoothscale(raw, (int(size), int(size)))
        except (ValueError, pygame.error):
            result = None
        if result is not None and color is not None:
            result = tint_surface(result, color)
    _icons[key] = result
    return result


def title_font_path() -> Optional[str]:
    global _title_font_checked, _title_font_path
    if not _title_font_checked:
        _title_font_checked = True
        candidates = [
            asset_path("fonts", "SmileySans-Oblique.ttf"),
            asset_path("fonts", "SmileySans-Oblique.otf"),
        ]
        for path in candidates:
            if os.path.exists(path):
                _title_font_path = path
                break
    return _title_font_path


def felt_texture() -> Optional[pygame.Surface]:
    return load_image("textures/felt.jpg")


def clear_asset_cache() -> None:
    """测试用：清空缓存（配合 DOUDIZHU_ASSETS_DIR 切换目录）。"""
    global _title_font_checked, _title_font_path
    _images.clear()
    _icons.clear()
    _title_font_checked = False
    _title_font_path = None
