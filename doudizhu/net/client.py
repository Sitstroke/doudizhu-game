"""联机客户端：连接房主服务器，接收状态快照并提交动作。"""
from __future__ import annotations

import socket
import threading
from typing import Callable, Optional

from .protocol import ProtocolError, recv_message, send_message


class GameClient:
    def __init__(self, on_message: Callable[[dict], None]):
        self.on_message = on_message
        self.seat: Optional[int] = None
        self.room: Optional[str] = None
        self.name: Optional[str] = None
        self._sock: Optional[socket.socket] = None
        self._send_lock = threading.Lock()
        self._reader: Optional[threading.Thread] = None
        self._closed = True

    @property
    def connected(self) -> bool:
        return self._sock is not None and not self._closed

    def connect(self, host: str, port: int, room: str, name: str, timeout: float = 5.0) -> None:
        """连接并完成握手；失败抛出异常（上层显示错误信息）。"""
        sock = socket.create_connection((host, port), timeout=timeout)
        try:
            sock.settimeout(timeout)
            send_message(sock, {"type": "hello", "room": str(room), "name": name})
            first = recv_message(sock)
            if first is None:
                raise ConnectionError("服务器没有响应")
            if first.get("type") == "error":
                raise ConnectionError(first.get("message") or "加入房间失败")
            if first.get("type") != "welcome":
                raise ProtocolError("服务器响应异常")
            self.seat = int(first["seat"])
            self.room = first.get("room")
            self.name = first.get("name", name)
        except Exception:
            try:
                sock.close()
            except OSError:
                pass
            raise

        self._sock = sock
        self._closed = False
        sock.settimeout(None)
        self._reader = threading.Thread(target=self._read_loop, name="doudizhu-client-reader", daemon=True)
        self._reader.start()

    def _read_loop(self) -> None:
        sock = self._sock
        try:
            while True:
                message = recv_message(sock)
                if message is None:
                    break
                self.on_message(message)
        except (ProtocolError, ConnectionError, OSError):
            pass
        finally:
            self._closed = True
            try:
                self.on_message({"type": "closed"})
            except Exception:
                pass

    def send_action(self, kind: str, **kwargs) -> bool:
        if not self.connected:
            return False
        payload = {"type": "action", "kind": kind}
        payload.update(kwargs)
        try:
            with self._send_lock:
                send_message(self._sock, payload)
            return True
        except OSError:
            return False

    def close(self) -> None:
        self._closed = True
        sock = self._sock
        self._sock = None
        if sock is not None:
            try:
                sock.close()
            except OSError:
                pass
