import random
import unittest

from doudizhu.cards import Card, create_deck
from doudizhu.game import Game, Phase
from doudizhu.rules import identify
from tests.helpers import hand


def make_playing(hands_spec, current=0, landlord=0, last=None, last_player=None, multiplier=1):
    """构造一个直接进入出牌阶段的局面（方便测规则）。"""
    game = Game()
    game.start_round(rng=random.Random(0))
    game.phase = Phase.PLAYING
    game.current_player_index = current
    game.landlord_index = landlord
    for seat, spec in enumerate(hands_spec):
        game.players[seat].hand = hand(spec)
        game.players[seat].role = "landlord" if seat == landlord else "farmer"
        game.players[seat].passed = False
    game.last_play = hand(last) if last else []
    game.last_combo = identify(game.last_play) if game.last_play else None
    game.last_play_player = last_player
    game.multiplier = multiplier
    game.pass_count = 0
    game.winner = None
    game.winner_seat = None
    game.bottom_cards = []
    return game


class DealAndBidTests(unittest.TestCase):
    def test_deal(self):
        game = Game()
        game.start_round(rng=random.Random(123))
        self.assertIs(game.phase, Phase.BIDDING)
        self.assertIn(game.current_player_index, (0, 1, 2))
        all_cards = []
        for player in game.players:
            self.assertEqual(len(player.hand), 17)
            self.assertEqual(player.hand, sorted(player.hand, key=lambda c: c.value))
            all_cards.extend(player.hand)
        self.assertEqual(len(game.bottom_cards), 3)
        all_cards.extend(game.bottom_cards)
        self.assertEqual(len(set(all_cards)), 54)
        self.assertEqual(set(all_cards), set(create_deck()))

    def test_bid_yes_becomes_landlord(self):
        game = Game()
        game.start_round(rng=random.Random(5))
        game.current_player_index = 0
        game.bid_count = 0
        bottom = list(game.bottom_cards)
        self.assertTrue(game.bid(0, True))
        self.assertIs(game.phase, Phase.PLAYING)
        self.assertEqual(game.landlord_index, 0)
        self.assertEqual(game.current_player_index, 0)
        self.assertEqual(game.multiplier, 1)
        self.assertEqual(game.players[0].role, "landlord")
        self.assertEqual(game.players[1].role, "farmer")
        self.assertEqual(game.players[2].role, "farmer")
        self.assertEqual(len(game.players[0].hand), 20)
        for card in bottom:
            self.assertIn(card, game.players[0].hand)
        self.assertEqual(game.players[0].hand, sorted(game.players[0].hand, key=lambda c: c.value))

    def test_bid_passes_rotate_clockwise_and_redeal(self):
        game = Game()
        game.start_round(rng=random.Random(7))
        game.current_player_index = 0
        game.bid_count = 0
        self.assertTrue(game.bid(0, False))
        self.assertEqual(game.current_player_index, 1)
        self.assertTrue(game.bid(1, False))
        self.assertEqual(game.current_player_index, 2)
        self.assertTrue(game.bid(2, False))
        # 三家都不叫：重新发牌
        self.assertIs(game.phase, Phase.BIDDING)
        self.assertEqual(game.bid_count, 0)
        self.assertEqual(game.redeals, 1)
        for player in game.players:
            self.assertEqual(len(player.hand), 17)

    def test_bid_multiplier_counts_previous_passes(self):
        game = Game()
        game.start_round(rng=random.Random(9))
        game.current_player_index = 0
        game.bid_count = 2
        self.assertTrue(game.bid(0, True))
        self.assertEqual(game.multiplier, 4)

    def test_invalid_bid(self):
        game = Game()
        game.start_round(rng=random.Random(3))
        game.current_player_index = 0
        self.assertFalse(game.bid(1, True))   # 不是他的回合
        self.assertIs(game.phase, Phase.BIDDING)
        self.assertTrue(game.bid(0, True))
        self.assertIs(game.phase, Phase.PLAYING)
        game2 = Game()
        self.assertFalse(game2.bid(0, True))  # WAITING 阶段


