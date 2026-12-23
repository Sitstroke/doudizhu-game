"""主菜单、加入房间、房间等待界面。"""
from __future__ import annotations

import pygame

from .. import __version__
from ..cards import Card
from . import theme
from .card_sprite import CardSprite

MENU_ITEMS = [
    ("menu_offline", "单机游戏", "primary", 350),
    ("menu_host", "创建房间", "blue", 434),
    ("menu_join", "加入房间", "blue", 518),
    ("menu_quit", "退出", "danger", 602),
]

JOIN_FIELDS = [
    ("join_ip", "房主 IP", "例如 192.168.1.10", 205),
    ("join_port", "端口", "5000", 265),
    ("join_room", "房间号", "4 位数字", 325),
    ("join_name", "昵称", "玩家", 385),
]


def draw_menu(app) -> None:
    screen = app.screen
    fonts = app.fonts
    screen.fill(theme.BG)
    pygame.draw.rect(screen, theme.BG_DARK, (0, 0, theme.W, 14))
    pygame.draw.rect(screen, theme.BG_DARK, (0, theme.H - 14, theme.W, 14))

    # 左右两张牌背装饰
    placeholder = Card("joker", "", 16)
    CardSprite(placeholder, 120, 340, width=78, height=110, raise_amount=0).draw(screen, fonts, show_back=True)
    CardSprite(placeholder, theme.W - 198, 340, width=78, height=110, raise_amount=0).draw(screen, fonts, show_back=True)
    fonts.draw(screen, "斗地主", 94, (160, 70, 100), center=(theme.W // 2 + 4, 180 + 5))
    fonts.draw(screen, "斗地主", 94, theme.GOLD, center=(theme.W // 2, 180))
    fonts.draw(screen, "单机对战 · 局域网联机", 26, (100, 40, 70), center=(theme.W // 2, 262))

    for key, label, style, y in MENU_ITEMS:
        app.add_button(key, pygame.Rect(theme.W // 2 - 150, y, 300, 64), label, style, True, 32)

    if app.error:
        fonts.draw(screen, app.error, 22, (150, 0, 30), center=(theme.W // 2, 700))
    fonts.draw(screen, f"v{__version__}", 16, (130, 80, 100), topleft=(theme.W - 70, theme.H - 32))


def draw_join(app) -> None:
    screen = app.screen
    fonts = app.fonts
    screen.fill(theme.BG)
    pygame.draw.rect(screen, theme.BG_DARK, (0, 0, theme.W, 14))
    panel = pygame.Rect(300, 110, 600, 580)
    pygame.draw.rect(screen, theme.PANEL_DARK, panel, border_radius=16)
    pygame.draw.rect(screen, theme.PANEL_BORDER, panel, 1, border_radius=16)
    fonts.draw(screen, "加入房间", 34, theme.TEXT_LIGHT, center=(theme.W // 2, 160))

    for key, label, _placeholder, y in JOIN_FIELDS:
        fonts.draw(screen, label, 22, theme.TEXT_MUTED, topleft=(352, y + 10))
        app.draw_input(key, pygame.Rect(470, y, 330, 44))

    if app.error:
        fonts.draw(screen, app.error, 20, (255, 130, 130), center=(theme.W // 2, 462))

    app.add_button("join_connect", pygame.Rect(450, 495, 150, 50), "加入", "primary", True, 26)
    app.add_button("join_back", pygame.Rect(620, 495, 150, 50), "返回", "neutral", True, 26)
    fonts.draw(
        screen,
        "房主点“创建房间”后，界面上会显示 IP、端口和房间号",
        18,
        theme.TEXT_MUTED,
        center=(theme.W // 2, 590),
    )


def _seat_label(seat: int) -> str:
    return "房主" if seat == 0 else f"玩家{seat + 1}"


def draw_room(app) -> None:
    screen = app.screen
    fonts = app.fonts
    screen.fill(theme.BG)
    pygame.draw.rect(screen, theme.BG_DARK, (0, 0, theme.W, 14))
    panel = pygame.Rect(290, 90, 620, 620)
    pygame.draw.rect(screen, theme.PANEL_DARK, panel, border_radius=16)
    pygame.draw.rect(screen, theme.PANEL_BORDER, panel, 1, border_radius=16)
    fonts.draw(screen, "房间", 34, theme.TEXT_LIGHT, center=(theme.W // 2, 138))

    seats = app.room.get("seats") or [
        {"seat": 0, "name": "房主", "connected": True},
        {"seat": 1, "name": "玩家2", "connected": False},
        {"seat": 2, "name": "玩家3", "connected": False},
    ]

    if app.mode == "host":
        code = app.room.get("room") or (app.server.room_code if app.server else "")
        port = app.server.port if app.server else ""
        fonts.draw(screen, "房间号", 20, theme.TEXT_MUTED, center=(theme.W // 2, 186))
        fonts.draw(screen, str(code), 72, theme.GOLD, center=(theme.W // 2, 240))
        fonts.draw(screen, f"服务器地址  {app.host_ip}:{port}", 26, theme.TEXT_LIGHT, center=(theme.W // 2, 300))
        hint = "同一局域网内的玩家填上面的地址和房间号加入" if app.server and not app.server.all_connected() else ""
    else:
        code = app.room.get("room") or (app.client.room if app.client else "")
        fonts.draw(screen, f"房间号 {code}", 44, theme.GOLD, center=(theme.W // 2, 210))
        fonts.draw(screen, "已加入房间，等待房主开始游戏…", 26, theme.TEXT_LIGHT, center=(theme.W // 2, 270))
        hint = ""

    for index, seat_info in enumerate(seats):
        y = 350 + index * 54
        seat = seat_info.get("seat", index)
        name = (seat_info.get("name") or _seat_label(seat))[:10]
        connected = bool(seat_info.get("connected"))
        fonts.draw(screen, _seat_label(seat), 22, theme.TEXT_MUTED, topleft=(360, y + 6))
        fonts.draw(screen, name, 24, theme.TEXT_LIGHT, topleft=(470, y + 4))
        status = "已加入" if connected else "等待加入"
        color = (120, 220, 130) if connected else theme.TEXT_MUTED
        fonts.draw(screen, status, 22, color, topleft=(720, y + 6))

    connected_others = sum(1 for s in seats if s.get("seat") in (1, 2) and s.get("connected"))
    if app.mode == "host":
        status_text = "玩家已到齐，可以开始游戏" if connected_others == 2 else f"等待玩家加入…（{connected_others}/2）"
        fonts.draw(screen, status_text, 24, theme.TEXT_LIGHT, center=(theme.W // 2, 525))
        ready = bool(app.server and app.server.all_connected())
        app.add_button("room_start", pygame.Rect(395, 565, 190, 56), "开始游戏", "primary", ready, 28)
        app.add_button("room_back", pygame.Rect(615, 565, 190, 56), "返回菜单", "neutral", True, 28)
    else:
        app.add_button("room_leave", pygame.Rect(505, 565, 190, 56), "离开房间", "danger", True, 28)

    if hint:
        fonts.draw(screen, hint, 18, theme.TEXT_MUTED, center=(theme.W // 2, 650))
    if app.error:
        fonts.draw(screen, app.error, 20, (255, 130, 130), center=(theme.W // 2, 678))
