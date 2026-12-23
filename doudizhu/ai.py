"""电脑出牌逻辑：按牌型生成候选着法，不穷举所有子集。"""
from __future__ import annotations

import random
from collections import Counter, defaultdict
from typing import Dict, List, Optional, Sequence

from .cards import Card, card_sort_key, sort_cards
from .rules import CardType, Combo, can_beat, identify

SUIT_RANK_LIMIT = 14  # A 以下（含 A）才能进顺子/连对/飞机


def _group(hand: Sequence[Card]) -> Dict[int, List[Card]]:
    groups: Dict[int, List[Card]] = defaultdict(list)
    for card in sort_cards(hand):
        groups[card.value].append(card)
    return dict(groups)


def _consecutive_runs(values: Sequence[int]) -> List[List[int]]:
    runs: List[List[int]] = []
    current: List[int] = []
    for value in values:
        if current and value == current[-1] + 1:
            current.append(value)
        else:
            if current:
                runs.append(current)
            current = [value]
    if current:
        runs.append(current)
    return runs


def generate_moves(hand: Sequence[Card]) -> List[List[Card]]:
    """生成当前手牌所有可出的牌型（去重）。"""
    hand = sort_cards(hand)
    groups = _group(hand)
    values = sorted(groups)
    moves: List[List[Card]] = []
    seen = set()

    def add(cards: Sequence[Card]) -> None:
        candidate = tuple(sort_cards(cards))
        if not candidate or candidate in seen:
            return
        if identify(candidate) is None:
            return
        seen.add(candidate)
        moves.append(list(candidate))

    # 王炸 / 炸弹
    if 16 in groups and 17 in groups:
        add([groups[16][0], groups[17][0]])
    for value in values:
        if len(groups[value]) == 4:
            add(groups[value][:4])

    # 单张 / 对子 / 三张
    for value in values:
        cards = groups[value]
        add(cards[:1])
        if len(cards) >= 2:
            add(cards[:2])
        if len(cards) >= 3:
            add(cards[:3])

    # 三带一 / 三带二
    def single_kicker_order(body: Sequence[int]) -> List[int]:
        others = [v for v in values if v not in body]
        return sorted(
            others,
            key=lambda v: (
                0 if len(groups[v]) == 1 else 1 if len(groups[v]) == 2 else 2,
                1 if v >= 16 else 0,
                v,
            ),
        )

    def pair_kicker_order(body: Sequence[int]) -> List[int]:
        others = [v for v in values if v not in body and len(groups[v]) >= 2]
        return sorted(others, key=lambda v: (0 if len(groups[v]) == 2 else 1, v))

    for value in values:
        if len(groups[value]) >= 3:
            body = groups[value][:3]
            kickers = single_kicker_order([value])
            if kickers:
                add(body + [groups[kickers[0]][0]])
            pairs = pair_kicker_order([value])
            if pairs:
                add(body + groups[pairs[0]][:2])

    # 顺子（>=5 张）
    straight_values = [v for v in values if v <= SUIT_RANK_LIMIT]
    for run in _consecutive_runs(straight_values):
        for start in range(len(run)):
            for length in range(5, len(run) - start + 1):
                window = run[start:start + length]
                add([groups[v][0] for v in window])

    # 连对（>=3 对）
    pair_values = [v for v in values if v <= SUIT_RANK_LIMIT and len(groups[v]) >= 2]
    for run in _consecutive_runs(pair_values):
        for start in range(len(run)):
            for length in range(3, len(run) - start + 1):
                window = run[start:start + length]
                add([card for v in window for card in groups[v][:2]])

    # 飞机（>=2 组三张，可带同数量单牌或对子）
    triple_values = [v for v in values if v <= SUIT_RANK_LIMIT and len(groups[v]) >= 3]
    for run in _consecutive_runs(triple_values):
        for start in range(len(run)):
            for length in range(2, len(run) - start + 1):
                window = run[start:start + length]
                body_cards = [card for v in window for card in groups[v][:3]]
                add(body_cards)

                # 带单：从不同点数里各取一张
                wings = single_kicker_order(window)
                if len(wings) >= length:
                    add(body_cards + [groups[v][0] for v in wings[:length]])

                # 带对：从不同点数里各取一对
                pair_wings = pair_kicker_order(window)
                if len(pair_wings) >= length:
                    add(body_cards + [card for v in pair_wings[:length] for card in groups[v][:2]])

    # 四带二
    for value in values:
        if len(groups[value]) != 4:
            continue
        quad = groups[value][:4]
        singles = single_kicker_order([value])
        if len(singles) >= 2:
            add(quad + [groups[v][0] for v in singles[:2]])
        pairs = pair_kicker_order([value])
        if pairs:
            add(quad + groups[pairs[0]][:2])
        if len(pairs) >= 2:
            add(quad + [card for v in pairs[:2] for card in groups[v][:2]])

    return moves


