"""电脑出牌逻辑。

三条原则：
1. 手牌拆分看“最少手数”：领出时选让剩余手牌最容易走完的牌型，而不是固定从最小单张开始；
2. 记牌：用公开信息（自己手牌 + 已打出的牌）推算对手可能还有哪些牌，判断自己的大牌是否安全；
3. 配合：农民不压队友的牌（除非自己能直接走完）、队友只剩一张时送最小单张；
   对手只剩一张时避免出会被压过的单张，对手只剩两张时避免出会被压过的对子。
"""
from __future__ import annotations

import random
from collections import Counter, defaultdict
from typing import Dict, List, Optional, Sequence

from .cards import Card, card_sort_key, sort_cards
from .rules import CardType, Combo, can_beat, identify

SUIT_RANK_LIMIT = 14  # A 以下（含 A）才能进顺子/连对/飞机

# 一副牌各点数的张数
FULL_COUNTS: Dict[int, int] = {value: 4 for value in range(3, 16)}
FULL_COUNTS[16] = 1
FULL_COUNTS[17] = 1

# 控制牌的估值（用于领出时尽量保留 2/王/A）
CONTROL_WEIGHTS = {17: 2.0, 16: 2.0, 15: 1.2, 14: 0.4}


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


def _remove_cards(hand: Sequence[Card], move: Sequence[Card]) -> List[Card]:
    remaining = list(hand)
    for card in move:
        remaining.remove(card)
    return remaining


# ---------------------------------------------------------------------- 候选着法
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
            penalty += 0.5
    if 16 in hand_counts and 17 in hand_counts:
        if (move_counts.get(16, 0) > 0) != (move_counts.get(17, 0) > 0):
            penalty += 1
    return int(penalty * 2)


# ---------------------------------------------------------------------- 手牌评估
def estimate_turns(hand: Sequence[Card]) -> int:
    """估算打完这手牌大约需要几手（越小越好）。

    先抠出王炸、炸弹、飞机、连对、顺子这些能一次甩掉多张的结构，
    再数剩下的三张/对子/单张，并让三张和飞机带走翅膀（少出一手）。
    """
    counts = Counter(card.value for card in hand)
    turns = 0

    if counts.get(16, 0) and counts.get(17, 0):
        counts[16] -= 1
        counts[17] -= 1
        turns += 1

    for value in range(3, 16):
        if counts.get(value, 0) >= 4:
            counts[value] -= 4
            turns += 1

    wing_slots = 0

    triple_values = [v for v in range(3, 15) if counts.get(v, 0) >= 3]
    for run in _consecutive_runs(triple_values):
        if len(run) >= 2:
            for value in run:
                counts[value] -= 3
            turns += 1
            wing_slots += len(run)

    pair_values = [v for v in range(3, 15) if counts.get(v, 0) >= 2]
    for run in _consecutive_runs(pair_values):
        if len(run) >= 3:
            for value in run:
                counts[value] -= 2
            turns += 1

    straight_values = [v for v in range(3, 15) if counts.get(v, 0) >= 1]
    for run in _consecutive_runs(straight_values):
        if len(run) >= 5:
            for value in run:
                counts[value] -= 1
            turns += 1

    singles = 0
    pairs = 0
    for value, count in counts.items():
        if count <= 0:
            continue
        if count >= 3:
            turns += 1
            wing_slots += 1
            count -= 3
        if count == 2:
            pairs += 1
        elif count == 1:
            singles += 1

    turns += singles + pairs
    turns -= min(wing_slots, singles + pairs)
    return max(turns, 0)


def _control_score(hand: Sequence[Card]) -> float:
    """手里控制牌（2、王、A、炸弹）的分值，越高越能掌控局面。"""
    counts = Counter(card.value for card in hand)
    score = 0.0
    for value, count in counts.items():
        score += CONTROL_WEIGHTS.get(value, 0.0) * count
    score += 1.5 * sum(1 for v in range(3, 16) if counts.get(v, 0) >= 4)
    if counts.get(16, 0) and counts.get(17, 0):
        score += 1.0
    return score


class PublicInfo:
    """只根据公开信息（自己手牌 + 已出的牌 + 各家剩余张数）做记牌。"""

    def __init__(self, game, seat: int):
        self.seat = seat
        players = game.players
        me = players[seat]
        self.my_role = me.role
        self.played = list(getattr(game, "played_cards", []))
        known = Counter(card.value for card in me.hand)
        known.update(card.value for card in self.played)
        self.unseen = {
            value: max(0, total - known.get(value, 0)) for value, total in FULL_COUNTS.items()
        }

        others = [player for player in players if player.seat != seat]
        if self.my_role is None:
            self.teammates = []
            self.opponents = others
        else:
            self.teammates = [player for player in others if player.role == self.my_role]
            self.opponents = [player for player in others if player.role != self.my_role]

    def is_teammate(self, seat: int) -> bool:
        return any(player.seat == seat for player in self.teammates)

    def _has_possible_bomb(self) -> bool:
        if self.unseen.get(16, 0) > 0 and self.unseen.get(17, 0) > 0:
            return True
        return any(self.unseen.get(value, 0) >= 4 for value in range(3, 16))

    def single_unbeatable(self, value: int) -> bool:
        """这张单张是否确定没人能压（没有更大的牌、也没有可能的炸弹/王炸）。"""
        if any(self.unseen.get(higher, 0) > 0 for higher in range(value + 1, 18)):
            return False
        return not self._has_possible_bomb()

    def pair_unbeatable(self, value: int) -> bool:
        if any(self.unseen.get(higher, 0) >= 2 for higher in range(value + 1, 16)):
            return False
        return not self._has_possible_bomb()


