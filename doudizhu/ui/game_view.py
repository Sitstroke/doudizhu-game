"""牌桌界面：绘制手牌、座位面板、操作按钮与结算浮层（带动效）。"""
from __future__ import annotations

import math
import time
from typing import Dict, List, Optional

import pygame

from ..cards import Card
from ..game import Phase
from . import draw, icons, layout, theme
from .anim import ease_out_back, ease_out_cubic
from .card_sprite import CardSprite
from .widgets import draw_pill

CARD_W, CARD_H = layout.HAND_SIZE


class GameView:
    def __init__(self, app):
        self.app = app
        self.own_sprites: List[CardSprite] = []
        self._lifts: Dict[Card, float] = {}
        self._hover_card: Optional[Card] = None

    # ------------------------------------------------------------------ 每帧更新（选中升降、悬停）
    def update(self, dt: float) -> None:
        app = self.app
        if app.screen_name != "game":
            return
        game = app.game
        hand = list(game.players[app.seat].hand) if len(game.players) > app.seat else []
        selected = set(app.selected)

        for card in list(self._lifts):
            if card not in hand:
                del self._lifts[card]
        speed = 12.0
        for card in hand:
            target = 1.0 if card in selected else 0.0
            current = self._lifts.get(card, target)
            if current < target:
                current = min(target, current + dt * speed)
            elif current > target:
                current = max(target, current - dt * speed)
            self._lifts[card] = current

        self._hover_card = None
        if (
            game.phase is Phase.PLAYING
            and game.current_player_index == app.seat
            and app.mouse_logical is not None
        ):
            for sprite in reversed(self.own_sprites):
                if sprite.is_clicked(app.mouse_logical):
                    self._hover_card = sprite.card
                    break

    # ------------------------------------------------------------------ 绘制
    def draw(self) -> None:
        app = self.app
        screen = app.screen
        game = app.game
        seat = app.seat

        screen.blit(draw.table_background(), (0, 0))
        self._draw_top_bar()

        if game.bottom_cards and self._bottom_revealed():
            self._draw_bottom_cards()

        left_seat = (seat + 1) % 3
        right_seat = (seat + 2) % 3
        self._draw_opponent(left_seat, horizontal=True)
        self._draw_opponent(right_seat, horizontal=False)

        self._draw_info_panel(left_seat, layout.LEFT_PANEL)
        self._draw_info_panel(right_seat, layout.RIGHT_PANEL)
        self._draw_info_panel(seat, layout.SELF_PANEL)

        self._draw_last_play()
        self._draw_status()
        self._draw_own_hand()
        self._draw_bomb_effect()

        if game.phase is not Phase.FINISHED:
            self._draw_top_buttons()

        self._draw_controls()

        if game.phase is Phase.FINISHED:
            self._draw_result()

    def _now(self) -> float:
        return 0.0 if self.app.timeline.muted else time.monotonic()

    def _draw_top_bar(self) -> None:
        app = self.app
        screen = app.screen
        fonts = app.fonts
        game = app.game

        pygame.draw.rect(screen, (5, 20, 18), (0, 0, theme.W, layout.TOP_BAR.height))
        # 顶部轻微高光
        strip = pygame.Surface((theme.W, 1), pygame.SRCALPHA)
        strip.fill((255, 255, 255, 22))
        screen.blit(strip, (0, 1))
        draw.draw_divider(screen, 0, theme.W, layout.TOP_BAR.bottom, theme.GOLD_DARK, 80, diamond=False)

        crown = icons.get_icon("landlord", 24, theme.GOLD)
        x = 24
        if crown is not None:
            screen.blit(crown, crown.get_rect(center=(x + 12, 32)))
            x += 32
        fonts.draw(screen, "斗地主", 34, theme.GOLD, midleft=(x, 32), title=True, shadow=theme.GOLD_DEEP)

        if game.phase is Phase.PLAYING:
            label = f"倍数 {game.multiplier}x"
            icon = "score"
        elif game.phase is Phase.BIDDING:
            label = "叫地主"
            icon = "landlord"
        elif game.phase is Phase.WAITING:
            label = "准备开始"
            icon = None
        else:
            label = "本局结束"
            icon = "award"
        draw_pill(
            screen,
            fonts,
            layout.PHASE_PILL_CENTER,
            label,
            bg=(9, 30, 27, 235),
            fg=theme.GOLD_BRIGHT,
            font_size=20,
            padding=(16, 7),
            icon=icon,
            icon_color=theme.GOLD,
            border=(232, 194, 106, 80),
        )

    def _bottom_revealed(self) -> bool:
        app = self.app
        game = app.game
        if game.phase in (Phase.PLAYING, Phase.FINISHED):
            return True
        return game.phase is Phase.BIDDING and app.admin_mode and app.mode == "offline"

    def _draw_bottom_cards(self) -> None:
        app = self.app
        game = app.game
        positions = layout.bottom_card_positions(len(game.bottom_cards))
        w, h = layout.BOTTOM_CARD_SIZE
        for card, (x, y) in zip(game.bottom_cards, positions):
            CardSprite(card, x, y, width=w, height=h, raise_amount=0).draw(app.screen, app.fonts)
        if positions:
            app.fonts.draw(
                app.screen,
                "底牌",
                15,
                theme.TEXT_MUTED,
                midleft=(positions[0][0] - 44, positions[0][1] + h // 2),
            )

    def _draw_info_panel(self, seat: int, rect: pygame.Rect) -> None:
        app = self.app
        screen = app.screen
        fonts = app.fonts
        game = app.game
        player = game.players[seat]
        is_me = seat == app.seat
        active = game.phase in (Phase.BIDDING, Phase.PLAYING) and game.current_player_index == seat
        t = self._now()

        fill = theme.GLASS_LIGHT if is_me else theme.GLASS
        border = (232, 194, 106, 110) if active else (255, 255, 255, 28)
        draw.draw_panel(screen, rect, radius=16, fill=fill, border=border, shadow=True, shadow_spread=8, shadow_alpha=90)

        if active:
            pulse = 0.5 + 0.5 * math.sin(t * 3.4)
            glow = pygame.Surface((rect.w + 14, rect.h + 14), pygame.SRCALPHA)
            pygame.draw.rect(
                glow,
                (248, 222, 150, int(50 + 100 * pulse)),
                (0, 0, rect.w + 14, rect.h + 14),
                3,
                border_radius=21,
            )
            screen.blit(glow, (rect.x - 7, rect.y - 7))

        # 头像
        avatar_center = (rect.x + 38, rect.y + 44)
        pygame.draw.circle(screen, (30, 84, 72) if is_me else (38, 74, 66), avatar_center, 24)
        ring = (248, 222, 150) if active else (232, 194, 106, 120)
        pygame.draw.circle(screen, ring, avatar_center, 24, 2)
        initial = player.name[:1] if player.name else "?"
        fonts.draw(screen, initial, 22, theme.TEXT, center=avatar_center, bold=True)

        # 昵称 / 身份 / 剩牌
        name = player.name[:6] if len(player.name) > 6 else player.name
        fonts.draw(screen, name, 20, theme.TEXT, topleft=(rect.x + 72, rect.y + 14), bold=is_me)
        if player.role == "landlord":
            crown = icons.get_icon("landlord", 16, theme.GOLD)
            if crown is not None:
                screen.blit(crown, (rect.x + 72, rect.y + 44))
            fonts.draw(screen, "地主", 18, theme.GOLD_BRIGHT, topleft=(rect.x + 94, rect.y + 42))
        elif player.role == "farmer":
            pygame.draw.circle(screen, theme.SUCCESS, (rect.x + 79, rect.y + 54), 4)
            fonts.draw(screen, "农民", 18, theme.SUCCESS, topleft=(rect.x + 90, rect.y + 42))
        else:
            fonts.draw(screen, "身份未定", 16, theme.TEXT_DIM, topleft=(rect.x + 72, rect.y + 44))
        fonts.draw(screen, f"剩 {len(player.hand)} 张", 16, theme.TEXT_MUTED, topleft=(rect.x + 72, rect.y + 74))

        # 状态徽章（右下角）
        if active:
            badge_text = "出牌中" if game.phase is Phase.PLAYING else "叫地主中"
            draw_pill(
                screen,
                fonts,
                (rect.right - 46, rect.bottom - 22),
                badge_text,
                bg=(196, 130, 28, 235),
                fg=(255, 248, 230),
                font_size=13,
                padding=(9, 3),
                bold=True,
            )
        elif player.passed:
            draw_pill(
                screen,
                fonts,
                (rect.right - 40, rect.bottom - 22),
                "不出",
                bg=(52, 68, 64, 230),
                fg=theme.TEXT_MUTED,
                font_size=13,
                padding=(9, 3),
            )

    def _draw_opponent(self, seat: int, horizontal: bool) -> None:
        app = self.app
        game = app.game
        player = game.players[seat]
        reveal = app.admin_mode and app.mode == "offline"
        if horizontal:
            positions = layout.opponent_row_positions(len(player.hand))
        else:
            positions = layout.opponent_col_positions(len(player.hand))
        for card, (x, y) in zip(player.hand, positions):
            CardSprite(card, x, y, width=CARD_W, height=CARD_H, raise_amount=0).draw(
                app.screen, app.fonts, show_back=not reveal
            )

    def _draw_own_hand(self) -> None:
        app = self.app
        game = app.game
        hand = game.players[app.seat].hand
        positions = layout.hand_positions(len(hand))
        selected_set = set(app.selected)
        deal_p = app.timeline.progress("deal", 0.55)

        self.own_sprites = []
        for index, (card, (x, y)) in enumerate(zip(hand, positions)):
            selected = card in selected_set
            lift = self._lifts.get(card, 1.0 if selected else 0.0)
            sprite = CardSprite(
                card, x, y, selected=selected, width=CARD_W, height=CARD_H, raise_amount=26, lift=lift
            )
            if deal_p < 1.0:
                delay = index * 0.016
                local = max(0.0, min(1.0, (deal_p - delay) / 0.6))
                eased = ease_out_cubic(local)
                origin_x, origin_y = theme.W // 2, 300
                sprite.x = int(origin_x + (x - origin_x) * eased)
                sprite.y = int(origin_y + (y - origin_y) * eased)
                sprite.lift = 0.0
                sprite.raise_amount = 0
                sprite.selected = False
                sprite.draw(app.screen, app.fonts, alpha=int(255 * min(1.0, local * 1.8 + 0.05)))
            else:
                highlight = 0.0
                hp = app.timeline.progress("hint", 1.1)
                if selected and hp < 1.0:
                    highlight = (0.5 + 0.5 * math.sin(hp * math.pi * 5)) * (1 - hp)
                sprite.draw(
                    app.screen,
                    app.fonts,
                    hover=(self._hover_card == card),
                    highlight=highlight,
                )
            self.own_sprites.append(sprite)

    def _draw_last_play(self) -> None:
        app = self.app
        game = app.game
        cards = game.last_play
        if not cards:
            return
        p = app.timeline.progress("play", 0.24)
        eased = ease_out_cubic(p)
        scale = 0.86 + 0.14 * eased
        alpha = int(255 * max(0.15, eased))
        for card, (x, y) in zip(cards, layout.last_play_positions(len(cards))):
            CardSprite(card, x, y, width=CARD_W, height=CARD_H, raise_amount=0).draw(
                app.screen, app.fonts, scale=scale, alpha=alpha
            )

    def _draw_status(self) -> None:
        app = self.app
        game = app.game
        if game.phase is Phase.BIDDING:
            if game.current_player_index == app.seat:
                text = "轮到你叫地主"
            else:
                text = f"等待 {game.players[game.current_player_index].name} 叫地主…"
        elif game.phase is Phase.PLAYING:
            if game.current_player_index == app.seat:
                text = "轮到你出牌"
            else:
                text = f"等待 {game.players[game.current_player_index].name} 出牌…"
        elif game.phase is Phase.WAITING and app.mode == "offline":
            text = "点击“开始游戏”发牌"
        else:
            text = ""
        if not text:
            return
        mine = game.phase in (Phase.BIDDING, Phase.PLAYING) and game.current_player_index == app.seat
        draw_pill(
            app.screen,
            app.fonts,
            (theme.W // 2, layout.STATUS_Y),
            text,
            bg=(6, 22, 20, 190),
            fg=(250, 232, 186) if mine else (196, 212, 204),
            font_size=21,
            padding=(22, 8),
            border=(232, 194, 106, 55) if mine else (255, 255, 255, 24),
        )

    def _draw_bomb_effect(self) -> None:
        app = self.app
        p = app.timeline.progress("bomb", 0.55)
        if p >= 1.0:
            return
        eased = ease_out_cubic(p)
        radius = int(50 + 190 * eased)
        ring = pygame.Surface((radius * 2 + 12, radius * 2 + 12), pygame.SRCALPHA)
        pygame.draw.circle(ring, (248, 222, 150, int(230 * (1 - p))), (radius + 6, radius + 6), radius, 4)
        app.screen.blit(ring, ring.get_rect(center=(theme.W // 2, 360)))
        app.fonts.draw(
            app.screen,
            f"倍数 ×{app.game.multiplier}",
            42,
            (255, 236, 176),
            center=(theme.W // 2, 360 - int(90 * eased)),
            title=True,
            shadow=theme.GOLD_DEEP,
        )

    def _draw_top_buttons(self) -> None:
        app = self.app
        if app.admin_available():
            app.add_button("admin_open", layout.ADMIN_BTN, "管理员", "secondary", True, 16, icon="admin")
        app.add_button("leave_game", layout.EXIT_BTN, "退出", "neutral", True, 16, icon="exit")

    def _draw_controls(self) -> None:
        app = self.app
        game = app.game
        seat = app.seat

        if game.phase is Phase.WAITING:
            if app.mode == "offline":
                app.add_button(
                    "game_start",
                    pygame.Rect(theme.W // 2 - 120, 368, 240, 64),
                    "开始游戏",
                    "primary",
                    True,
                    30,
                    icon="play",
                    title=True,
                )
            return

        if game.phase is Phase.BIDDING and game.current_player_index == seat:
            app.add_button("bid_yes", pygame.Rect(theme.W // 2 - 165, 506, 155, 56), "抢地主", "primary", True, 26, icon="landlord")
            app.add_button("bid_no", pygame.Rect(theme.W // 2 + 10, 506, 155, 56), "不抢", "secondary", True, 26, icon="pass")
            return

        if game.phase is Phase.PLAYING and game.current_player_index == seat:
            play_rect, pass_rect, hint_rect = layout.control_rects(3)
            app.add_button("play", play_rect, "出牌", "primary", True, 24, icon="play")
            app.add_button("pass", pass_rect, "不出", "secondary", bool(game.last_play), 24, icon="pass")
            app.add_button("hint", hint_rect, "提示", "teal", True, 24, icon="hint")

    def _draw_result(self) -> None:
        app = self.app
        game = app.game
        screen = app.screen
        fonts = app.fonts
        seat = app.seat

        overlay = pygame.Surface((theme.W, theme.H), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 145))
        screen.blit(overlay, (0, 0))

        p = app.timeline.progress("result", 0.32)
        eased = ease_out_back(p)
        offset = int((1 - eased) * 26)
        panel = layout.RESULT_PANEL.move(0, offset)
        draw.draw_panel(
            screen,
            panel,
            radius=22,
            fill=theme.GLASS_STRONG,
            border=(232, 194, 106, 120),
            shadow_spread=20,
            shadow_alpha=170,
        )

        fonts.draw(screen, "本局结束", 20, theme.TEXT_MUTED, center=(panel.centerx, panel.y + 42))
        draw.draw_divider(screen, panel.centerx - 150, panel.centerx + 150, panel.y + 66, theme.GOLD_DARK, 100)

        self_win = (game.winner == "landlord" and game.landlord_index == seat) or (
            game.winner == "farmer" and game.landlord_index != seat
        )
        headline = "恭喜你赢了！" if self_win else "再接再厉！"
        headline_color = theme.GOLD_BRIGHT if self_win else theme.TEXT
        fonts.draw(
            screen,
            headline,
            46,
            headline_color,
            center=(panel.centerx, panel.y + 116),
            title=True,
            shadow=theme.GOLD_DEEP,
        )

        result = "地主获胜" if game.winner == "landlord" else "农民获胜"
        draw_pill(
            screen,
            fonts,
            (panel.centerx, panel.y + 170),
            f"{result}  ·  倍数 {game.multiplier}x  ·  底分 {game.base_score}",
            bg=(8, 28, 24, 220),
            fg=theme.TEXT,
            font_size=21,
            padding=(20, 8),
            icon="score",
            icon_color=theme.GOLD,
            border=(232, 194, 106, 70),
        )

        if app.mode in ("offline", "host"):
            can_restart = app.mode == "offline" or bool(app.server and app.server.all_connected())
            app.add_button(
                "restart",
                pygame.Rect(panel.centerx - 190, panel.y + 222, 180, 54),
                "再来一局",
                "primary",
                can_restart,
                25,
                icon="restart",
            )
            app.add_button(
                "leave_game",
                pygame.Rect(panel.centerx + 10, panel.y + 222, 180, 54),
                "返回菜单",
                "neutral",
                True,
                25,
                icon="leave",
            )
            if app.mode == "offline" and app.admin_mode:
                app.add_button(
                    "admin_pick_open",
                    pygame.Rect(panel.centerx - 115, panel.y + 296, 230, 48),
                    "选择下一局的牌",
                    "secondary",
                    True,
                    22,
                    icon="card",
                )
            elif not can_restart:
                fonts.draw(
                    screen,
                    "有玩家未连接，等其重新加入后才能再来一局",
                    18,
                    theme.TEXT_MUTED,
                    center=(panel.centerx, panel.y + 312),
                )
        else:
            fonts.draw(screen, "等待房主开始下一局…", 24, theme.TEXT, center=(panel.centerx, panel.y + 236))
            app.add_button(
                "leave_game",
                pygame.Rect(panel.centerx - 105, panel.y + 282, 210, 52),
                "离开房间",
                "danger",
                True,
                24,
                icon="leave",
            )

    # ------------------------------------------------------------------ 交互
    def handle_card_click(self, pos) -> bool:
        app = self.app
        game = app.game
        if game.phase is not Phase.PLAYING or game.current_player_index != app.seat:
            return False
        for sprite in reversed(self.own_sprites):
            if sprite.is_clicked(pos):
                card = sprite.card
                if card in app.selected:
                    app.selected.remove(card)
                else:
                    app.selected.append(card)
                return True
        return False
