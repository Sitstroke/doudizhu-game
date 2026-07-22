from enum import Enum
import random
from card_types import get_card_type, can_beat


class GameState(Enum):
    WAITING = 0
    BIDDING = 1
    PLAYING = 2
    GAME_OVER = 3


class Player:
    def __init__(self, player_id, is_ai=False):
        self.player_id = player_id
        self.hand_cards = []
        self.role = None
        self.is_ai = is_ai
        self.has_passed = False

    def sort_hand(self):
        self.hand_cards.sort(key=lambda x: x[2])

    def add_cards(self, cards):
        self.hand_cards.extend(cards)
        self.sort_hand()

    def remove_cards(self, cards):
        for card in cards:
            self.hand_cards.remove(card)

    def __repr__(self):
        return f"Player {self.player_id} ({'AI' if self.is_ai else 'Human'})"


class Game:
    def __init__(self):
        self.players = [
            Player(0, is_ai=False),
            Player(1, is_ai=True),
            Player(2, is_ai=True)
        ]
        self.state = GameState.WAITING
        self.current_player_index = 0
        self.last_play_cards = []
        self.last_play_type = None
        self.last_play_player = None
        self.pass_count = 0
        self.multiplier = 1
        self.base_score = 1
        self.landlord_index = None
        self.dizhu_cards = []
        self.bid_count = 0
        self.winner = None

    def reset(self):
        for player in self.players:
            player.hand_cards = []
            player.role = None
            player.has_passed = False
        self.state = GameState.WAITING
        self.current_player_index = 0
        self.last_play_cards = []
        self.last_play_type = None
        self.last_play_player = None
        self.pass_count = 0
        self.multiplier = 1
        self.landlord_index = None
        self.dizhu_cards = []
        self.bid_count = 0
        self.winner = None

    def shuffle_and_deal(self, deck):
        random.shuffle(deck)
        self.dizhu_cards = deck[-3:]
        for i in range(3):
            self.players[i].hand_cards = deck[i*17:(i+1)*17]
            self.players[i].sort_hand()

    def start_bidding(self):
        self.state = GameState.BIDDING
        self.current_player_index = random.randint(0, 2)

    def bid(self, player_index, want_landlord):
        if self.state != GameState.BIDDING:
            return False
        
        if player_index != self.current_player_index:
            return False
        
        if want_landlord:
            self.landlord_index = player_index
            self.players[player_index].role = 'landlord'
            self.players[player_index].add_cards(self.dizhu_cards)
            for i in range(3):
                if i != player_index:
                    self.players[i].role = 'farmer'
            self.multiplier *= (2 ** self.bid_count)
            self.state = GameState.PLAYING
            self.current_player_index = player_index
            return True
        else:
            self.bid_count += 1
            self.current_player_index = (self.current_player_index - 1) % 3
            if self.bid_count >= 3:
                return False
            return True

    def ai_bid(self, player_index):
        player = self.players[player_index]
        hand_values = [c[2] for c in player.hand_cards]
        
        big_cards = sum(1 for v in hand_values if v >= 14)
        has_bomb = any(hand_values.count(v) >= 4 for v in set(hand_values))
        has_rocket = 16 in hand_values and 17 in hand_values
        
        score = big_cards * 2 + (4 if has_bomb else 0) + (5 if has_rocket else 0)
        
        want_landlord = score >= 6 or random.random() < 0.3
        return self.bid(player_index, want_landlord)

    def is_valid_play(self, player, cards):
        if not cards:
            return False
        
        type_info = get_card_type(cards)
        if not type_info:
            return False
        
        for card in cards:
            if card not in player.hand_cards:
                return False
        
        if self.last_play_cards:
            current_player_index = self.players.index(player)
            if current_player_index != self.last_play_player:
                if not can_beat(self.last_play_type, type_info):
                    return False
        
        return True

    def play_turn(self, player_index, cards):
        if self.state != GameState.PLAYING:
            return False
        
        if player_index != self.current_player_index:
            return False
        
        player = self.players[player_index]
        
        if not cards:
            player.has_passed = True
            self.pass_count += 1
            
            if self.pass_count >= 2:
                self.last_play_cards = []
                self.last_play_type = None
                self.pass_count = 0
            
            self.current_player_index = (self.current_player_index - 1) % 3
            return True
        
        if not self.is_valid_play(player, cards):
            return False
        
        type_info = get_card_type(cards)
        if type_info and (type_info[0].name == 'BOMB' or type_info[0].name == 'ROCKET'):
            self.multiplier *= 2
        
        player.remove_cards(cards)
        self.last_play_cards = cards
        self.last_play_type = type_info
        self.last_play_player = player_index
        self.pass_count = 0
        
        for p in self.players:
            p.has_passed = False
        
        if len(player.hand_cards) == 0:
            self.end_game(player_index)
            return True
        
        self.current_player_index = (self.current_player_index + 1) % 3
        return True

    def ai_play(self, player_index):
        player = self.players[player_index]
        
        if not self.last_play_cards:
            cards = self.find_min_play(player.hand_cards)
            if cards:
                return self.play_turn(player_index, cards)
            return False
        
        cards = self.find_beating_play(player.hand_cards, self.last_play_type)
        if cards:
            return self.play_turn(player_index, cards)
        else:
            return self.play_turn(player_index, [])

    def find_min_play(self, hand_cards):
        from itertools import combinations
        
        for length in range(1, min(6, len(hand_cards) + 1)):
            for combo in combinations(sorted(hand_cards, key=lambda x: x[2]), length):
                type_info = get_card_type(list(combo))
                if type_info:
                    return list(combo)
        return None

    def find_beating_play(self, hand_cards, prev_type_info):
        from itertools import combinations
        
        prev_type, prev_key = prev_type_info
        
        bombs = self.find_all_bombs(hand_cards)
        for bomb in bombs:
            type_info = get_card_type(bomb)
            if can_beat(prev_type_info, type_info):
                return bomb
        
        candidates = []
        for length in range(1, len(hand_cards) + 1):
            for combo in combinations(sorted(hand_cards, key=lambda x: x[2]), length):
                type_info = get_card_type(list(combo))
                if type_info and can_beat(prev_type_info, type_info):
                    candidates.append((type_info[1], list(combo)))
        
        if candidates:
            candidates.sort(key=lambda x: x[0])
            return candidates[0][1]
        
        return None

    def find_all_bombs(self, hand_cards):
        from itertools import combinations
        bombs = []
        values = [c[2] for c in hand_cards]
        
        if 16 in values and 17 in values:
            joker = next(c for c in hand_cards if c[2] == 16)
            JOKER = next(c for c in hand_cards if c[2] == 17)
            bombs.append([joker, JOKER])
        
        for v in set(values):
            if values.count(v) == 4:
                bomb = [c for c in hand_cards if c[2] == v]
                bombs.append(bomb)
        
        return bombs

    def end_game(self, winner_index):
        self.state = GameState.GAME_OVER
        if self.players[winner_index].role == 'landlord':
            self.winner = 'landlord'
        else:
            self.winner = 'farmer'

    def get_current_player(self):
        return self.players[self.current_player_index]
