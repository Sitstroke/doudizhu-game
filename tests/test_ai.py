import itertools
import random
import unittest

from doudizhu import ai
from doudizhu.cards import create_deck
from doudizhu.game import Game, Phase
from doudizhu.rules import CardType, can_beat, identify
from tests.helpers import hand


def _playing(hands_spec, current=0, landlord=0, last=None, last_player=None):
    """构造一个直接进入出牌阶段的局面。"""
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
    game.played_cards = []
    game.multiplier = 1
    game.winner = None
    game.winner_seat = None
    return game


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
        self.assertEqual(ai.hint_for_game(game, seat), ai.choose_play(game, seat))


class HandEvaluationTests(unittest.TestCase):
    def test_estimate_turns(self):
        cases = {
            "3 4 5 6 7": 1,
            "3 3 4 4 5 5": 1,
            "3 3 3 4 4 4 5 6": 1,
            "3 3 3 4 4 4 5 5 6 6": 1,
            "3 3 3 4": 1,
            "3 4": 2,
            "3 3 3 3": 1,
            "w W": 1,
            "3 3 4 4 5 5 6 6": 1,
            "3 3 3 3 4 5 6 7 8": 2,
            "3 3 4 5 6 7 8": 2,
        }
        for spec, expected in cases.items():
            self.assertEqual(ai.estimate_turns(hand(spec)), expected, spec)

    def test_public_info_counts_and_roles(self):
        game = Game()
        game.start_round(rng=random.Random(123))
        game.current_player_index = 0
        game.bid(0, True)
        self.assertEqual(sum(ai.PublicInfo(game, 0).unseen.values()), 54 - 20)

        farmer_info = ai.PublicInfo(game, 1)
        self.assertEqual([p.seat for p in farmer_info.opponents], [0])
        self.assertEqual([p.seat for p in farmer_info.teammates], [2])
        before = sum(farmer_info.unseen.values())
        card = game.players[0].hand[0]
        self.assertTrue(game.play(0, [card]))
        after = sum(ai.PublicInfo(game, 1).unseen.values())
        self.assertEqual(after, before - 1)

    def test_single_unbeatable(self):
        game = _playing(
            ["2 w W A K Q J 10 9 8 7 6 5 4 3 3 3 3", "4 4 5 5 6 6", "7 7 8 8 9 9"],
            current=0,
            landlord=0,
        )
        info = ai.PublicInfo(game, 0)
        self.assertTrue(info.single_unbeatable(15))  # 2、王都在自己手里，外面没有炸弹
        self.assertFalse(info.single_unbeatable(14))  # A 会被 2/王压

        other = _playing(["A 4 5 6 7 8 9 10 J Q K 3 3 3 3 5 6", "w W 4 5", "7 8 9 10 J Q K"], current=0, landlord=0)
        self.assertFalse(ai.PublicInfo(other, 0).single_unbeatable(14))


class StrategyTests(unittest.TestCase):
    def test_lead_feeds_lowest_single_to_teammate_with_one_card(self):
        game = _playing(
            ["3 4 5 6 8", "9", "10 J Q K A 2 w W 3 4 5 6 7 8 9 10 J Q K A 2 3 4 5 6 7 8 9 10 J Q"],
            current=0,
            landlord=2,
        )
        move = ai.choose_play(game, 0)
        self.assertEqual([card.value for card in move], [3])

    def test_lead_avoids_beatable_single_when_opponent_has_one_card(self):
        # 手里有对子时先出对子（对手只剩一张，压不了对子）
        game = _playing(
            ["3 3 4 5 6 8", "10 J Q K A 2 w W 3 4 5 6 7 8 9 10 J Q K A 2", "9"],
            current=0,
            landlord=0,
        )
        move = ai.choose_play(game, 0)
        self.assertEqual(identify(move).type, CardType.PAIR)

        # 只有单张时出最大的单张
        only_singles = _playing(
            ["3 4 5 6 8", "10 J Q K A 2 w W 3 4 5 6 7 8 9 10 J Q K A 2", "9"],
            current=0,
            landlord=0,
        )
        move = ai.choose_play(only_singles, 0)
        self.assertEqual([card.value for card in move], [8])

    def test_farmer_does_not_beat_teammate_unless_finishing(self):
        game = _playing(
            ["5", "7 8", "9 10 J Q K A 2 3 4 5 6 7 8 9 10 J Q K A 2 3 4 5 6 7 8 9 10 J Q"],
            current=1,
            landlord=2,
            last="5",
            last_player=0,
        )
        self.assertEqual(ai.choose_play(game, 1), [])

        finishing = _playing(
            ["5", "7", "9 10 J Q K A 2 3 4 5 6 7 8 9 10 J Q K A 2 3 4 5 6 7 8 9 10 J Q"],
            current=1,
            landlord=2,
            last="5",
            last_player=0,
        )
        self.assertEqual([card.value for card in ai.choose_play(finishing, 1)], [7])

    def test_does_not_waste_bomb_early(self):
        early = _playing(
            ["5 5 5 5 4 4", "3 4 5 6 7 8 9 10 J Q K A 2 w W", "3 4 5 6 7 8 9 10 J Q"],
            current=0,
            landlord=2,
            last="A",
            last_player=2,
        )
        self.assertEqual(ai.choose_play(early, 0), [])

        # 地主只剩两张：必须炸
        urgent = _playing(
            ["5 5 5 5 4 4", "3 4 5 6 7 8 9 10 J Q K A 2 w W", "3 4"],
            current=0,
            landlord=2,
            last="A",
            last_player=2,
        )
        self.assertEqual(identify(ai.choose_play(urgent, 0)).type, CardType.BOMB)

    def test_whole_hand_wins_in_one_lead(self):
        game = _playing(
            ["3 4 5 6 7", "8 9", "10 J Q K A 2 w W 3 4 5 6 7 8 9 10 J Q K A 2 3 4 5 6 7 8 9 10 J Q"],
            current=0,
            landlord=2,
        )
        move = ai.choose_play(game, 0)
        self.assertEqual(identify(move).type, CardType.STRAIGHT)
        self.assertEqual(len(move), 5)


if __name__ == "__main__":
    unittest.main()
