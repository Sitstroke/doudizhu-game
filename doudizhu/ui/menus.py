"""主菜单、加入房间、房间等待界面。"""
from __future__ import annotations

import math
import time

import pygame

from .. import __version__
from ..cards import Card
from . import draw, icons, theme
from .anim import ease_out_back
from .card_sprite import CardSprite
from .widgets import draw_pill
from .layout import W, H

MENU_ITEMS = [
    ("menu_offline", "单机游戏", "primary", "single", 372),
    ("menu_host", "创建房间", "secondary", "create_room", 444),
    ("menu_join", "加入房间", "secondary", "join", 516),
    ("menu_quit", "退出", "neutral", "exit", 588),
]

JOIN_FIELDS = [
    ("join_ip", "房主 IP", "例如 192.168.1.10", (360, 284)),
    ("join_port", "端口", "5000", (660, 284)),
    ("join_room", "房间号", "4 位数字", (360, 376)),
    ("join_name", "昵称", "玩家", (660, 376)),
]


def _now(app) -> float:
    return 0.0 if app.timeline.muted else time.monotonic()


def _watermark(app, kind: str, size: int, pos, alpha: int = 16) -> None:
    image = draw.suit_surface(kind, size, (255, 255, 255)).copy()
    image.set_alpha(alpha)
    app.screen.blit(image, pos)


def _draw_rotated_back(app, center, width: int, height: int, angle: float) -> None:
    card = CardSprite(Card("joker", "", 16), 0, 0, width=width, height=height, raise_amount=0)
    layer = pygame.Surface((width, height), pygame.SRCALPHA)
    card.draw(layer, app.fonts, show_back=True)
    rotated = pygame.transform.rotozoom(layer, angle, 1.0)
    app.screen.blit(rotated, rotated.get_rect(center=center))