class PlayTests(unittest.TestCase):
    def test_lead_and_turn_order(self):
        game = make_playing(["3 4 5", "6 7", "8 9"])
        self.assertTrue(game.play(0, hand("3")))
        self.assertEqual([c.value for c in game.players[0].hand], [4, 5])
        self.assertEqual(game.current_player_index, 1)
        self.assertEqual([c.value for c in game.last_play], [3])
        self.assertTrue(game.play(1, hand("6")))
        self.assertEqual(game.current_player_index, 2)
        self.assertTrue(game.play(2, hand("8")))
        self.assertEqual(game.current_player_index, 0)

    def test_wrong_turn_and_unowned_cards_rejected(self):
        game = make_playing(["3 4 5", "6 7", "8 9"])
        self.assertFalse(game.play(1, hand("4")))          # 没轮到
        self.assertFalse(game.play(0, hand("6")))          # 手里没有
        self.assertFalse(game.play(0, hand("3 4")))        # 牌型不合法
        self.assertEqual(len(game.players[0].hand), 3)

    def test_must_beat_previous(self):
        game = make_playing(["3 3 4", "5 5 6", "7 7 8"], current=1, last="3 3", last_player=0)
        self.assertFalse(game.play(1, hand("6")))          # 类型不同
        self.assertFalse(game.play(1, hand("4 4")))        # 压不过
        self.assertTrue(game.play(1, hand("5 5")))
        self.assertEqual(game.current_player_index, 2)

    def test_duplicate_cards_rejected(self):
        game = make_playing(["3 4 5 6", "7 8", "9 10"])
        card = game.players[0].hand[0]
        self.assertFalse(game.play(0, [card, card]))
        self.assertEqual(len(game.players[0].hand), 4)

    def test_pass_twice_clears_trick(self):
        game = make_playing(["3 4 5", "6 7", "8 9"], current=0)
        self.assertTrue(game.play(0, hand("3")))
        self.assertEqual(game.current_player_index, 1)
        self.assertTrue(game.play(1, []))
        self.assertEqual(game.current_player_index, 2)
        self.assertEqual(game.pass_count, 1)
        self.assertTrue(game.players[1].passed)
        self.assertTrue(game.play(2, []))
        # 两家都不出：清空上一手，轮回到上一个出牌的人
        self.assertEqual(game.current_player_index, 0)
        self.assertEqual(game.pass_count, 0)
        self.assertEqual(game.last_play, [])
        self.assertIsNone(game.last_play_player)
        self.assertFalse(any(p.passed for p in game.players))
        # 自己领出时不能选择不出
        self.assertFalse(game.play(0, []))

    def test_pass_not_allowed_when_leading(self):
        game = make_playing(["3 4 5", "6 7", "8 9"], current=0)
        self.assertFalse(game.play(0, []))

    def test_bomb_and_rocket_double_multiplier(self):
        game = make_playing(["3 3 3 3 4", "5 5 5 5 6", "w W 7"], current=0, multiplier=2)
        self.assertTrue(game.play(0, hand("3 3 3 3")))
        self.assertEqual(game.multiplier, 4)
        self.assertTrue(game.play(1, hand("5 5 5 5")))
        self.assertEqual(game.multiplier, 8)
        self.assertTrue(game.play(2, hand("w W")))
        self.assertEqual(game.multiplier, 16)

    def test_bomb_cannot_beat_rocket(self):
        game = make_playing(["w W 3", "4 4 4 4 5", "6 6 6 6 7"], current=1, last="w W", last_player=0)
        self.assertFalse(game.play(1, hand("4 4 4 4")))

    def test_landlord_wins(self):
        game = make_playing(["3", "4 5", "6 7"], current=0, landlord=0)
        self.assertTrue(game.play(0, hand("3")))
        self.assertIs(game.phase, Phase.FINISHED)
        self.assertEqual(game.winner, "landlord")
        self.assertEqual(game.winner_seat, 0)

    def test_farmer_wins(self):
        game = make_playing(["3 4", "5", "6 7"], current=1, landlord=0, last="3", last_player=0)
        self.assertTrue(game.play(1, hand("5")))
        self.assertIs(game.phase, Phase.FINISHED)
        self.assertEqual(game.winner, "farmer")
        self.assertEqual(game.winner_seat, 1)

    def test_play_after_finish_rejected(self):
        game = make_playing(["3", "4 5", "6 7"], current=0, landlord=0)
        game.play(0, hand("3"))
        self.assertFalse(game.play(1, hand("4")))

    def test_validate_play_messages(self):
        game = make_playing(["3 4 5", "6 7", "8 9"], current=0)
        self.assertEqual(game.validate_play(0, hand("3")), "")
        self.assertNotEqual(game.validate_play(1, hand("6")), "")
        self.assertNotEqual(game.validate_play(0, hand("9")), "")
        self.assertNotEqual(game.validate_play(0, hand("3 4")), "")

    def test_forced_hand_is_used_for_next_deal(self):
        game = Game()
        forced = create_deck()[:17]
        game.start_round(rng=random.Random(11), forced_hand=forced)
        for card in forced:
            self.assertIn(card, game.players[0].hand)
        self.assertEqual(len(game.players[0].hand), 17)
        cards = [c for p in game.players for c in p.hand] + game.bottom_cards
        self.assertEqual(len(set(cards)), 54)


class SnapshotTests(unittest.TestCase):
    def test_round_trip_and_continue(self):
        game = Game()
        game.start_round(rng=random.Random(21))
        game.current_player_index = 0
        game.bid(0, True)
        # 出一手最小的单牌
        card = game.players[0].hand[0]
        self.assertTrue(game.play(0, [card]))

        data = game.to_dict()
        copy = Game.from_dict(data)
        self.assertEqual(copy.to_dict(), data)

        # 两个对象继续走同样的动作，仍应一致
        for _ in range(20):
            if game.phase is Phase.FINISHED:
                break
            seat = game.current_player_index
            from doudizhu import ai

            move = ai.choose_play(game, seat)
            ok_a = game.play(seat, move)
            ok_b = copy.play(seat, move)
            self.assertEqual(ok_a, ok_b)
        self.assertEqual(copy.to_dict(), game.to_dict())

    def test_from_dict_rejects_bad_shape(self):
        with self.assertRaises(Exception):
            Game.from_dict({"players": []})


if __name__ == "__main__":
    unittest.main()
