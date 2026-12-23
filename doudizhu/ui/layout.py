"""逻辑画布 1280×800 上的统一布局。"""
from __future__ import annotations

from typing import List, Tuple

import pygame

from . import theme

W, H = theme.W, theme.H

TOP_BAR = pygame.Rect(0, 0, W, 64)

# 牌桌
BOTTOM_CARDS_Y = 74
BOTTOM_CARD_SIZE = (52, 74)
BOTTOM_CARD_GAP = 10

LEFT_PANEL = pygame.Rect(24, 104, 224, 108)
RIGHT_PANEL = pygame.Rect(W - 248, 104, 224, 108)
SELF_PANEL = pygame.Rect(24, 584, 224, 108)

OPPONENT_ROW_Y = 164
OPPONENT_ROW_SPACING = 22
OPPONENT_COL_X = W - 92
OPPONENT_COL_Y = 228
OPPONENT_COL_BOTTOM = 706

LAST_PLAY_Y = 316
LAST_PLAY_CENTER_X = W // 2
STATUS_Y = 454

HAND_Y = 632
HAND_SIZE = (64, 92)
HAND_SPACING = 36
HAND_CENTER_X = W // 2

CONTROL_Y = 744
CONTROL_H = 44
CONTROL_W = 116
CONTROL_GAP = 14

ADMIN_BTN = pygame.Rect(W - 240, 14, 110, 36)
EXIT_BTN = pygame.Rect(W - 122, 14, 98, 36)
PHASE_PILL_CENTER = (W // 2, 32)

# 结算弹窗
RESULT_PANEL = pygame.Rect(W // 2 - 280, H // 2 - 205, 560, 410)


def hand_positions(count: int) -> List[Tuple[int, int]]:
    if count <= 0:
        return []
    total = HAND_SIZE[0] + max(0, count - 1) * HAND_SPACING
    start_x = HAND_CENTER_X - total // 2
    return [(start_x + i * HAND_SPACING, HAND_Y) for i in range(count)]


def opponent_row_positions(count: int) -> List[Tuple[int, int]]:
    if count <= 0:
        return []
    total = HAND_SIZE[0] + max(0, count - 1) * OPPONENT_ROW_SPACING
    start_x = W // 2 - total // 2
    return [(start_x + i * OPPONENT_ROW_SPACING, OPPONENT_ROW_Y) for i in range(count)]


def opponent_col_positions(count: int) -> List[Tuple[int, int]]:
    if count <= 0:
        return []
    card_h = HAND_SIZE[1]
    if count <= 1:
        spacing = 0.0
    else:
        spacing = min(30.0, (OPPONENT_COL_BOTTOM - OPPONENT_COL_Y - card_h) / (count - 1))
    return [(OPPONENT_COL_X, int(OPPONENT_COL_Y + i * spacing)) for i in range(count)]


def bottom_card_positions(count: int) -> List[Tuple[int, int]]:
    if count <= 0:
        return []
    cw, ch = BOTTOM_CARD_SIZE
    total = cw * count + BOTTOM_CARD_GAP * (count - 1)
    start_x = W // 2 - total // 2
    return [(start_x + i * (cw + BOTTOM_CARD_GAP), BOTTOM_CARDS_Y) for i in range(count)]


def last_play_positions(count: int) -> List[Tuple[int, int]]:
    if count <= 0:
        return []
    card_w = HAND_SIZE[0]
    if count <= 1:
        spacing = 0
    else:
        spacing = min(40, (900 - card_w) // (count - 1))
    total = card_w + (count - 1) * spacing
    start_x = LAST_PLAY_CENTER_X - total // 2
    return [(int(start_x + i * spacing), LAST_PLAY_Y) for i in range(count)]


def control_rects(count: int) -> List[pygame.Rect]:
    """底部操作按钮（出牌/不出/提示）。"""
    total = count * CONTROL_W + (count - 1) * CONTROL_GAP
    start_x = W // 2 - total // 2
    return [pygame.Rect(start_x + i * (CONTROL_W + CONTROL_GAP), CONTROL_Y, CONTROL_W, CONTROL_H) for i in range(count)]
