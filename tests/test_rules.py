import unittest

from doudizhu.rules import CardType, Combo, can_beat, identify
from tests.helpers import hand


class IdentifyTests(unittest.TestCase):
    def assertCombo(self, spec, card_type, key=None, size=None):
        combo = identify(hand(spec))
        self.assertIsNotNone(combo, spec)
        self.assertIs(combo.type, card_type, spec)
        if key is not None:
            self.assertEqual(combo.key, key, spec)
        if size is not None:
            self.assertEqual(combo.size, size, spec)
        return combo

    def assertInvalid(self, spec):
        self.assertIsNone(identify(hand(spec)), spec)

    def test_basic_types(self):
        self.assertCombo("3", CardType.SINGLE, 3, 1)
        self.assertCombo("K K", CardType.PAIR, 13, 2)
        self.assertCombo("2 2 2", CardType.TRIPLE, 15, 3)
        self.assertCombo("7 7 7 7", CardType.BOMB, 7, 4)
        self.assertCombo("w W", CardType.ROCKET, 17, 2)
        self.assertCombo("7 7 7 3", CardType.TRIPLE_ONE, 7, 4)
        self.assertCombo("7 7 7 3 3", CardType.TRIPLE_TWO, 7, 5)

    def test_invalid_basic(self):
        self.assertInvalid("3 4")
        self.assertInvalid("3 3 4 4")
        self.assertInvalid("3 3 3 4 4 4 5 5 5 6 6 6 7")  # 13 张凑不出合法牌型
        self.assertInvalid("w 3")

    def test_straight(self):
        self.assertCombo("3 4 5 6 7", CardType.STRAIGHT, 7, 5)
        self.assertCombo("3 4 5 6 7 8 9 10 J Q K A", CardType.STRAIGHT, 14, 12)
        self.assertInvalid("J Q K A 2")          # 2 不能进顺子
        self.assertInvalid("10 J Q K A w")       # 王不能进顺子
        self.assertInvalid("3 4 5 6 8")          # 不连续
        self.assertInvalid("3 4 5 6 7 8 9 10 J Q K A 2")  # 含 2

    def test_pair_straight(self):
        self.assertCombo("3 3 4 4 5 5", CardType.PAIR_STRAIGHT, 5, 6)
        self.assertCombo("7 7 8 8 9 9 10 10", CardType.PAIR_STRAIGHT, 10, 8)
        self.assertInvalid("3 3 4 4 5 6")        # 不是全对子
        self.assertInvalid("K K A A 2 2")        # 含 2
        self.assertInvalid("3 3 4 4 5 5 7 7")    # 不连续
        self.assertInvalid("A A 2 2 2 3")        # 连对不能含 2，也凑不成别的牌型

    def test_plane(self):
        self.assertCombo("3 3 3 4 4 4", CardType.PLANE, 4, 6)
        self.assertCombo("5 5 5 6 6 6 7 7 7", CardType.PLANE, 7, 9)
        # 飞机带单
        self.assertCombo("3 3 3 4 4 4 5 6", CardType.PLANE_SINGLE, 4, 8)
        self.assertCombo("3 3 3 4 4 4 2 w", CardType.PLANE_SINGLE, 4, 8)
        # 飞机带对
        self.assertCombo("3 3 3 4 4 4 5 5 6 6", CardType.PLANE_PAIR, 4, 10)
        # 2 不能作为三张主体
        self.assertInvalid("A A A 2 2 2")
        # 翅膀张数不对
        self.assertInvalid("3 3 3 4 4 4 5 6 7 8")
        self.assertInvalid("3 3 3 4 4 4 5 5 6 7")
        # 带单要求翅膀互不相同（严格规则）
        self.assertInvalid("3 3 3 4 4 4 5 5")
        # 三张必须连续
        self.assertInvalid("3 3 3 5 5 5 6 6 6")
        # 4 张同点只算炸弹，不能再当飞机三张主体
        self.assertInvalid("3 3 3 3 4 4 4 4")

    def test_four_two(self):
        self.assertCombo("3 3 3 3 5 6", CardType.FOUR_TWO, 3, 6)
        self.assertCombo("3 3 3 3 5 5", CardType.FOUR_TWO, 3, 6)
        self.assertCombo("3 3 3 3 5 5 6 6", CardType.FOUR_TWO, 3, 8)
        self.assertInvalid("3 3 3 3 5 6 7 8")
        self.assertInvalid("3 3 3 3 5 5 5 5")
        self.assertInvalid("3 3 3 3 5 6 7")
        self.assertInvalid("3 3 3 3 5 6 6 7")  # 8 张带牌必须凑成两对


class BeatTests(unittest.TestCase):
    def combo(self, spec):
        return identify(hand(spec))

    def test_basic_beats(self):
        self.assertTrue(can_beat(self.combo("3"), self.combo("4")))
        self.assertFalse(can_beat(self.combo("4"), self.combo("4")))
        self.assertFalse(can_beat(self.combo("4"), self.combo("3")))

    def test_bomb_and_rocket(self):
        bomb = self.combo("5 5 5 5")
        rocket = self.combo("w W")
        self.assertTrue(can_beat(self.combo("A"), bomb))
        self.assertFalse(can_beat(rocket, bomb))
        self.assertTrue(can_beat(bomb, self.combo("6 6 6 6")))
        self.assertFalse(can_beat(self.combo("6 6 6 6"), bomb))
        self.assertTrue(can_beat(bomb, rocket))
        self.assertFalse(can_beat(rocket, self.combo("A")))

    def test_same_type_different_size_rejected(self):
        short_straight = self.combo("3 4 5 6 7")          # 5 张
        long_straight = self.combo("4 5 6 7 8 9")         # 6 张
        self.assertFalse(can_beat(short_straight, long_straight))
        self.assertTrue(can_beat(short_straight, self.combo("4 5 6 7 8")))

        short_pairs = self.combo("3 3 4 4 5 5")
        long_pairs = self.combo("4 4 5 5 6 6 7 7")
        self.assertFalse(can_beat(short_pairs, long_pairs))

        plane2 = self.combo("3 3 3 4 4 4")
        plane3 = self.combo("4 4 4 5 5 5 6 6 6")
        self.assertFalse(can_beat(plane2, plane3))

    def test_plane_variants_compare_by_key(self):
        prev = self.combo("3 3 3 4 4 4 5 6")
        higher = self.combo("4 4 4 5 5 5 7 8")
        self.assertTrue(can_beat(prev, higher))
        self.assertFalse(can_beat(higher, prev))
        # 带单和带对不同牌型不能互压
        self.assertFalse(can_beat(prev, self.combo("4 4 4 5 5 5 7 7 8 8")))

    def test_four_two_size_must_match(self):
        four_single = self.combo("3 3 3 3 5 6")            # 6 张
        four_pairs = self.combo("4 4 4 4 5 5 6 6")         # 8 张
        self.assertFalse(can_beat(four_single, four_pairs))
        self.assertTrue(can_beat(four_single, self.combo("4 4 4 4 5 6")))
        self.assertTrue(can_beat(four_pairs, self.combo("5 5 5 5 6 6 7 7")))

    def test_free_play_always_allowed(self):
        self.assertTrue(can_beat(None, self.combo("3")))

    def test_invalid_combo_never_used(self):
        self.assertIsNone(self.combo("3 4"))


if __name__ == "__main__":
    unittest.main()
