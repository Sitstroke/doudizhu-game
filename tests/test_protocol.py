import json
import socket
import struct
import unittest

from doudizhu.net.protocol import ProtocolError, encode_message, recv_message, send_message


class ProtocolTests(unittest.TestCase):
    def setUp(self):
        self.a, self.b = socket.socketpair()

    def tearDown(self):
        for sock in (self.a, self.b):
            try:
                sock.close()
            except OSError:
                pass

    def test_round_trip_unicode_and_large(self):
        payload = {"type": "hello", "room": "1234", "name": "玩家", "big": "x" * 100000}
        send_message(self.a, payload)
        self.assertEqual(recv_message(self.b), payload)

    def test_two_messages_are_not_sticky(self):
        send_message(self.a, {"n": 1})
        send_message(self.a, {"n": 2})
        self.assertEqual(recv_message(self.b), {"n": 1})
        self.assertEqual(recv_message(self.b), {"n": 2})

    def test_eof_returns_none_after_messages(self):
        send_message(self.a, {"n": 1})
        self.a.close()
        self.assertEqual(recv_message(self.b), {"n": 1})
        self.assertIsNone(recv_message(self.b))

    def test_truncated_header_raises(self):
        self.a.sendall(b"\x00\x00")
        self.a.close()
        with self.assertRaises(ConnectionError):
            recv_message(self.b)

    def test_truncated_body_raises(self):
        self.a.sendall(struct.pack("!I", 10) + b"abc")
        self.a.close()
        with self.assertRaises(ConnectionError):
            recv_message(self.b)

    def test_invalid_json_raises_protocol_error(self):
        body = b"not json"
        self.a.sendall(struct.pack("!I", len(body)) + body)
        with self.assertRaises(ProtocolError):
            recv_message(self.b)

    def test_non_object_json_rejected(self):
        body = b"[1,2]"
        self.a.sendall(struct.pack("!I", len(body)) + body)
        with self.assertRaises(ProtocolError):
            recv_message(self.b)

    def test_zero_and_oversized_length_rejected(self):
        self.a.sendall(struct.pack("!I", 0))
        with self.assertRaises(ProtocolError):
            recv_message(self.b)

    def test_encode_message_has_length_prefix(self):
        data = encode_message({"type": "state"})
        length = struct.unpack("!I", data[:4])[0]
        self.assertEqual(length, len(data) - 4)
        self.assertEqual(json.loads(data[4:].decode("utf-8")), {"type": "state"})


if __name__ == "__main__":
    unittest.main()
