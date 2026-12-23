"""带长度前缀的 JSON 消息协议。

帧格式：4 字节大端长度 + UTF-8 JSON。保证一次 recv 不会把两条消息粘在一起，
也不会在消息中间被截断（旧版直接 socket.send(json) + recv(1024) 会丢消息）。
"""
from __future__ import annotations

import json
import struct
from typing import Any, Dict, Optional

MAX_MESSAGE_BYTES = 512 * 1024


class ProtocolError(Exception):
    """收到无法解析或不合法的消息。"""


def encode_message(payload: Dict[str, Any]) -> bytes:
    body = json.dumps(payload, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    if len(body) > MAX_MESSAGE_BYTES:
        raise ProtocolError("消息过大")
    return struct.pack("!I", len(body)) + body


def send_message(sock, payload: Dict[str, Any]) -> None:
    sock.sendall(encode_message(payload))


def _recv_exact(sock, count: int) -> Optional[bytes]:
    chunks = bytearray()
    while len(chunks) < count:
        chunk = sock.recv(count - len(chunks))
        if not chunk:
            if not chunks:
                return None
            raise ConnectionError("连接中断，消息不完整")
        chunks.extend(chunk)
    return bytes(chunks)


def recv_message(sock) -> Optional[Dict[str, Any]]:
    """读取一条消息；对端正常关闭连接返回 None。"""
    header = _recv_exact(sock, 4)
    if header is None:
        return None
    (length,) = struct.unpack("!I", header)
    if length == 0 or length > MAX_MESSAGE_BYTES:
        raise ProtocolError("非法的消息长度")
    body = _recv_exact(sock, length)
    if body is None:
        raise ConnectionError("连接中断，消息不完整")
    try:
        payload = json.loads(body.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise ProtocolError("消息不是合法的 JSON") from exc
    if not isinstance(payload, dict):
        raise ProtocolError("消息必须是 JSON 对象")
    return payload
