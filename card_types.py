from enum import Enum
from collections import Counter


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


def get_card_value(card):
    card_map = {
        '3': 3, '4': 4, '5': 5, '6': 6, '7': 7, '8': 8, '9': 9, '10': 10,
        'J': 11, 'Q': 12, 'K': 13, 'A': 14, '2': 15,
        'joker': 16, 'JOKER': 17
    }
    return card_map[card]


def create_deck():
    suits = ['♠', '♥', '♣', '♦']
    ranks = ['3', '4', '5', '6', '7', '8', '9', '10', 'J', 'Q', 'K', 'A', '2']
    deck = []
    for suit in suits:
        for rank in ranks:
            deck.append((rank, suit, get_card_value(rank)))
    deck.append(('joker', '', 16))
    deck.append(('JOKER', '', 17))
    return deck


def get_card_type(cards):
    if not cards:
        return None
    
    values = sorted([c[2] for c in cards])
    count = Counter(values)
    count_items = sorted(count.items(), key=lambda x: (-x[1], -x[0]))
    
    if len(cards) == 1:
        return (CardType.SINGLE, values[0])
    
    if len(cards) == 2:
        if values == [16, 17]:
            return (CardType.ROCKET, 17)
        elif values[0] == values[1]:
            return (CardType.PAIR, values[0])
        return None
    
    if len(cards) == 3:
        if len(count) == 1:
            return (CardType.TRIPLE, values[0])
        return None
    
    if len(cards) == 4:
        if len(count) == 1:
            return (CardType.BOMB, values[0])
        if len(count) == 2:
            if count_items[0][1] == 3 and count_items[1][1] == 1:
                return (CardType.TRIPLE_ONE, count_items[0][0])
        return None
    
    if len(cards) == 5:
        if len(count) == 2:
            if count_items[0][1] == 3 and count_items[1][1] == 2:
                return (CardType.TRIPLE_TWO, count_items[0][0])
        if is_straight(values, 5):
            return (CardType.STRAIGHT, values[-1])
        return None
    
    if len(cards) >= 6:
        if len(count) == 1 and len(cards) == 4:
            return (CardType.BOMB, values[0])
        
        if is_straight(values, len(cards)):
            return (CardType.STRAIGHT, values[-1])
        
        if is_pair_straight(values):
            return (CardType.PAIR_STRAIGHT, values[-1])
        
        plane_info = is_plane(values, len(cards))
        if plane_info:
            plane_type, key_value = plane_info
            return (plane_type, key_value)
        
        four_two_info = is_four_two(values, count, count_items)
        if four_two_info:
            return (CardType.FOUR_TWO, four_two_info)
    
    return None


def is_straight(values, length):
    if length < 5:
        return False
    if 15 in values or 16 in values or 17 in values:
        return False
    for i in range(1, length):
        if values[i] - values[i-1] != 1:
            return False
    return True


def is_pair_straight(values):
    if len(values) < 6 or len(values) % 2 != 0:
        return False
    if 15 in values or 16 in values or 17 in values:
        return False
    count = Counter(values)
    for v, c in count.items():
        if c != 2:
            return False
    sorted_v = sorted(count.keys())
    for i in range(1, len(sorted_v)):
        if sorted_v[i] - sorted_v[i-1] != 1:
            return False
    return True


def is_plane(values, length):
    count = Counter(values)
    count_items = sorted(count.items(), key=lambda x: (-x[1], -x[0]))
    
    triples = [v for v, c in count_items if c == 3]
    if len(triples) < 2:
        return None
    
    sorted_triples = sorted(triples)
    for i in range(1, len(sorted_triples)):
        if sorted_triples[i] - sorted_triples[i-1] != 1:
            return None
    
    if 15 in triples or 16 in triples or 17 in triples:
        return None
    
    expected_length = 3 * len(triples)
    if length == expected_length:
        return (CardType.PLANE, sorted_triples[-1])
    
    singles = [v for v, c in count_items if c == 1]
    pairs = [v for v, c in count_items if c == 2]
    
    if length == expected_length + len(triples):
        if len(singles) == len(triples) and len(pairs) == 0:
            return (CardType.PLANE_SINGLE, sorted_triples[-1])
    
    if length == expected_length + 2 * len(triples):
        if len(pairs) == len(triples) and len(singles) == 0:
            return (CardType.PLANE_PAIR, sorted_triples[-1])
    
    return None


def is_four_two(values, count, count_items):
    if len(count_items) < 2:
        return None
    if count_items[0][1] != 4:
        return None
    four_value = count_items[0][0]
    
    remaining = count_items[1:]
    if len(remaining) == 1 and remaining[0][1] == 2:
        return four_value
    if len(remaining) == 2 and remaining[0][1] == 1 and remaining[1][1] == 1:
        return four_value
    if len(remaining) == 2 and remaining[0][1] == 2 and remaining[1][1] == 2:
        return four_value
    
    return None


def can_beat(prev_type_info, cur_type_info):
    if not prev_type_info:
        return True
    
    prev_type, prev_key = prev_type_info
    cur_type, cur_key = cur_type_info
    
    if cur_type == CardType.ROCKET:
        return True
    
    if cur_type == CardType.BOMB:
        if prev_type != CardType.BOMB and prev_type != CardType.ROCKET:
            return True
        if prev_type == CardType.BOMB:
            return cur_key > prev_key
        return False
    
    if prev_type == CardType.BOMB or prev_type == CardType.ROCKET:
        return False
    
    if prev_type != cur_type:
        return False
    
    return cur_key > prev_key
