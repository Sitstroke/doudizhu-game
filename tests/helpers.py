"""测试辅助工具：用文本写出手牌。"""
from __future__ import annotations

from collections import Counter
from typing import List

from doudizhu.cards import Card, RANK_VALUES, SUITS


def hand(spec: str) -> List[Card]:
    """把 "3 3 4 5 J w W" 这样的文本转成牌列表。

    w = 小王，W = 大王；同点数的牌自动分配不同花色（最多 4 张）。
    """
    used = Counter()
    cards: List[Card] = []
    for token in spec.split():
        if token == "w":
            cards.append(Card("joker", "", 16))
        elif token == "W":
            cards.append(Card("JOKER", "", 17))
        else:
            rank = token.upper() if token in "jqkaJQKA" else token
            if rank not in RANK_VALUES:
                raise ValueError(f"未知的牌: {token}")
            index = used[rank]
            cards.append(Card(rank, SUITS[index % 4], RANK_VALUES[rank]))
            used[rank] += 1
    return cards
