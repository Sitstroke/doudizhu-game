"""无界面整局模拟：三个座位都交给 AI，用来检查引擎能否稳定打完。

用法：
    python scripts/simulate.py --games 200 --seed 1
"""
from __future__ import annotations

import argparse
import os
import random
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from doudizhu import ai  # noqa: E402
from doudizhu.game import Game, Phase  # noqa: E402


def play_round(game: Game) -> int:
    game.start_round()
    moves = 0
    while game.phase is not Phase.FINISHED:
        seat = game.current_player_index
        if game.phase is Phase.BIDDING:
            ok = game.bid(seat, ai.should_bid(game.players[seat].hand, game.rng))
        else:
            ok = game.play(seat, ai.choose_play(game, seat))
        moves += 1
        if not ok:
            raise RuntimeError(f"非法动作: phase={game.phase} seat={seat}")
        if moves > 2000:
            raise RuntimeError("对局步数过多，可能卡死")
    return moves


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--games", type=int, default=200)
    parser.add_argument("--seed", type=int, default=1)
    args = parser.parse_args()

    rng = random.Random(args.seed)
    game = Game(rng=rng)
    landlord_wins = 0
    total_moves = 0
    max_moves = 0
    start = time.time()
    for _ in range(args.games):
        moves = play_round(game)
        total_moves += moves
        max_moves = max(max_moves, moves)
        landlord_wins += game.winner == "landlord"

    elapsed = time.time() - start
    print(f"完成 {args.games} 局，用时 {elapsed:.2f}s")
    print(f"地主胜 {landlord_wins} / 农民胜 {args.games - landlord_wins}")
    print(f"平均动作数 {total_moves / args.games:.1f}，单局最多 {max_moves}")


if __name__ == "__main__":
    main()
