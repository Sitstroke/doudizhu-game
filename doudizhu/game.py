"""斗地主对局状态机（不依赖 pygame，可在测试/服务端独立运行）。"""
from __future__ import annotations

import random
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Dict, List, Optional, Sequence

from .cards import (
    Card,
    card_sort_key,
    card_to_data,
    cards_from_data,
    cards_to_data,
    create_deck,
)
from .rules import CardType, Combo, can_beat, combo_from_data, combo_to_data, identify


class Phase(Enum):
    WAITING = "waiting"
    BIDDING = "bidding"
    PLAYING = "playing"
    FINISHED = "finished"


@dataclass
class Player:
    seat: int
    name: str
    is_ai: bool = False
    hand: List[Card] = field(default_factory=list)
    role: Optional[str] = None  # "landlord" / "farmer"
    passed: bool = False


def default_players() -> List[Player]:
    return [
        Player(0, "你", is_ai=False),
        Player(1, "电脑A", is_ai=True),
        Player(2, "电脑B", is_ai=True),
    ]


class Game:
    """一局斗地主。

    阶段：WAITING → BIDDING → PLAYING → FINISHED。
    座位顺序固定为 0 → 1 → 2 → 0（顺时针），叫地主与出牌同向。
    """

    def __init__(self, players: Optional[Sequence[Player]] = None, rng: Optional[random.Random] = None):
        self.players: List[Player] = list(players) if players is not None else default_players()
        if len(self.players) != 3:
            raise ValueError("斗地主需要 3 个玩家")
        self.rng = rng or random.Random()
        self.reset()

    # ------------------------------------------------------------------ 状态
    def reset(self) -> None:
        """清空成等待开始的空对局。"""
        for player in self.players:
            player.hand = []
            player.role = None
            player.passed = False
        self.phase: Phase = Phase.WAITING
        self.current_player_index: int = 0
        self.last_play: List[Card] = []
        self.last_combo: Optional[Combo] = None
        self.last_play_player: Optional[int] = None
        self.played_cards: List[Card] = []  # 本局已经打出的所有牌（公开信息，供记牌用）
        self.pass_count: int = 0
        self.multiplier: int = 1
        self.base_score: int = 1
        self.landlord_index: Optional[int] = None
        self.bottom_cards: List[Card] = []
        self.bid_count: int = 0
        self.winner: Optional[str] = None  # "landlord" / "farmer"
        self.winner_seat: Optional[int] = None
        self.redeals: int = 0

    # ------------------------------------------------------------------ 发牌
    def start_round(
        self,
        rng: Optional[random.Random] = None,
        forced_hand: Optional[Sequence[Card]] = None,
    ) -> None:
        """洗牌发牌并进入叫地主阶段。forced_hand 用于调试模式指定玩家手牌。"""
        if rng is not None:
            self.rng = rng
        self.reset()

        deck = create_deck()
        picked: List[Card] = []
        if forced_hand:
            for card in forced_hand:
                if card in deck and card not in picked and len(picked) < 17:
                    picked.append(card)

        if picked:
            for card in picked:
                deck.remove(card)
            self.rng.shuffle(deck)
            extra_needed = 17 - len(picked)
            hand_zero = picked + deck[:extra_needed]
            deck = deck[extra_needed:]
        else:
            self.rng.shuffle(deck)
            hand_zero = deck[:17]
            deck = deck[17:]

        hands = [hand_zero, deck[:17], deck[17:34]]
        self.bottom_cards = sorted(deck[34:37], key=card_sort_key)

        for seat, hand in enumerate(hands):
            self.players[seat].hand = sorted(hand, key=card_sort_key)

        self.phase = Phase.BIDDING
        self.bid_count = 0
        self.current_player_index = self.rng.randrange(3)

    # ------------------------------------------------------------------ 叫地主
    def bid(self, seat: int, want_landlord: bool) -> bool:
        """叫地主。第一个说要的人当地主；三家都不叫则重新发牌。"""
        if self.phase is not Phase.BIDDING:
            return False
        if seat != self.current_player_index:
            return False

        if want_landlord:
            landlord = self.players[seat]
            self.landlord_index = seat
            for player in self.players:
                player.role = "landlord" if player.seat == seat else "farmer"
                player.passed = False
            landlord.hand = sorted(landlord.hand + self.bottom_cards, key=card_sort_key)
            self.multiplier *= 2 ** self.bid_count
            self.phase = Phase.PLAYING
            self.current_player_index = seat
            self.last_play = []
            self.last_combo = None
            self.last_play_player = None
            self.pass_count = 0
            return True

        self.bid_count += 1
        self.current_player_index = (seat + 1) % 3
        if self.bid_count >= 3:
            # 三家都不叫：保留玩家/座位信息，重新洗牌发牌
            self.redeals += 1
            deals = self.redeals
            self.start_round()
            self.redeals = deals
        return True

    # ------------------------------------------------------------------ 校验
    def validate_play(self, seat: int, cards: Sequence[Card]) -> Optional[str]:
        """返回空串表示可以出牌，否则返回给玩家看的原因。"""
        if self.phase is not Phase.PLAYING:
            return "当前不在出牌阶段"
        if seat != self.current_player_index:
            return "还没到你的回合"
        if not cards:
            return "请选择要出的牌"
        if len(set(cards)) != len(cards):
            return "不能重复选择同一张牌"
        hand = self.players[seat].hand
        for card in cards:
            if card not in hand:
                return "你手里没有这张牌"
        combo = identify(cards)
        if combo is None:
            return "牌型不合法"
        if self.last_play and self.last_play_player != seat:
            if not can_beat(self.last_combo, combo):
                return "压不过上一手牌"
        return ""

    # ------------------------------------------------------------------ 出牌
    def play(self, seat: int, cards: Sequence[Card]) -> bool:
        """出一手牌；cards 为空表示不出。成功返回 True。"""
        if self.phase is not Phase.PLAYING or seat != self.current_player_index:
            return False

        player = self.players[seat]

        if not cards:
            # 只有跟牌时才能选择不出
            if not self.last_play or self.last_play_player == seat:
                return False
            player.passed = True
            self.pass_count += 1
            if self.pass_count >= 2:
                self._clear_trick()
            self.current_player_index = (seat + 1) % 3
            return True

        if self.validate_play(seat, cards):
            return False

        cards = list(cards)
        combo = identify(cards)
        if combo is None:  # pragma: no cover - validate_play 已保证
            return False
        if combo.type in (CardType.BOMB, CardType.ROCKET):
            self.multiplier *= 2

        for card in cards:
            player.hand.remove(card)
        self.played_cards.extend(cards)
        self.last_play = cards
        self.last_combo = combo
        self.last_play_player = seat
        self.pass_count = 0
        for other in self.players:
            other.passed = False

        if not player.hand:
            self._finish(seat)
            return True

        self.current_player_index = (seat + 1) % 3
        return True

    def _clear_trick(self) -> None:
        self.last_play = []
        self.last_combo = None
        self.last_play_player = None
        self.pass_count = 0
        for player in self.players:
            player.passed = False

    def _finish(self, winner_seat: int) -> None:
        self.phase = Phase.FINISHED
        self.winner_seat = winner_seat
        self.winner = "landlord" if self.players[winner_seat].role == "landlord" else "farmer"

    # ------------------------------------------------------------------ 便捷属性
    @property
    def current_player(self) -> Player:
        return self.players[self.current_player_index]

    def player(self, seat: int) -> Player:
        return self.players[seat]

    # ------------------------------------------------------------------ 序列化（联机快照）
    def to_dict(self) -> Dict[str, Any]:
        return {
            "phase": self.phase.name,
            "current": self.current_player_index,
            "multiplier": self.multiplier,
            "base_score": self.base_score,
            "landlord": self.landlord_index,
            "bottom": cards_to_data(self.bottom_cards),
            "bid_count": self.bid_count,
            "pass_count": self.pass_count,
            "last_play": cards_to_data(self.last_play),
            "last_combo": combo_to_data(self.last_combo),
            "last_play_player": self.last_play_player,
            "played": cards_to_data(self.played_cards),
            "winner": self.winner,
            "winner_seat": self.winner_seat,
            "redeals": self.redeals,
            "players": [
                {
                    "seat": p.seat,
                    "name": p.name,
                    "is_ai": p.is_ai,
                    "role": p.role,
                    "passed": p.passed,
                    "hand": cards_to_data(p.hand),
                }
                for p in self.players
            ],
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any], rng: Optional[random.Random] = None) -> "Game":
        if not isinstance(data, dict):
            raise ValueError("对局数据格式错误")
        raw_players = data["players"]
        if not isinstance(raw_players, list) or len(raw_players) != 3:
            raise ValueError("玩家数据格式错误")
        players = [
            Player(
                seat=int(item["seat"]),
                name=str(item["name"]),
                is_ai=bool(item.get("is_ai", False)),
            )
            for item in raw_players
        ]
        game = cls(players=players, rng=rng)
        # 构造函数会 reset，这里再按快照恢复每个玩家的手牌/身份
        for player, item in zip(players, raw_players):
            player.hand = cards_from_data(item.get("hand", []))
            player.role = item.get("role")
            player.passed = bool(item.get("passed", False))
        game.phase = Phase[data["phase"]]
        game.current_player_index = int(data["current"])
        game.multiplier = int(data["multiplier"])
        game.base_score = int(data.get("base_score", 1))
        game.landlord_index = data.get("landlord")
        game.bottom_cards = cards_from_data(data.get("bottom", []))
        game.bid_count = int(data.get("bid_count", 0))
        game.pass_count = int(data.get("pass_count", 0))
        game.last_play = cards_from_data(data.get("last_play", []))
        game.last_combo = combo_from_data(data.get("last_combo"))
        game.last_play_player = data.get("last_play_player")
        game.played_cards = cards_from_data(data.get("played", []))
        game.winner = data.get("winner")
        game.winner_seat = data.get("winner_seat")
        game.redeals = int(data.get("redeals", 0))
        return game
