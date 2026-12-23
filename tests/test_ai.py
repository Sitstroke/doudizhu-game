import itertools
import random
import unittest

from doudizhu import ai
from doudizhu.cards import create_deck
from doudizhu.game import Game
from doudizhu.rules import can_beat, identify
from tests.helpers import hand


class FixedRandom:
    def __init__(self, value):
        self.value = value

    def random(self):
        return self.value


class GeneratorTests(unittest.TestCase):
    def test_generated_moves_are_always_valid(self):
        rng = random.Random(2024)
        deck = create_deck()
        for _ in range(200):
            size = rng.randint(1, 15)
            cards = rng.sample(deck, size)
            hand_set = set(cards)
            for move in ai.generate_moves(cards):
                self.assertIsNotNone(identify(move))
                self.assertEqual(len(set(move)), len(move))
                self.assertTrue(set(move) <= hand_set)

    def test_find_beating_matches_bruteforce(self):
        rng = random.Random(7)
        deck = create_deck()
        fixed_previous = [
            identify(hand("5")),
            identify(hand("5 5")),
            identify(hand("5 5 5")),
            identify(hand("5 5 5 3")),
            identify(hand("5 5 5 3 3")),
            identify(hand("3 4 5 6 7")),
            identify(hand("3 3 4 4 5 5")),
            identify(hand("3 3 3 4 4 4")),
            identify(hand("3 3 3 4 4 4 6 7")),
            identify(hand("3 3 3 4 4 4 6 6 7 7")),
            identify(hand("3 3 3 3 6 7")),
            identify(hand("3 3 3 3 6 6 7 7")),
            identify(hand("4 4 4 4")),
            identify(hand("w W")),
            identify(hand("A A")),
            identify(hand("2")),
        ]

        for _ in range(120):
            size = rng.randint(1, 11)
            cards = rng.sample(deck, size)
            previous = rng.choice(fixed_previous)

            exists = False
            for length in range(1, len(cards) + 1):
                for combination in itertools.combinations(cards, length):
                    combo = identify(list(combination))
                    if combo is not None and can_beat(previous, combo):
                        exists = True
                        break
                if exists:
                    break

            move = ai.find_beating(cards, previous)
            if move:
                combo = identify(move)
                self.assertIsNotNone(combo)
                self.assertTrue(can_beat(previous, combo))
                self.assertTrue(set(move) <= set(cards))
                self.assertEqual(len(set(move)), len(move))
            self.assertEqual(bool(move), exists, f"cards={cards} prev={previous}")

    def test_find_lead_returns_valid_move(self):
        rng = random.Random(99)
        deck = create_deck()
        for _ in range(100):
            cards = rng.sample(deck, rng.randint(1, 17))
            move = ai.find_lead(cards)
            self.assertTrue(move)
            self.assertIsNotNone(identify(move))
            self.assertTrue(set(move) <= set(cards))
            if identify(cards) is not None:
                self.assertEqual(set(move), set(cards))  # 能一次走完就直接走完

    def test_find_lead_does_not_break_bomb_unnecessarily(self):
        cards = hand("3 3 3 3 4 5 6")
        move = ai.find_lead(cards)
        self.assertIsNotNone(identify(move))
        used_threes = [c for c in move if c.value == 3]
        self.assertIn(len(used_threes), (0, 4))  # 要么不碰四张 3，要么一起用掉


class BidTests(unittest.TestCase):
    def test_weak_hand_uses_random_threshold(self):
        weak = hand("3 4 5 6 7 8 9 10 J Q")  # 没有 A/2/王/炸弹
        self.assertFalse(ai.should_bid(weak, FixedRandom(0.5)))
        self.assertTrue(ai.should_bid(weak, FixedRandom(0.1)))

    def test_big_cards_force_bid(self):
        cards = hand("A A 2 2 3 4 5 6 7 8 9 10 J Q K")  # 四张大牌 -> 8 分
        self.assertTrue(ai.should_bid(cards, FixedRandom(0.99)))

    def test_rocket_and_bomb_score(self):
        rocket = hand("w W 3 4 5 6 7 8 9 10 J Q K 2 2 2 3")  # 15 张
        self.assertTrue(ai.should_bid(rocket, FixedRandom(0.99)))


class AiGameplayTests(unittest.TestCase):
    def test_choose_play_follows_rules_through_full_round(self):
        rng = random.Random(42)
        game = Game(rng=rng)
        game.start_round(rng=rng)
        steps = 0
        while game.phase.name != "FINISHED" and steps < 500:
            steps += 1
            seat = game.current_player_index
            if game.phase.name == "BIDDING":
                self.assertTrue(game.bid(seat, ai.should_bid(game.players[seat].hand, game.rng)))
            else:
                move = ai.choose_play(game, seat)
                self.assertTrue(game.play(seat, move), f"step={steps} seat={seat} move={move}")
        self.assertEqual(game.phase.name, "FINISHED", "一整局应该在有限步内结束")
        self.assertIn(game.winner, ("landlord", "farmer"))

    def test_hint_matches_choose_play(self):
        game = Game()
        game.start_round(rng=random.Random(5))
        game.current_player_index = 0
        game.bid(0, True)
        seat = game.current_player_index
        self.assertEqual(ai.hint(game.players[seat].hand, None), ai.choose_play(game, seat))


if __name__ == "__main__":
    unittest.main()
