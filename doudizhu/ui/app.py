"""应用主循环：界面状态机、离线对局 AI 调度与网络事件处理。"""
from __future__ import annotations

import queue
import socket
import time
from typing import Dict, List, Optional, Tuple

import pygame

from .. import ai, config
from ..cards import Card, card_to_data
from ..game import Game, Phase, Player
from ..net.client import GameClient
from ..net.server import GameServer
from . import admin_view, menus, theme
from .game_view import GameView
from .widgets import TextInput, draw_button, draw_input as draw_input_widget

SCREEN_MENU = "menu"
SCREEN_JOIN = "join"
SCREEN_ROOM = "room"
SCREEN_GAME = "game"


def local_ip() -> str:
    try:
        probe = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        probe.settimeout(0.2)
        probe.connect(("8.8.8.8", 80))
        address = probe.getsockname()[0]
        probe.close()
        return address
    except OSError:
        return "127.0.0.1"


class GameApp:
    def __init__(self) -> None:
        pygame.init()
        self.screen = pygame.display.set_mode((theme.W, theme.H))
        pygame.display.set_caption("斗地主")
        self.clock = pygame.time.Clock()
        self.fonts = theme.Fonts()
        self.running = True

        self.screen_name = SCREEN_MENU
        self.mode = "offline"  # offline | host | client
        self.game = Game()
        self.seat = 0
        self.selected: List[Card] = []

        # 每帧重建的控件
        self.buttons: Dict[str, Tuple[pygame.Rect, bool]] = {}
        self.button_order: List[str] = []
        self.input_rects: Dict[str, pygame.Rect] = {}
        self.focus_key: Optional[str] = None
        self.inputs: Dict[str, TextInput] = {
            "join_ip": TextInput("join_ip", "127.0.0.1", max_len=64, placeholder="例如 192.168.1.10"),
            "join_port": TextInput("join_port", "5000", max_len=5, digits_only=True),
            "join_room": TextInput("join_room", "", max_len=4, digits_only=True, placeholder="4 位数字"),
            "join_name": TextInput("join_name", "玩家", max_len=12),
            "admin_user": TextInput("admin_user", "", max_len=20, placeholder="用户名"),
            "admin_pass": TextInput("admin_pass", "", max_len=32, password=True, placeholder="密码"),
        }

        # 消息与提示
        self.error = ""
        self.flash_msg = ""
        self.flash_until = 0.0

        # 离线 AI 节奏
        self.ai_timer = 0.0
        self.ai_interval = 0.55

        # 网络
        self.queue: "queue.Queue[Tuple[str, object]]" = queue.Queue()
        self.server: Optional[GameServer] = None
        self.client: Optional[GameClient] = None
        self.room: dict = {"room": "", "seats": []}
        self.host_ip = "127.0.0.1"

        # 管理员/调试模式
        self.admin_mode = False
        self.show_admin_login = False
        self.admin_error = ""
        self.show_card_pick = False
        self.admin_picked: List[Card] = []

        self.game_view = GameView(self)

    # ------------------------------------------------------------------ 控件注册/绘制
    def add_button(self, key: str, rect, label: str, style: str = "primary", enabled: bool = True, font_size: int = 28) -> None:
        rect = pygame.Rect(rect)
        hovered = rect.collidepoint(pygame.mouse.get_pos())
        draw_button(self.screen, self.fonts, rect, label, style, enabled, hovered, font_size)
        self.buttons[key] = (rect, enabled)
        self.button_order.append(key)

    def draw_input(self, key: str, rect) -> None:
        widget = self.inputs[key]
        widget.rect = draw_input_widget(
            self.screen, self.fonts, widget, self.focus_key == key, pygame.Rect(rect)
        )
        self.input_rects[key] = widget.rect

    def admin_available(self) -> bool:
        return self.mode == "offline"

    def flash(self, message: str, duration: float = 2.0) -> None:
        self.flash_msg = message
        self.flash_until = time.time() + duration

    # ------------------------------------------------------------------ 事件
    def handle_event(self, event: pygame.event.Event) -> None:
        if event.type == pygame.QUIT:
            self.running = False
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            self.handle_click(event.pos)
        elif event.type == pygame.KEYDOWN:
            self.handle_key(event)

    def handle_click(self, pos) -> None:
        if self.show_admin_login:
            admin_view.click_login(self, pos)
            return
        if self.show_card_pick:
            admin_view.click_picker(self, pos)
            return

        for key in reversed(self.button_order):
            button = self.buttons.get(key)
            if button is None:
                continue
            rect, enabled = button
            if rect.collidepoint(pos):
                if enabled:
                    self.on_button(key)
                return

        for key, rect in self.input_rects.items():
            if rect.collidepoint(pos):
                self.focus_key = key
                return

        if self.screen_name == SCREEN_GAME:
            self.game_view.handle_card_click(pos)

    def handle_key(self, event: pygame.event.Event) -> None:
        if self.show_admin_login:
            self._admin_login_key(event)
            return
        if self.show_card_pick:
            return
        if event.key == pygame.K_ESCAPE:
            if self.screen_name == SCREEN_JOIN:
                self.error = ""
                self.focus_key = None
                self.screen_name = SCREEN_MENU
            elif self.screen_name == SCREEN_ROOM:
                self.on_button("room_back" if self.mode == "host" else "room_leave")
            return
        if self.screen_name == SCREEN_JOIN:
            self._join_key(event)

    def _join_key(self, event: pygame.event.Event) -> None:
        order = ["join_ip", "join_port", "join_room", "join_name"]
        if event.key == pygame.K_BACKSPACE:
            self._backspace_focused()
        elif event.key in (pygame.K_TAB, pygame.K_DOWN, pygame.K_UP):
            index = order.index(self.focus_key) if self.focus_key in order else -1
            step = -1 if event.key == pygame.K_UP else 1
            self.focus_key = order[(index + step) % len(order)]
        elif event.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
            self.on_button("join_connect")
        elif event.unicode:
            widget = self.inputs.get(self.focus_key or "")
            if widget is not None:
                widget.type_char(event.unicode)

    def _admin_login_key(self, event: pygame.event.Event) -> None:
        if event.key == pygame.K_ESCAPE:
            self.show_admin_login = False
            self.admin_error = ""
            self.focus_key = None
        elif event.key == pygame.K_BACKSPACE:
            self._backspace_focused()
        elif event.key == pygame.K_TAB:
            self.focus_key = "admin_pass" if self.focus_key == "admin_user" else "admin_user"
        elif event.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
            self.on_button("admin_login_submit")
        elif event.unicode:
            widget = self.inputs.get(self.focus_key or "")
            if widget is not None:
                widget.type_char(event.unicode)

    def _backspace_focused(self) -> None:
        widget = self.inputs.get(self.focus_key or "")
        if widget is not None:
            widget.backspace()

    # ------------------------------------------------------------------ 按钮分发
    def on_button(self, key: str) -> None:
        handlers = {
            "menu_offline": self.start_offline,
            "menu_host": self.start_hosting,
            "menu_join": self.open_join,
            "menu_quit": self.quit_game,
            "join_back": self.back_to_menu,
            "join_connect": self.connect_to_room,
            "room_start": self.start_online_round,
            "room_back": self.leave_room,
            "room_leave": self.leave_room,
            "game_start": self.start_offline_round,
            "bid_yes": lambda: self.submit_action("bid", True),
            "bid_no": lambda: self.submit_action("bid", False),
            "play": lambda: self.submit_action("play"),
            "pass": lambda: self.submit_action("pass"),
            "hint": self.give_hint,
            "restart": self.restart_round,
            "leave_game": self.leave_game,
            "admin_open": self.open_admin_login,
            "admin_login_submit": self.submit_admin_login,
            "admin_login_cancel": self.close_admin_login,
            "admin_pick_open": self.open_card_pick,
            "admin_pick_confirm": self.confirm_card_pick,
            "admin_pick_cancel": self.cancel_card_pick,
        }
        handler = handlers.get(key)
        if handler is not None:
            handler()

    def quit_game(self) -> None:
        self.running = False

    # ------------------------------------------------------------------ 离线流程
    def start_offline(self) -> None:
        self.cleanup_network()
        self.mode = "offline"
        self.seat = 0
        self.game = Game()
        self.game.reset()
        self.selected = []
        self.admin_mode = False
        self.show_admin_login = False
        self.show_card_pick = False
        self.error = ""
        self.focus_key = None
        self.ai_timer = self.ai_interval
        self.screen_name = SCREEN_GAME

    def start_offline_round(self) -> None:
        forced = self.admin_picked if (self.admin_mode and self.admin_picked) else None
        self.game.start_round(forced_hand=forced)
        self.selected = []
        self.ai_timer = self.ai_interval
        self.flash_msg = ""

    # ------------------------------------------------------------------ 联机流程
    def start_hosting(self) -> None:
        self.cleanup_network()
        self.error = ""
        players = [
            Player(0, "房主", False),
            Player(1, "玩家2", False),
            Player(2, "玩家3", False),
        ]
        game = Game(players=players)
        server = GameServer(game, host="0.0.0.0", port=config.DEFAULT_PORT, host_name="房主")
        server.on_state = lambda state: self.queue.put(("state", state))
        server.on_room = lambda room: self.queue.put(("room", room))
        try:
            server.start()
        except OSError as exc:
            self.error = f"启动房间失败：{exc}"
            return
        self.server = server
        self.client = None
        self.mode = "host"
        self.seat = 0
        self.game = Game.from_dict(server.snapshot())
        self.room = server.room_info()
        self.host_ip = local_ip()
        self.selected = []
        self.admin_mode = False
        self.show_admin_login = False
        self.show_card_pick = False
        self.ai_timer = self.ai_interval
        self.screen_name = SCREEN_ROOM

    def open_join(self) -> None:
        self.error = ""
        self.focus_key = "join_ip"
        self.screen_name = SCREEN_JOIN

    def connect_to_room(self) -> None:
        ip = self.inputs["join_ip"].value.strip()
        port_text = self.inputs["join_port"].value.strip()
        room_code = self.inputs["join_room"].value.strip()
        name = self.inputs["join_name"].value.strip() or "玩家"
        if not ip:
            self.error = "请输入房主 IP"
            return
        if not (port_text.isdigit() and 1 <= int(port_text) <= 65535):
            self.error = "请输入正确的端口 (1-65535)"
            return
        if not (len(room_code) == 4 and room_code.isdigit()):
            self.error = "请输入 4 位房间号"
            return

        self.cleanup_network()
        client = GameClient(self._client_message)
        try:
            client.connect(ip, int(port_text), room_code, name, timeout=4.0)
        except Exception as exc:  # 连接失败的提示直接展示
            self.error = str(exc) or "连接失败"
            return
        self.client = client
        self.mode = "client"
        self.seat = client.seat if client.seat is not None else 1
        self.game = Game()
        self.room = {"room": room_code, "seats": []}
        self.selected = []
        self.admin_mode = False
        self.error = ""
        self.focus_key = None
        self.screen_name = SCREEN_ROOM

    def start_online_round(self) -> None:
        if self.mode != "host" or self.server is None:
            return
        if not self.server.start_round():
            self.error = "等待两名玩家加入后再开始"

    def leave_room(self) -> None:
        self.cleanup_network()
        self.back_to_menu()

    def back_to_menu(self) -> None:
        self.mode = "offline"
        self.seat = 0
        self.game = Game()
        self.room = {"room": "", "seats": []}
        self.selected = []
        self.error = ""
        self.focus_key = None
        self.screen_name = SCREEN_MENU

    def leave_game(self) -> None:
        self.cleanup_network()
        self.show_admin_login = False
        self.show_card_pick = False
        self.admin_mode = False
        self.back_to_menu()

    def cleanup_network(self) -> None:
        if self.server is not None:
            server = self.server
            self.server = None
            try:
                server.stop()
            except Exception:
                pass
        if self.client is not None:
            client = self.client
            self.client = None
            try:
                client.close()
            except Exception:
                pass
        while True:
            try:
                self.queue.get_nowait()
            except queue.Empty:
                break

    def _client_message(self, message: dict) -> None:
        """GameClient 后台线程回调：转成队列事件交给界面线程。"""
        msg_type = message.get("type")
        if msg_type == "room":
            self.queue.put(("room", message))
        elif msg_type == "state":
            self.queue.put(("state", message.get("state")))
        elif msg_type == "error":
            self.queue.put(("error", message.get("message") or "发生错误"))
        elif msg_type == "closed":
            self.queue.put(("closed", None))

    # ------------------------------------------------------------------ 动作
    def submit_action(self, kind: str, want: Optional[bool] = None) -> None:
        game = self.game
        seat = self.seat

        if self.mode == "offline":
            self._submit_local(game, seat, kind, want)
        elif self.mode == "host":
            if self.server is None:
                return
            if kind == "bid":
                ok = self.server.submit_action(0, "bid", bool(want))
            elif kind == "play":
                cards = list(self.selected)
                error = game.validate_play(seat, cards)
                if error:
                    self.flash(error)
                    return
                ok = self.server.submit_action(0, "play", cards)
                if ok:
                    self.selected = []
            else:
                ok = self.server.submit_action(0, "pass")
            if not ok:
                self.flash("操作未被接受，请稍候再试")
            self.ai_timer = self.ai_interval
        else:
            if self.client is None:
                self.flash("连接已断开")
                return
            if kind == "bid":
                if not self.client.send_action("bid", want=bool(want)):
                    self.flash("发送失败，连接可能已断开")
            elif kind == "play":
                cards = list(self.selected)
                error = game.validate_play(seat, cards)
                if error:
                    self.flash(error)
                    return
                if self.client.send_action("play", cards=[card_to_data(card) for card in cards]):
                    self.selected = []
                else:
                    self.flash("发送失败，连接可能已断开")
            else:
                if self.client.send_action("pass"):
                    self.selected = []
                else:
                    self.flash("发送失败，连接可能已断开")

    def _submit_local(self, game: Game, seat: int, kind: str, want: Optional[bool]) -> None:
        if kind == "bid":
            if not game.bid(seat, bool(want)):
                self.flash("现在不能叫地主")
        elif kind == "play":
            cards = list(self.selected)
            error = game.validate_play(seat, cards)
            if error:
                self.flash(error)
                return
            if game.play(seat, cards):
                self.selected = []
        elif kind == "pass":
            if game.last_play and game.play(seat, []):
                self.selected = []
        self.ai_timer = self.ai_interval
        self._prune_selection()

    def _prune_selection(self) -> None:
        hand = self.game.players[self.seat].hand
        self.selected = [card for card in self.selected if card in hand]

    def give_hint(self) -> None:
        game = self.game
        seat = self.seat
        if game.phase is not Phase.PLAYING or game.current_player_index != seat:
            return
        hand = game.players[seat].hand
        if not game.last_play or game.last_play_player == seat:
            cards = ai.find_lead(hand)
        else:
            cards = ai.find_beating(hand, game.last_combo)
        if cards:
            self.selected = list(cards)
        else:
            self.flash("没有能压过的牌，建议不出")

    def restart_round(self) -> None:
        if self.mode == "offline":
            self.start_offline_round()
        elif self.mode == "host" and self.server is not None:
            if not self.server.start_round():
                self.flash("有玩家未连接，暂时不能开始下一局")
        else:
            self.flash("等待房主开始下一局…")

    # ------------------------------------------------------------------ 管理员/调试
    def open_admin_login(self) -> None:
        self.show_admin_login = True
        self.admin_error = ""
        self.focus_key = "admin_user"
        self.inputs["admin_user"].value = ""
        self.inputs["admin_pass"].value = ""

    def close_admin_login(self) -> None:
        self.show_admin_login = False
        self.admin_error = ""
        self.focus_key = None

    def submit_admin_login(self) -> None:
        ok, message = config.check_admin(
            self.inputs["admin_user"].value, self.inputs["admin_pass"].value
        )
        if ok:
            self.admin_mode = True
            self.show_admin_login = False
            self.admin_error = ""
            self.focus_key = None
        else:
            self.admin_error = message

    def open_card_pick(self) -> None:
        self.show_card_pick = True
        self.focus_key = None

    def confirm_card_pick(self) -> None:
        self.show_card_pick = False

    def cancel_card_pick(self) -> None:
        self.show_card_pick = False
        self.admin_picked = []

    # ------------------------------------------------------------------ 每帧更新
    def update(self, dt: float) -> None:
        self.drain_network()
        if self.flash_msg and time.time() > self.flash_until:
            self.flash_msg = ""
        if self.screen_name != SCREEN_GAME:
            return

        game = self.game
        if self.mode == "offline":
            if game.phase in (Phase.BIDDING, Phase.PLAYING) and game.current_player_index != self.seat:
                self.ai_timer -= dt
                if self.ai_timer <= 0:
                    self.ai_timer = self.ai_interval
                    seat = game.current_player_index
                    if game.phase is Phase.BIDDING:
                        want = ai.should_bid(game.players[seat].hand, game.rng)
                        game.bid(seat, want)
                    else:
                        cards = ai.choose_play(game, seat)
                        game.play(seat, cards)
                    self._prune_selection()
            else:
                self.ai_timer = self.ai_interval
        elif self.mode == "host":
            current = game.current_player_index
            if (
                self.server is not None
                and game.phase in (Phase.BIDDING, Phase.PLAYING)
                and current != 0
                and not self.server.is_connected(current)
            ):
                self.ai_timer -= dt
                if self.ai_timer <= 0:
                    self.ai_timer = self.ai_interval
                    self.server.ai_move(current)
            else:
                self.ai_timer = self.ai_interval

    def drain_network(self) -> None:
        while True:
            try:
                kind, payload = self.queue.get_nowait()
            except queue.Empty:
                break
            if kind == "state" and self.mode in ("host", "client"):
                try:
                    game = Game.from_dict(payload)
                except Exception:
                    continue
                self.game = game
                if self.screen_name in (SCREEN_ROOM, SCREEN_JOIN) and game.phase is not Phase.WAITING:
                    self.screen_name = SCREEN_GAME
                self._prune_selection()
            elif kind == "room" and self.mode in ("host", "client"):
                self.room = payload
            elif kind == "error":
                self.flash(str(payload))
            elif kind == "closed" and self.mode == "client" and self.screen_name != SCREEN_MENU:
                self.client = None
                self.mode = "offline"
                self.screen_name = SCREEN_MENU
                self.game = Game()
                self.room = {"room": "", "seats": []}
                self.selected = []
                self.error = "与服务器的连接已断开"

    # ------------------------------------------------------------------ 绘制
    def draw(self) -> None:
        self.buttons = {}
        self.button_order = []
        self.input_rects = {}
        if self.screen_name == SCREEN_MENU:
            menus.draw_menu(self)
        elif self.screen_name == SCREEN_JOIN:
            menus.draw_join(self)
        elif self.screen_name == SCREEN_ROOM:
            menus.draw_room(self)
        else:
            self.game_view.draw()
        if self.show_admin_login:
            admin_view.draw_login(self)
        elif self.show_card_pick:
            admin_view.draw_picker(self)
        self._draw_flash()

    def _draw_flash(self) -> None:
        if not self.flash_msg or time.time() > self.flash_until:
            return
        image = self.fonts.get(24).render(self.flash_msg, True, (255, 255, 255))
        rect = image.get_rect(center=(theme.W // 2, 560))
        background = rect.inflate(44, 22)
        overlay = pygame.Surface((background.width, background.height), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 175))
        self.screen.blit(overlay, background.topleft)
        self.screen.blit(image, rect)

    # ------------------------------------------------------------------ 主循环
    def run(self) -> None:
        try:
            while self.running:
                dt = self.clock.tick(60) / 1000.0
                for event in pygame.event.get():
                    self.handle_event(event)
                self.update(dt)
                self.draw()
                pygame.display.flip()
        finally:
            self.shutdown()

    def shutdown(self) -> None:
        self.cleanup_network()
        pygame.quit()
