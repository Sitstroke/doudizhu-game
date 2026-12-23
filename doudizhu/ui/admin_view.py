"""管理员/调试模式的浮层：登录与选牌。"""
from __future__ import annotations

from typing import List, Tuple

import pygame

from ..cards import Card, create_deck
from . import draw, theme
from .card_sprite import CardSprite
from .widgets import draw_button, draw_pill

# 登录浮层
LOGIN_PANEL = pygame.Rect(420, 210, 440, 390)
LOGIN_USER_RECT = pygame.Rect(464, 368, 352, 44)
LOGIN_PASS_RECT = pygame.Rect(464, 456, 352, 44)
LOGIN_OK_RECT = pygame.Rect(490, 550, 140, 46)
LOGIN_CANCEL_RECT = pygame.Rect(650, 550, 140, 46)

# 选牌浮层
PICK_PANEL = pygame.Rect(170, 70, 940, 660)
PICK_CARD_SIZE = (52, 74)
PICK_OK_RECT = pygame.Rect(470, 612, 150, 46)
PICK_CANCEL_RECT = pygame.Rect(660, 612, 150, 46)


def _dim(surface: pygame.Surface, alpha: int = 150) -> None:
    overlay = pygame.Surface((theme.W, theme.H), pygame.SRCALPHA)
    overlay.fill((0, 0, 0, alpha))
    surface.blit(overlay, (0, 0))


def picker_layout() -> List[Tuple[Card, pygame.Rect]]:
    """全副牌在选牌浮层中的位置：13 列，最后一行大小王。"""
    layout: List[Tuple[Card, pygame.Rect]] = []
    w, h = PICK_CARD_SIZE
    step_x, step_y = w + 10, h + 12
    grid_w = 13 * step_x - 10
    start_x = theme.W // 2 - grid_w // 2
    start_y = 166
    for index, card in enumerate(create_deck()):
        row = index // 13
        col = index % 13
        layout.append((card, pygame.Rect(start_x + col * step_x, start_y + row * step_y, w, h)))
    return layout


def draw_login(app) -> None:
    screen = app.screen
    fonts = app.fonts
    _dim(screen)
    draw.draw_panel(
        screen,
        LOGIN_PANEL,
        radius=18,
        fill=theme.GLASS_STRONG,
        border=theme.GLASS_BORDER,
        shadow_spread=18,
        shadow_alpha=160,
    )
    fonts.draw(screen, "管理员登录", 34, theme.GOLD, center=(LOGIN_PANEL.centerx, LOGIN_PANEL.y + 46), title=True)
    draw.draw_divider(screen, LOGIN_PANEL.centerx - 100, LOGIN_PANEL.centerx + 100, LOGIN_PANEL.y + 78, theme.GOLD_DARK, 110)
    fonts.draw(screen, "调试模式：查看对手手牌、指定下一局手牌", 15, theme.TEXT_MUTED, center=(LOGIN_PANEL.centerx, LOGIN_PANEL.y + 102))

    fonts.draw(screen, "用户名", 18, theme.TEXT_MUTED, topleft=(LOGIN_USER_RECT.x, LOGIN_USER_RECT.y - 26))
    fonts.draw(screen, "密码", 18, theme.TEXT_MUTED, topleft=(LOGIN_PASS_RECT.x, LOGIN_PASS_RECT.y - 26))
    app.draw_input("admin_user", LOGIN_USER_RECT)
    app.draw_input("admin_pass", LOGIN_PASS_RECT)

    if app.admin_error:
        fonts.draw(screen, app.admin_error, 18, (255, 156, 140), center=(LOGIN_PANEL.centerx, LOGIN_PANEL.y + 318))

    hover = app.mouse_logical
    draw_button(screen, fonts, LOGIN_OK_RECT, "登录", "primary", hovered=LOGIN_OK_RECT.collidepoint(hover), font_size=24, icon="admin")
    draw_button(screen, fonts, LOGIN_CANCEL_RECT, "取消", "neutral", hovered=LOGIN_CANCEL_RECT.collidepoint(hover), font_size=24)


def click_login(app, pos) -> bool:
    if LOGIN_USER_RECT.collidepoint(pos):
        app.focus_key = "admin_user"
        return True
    if LOGIN_PASS_RECT.collidepoint(pos):
        app.focus_key = "admin_pass"
        return True
    if LOGIN_OK_RECT.collidepoint(pos):
        app.on_button("admin_login_submit")
        return True
    if LOGIN_CANCEL_RECT.collidepoint(pos):
        app.on_button("admin_login_cancel")
        return True
    return False


def draw_picker(app) -> None:
    screen = app.screen
    fonts = app.fonts
    _dim(screen)

    # 面板随打开时间滑入
    p = app.timeline.progress("picker", 0.18)
    offset = int((1 - p) * 18)
    panel = PICK_PANEL.move(0, offset)
    draw.draw_panel(
        screen,
        panel,
        radius=18,
        fill=theme.GLASS_STRONG,
        border=theme.GLASS_BORDER,
        shadow_spread=18,
        shadow_alpha=160,
    )
    fonts.draw(screen, "选择下一局的牌", 34, theme.GOLD, center=(panel.centerx, panel.y + 42), title=True)
    draw_pill(
        screen,
        fonts,
        (panel.right - 96, panel.y + 44),
        f"已选 {len(app.admin_picked)}/17",
        bg=(10, 32, 28, 220),
        fg=theme.GOLD_BRIGHT if len(app.admin_picked) == 17 else theme.TEXT,
        font_size=18,
        padding=(14, 6),
        border=(232, 194, 106, 80),
    )
    fonts.draw(screen, "最多 17 张，未选够的牌下一局随机补齐；点“确认”生效", 15, theme.TEXT_DIM, center=(panel.centerx, panel.y + 76))

    for card, rect in picker_layout():
        rect = rect.move(0, offset)
        sprite = CardSprite(
            card,
            rect.x,
            rect.y,
            selected=card in app.admin_picked,
            width=rect.width,
            height=rect.height,
            raise_amount=0,
        )
        sprite.draw(screen, fonts)

    ok_rect = PICK_OK_RECT.move(0, offset)
    cancel_rect = PICK_CANCEL_RECT.move(0, offset)
    hover = app.mouse_logical
    draw_button(screen, fonts, ok_rect, "确认", "primary", hovered=ok_rect.collidepoint(hover), font_size=24)
    draw_button(screen, fonts, cancel_rect, "取消", "danger", hovered=cancel_rect.collidepoint(hover), font_size=24)


def click_picker(app, pos) -> bool:
    p = app.timeline.progress("picker", 0.18)
    offset = int((1 - p) * 18)
    if PICK_OK_RECT.move(0, offset).collidepoint(pos):
        app.on_button("admin_pick_confirm")
        return True
    if PICK_CANCEL_RECT.move(0, offset).collidepoint(pos):
        app.on_button("admin_pick_cancel")
        return True
    for card, rect in picker_layout():
        if rect.move(0, offset).collidepoint(pos):
            if card in app.admin_picked:
                app.admin_picked.remove(card)
            elif len(app.admin_picked) < 17:
                app.admin_picked.append(card)
            return True
    return False
