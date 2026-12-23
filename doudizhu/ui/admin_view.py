"""管理员/调试模式的浮层：登录与选牌。"""
from __future__ import annotations

from typing import List, Tuple

import pygame

from ..cards import Card, create_deck
from . import theme
from .card_sprite import CardSprite
from .widgets import draw_button

LOGIN_PANEL = pygame.Rect(360, 230, 480, 340)
LOGIN_USER_RECT = pygame.Rect(470, 320, 300, 40)
LOGIN_PASS_RECT = pygame.Rect(470, 380, 300, 40)
LOGIN_OK_RECT = pygame.Rect(470, 450, 130, 44)
LOGIN_CANCEL_RECT = pygame.Rect(640, 450, 130, 44)

PICK_PANEL = pygame.Rect(150, 100, 900, 600)
PICK_OK_RECT = pygame.Rect(410, 625, 140, 44)
PICK_CANCEL_RECT = pygame.Rect(650, 625, 140, 44)


def _dim(surface: pygame.Surface) -> None:
    overlay = pygame.Surface((theme.W, theme.H), pygame.SRCALPHA)
    overlay.fill((0, 0, 0, 130))
    surface.blit(overlay, (0, 0))


def picker_layout() -> List[Tuple[Card, pygame.Rect]]:
    """全副牌在选牌浮层中的位置（13 列，最后一行两张王）。"""
    layout: List[Tuple[Card, pygame.Rect]] = []
    for index, card in enumerate(create_deck()):
        row = index // 13
        col = index % 13
        rect = pygame.Rect(215 + col * 60, 190 + row * 80, 50, 70)
        layout.append((card, rect))
    return layout


def draw_login(app) -> None:
    screen = app.screen
    _dim(screen)
    pygame.draw.rect(screen, theme.PANEL_DARK, LOGIN_PANEL, border_radius=14)
    pygame.draw.rect(screen, theme.PANEL_BORDER, LOGIN_PANEL, 1, border_radius=14)
    app.fonts.draw(screen, "管理员登录", 30, theme.TEXT_LIGHT, center=(LOGIN_PANEL.centerx, LOGIN_PANEL.y + 40))
    app.fonts.draw(screen, "用户名", 22, theme.TEXT_MUTED, topleft=(LOGIN_PANEL.x + 36, LOGIN_USER_RECT.y + 9))
    app.fonts.draw(screen, "密码", 22, theme.TEXT_MUTED, topleft=(LOGIN_PANEL.x + 36, LOGIN_PASS_RECT.y + 9))
    app.draw_input("admin_user", LOGIN_USER_RECT)
    app.draw_input("admin_pass", LOGIN_PASS_RECT)
    if app.admin_error:
        app.fonts.draw(screen, app.admin_error, 18, (255, 130, 130), center=(LOGIN_PANEL.centerx, LOGIN_PANEL.y + 286))
    hover = pygame.mouse.get_pos()
    draw_button(screen, app.fonts, LOGIN_OK_RECT, "登录", "primary", hovered=LOGIN_OK_RECT.collidepoint(hover), font_size=24)
    draw_button(screen, app.fonts, LOGIN_CANCEL_RECT, "取消", "neutral", hovered=LOGIN_CANCEL_RECT.collidepoint(hover), font_size=24)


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
    _dim(screen)
    pygame.draw.rect(screen, theme.PANEL_DARK, PICK_PANEL, border_radius=14)
    pygame.draw.rect(screen, theme.PANEL_BORDER, PICK_PANEL, 1, border_radius=14)
    app.fonts.draw(
        screen,
        f"选择下一局的牌（已选 {len(app.admin_picked)}/17）",
        28,
        theme.TEXT_LIGHT,
        center=(PICK_PANEL.centerx, PICK_PANEL.y + 36),
    )
    for card, rect in picker_layout():
        sprite = CardSprite(
            card,
            rect.x,
            rect.y,
            selected=card in app.admin_picked,
            width=rect.width,
            height=rect.height,
            raise_amount=0,
        )
        sprite.draw(screen, app.fonts)
    hover = pygame.mouse.get_pos()
    draw_button(screen, app.fonts, PICK_OK_RECT, "确认", "primary", hovered=PICK_OK_RECT.collidepoint(hover), font_size=24)
    draw_button(screen, app.fonts, PICK_CANCEL_RECT, "取消", "danger", hovered=PICK_CANCEL_RECT.collidepoint(hover), font_size=24)


def click_picker(app, pos) -> bool:
    if PICK_OK_RECT.collidepoint(pos):
        app.on_button("admin_pick_confirm")
        return True
    if PICK_CANCEL_RECT.collidepoint(pos):
        app.on_button("admin_pick_cancel")
        return True
    for card, rect in picker_layout():
        if rect.collidepoint(pos):
            if card in app.admin_picked:
                app.admin_picked.remove(card)
            elif len(app.admin_picked) < 17:
                app.admin_picked.append(card)
            return True
    return False
