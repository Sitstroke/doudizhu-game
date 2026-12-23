"""牌桌界面：绘制手牌、玩家信息、操作按钮与结算浮层。"""
from __future__ import annotations

import pygame

from ..game import Phase
from . import theme
from .card_sprite import CardSprite


class GameView:
    def __init__(self, app):
        self.app = app
        self.own_sprites: list[CardSprite] = []

    # ------------------------------------------------------------------ 绘制
    def draw(self) -> None:
        app = self.app
        screen = app.screen
        fonts = app.fonts
        game = app.game
        seat = app.seat

        screen.fill(theme.BG)
        pygame.draw.rect(screen, theme.BG_DARK, (0, 0, theme.W, 94))
        pygame.draw.rect(screen, theme.BG_DARK, (0, theme.H - 100, theme.W, 100))

        # 标题与阶段信息
        fonts.draw(screen, "斗地主", 40, (160, 70, 100), topleft=(26, 22))
        fonts.draw(screen, "斗地主", 40, theme.GOLD, topleft=(24, 20))
        self._draw_phase_pill()

        # 底牌
        if game.bottom_cards and self._bottom_revealed():
            total = 60 * 3 + 8 * 2
            start_x = (theme.W - total) // 2
            for index, card in enumerate(game.bottom_cards):
                CardSprite(card, start_x + index * 68, 58).draw(screen, fonts)
            fonts.draw(screen, "底牌", 18, (255, 255, 255), topleft=(start_x - 46, 88))

        # 左右对手
        left_seat = (seat + 1) % 3
        right_seat = (seat + 2) % 3
        self._draw_info_box(left_seat, pygame.Rect(24, 110, 200, 100))
        self._draw_info_box(right_seat, pygame.Rect(theme.W - 224, 110, 200, 100))
        self._draw_opponent(left_seat, horizontal=True)
        self._draw_opponent(right_seat, horizontal=False)

        # 自己的信息与手牌
        self._draw_info_box(seat, pygame.Rect(24, 604, 200, 100))
        self._draw_own_hand()

        # 上一手牌
        if game.last_play:
            count = len(game.last_play)
            spacing = 40 if count <= 1 else min(40, (900 - 60) // (count - 1))
            total = 60 + (count - 1) * spacing
            start_x = (theme.W - total) // 2
            for index, card in enumerate(game.last_play):
                CardSprite(card, start_x + index * spacing, 330).draw(screen, fonts)

        self._draw_status_line()

        # 顶部按钮
        if game.phase is not Phase.FINISHED:
            if app.admin_available():
                app.add_button("admin_open", pygame.Rect(theme.W - 196, 16, 88, 36), "管理员", "neutral", True, 20)
            app.add_button("leave_game", pygame.Rect(theme.W - 98, 16, 74, 36), "退出", "neutral", True, 20)

        self._draw_controls()

        if game.phase is Phase.FINISHED:
            self._draw_result()

    def _draw_phase_pill(self) -> None:
        app = self.app
        game = app.game
        if game.phase is Phase.PLAYING:
            label = f"倍数 {game.multiplier}x"
        elif game.phase is Phase.BIDDING:
            label = "叫地主"
        elif game.phase is Phase.WAITING:
            label = "准备开始"
        else:
            label = "本局结束"
        pill = pygame.Rect(theme.W // 2 - 95, 16, 190, 40)
        pygame.draw.rect(app.screen, (60, 52, 70), pill, border_radius=20)
        app.fonts.draw(app.screen, label, 22, (255, 240, 150), center=pill.center)

    def _bottom_revealed(self) -> bool:
        app = self.app
        game = app.game
        if game.phase in (Phase.PLAYING, Phase.FINISHED):
            return True
        return game.phase is Phase.BIDDING and app.admin_mode and app.mode == "offline"

    def _draw_info_box(self, seat: int, rect: pygame.Rect) -> None:
        app = self.app
        screen = app.screen
        fonts = app.fonts
        game = app.game
        player = game.players[seat]

        pygame.draw.rect(screen, (173, 216, 230), rect, border_radius=12)
        pygame.draw.rect(screen, (135, 206, 235), rect.inflate(-10, -10), border_radius=10)
        name = player.name[:8]
        fonts.draw(screen, name, 19, (25, 25, 25), topleft=(rect.x + 12, rect.y + 8))

        if player.role == "landlord":
            role, color = "地主", (210, 105, 0)
        elif player.role == "farmer":
            role, color = "农民", (0, 115, 0)
        else:
            role, color = "未定", (95, 95, 105)
        fonts.draw(screen, role, 20, color, topleft=(rect.x + 12, rect.y + 34))
        fonts.draw(screen, f"剩 {len(player.hand)} 张", 19, (25, 25, 25), topleft=(rect.x + 12, rect.y + 62))

        badge = None
        badge_color = (120, 120, 120)
        if game.phase is Phase.PLAYING and game.current_player_index == seat:
            badge, badge_color = "出牌中", (235, 140, 0)
        elif player.passed:
            badge = "不出"
        if badge:
            badge_rect = pygame.Rect(rect.right - 70, rect.y + 8, 60, 26)
            pygame.draw.rect(screen, badge_color, badge_rect, border_radius=8)
            fonts.draw(screen, badge, 16, (255, 255, 255), center=badge_rect.center)

    def _draw_opponent(self, seat: int, horizontal: bool) -> None:
        app = self.app
        game = app.game
        player = game.players[seat]
        count = len(player.hand)
        reveal = app.admin_mode and app.mode == "offline"

        if horizontal:
            spacing = 22
            total = 60 + max(0, count - 1) * spacing
            start_x = 700 - total // 2
            for index, card in enumerate(player.hand):
                CardSprite(card, start_x + index * spacing, 160).draw(app.screen, app.fonts, show_back=not reveal)
        else:
            if count <= 1:
                spacing = 0
            else:
                spacing = min(30, (700 - 252 - 85) / (count - 1))
            for index, card in enumerate(player.hand):
                CardSprite(card, theme.W - 76, int(252 + index * spacing)).draw(
                    app.screen, app.fonts, show_back=not reveal
                )

    def _draw_own_hand(self) -> None:
        app = self.app
        game = app.game
        hand = game.players[app.seat].hand
        count = len(hand)
        spacing = 34
        total = 60 + max(0, count - 1) * spacing
        start_x = (theme.W - total) // 2
        self.own_sprites = []
        for index, card in enumerate(hand):
            sprite = CardSprite(card, start_x + index * spacing, 628, selected=card in app.selected)
            sprite.draw(app.screen, app.fonts)
            self.own_sprites.append(sprite)

    def _draw_status_line(self) -> None:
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
        if text:
            app.fonts.draw(app.screen, text, 24, (90, 25, 65), center=(theme.W // 2, 468))

    def _draw_controls(self) -> None:
        app = self.app
        game = app.game
        seat = app.seat

        if game.phase is Phase.WAITING:
            if app.mode == "offline":
                app.add_button("game_start", pygame.Rect(theme.W // 2 - 110, 380, 220, 62), "开始游戏", "primary", True, 32)
            return

        if game.phase is Phase.BIDDING and game.current_player_index == seat:
            app.add_button("bid_yes", pygame.Rect(theme.W // 2 - 145, 500, 140, 54), "抢地主", "danger", True, 28)
            app.add_button("bid_no", pygame.Rect(theme.W // 2 + 5, 500, 140, 54), "不抢", "neutral", True, 28)
            return

        if game.phase is Phase.PLAYING and game.current_player_index == seat:
            app.add_button("play", pygame.Rect(theme.W // 2 - 190, 732, 110, 42), "出牌", "primary", True, 26)
            app.add_button(
                "pass",
                pygame.Rect(theme.W // 2 - 60, 732, 110, 42),
                "不出",
                "danger",
                bool(game.last_play),
                26,
            )
            app.add_button("hint", pygame.Rect(theme.W // 2 + 70, 732, 110, 42), "提示", "blue", True, 26)

    def _draw_result(self) -> None:
        app = self.app
        game = app.game
        fonts = app.fonts
        screen = app.screen
        seat = app.seat

        overlay = pygame.Surface((theme.W, theme.H), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 120))
        screen.blit(overlay, (0, 0))

        panel = pygame.Rect(340, 190, 520, 410)
        pygame.draw.rect(screen, theme.PANEL_DARK, panel, border_radius=16)
        pygame.draw.rect(screen, theme.PANEL_BORDER, panel, 1, border_radius=16)
        fonts.draw(screen, "本局结束", 26, theme.TEXT_MUTED, center=(theme.W // 2, panel.y + 42))

        self_win = (game.winner == "landlord" and game.landlord_index == seat) or (
            game.winner == "farmer" and game.landlord_index != seat
        )
        headline = "恭喜你赢了！" if self_win else "再接再厉！"
        fonts.draw(screen, headline, 42, theme.GOLD, center=(theme.W // 2, panel.y + 98))

        result = "地主获胜" if game.winner == "landlord" else "农民获胜"
        detail = f"{result} · 倍数 {game.multiplier}x · 底分 {game.base_score}"
        fonts.draw(screen, detail, 24, theme.TEXT_LIGHT, center=(theme.W // 2, panel.y + 150))

        if app.mode in ("offline", "host"):
            can_restart = app.mode == "offline" or bool(app.server and app.server.all_connected())
            app.add_button("restart", pygame.Rect(theme.W // 2 - 185, panel.y + 200, 170, 52), "再来一局", "primary", can_restart, 26)
            app.add_button("leave_game", pygame.Rect(theme.W // 2 + 15, panel.y + 200, 170, 52), "返回菜单", "neutral", True, 26)
            if app.mode == "offline" and app.admin_mode:
                app.add_button(
                    "admin_pick_open",
                    pygame.Rect(theme.W // 2 - 110, panel.y + 272, 220, 46),
                    "选择下一局的牌",
                    "blue",
                    True,
                    22,
                )
            elif not can_restart:
                fonts.draw(screen, "有玩家未连接，等其重新加入后才能再来一局", 18, theme.TEXT_MUTED, center=(theme.W // 2, panel.y + 286))
        else:
            fonts.draw(screen, "等待房主开始下一局…", 24, theme.TEXT_LIGHT, center=(theme.W // 2, panel.y + 220))
            app.add_button("leave_game", pygame.Rect(theme.W // 2 - 95, panel.y + 272, 190, 52), "离开房间", "danger", True, 26)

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
