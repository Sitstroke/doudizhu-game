"""斗地主牌型识别与大小比较。

一次出牌被抽象为 Combo(type, key, size)：
- type: 牌型
- key:  比较用的主点数（顺子/连对/飞机取最大点数，炸弹取点数，王炸取 17）
- size: 总张数。同牌型必须张数相同才能比较（顺子/连对/飞机不会被短牌型反压）。
"""
from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
from enum import Enum
from typing import Optional, Sequence

from .cards import Card


class CardType(Enum):
    SINGLE = 1
    PAIR = 2
    TRIPLE = 3
    TRIPLE_ONE = 4
    TRIPLE_TWO = 5
    STRAIGHT = 6
    PAIR_STRAIGHT = 7
    PLANE = 8
    PLANE_SINGLE = 9
    PLANE_PAIR = 10
    FOUR_TWO = 11
    BOMB = 12
    ROCKET = 13


@dataclass(frozen=True)
class Combo:
    type: CardType
    key: int
    size: int


def _is_consecutive(values: Sequence[int]) -> bool:
    return all(values[i] - values[i - 1] == 1 for i in range(1, len(values)))


def _identify_plane(counts: Counter, total: int) -> Optional[Combo]:
    """飞机：连续三张（>=2 组）可带同数量的单牌或对子。

    采用严格规则：
    - 三张主体必须恰好出现 3 次，连续且不超过 A；
    - 带单：翅膀为互不相同的单张；带对：翅膀为互不相同的对子。
    """
    triples = sorted(v for v, c in counts.items() if c == 3)
    if len(triples) < 2:
        return None

    best: Optional[Combo] = None
    for length in range(2, len(triples) + 1):
        for start in range(0, len(triples) - length + 1):
            window = triples[start:start + length]
            if window[-1] > 14 or not _is_consecutive(window):
                continue

            body = set(window)
            rest = {v: c for v, c in counts.items() if v not in body}
            rest_total = sum(rest.values())
            rest_counts = sorted(rest.values())

            combo: Optional[Combo] = None
            if total == 3 * length and rest_total == 0:
                combo = Combo(CardType.PLANE, window[-1], total)
            elif total == 4 * length and rest_total == length and rest_counts == [1] * length:
                combo = Combo(CardType.PLANE_SINGLE, window[-1], total)
            elif (
                total == 5 * length
                and rest_total == 2 * length
                and rest_counts == [2] * length
            ):
                combo = Combo(CardType.PLANE_PAIR, window[-1], total)

            if combo is not None and (best is None or combo.key > best.key):
                best = combo
    return best


def _identify_four_two(counts: Counter, total: int) -> Optional[Combo]:
    """四带二：四张 + 两张单牌（也允许一对）/ 四张 + 两对。"""
    if total not in (6, 8):
        return None
    quads = [v for v, c in counts.items() if c == 4]
    if len(quads) != 1:
        return None
    quad = quads[0]
    rest = [c for v, c in counts.items() if v != quad]
    if total == 6 and sorted(rest) in ([2], [1, 1]):
        return Combo(CardType.FOUR_TWO, quad, 6)
    if total == 8 and sorted(rest) == [2, 2]:
        return Combo(CardType.FOUR_TWO, quad, 8)
    return None


def identify(cards: Sequence[Card]) -> Optional[Combo]:
    """识别一手牌的牌型；不合法返回 None。"""
    total = len(cards)
    if total == 0:
        return None

    counts = Counter(card.value for card in cards)
    values = sorted(counts)
    distinct = len(values)

    if total == 1:
        return Combo(CardType.SINGLE, values[0], 1)

    if total == 2:
        if values == [16, 17]:
            return Combo(CardType.ROCKET, 17, 2)
        if distinct == 1:
            return Combo(CardType.PAIR, values[0], 2)
        return None

    if total == 3:
        if distinct == 1:
            return Combo(CardType.TRIPLE, values[0], 3)
        return None

    if total == 4:
        if distinct == 1:
            return Combo(CardType.BOMB, values[0], 4)
        if distinct == 2 and sorted(counts.values()) == [1, 3]:
            triple_value = next(v for v, c in counts.items() if c == 3)
            return Combo(CardType.TRIPLE_ONE, triple_value, 4)
        return None

    if total == 5:
        if distinct == 2 and sorted(counts.values()) == [2, 3]:
            triple_value = next(v for v, c in counts.items() if c == 3)
            return Combo(CardType.TRIPLE_TWO, triple_value, 5)
        # 5 张顺子留给下面统一处理
    # 顺子：至少 5 张、全部不重复、连续、不含 2/王
    if (
        total >= 5
        and distinct == total
        and values[-1] <= 14
        and _is_consecutive(values)
    ):
        return Combo(CardType.STRAIGHT, values[-1], total)

    # 连对：至少 3 对、连续、不含 2/王
    if (
        total >= 6
        and total % 2 == 0
        and distinct == total // 2
        and values[-1] <= 14
        and _is_consecutive(values)
        and all(c == 2 for c in counts.values())
    ):
        return Combo(CardType.PAIR_STRAIGHT, values[-1], total)

    if total >= 6:
        plane = _identify_plane(counts, total)
        if plane is not None:
            return plane
        four_two = _identify_four_two(counts, total)
        if four_two is not None:
            return four_two
    return None


def can_beat(previous: Optional[Combo], current: Combo) -> bool:
    """判断 current 能否压过 previous（previous 为 None 表示自由出牌）。"""
    if previous is None:
        return True
    if current.type is CardType.ROCKET:
        return True
    if previous.type is CardType.ROCKET:
        return False

    if current.type is CardType.BOMB:
        if previous.type is CardType.BOMB:
            return current.key > previous.key
        return True
    if previous.type is CardType.BOMB:
        return False

    if current.type is not previous.type:
        return False
    # 同牌型张数必须一致：长顺子/连对/飞机/四带二不能互相压制
    if current.size != previous.size:
        return False
    return current.key > previous.key


def combo_to_data(combo: Optional[Combo]):
    if combo is None:
        return None
    return {"type": combo.type.name, "key": combo.key, "size": combo.size}


def combo_from_data(data) -> Optional[Combo]:
    if data is None:
        return None
    if not isinstance(data, dict):
        raise ValueError("牌型数据格式错误")
    return Combo(CardType[data["type"]], int(data["key"]), int(data["size"]))
