"""扑克牌基础模型：一张牌是 (rank, suit, value) 三元组。"""
from __future__ import annotations

from typing import Any, List, NamedTuple, Sequence


class Card(NamedTuple):
    """一张牌。rank/suit 用于显示，value 用于规则比较（3..15，16=小王，17=大王）。"""

    rank: str
    suit: str
    value: int

    def __str__(self) -> str:
        if self.rank == "joker":
            return "小王"
        if self.rank == "JOKER":
            return "大王"
        return f"{self.suit}{self.rank}"


SUITS = ("♠", "♥", "♣", "♦")
SUIT_ORDER = {suit: index for index, suit in enumerate(SUITS)}

# 3..A 为 3..14，2 为 15；大小王为 16/17。
RANKS = ("3", "4", "5", "6", "7", "8", "9", "10", "J", "Q", "K", "A", "2")
RANK_VALUES = {rank: index + 3 for index, rank in enumerate(RANKS)}
RANK_VALUES["joker"] = 16
RANK_VALUES["JOKER"] = 17

JOKER_SMALL = 16
JOKER_BIG = 17


def get_card_value(rank: str) -> int:
    return RANK_VALUES[rank]


def create_deck() -> List[Card]:
    """生成一副 54 张的牌（未洗牌）。"""
    deck: List[Card] = []
    for suit in SUITS:
        for rank in RANKS:
            deck.append(Card(rank, suit, RANK_VALUES[rank]))
    deck.append(Card("joker", "", JOKER_SMALL))
    deck.append(Card("JOKER", "", JOKER_BIG))
    return deck


def card_sort_key(card: Card):
    """手牌排序：按点数从小到大，同点数按花色固定顺序。"""
    return (card.value, SUIT_ORDER.get(card.suit, len(SUITS)))


def sort_cards(cards: Sequence[Card]) -> List[Card]:
    return sorted(cards, key=card_sort_key)


def card_to_data(card: Card) -> List[Any]:
    """序列化为 JSON 友好的 [rank, suit, value]。"""
    return [card.rank, card.suit, int(card.value)]


def card_from_data(data: Any) -> Card:
    if not isinstance(data, (list, tuple)) or len(data) != 3:
        raise ValueError("牌的格式错误")
    rank, suit, value = data
    if not isinstance(rank, str) or not isinstance(suit, str):
        raise ValueError("牌的格式错误")
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError("牌的格式错误")
    if not 3 <= value <= 17:
        raise ValueError("牌的点数超出范围")
    return Card(rank, suit, value)


def cards_to_data(cards: Sequence[Card]) -> List[List[Any]]:
    return [card_to_data(card) for card in cards]


def cards_from_data(items: Any) -> List[Card]:
    if not isinstance(items, (list, tuple)):
        raise ValueError("手牌数据格式错误")
    return [card_from_data(item) for item in items]


def parse_cards(items: Any) -> List[Card]:
    """网络/存档输入的宽松校验，失败抛出 ValueError。"""
    return cards_from_data(items)
