"""房间服务器：房主本机运行，维护权威对局并广播状态快照。

座位 0 是房主（由本机 UI 直接提交动作），座位 1、2 是远程客户端。
所有动作都经过 Game 校验，客户端只负责渲染和请求。
"""
from __future__ import annotations

import random
import socket
import threading
from typing import Callable, Dict, List, Optional

from .. import ai
from ..cards import Card, parse_cards
from ..game import Game, Phase
from .protocol import ProtocolError, recv_message, send_message

HELLO_TIMEOUT = 10.0


def _close_quiet(sock) -> None:
    if sock is None:
        return
    try:
        sock.close()
    except OSError:
        pass


class GameServer:
    def __init__(
        self,
        game: Game,
        host: str = "0.0.0.0",
        port: int = 5000,
        room_code: Optional[str] = None,
        host_name: str = "房主",
    ):
        self.game = game
        self.room_code = room_code or f"{random.randint(1000, 9999):04d}"
        self._host = host
        self._port = port
        self._sock: Optional[socket.socket] = None
        self._thread: Optional[threading.Thread] = None
        self._running = False
        self._lock = threading.RLock()
        self._clients: Dict[int, socket.socket] = {}
        self._names: Dict[int, Optional[str]] = {0: host_name, 1: None, 2: None}
        self.on_state: Optional[Callable[[dict], None]] = None
        self.on_room: Optional[Callable[[dict], None]] = None

        self.game.players[0].name = host_name
        self.game.players[0].is_ai = False
        for seat in (1, 2):
            self.game.players[seat].name = f"玩家{seat + 1}"
            self.game.players[seat].is_ai = False

    # ------------------------------------------------------------------ 生命周期
    @property
    def port(self) -> int:
        if self._sock is not None:
            try:
                return self._sock.getsockname()[1]
            except OSError:
                pass
        return self._port

    @property
    def running(self) -> bool:
        return self._running

    def start(self) -> None:
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        try:
            sock.bind((self._host, self._port))
            sock.listen(4)
        except OSError:
            _close_quiet(sock)
            raise
        sock.settimeout(0.5)
        self._sock = sock
        self._running = True
        self._thread = threading.Thread(target=self._accept_loop, name="doudizhu-server", daemon=True)
        self._thread.start()

    def stop(self) -> None:
        self._running = False
        with self._lock:
            clients = list(self._clients.values())
            self._clients.clear()
        for conn in clients:
            _close_quiet(conn)
        listener = self._sock
        self._sock = None
        _close_quiet(listener)
        if self._thread is not None and self._thread.is_alive() and threading.current_thread() is not self._thread:
            self._thread.join(timeout=1.5)

    # ------------------------------------------------------------------ 对外（房主 UI / 测试）
    def all_connected(self) -> bool:
        with self._lock:
            return all(seat in self._clients for seat in (1, 2))

    def is_connected(self, seat: int) -> bool:
        if seat == 0:
            return True
        with self._lock:
            return seat in self._clients

    def snapshot(self) -> dict:
        with self._lock:
            return self.game.to_dict()

    def room_info(self) -> dict:
        with self._lock:
            return self._room_payload()

    def submit_action(self, seat: int, kind: str, payload=None) -> bool:
        """提交一次动作；成功则广播新状态。"""
        with self._lock:
            if kind == "bid":
                ok = self.game.bid(seat, bool(payload))
            elif kind == "pass":
                ok = self.game.play(seat, [])
            elif kind == "play":
                ok = self.game.play(seat, list(payload or []))
            else:
                ok = False
            if ok:
                self._broadcast_state_locked()
            return ok

    def start_round(self) -> bool:
        with self._lock:
            if not self.all_connected():
                return False
            self.game.start_round()
            self._broadcast_state_locked()
            return True

    def ai_move(self, seat: int) -> bool:
        """替掉线/未连接的非房主座位走一步（房主 UI 在超时后调用）。"""
        with self._lock:
            if seat == 0 or seat in self._clients:
                return False
            if self.game.phase is Phase.BIDDING and self.game.current_player_index == seat:
                hand = self.game.players[seat].hand
                return self.submit_action(seat, "bid", ai.should_bid(hand, self.game.rng))
            if self.game.phase is Phase.PLAYING and self.game.current_player_index == seat:
                cards = ai.choose_play(self.game, seat)
                return self.submit_action(seat, "play" if cards else "pass", cards)
            return False

    # ------------------------------------------------------------------ 监听
    def _accept_loop(self) -> None:
        while self._running and self._sock is not None:
            try:
                conn, _addr = self._sock.accept()
            except socket.timeout:
                continue
            except OSError:
                break
            threading.Thread(target=self._serve, args=(conn,), name="doudizhu-client", daemon=True).start()

    def _serve(self, conn: socket.socket) -> None:
        seat: Optional[int] = None
        try:
            conn.settimeout(HELLO_TIMEOUT)
            hello = recv_message(conn)
            if not isinstance(hello, dict) or hello.get("type") != "hello":
                raise ProtocolError("缺少握手")
            if str(hello.get("room", "")).strip() != self.room_code:
                send_message(conn, {"type": "error", "message": "房间号错误"})
                return
            name = str(hello.get("name", "")).strip()[:12] or "玩家"

            with self._lock:
                seat = self._next_seat_locked()
                if seat is None:
                    send_message(conn, {"type": "error", "message": "房间已满"})
                    return
                self._clients[seat] = conn
                self._names[seat] = name
                self.game.players[seat].name = name
                send_message(
                    conn,
                    {"type": "welcome", "seat": seat, "room": self.room_code, "name": name},
                )
                self._broadcast_room_locked()
                if self.game.phase is not Phase.WAITING:
                    send_message(conn, {"type": "state", "state": self.game.to_dict()})

            conn.settimeout(None)
            while self._running:
                message = recv_message(conn)
                if message is None:
                    break
                self._handle_client_message(seat, message)
        except (ProtocolError, ConnectionError, OSError, socket.timeout):
            pass
        finally:
            if seat is not None:
                self._disconnect(seat, conn)
            else:
                _close_quiet(conn)

    def _handle_client_message(self, seat: int, message: dict) -> None:
        if message.get("type") != "action":
            return
        kind = message.get("kind")
        if kind == "bid":
            self.submit_action(seat, "bid", bool(message.get("want")))
        elif kind == "pass":
            self.submit_action(seat, "pass")
        elif kind == "play":
            try:
                cards: List[Card] = parse_cards(message.get("cards", []))
            except ValueError:
                return
            self.submit_action(seat, "play", cards)

    def _next_seat_locked(self) -> Optional[int]:
        for seat in (1, 2):
            if seat not in self._clients:
                return seat
        return None

    def _disconnect(self, seat: int, conn: socket.socket) -> None:
        removed = False
        with self._lock:
            if self._clients.get(seat) is conn:
                self._clients.pop(seat, None)
                self._names[seat] = None
                self.game.players[seat].name = f"玩家{seat + 1}"
                removed = True
        _close_quiet(conn)
        if removed:
            with self._lock:
                self._broadcast_room_locked()
                if self.game.phase is not Phase.WAITING:
                    self._broadcast_state_locked()

    # ------------------------------------------------------------------ 广播
    def _room_payload(self) -> dict:
        seats = []
        for seat in (0, 1, 2):
            seats.append(
                {
                    "seat": seat,
                    "name": self._names[seat] or f"玩家{seat + 1}",
                    "connected": seat == 0 or seat in self._clients,
                }
            )
        return {"type": "room", "room": self.room_code, "seats": seats}

    def _send_all_locked(self, payload: dict) -> None:
        for conn in list(self._clients.values()):
            try:
                send_message(conn, payload)
            except OSError:
                # 发送失败交给该连接的接收线程收尾
                pass

    def _broadcast_room_locked(self) -> None:
        payload = self._room_payload()
        self._send_all_locked(payload)
        if self.on_room is not None:
            self.on_room(payload)

    def _broadcast_state_locked(self) -> None:
        payload = {"type": "state", "state": self.game.to_dict()}
        self._send_all_locked(payload)
        if self.on_state is not None:
            self.on_state(payload["state"])