def draw_menu(app) -> None:
    screen = app.screen
    fonts = app.fonts
    screen.blit(draw.table_background(), (0, 0))
    _watermark(app, "♠", 380, (-70, 30), 14)
    _watermark(app, "♥", 380, (W - 290, H - 300), 12)

    # 两张装饰牌（缓慢浮动）
    t = _now(app)
    bob = math.sin(t * 1.1) * 6
    _draw_rotated_back(app, (168, 560 + bob), 96, 138, 13)
    _draw_rotated_back(app, (W - 168, 560 - bob), 96, 138, -13)

    # 顶部小标 + 主标题
    fonts.draw(screen, "经 典 三 人 扑 克", 20, theme.GOLD_DARK, center=(W // 2, 122), bold=True)
    fonts.draw(screen, "斗地主", 126, theme.GOLD_DEEP, center=(W // 2 + 5, 214 + 6), title=True)
    fonts.draw(screen, "斗地主", 126, theme.GOLD, center=(W // 2, 214), title=True, shadow=(92, 62, 24), shadow_offset=(0, 4))
    # 标题两侧花色
    suit_spade = draw.suit_surface("♠", 30, theme.GOLD_DARK).copy()
    suit_spade.set_alpha(210)
    screen.blit(suit_spade, (W // 2 - 250, 196))
    suit_heart = draw.suit_surface("♥", 30, theme.GOLD_DARK).copy()
    suit_heart.set_alpha(210)
    screen.blit(suit_heart, (W // 2 + 220, 196))

    fonts.draw(screen, "单机对战 · 局域网联机", 24, theme.TEXT_MUTED, center=(W // 2, 306))
    draw.draw_divider(screen, W // 2 - 190, W // 2 + 190, 338, theme.GOLD_DARK, 120)

    for key, label, style, icon, y in MENU_ITEMS:
        app.add_button(key, pygame.Rect(W // 2 - 170, y, 340, 58), label, style, True, 28, icon=icon)

    if app.error:
        fonts.draw(screen, app.error, 22, (255, 156, 140), center=(W // 2, 690))
    fonts.draw(screen, f"v{__version__}", 16, theme.TEXT_DIM, center=(W // 2, H - 26))
    fonts.draw(screen, "提示：单机模式右上角可开启管理员调试模式", 15, theme.TEXT_DIM, center=(W // 2, H - 50))


def draw_join(app) -> None:
    screen = app.screen
    fonts = app.fonts
    screen.blit(draw.table_background(), (0, 0))
    _watermark(app, "♣", 340, (W - 240, -40), 12)

    panel = pygame.Rect(320, 122, 640, 536)
    draw.draw_panel(screen, panel, radius=20, fill=theme.GLASS_STRONG, border=theme.GLASS_BORDER, shadow_spread=18, shadow_alpha=150)
    fonts.draw(screen, "加入房间", 38, theme.GOLD, center=(W // 2, panel.y + 48), title=True)
    draw.draw_divider(screen, W // 2 - 110, W // 2 + 110, panel.y + 82, theme.GOLD_DARK, 120)
    fonts.draw(screen, "输入房主界面显示的地址与房间号", 18, theme.TEXT_MUTED, center=(W // 2, panel.y + 106))

    for key, label, _placeholder, (x, y) in JOIN_FIELDS:
        fonts.draw(screen, label, 18, theme.TEXT_MUTED, topleft=(x, y - 28))
        app.draw_input(key, pygame.Rect(x, y, 260, 46))

    if app.error:
        fonts.draw(screen, app.error, 20, (255, 156, 140), center=(W // 2, panel.y + 338))

    app.add_button("join_connect", pygame.Rect(448, panel.y + 372, 170, 50), "加入", "primary", True, 26, icon="join")
    app.add_button("join_back", pygame.Rect(662, panel.y + 372, 170, 50), "返回", "neutral", True, 26, icon="leave")
    fonts.draw(
        screen,
        "房主点“创建房间”后，界面上会显示 IP、端口和房间号",
        16,
        theme.TEXT_DIM,
        center=(W // 2, panel.y + 478),
    )


def _draw_code_tiles(app, code: str, center_y: int) -> None:
    screen = app.screen
    fonts = app.fonts
    code = (code or "----")[:4].ljust(4, "-")
    tile_w, tile_h, gap = 66, 78, 14
    total = tile_w * 4 + gap * 3
    start_x = W // 2 - total // 2
    p = app.timeline.progress("room_code", 0.55)
    for index, char in enumerate(code):
        delay = index * 0.08
        local = max(0.0, min(1.0, (p - delay) / (1.0 - 0.24)))
        eased = ease_out_back(local)
        y = center_y - tile_h // 2 + int((1 - eased) * 16)
        rect = pygame.Rect(start_x + index * (tile_w + gap), y, tile_w, tile_h)
        draw.draw_panel(
            screen,
            rect,
            radius=14,
            fill=(10, 32, 28, 235),
            border=(232, 194, 106, 130),
            shadow=True,
            shadow_spread=6,
            shadow_alpha=80,
        )
        fonts.draw(screen, char, 48, theme.GOLD_BRIGHT, center=rect.center, title=True, shadow=theme.GOLD_DEEP)


def _seat_payload(app):
    seats = app.room.get("seats")
    if seats and len(seats) == 3:
        return seats
    return [
        {"seat": 0, "name": "房主", "connected": True},
        {"seat": 1, "name": "玩家2", "connected": False},
        {"seat": 2, "name": "玩家3", "connected": False},
    ]


def _draw_seat_card(app, rect: pygame.Rect, seat_info: dict) -> None:
    screen = app.screen
    fonts = app.fonts
    seat = int(seat_info.get("seat", 0))
    name = (seat_info.get("name") or f"玩家{seat + 1}")[:8]
    connected = bool(seat_info.get("connected"))
    label = "房主" if seat == 0 else f"座位 {seat + 1}"

    fill = theme.GLASS_LIGHT if connected else (8, 22, 20, 150)
    border = (232, 194, 106, 120) if connected else (255, 255, 255, 26)
    draw.draw_panel(screen, rect, radius=14, fill=fill, border=border, shadow=False)

    fonts.draw(screen, label, 14, theme.TEXT_DIM, topleft=(rect.x + 12, rect.y + 10))

    avatar_center = (rect.centerx, rect.y + 52)
    pygame.draw.circle(screen, (28, 82, 70) if connected else (38, 52, 48), avatar_center, 26)
    pygame.draw.circle(screen, (232, 194, 106, 160) if connected else (90, 108, 100), avatar_center, 26, 2)
    initial = name[:1] if name else "?"
    fonts.draw(screen, initial, 24, theme.TEXT if connected else theme.TEXT_DIM, center=avatar_center, bold=True)

    fonts.draw(screen, name, 22, theme.TEXT if connected else theme.TEXT_MUTED, center=(rect.centerx, rect.y + 96))
    status = "已加入" if connected else "等待加入"
    color = theme.SUCCESS if connected else theme.TEXT_DIM
    draw_pill(
        screen,
        fonts,
        (rect.centerx, rect.y + 126),
        status,
        bg=(12, 36, 30, 200) if connected else (16, 28, 26, 160),
        fg=color,
        font_size=15,
        padding=(12, 4),
    )


def draw_room(app) -> None:
    screen = app.screen
    fonts = app.fonts
    screen.blit(draw.table_background(), (0, 0))
    _watermark(app, "♠", 340, (W - 250, H - 250), 12)

    panel = pygame.Rect(300, 96, 680, 632)
    draw.draw_panel(screen, panel, radius=20, fill=theme.GLASS_STRONG, border=theme.GLASS_BORDER, shadow_spread=18, shadow_alpha=150)
    fonts.draw(screen, "房间", 36, theme.GOLD, center=(W // 2, panel.y + 42), title=True)
    draw.draw_divider(screen, W // 2 - 90, W // 2 + 90, panel.y + 72, theme.GOLD_DARK, 110)

    seats = _seat_payload(app)
    connected_others = sum(1 for s in seats if s.get("seat") in (1, 2) and s.get("connected"))
    t = _now(app)

    if app.mode == "host":
        code = app.room.get("room") or (app.server.room_code if app.server else "")
        port = app.server.port if app.server else ""
        fonts.draw(screen, "房间号", 16, theme.TEXT_MUTED, center=(W // 2, panel.y + 102))
        _draw_code_tiles(app, str(code), panel.y + 160)
        fonts.draw(screen, "服务器地址", 16, theme.TEXT_MUTED, center=(W // 2, panel.y + 224))
        address = f"{app.host_ip}:{port}"
        draw_pill(
            screen,
            fonts,
            (W // 2, panel.y + 256),
            address,
            bg=(8, 26, 24, 210),
            fg=theme.TEXT,
            font_size=24,
            padding=(22, 8),
            border=(232, 194, 106, 70),
        )
        fonts.draw(screen, "同一局域网内的玩家填上面的地址和房间号加入", 16, theme.TEXT_DIM, center=(W // 2, panel.y + 302))
    else:
        code = app.room.get("room") or (app.client.room if app.client else "")
        fonts.draw(screen, f"房间号 {code}", 40, theme.GOLD, center=(W // 2, panel.y + 140), title=True)
        pulse = 0.65 + 0.35 * math.sin(t * 2.6)
        icon = icons.get_icon("waiting", 28, theme.GOLD)
        text = "等待房主开始游戏…"
        text_img = fonts.get(22).render(text, True, theme.TEXT_MUTED)
        total_w = text_img.get_width() + (icon.get_width() + 10 if icon else 0)
        x = W // 2 - total_w // 2
        if icon is not None:
            icon = icon.copy()
            icon.set_alpha(int(255 * pulse))
            screen.blit(icon, (x, panel.y + 202))
            x += icon.get_width() + 10
        text_img.set_alpha(int(190 + 55 * pulse))
        screen.blit(text_img, (x, panel.y + 202 + (28 - text_img.get_height()) // 2))
        fonts.draw(screen, "房主开始后会自动进入牌桌", 16, theme.TEXT_DIM, center=(W // 2, panel.y + 262))
        fonts.draw(screen, "房间号已校验，请保持连接", 16, theme.TEXT_DIM, center=(W // 2, panel.y + 288))

    # 座位卡片
    seat_w, seat_h, gap = 196, 150, 16
    total = seat_w * 3 + gap * 2
    start_x = W // 2 - total // 2
    for index, seat_info in enumerate(seats):
        rect = pygame.Rect(start_x + index * (seat_w + gap), panel.y + 340, seat_w, seat_h)
        _draw_seat_card(app, rect, seat_info)

    if app.mode == "host":
        if connected_others == 2:
            fonts.draw(screen, "玩家已到齐，可以开始游戏", 22, theme.SUCCESS, center=(W // 2, panel.y + 516))
        else:
            fonts.draw(screen, f"等待玩家加入…（{connected_others}/2）", 22, theme.TEXT_MUTED, center=(W // 2, panel.y + 516))
        ready = bool(app.server and app.server.all_connected())
        app.add_button("room_start", pygame.Rect(414, panel.y + 546, 220, 54), "开始游戏", "primary", ready, 26, icon="play")
        app.add_button("room_back", pygame.Rect(656, panel.y + 546, 200, 54), "返回菜单", "neutral", True, 26, icon="leave")
    else:
        app.add_button("room_leave", pygame.Rect(W // 2 - 105, panel.y + 546, 210, 54), "离开房间", "danger", True, 26, icon="leave")

    if app.error:
        fonts.draw(screen, app.error, 20, (255, 156, 140), center=(W // 2, panel.y + 614))