def _break_penalty(hand: Sequence[Card], move: Sequence[Card]) -> int:
    """拆炸弹、拆王炸、抽走对子/三张的惩罚，用于选一个更“整”的着法。"""
    hand_counts = Counter(card.value for card in hand)
    move_counts = Counter(card.value for card in move)
    penalty = 0
    for value, total in hand_counts.items():
        used = move_counts.get(value, 0)
        if used == 0:
            continue
        if total == 4 and used < 4:
            penalty += 1
        elif total == 3 and used < 3 and used > 0 and value not in (16, 17):
            # 拆三张（如用它当单张翅膀）轻微扣分
            penalty += 0.5
    if 16 in hand_counts and 17 in hand_counts:
        if (move_counts.get(16, 0) > 0) != (move_counts.get(17, 0) > 0):
            penalty += 1
    return int(penalty * 2)


def find_lead(hand: Sequence[Card]) -> List[Card]:
    """自由出牌时选一手牌：优先一次出完；否则尽量不拆牌、出得多的低点数牌。"""
    hand = sort_cards(hand)
    if not hand:
        return []
    if identify(hand) is not None:
        return list(hand)
    moves = generate_moves(hand)
    if not moves:
        return [hand[0]]

    normal = [m for m in moves if identify(m).type not in (CardType.BOMB, CardType.ROCKET)]
    pool = normal or moves
    return min(
        pool,
        key=lambda m: (_break_penalty(hand, m), -len(m), identify(m).key),
    )


def find_beating(hand: Sequence[Card], previous: Optional[Combo]) -> List[Card]:
    """找一手能压过 previous 的最小牌；没有返回空列表（表示不出）。"""
    hand = sort_cards(hand)
    if previous is None:
        return find_lead(hand)
    if previous.type is CardType.ROCKET:
        return []

    combo_map = [(m, identify(m)) for m in generate_moves(hand)]
    same = [
        (m, c)
        for m, c in combo_map
        if c is not None
        and c.type is previous.type
        and c.size == previous.size
        and c.key > previous.key
    ]
    if same:
        return min(same, key=lambda item: (item[1].key, _break_penalty(hand, item[0])))[0]

    rockets = [m for m, c in combo_map if c is not None and c.type is CardType.ROCKET]
    bombs = [
        (m, c)
        for m, c in combo_map
        if c is not None and c.type is CardType.BOMB and can_beat(previous, c)
    ]
    if previous.type is CardType.BOMB:
        return rockets[0] if rockets else []
    if bombs:
        return min(bombs, key=lambda item: (item[1].key, _break_penalty(hand, item[0])))[0]
    return rockets[0] if rockets else []


def choose_play(game, seat: int) -> List[Card]:
    """根据 game 当前状态为 seat 选牌；空列表表示不出。"""
    hand = game.players[seat].hand
    if not game.last_play or game.last_play_player == seat:
        return find_lead(hand)
    return find_beating(hand, game.last_combo)


def should_bid(hand: Sequence[Card], rng: Optional[random.Random] = None) -> bool:
    """叫地主倾向：大牌/炸弹/王炸加分，否则三成概率抢。"""
    counts = Counter(card.value for card in hand)
    big_cards = sum(1 for card in hand if card.value >= 14)
    has_bomb = any(count >= 4 for count in counts.values())
    has_rocket = 16 in counts and 17 in counts
    score = big_cards * 2 + (4 if has_bomb else 0) + (5 if has_rocket else 0)
    if score >= 6:
        return True
    rng = rng or random.Random()
    return rng.random() < 0.3


def hint(hand: Sequence[Card], previous: Optional[Combo]) -> List[Card]:
    """玩家点“提示”时复用同一套搜索：返回建议出的牌，压不过返回空列表。"""
    if previous is None:
        return find_lead(hand)
    return find_beating(hand, previous)