# ---------------------------------------------------------------------- 纯手牌选择
def find_lead(hand: Sequence[Card]) -> List[Card]:
    """不带对局信息的领出：优先一次出完，否则选让剩余手牌手数最少的牌型。"""
    hand = sort_cards(hand)
    if not hand:
        return []
    if identify(hand) is not None:
        return list(hand)
    moves = generate_moves(hand)
    if not moves:
        return [hand[0]]

    def score(move: Sequence[Card]):
        combo = identify(move)
        remaining = _remove_cards(hand, move)
        bonus = 25.0 if combo.type in (CardType.BOMB, CardType.ROCKET) else 0.0
        return (
            estimate_turns(remaining) * 10.0
            - _control_score(remaining) * 1.5
            + _break_penalty(hand, move)
            + bonus,
            -len(move),
            combo.key,
        )

    return min(moves, key=score)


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


# ---------------------------------------------------------------------- 带对局策略的选牌
def choose_lead(game, seat: int) -> List[Card]:
    """领出：结合手数、控制牌、记牌与队友/对手剩余张数选牌。"""
    hand = sort_cards(game.players[seat].hand)
    if not hand:
        return []
    if identify(hand) is not None:
        return list(hand)

    moves = generate_moves(hand)
    if not moves:
        return [hand[0]]

    info = PublicInfo(game, seat)
    threat_one = any(len(player.hand) == 1 for player in info.opponents)
    threat_two = any(len(player.hand) == 2 for player in info.opponents)
    teammate_one = any(len(player.hand) == 1 for player in info.teammates)

    # 队友只剩一张、对手没有一手走完的威胁：送最小的单张让队友走
    if teammate_one and not threat_one:
        singles = [move for move in moves if identify(move).type is CardType.SINGLE]
        if singles:
            return min(singles, key=lambda move: identify(move).key)

    def score(move: Sequence[Card]):
        combo = identify(move)
        remaining = _remove_cards(hand, move)
        value = estimate_turns(remaining) * 10.0 - _control_score(remaining) * 1.5
        value += _break_penalty(hand, move)

        if combo.type in (CardType.BOMB, CardType.ROCKET):
            value += 25.0  # 不轻易先手扔炸弹

        if threat_one and combo.type is CardType.SINGLE and not info.single_unbeatable(combo.key):
            # 对手只剩一张：别出会被压过的单张，迫不得已时优先出大的
            value += 30.0 - min(combo.key, 15) * 0.4
        if threat_two and combo.type is CardType.PAIR and not info.pair_unbeatable(combo.key):
            # 对手只剩两张：别送能被压过的对子
            value += 8.0

        return (value, -len(move), combo.key)

    return min(moves, key=score)


def choose_play(game, seat: int) -> List[Card]:
    """根据 game 当前状态为 seat 选牌；空列表表示不出。"""
    hand = game.players[seat].hand
    if not hand:
        return []

    if not game.last_play or game.last_play_player == seat:
        return choose_lead(game, seat)

    previous = game.last_combo
    if previous is None:
        return choose_lead(game, seat)

    info = PublicInfo(game, seat)
    last_seat = game.last_play_player
    last_player = game.players[last_seat]

    # 队友刚出的牌：能一次走完就压，否则不抢队友的牌
    if info.is_teammate(last_seat):
        whole = identify(hand)
        if whole is not None and can_beat(previous, whole):
            return list(hand)
        return []

    move = find_beating(hand, previous)
    if not move:
        return []

    combo = identify(move)
    if combo is None:
        return []

    # 炸弹/王炸只在关键时候用：
    # - 压的是对手的炸弹/王炸（此时本来也只有炸弹/王炸能压）
    # - 对手快走完（<=2 张）、自己出完能赢、或对手 <=4 张且自己也快走完
    if combo.type in (CardType.BOMB, CardType.ROCKET):
        if previous.type not in (CardType.BOMB, CardType.ROCKET):
            opponent_left = len(last_player.hand)
            my_left = len(hand) - len(move)
            urgent = opponent_left <= 2 or my_left == 0 or (opponent_left <= 4 and my_left <= 8)
            if not urgent:
                return []

    return move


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
    """纯手牌提示（不看对局信息）：返回建议出的牌，压不过返回空列表。"""
    if previous is None:
        return find_lead(hand)
    return find_beating(hand, previous)


def hint_for_game(game, seat: int) -> List[Card]:
    """玩家点“提示”时用：与电脑走同一套带记牌/配合的策略。"""
    return choose_play(game, seat)
