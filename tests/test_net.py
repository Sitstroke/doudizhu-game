import queue
import random
import time
import unittest

from doudizhu import ai
from doudizhu.cards import cards_to_data
from doudizhu.game import Game, Phase
from doudizhu.net.client import GameClient
from doudizhu.net.server import GameServer


def wait_until(predicate, timeout=5.0):
    deadline = time.time() + timeout
    while time.time() < deadline:
        if predicate():
            return True
        time.sleep(0.01)
    return predicate()


class NetworkTests(unittest.TestCase):
    def setUp(self):
        self.game = Game()
        self.host_states = []
        self.host_rooms = []
        self.server = GameServer(self.game, host="127.0.0.1", port=0, room_code="4321", host_name="房主")
        self.server.on_state = self.host_states.append
        self.server.on_room = self.host_rooms.append
        self.server.start()
        self.port = self.server.port
        self.clients = []
        self.queues = []

    def tearDown(self):
        for client in self.clients:
            client.close()
        self.server.stop()

    def connect_client(self, name, room="4321"):
        messages = queue.Queue()
        client = GameClient(messages.put)
        client.connect("127.0.0.1", self.port, room, name, timeout=3.0)
        self.clients.append(client)
        self.queues.append(messages)
        return client, messages

    def wait_for_message(self, messages, msg_type, timeout=5.0):
        collected = []
        deadline = time.time() + timeout
        while time.time() < deadline:
            try:
                message = messages.get(timeout=0.05)
            except queue.Empty:
                continue
            collected.append(message)
            if message.get("type") == msg_type:
                return message
        self.fail(f"没有等到 {msg_type} 消息，收到: {collected}")

    def test_wrong_room_rejected(self):
        client = GameClient(lambda msg: None)
        with self.assertRaises(ConnectionError) as ctx:
            client.connect("127.0.0.1", self.port, "0000", "闯入者", timeout=2.0)
        self.assertIn("房间号", str(ctx.exception))

    def test_connect_and_room_info(self):
        c1, _ = self.connect_client("小明")
        c2, _ = self.connect_client("小红")
        self.assertIsNotNone(c1.seat)
        self.assertNotEqual(c1.seat, c2.seat)
        self.assertIn(c1.seat, (1, 2))
        self.assertIn(c2.seat, (1, 2))
        self.assertTrue(wait_until(lambda: self.server.all_connected()))
        info = self.server.room_info()
        names = {seat["seat"]: seat["name"] for seat in info["seats"]}
        self.assertEqual(names[0], "房主")
        self.assertEqual({names[c1.seat], names[c2.seat]}, {"小明", "小红"})
        self.assertTrue(all(seat["connected"] for seat in info["seats"]))

    def test_full_game_over_network(self):
        c1, q1 = self.connect_client("小明")
        c2, q2 = self.connect_client("小红")
        self.assertTrue(wait_until(lambda: self.server.all_connected()))
        seat_clients = {c1.seat: (c1, q1), c2.seat: (c2, q2)}

        self.assertTrue(self.server.start_round())
        self.assertTrue(wait_until(lambda: len(self.host_states) > 0))
        first_state = self.host_states[-1]
        self.assertEqual(first_state["phase"], "BIDDING")
        for seat in (0, 1, 2):
            self.assertEqual(len(first_state["players"][seat]["hand"]), 17)

        # 垃圾数据不应让服务器崩溃
        c1.send_action("play", cards=[["x", "y", 99]])
        time.sleep(0.1)
        self.assertEqual(len(self.host_states), 1)

        steps = 0
        while steps < 600:
            steps += 1
            snapshot = self.server.snapshot()
            phase = snapshot["phase"]
            if phase == "FINISHED":
                break
            view = Game.from_dict(snapshot)
            current = view.current_player_index
            before = len(self.host_states)

            if phase == "BIDDING":
                want = ai.should_bid(view.players[current].hand, random.Random(steps))
                if current == 0:
                    self.server.submit_action(0, "bid", want)
                else:
                    seat_clients[current][0].send_action("bid", want=want)
            else:
                move = ai.choose_play(view, current)
                if current == 0:
                    self.server.submit_action(0, "play" if move else "pass", move)
                else:
                    if move:
                        seat_clients[current][0].send_action("play", cards=cards_to_data(move))
                    else:
                        seat_clients[current][0].send_action("pass")

            self.assertTrue(
                wait_until(lambda: len(self.host_states) > before),
                f"第 {steps} 步没有收到新状态: phase={phase} current={current}",
            )

        self.assertEqual(self.server.snapshot()["phase"], "FINISHED", f"steps={steps}")
        self.assertIn(self.server.snapshot()["winner"], ("landlord", "farmer"))

        # 两个客户端最终也收到了结束状态（网络广播比房主回调稍晚，稍等片刻）
        for queue_ in (q1, q2):
            final_state = None
            deadline = time.time() + 3.0
            while time.time() < deadline:
                try:
                    message = queue_.get(timeout=0.05)
                except queue.Empty:
                    continue
                if message.get("type") == "state":
                    final_state = message["state"]
                    if final_state.get("phase") == "FINISHED":
                        break
            self.assertIsNotNone(final_state)
            self.assertEqual(final_state.get("phase"), "FINISHED")

    def test_disconnect_and_ai_takeover(self):
        c1, _ = self.connect_client("掉线玩家")
        c2, q2 = self.connect_client("在线玩家")
        self.assertTrue(wait_until(lambda: self.server.all_connected()))
        seat = c1.seat
        c1.close()
        self.assertTrue(wait_until(lambda: not self.server.is_connected(seat)))
        self.assertFalse(self.server.all_connected())
        # 房主收到座位空出的房间广播
        self.assertTrue(
            wait_until(
                lambda: any(
                    seat_info["seat"] == seat and not seat_info["connected"]
                    for room in self.host_rooms
                    for seat_info in room["seats"]
                )
            )
        )
        # 不满 3 人不能再开一局
        self.assertFalse(self.server.start_round())

        # 让掉线座位轮到出牌，服务器可以替他走一步（AI 接管）
        with self.server._lock:
            self.game.start_round(rng=random.Random(3))
            self.game.current_player_index = seat
            self.game.phase = Phase.PLAYING
            self.game.landlord_index = seat
            self.game.players[seat].role = "landlord"
            self.game.players[(seat + 1) % 3].role = "farmer"
            self.game.players[(seat + 2) % 3].role = "farmer"
            self.game.current_player_index = seat
            before = len(self.host_states)
            self.assertTrue(self.server.ai_move(seat))
        self.assertGreater(len(self.host_states), before)

    def test_server_not_started_on_busy_port(self):
        import socket

        blocker = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        blocker.bind(("127.0.0.1", 0))
        blocker.listen(1)
        try:
            busy_port = blocker.getsockname()[1]
            other = GameServer(Game(), host="127.0.0.1", port=busy_port)
            with self.assertRaises(OSError):
                other.start()
        finally:
            blocker.close()


if __name__ == "__main__":
    unittest.main()
