"""无头渲染各界面为 PNG，便于人工检查布局与配色。

用法：
    python scripts/preview_ui.py [--out .qa/ui] [--size 1280x800]
"""
from __future__ import annotations

import argparse
import os
import random
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
os.environ.setdefault("DOUDIZHU_NO_ANIM", "1")

import pygame  # noqa: E402

from doudizhu.game import Game, Phase  # noqa: E402
from doudizhu.rules import identify  # noqa: E402
from doudizhu.ui.app import GameApp  # noqa: E402
from tests.helpers import hand  # noqa: E402


class FakeServer:
    port = 5000

    def __init__(self, connected: bool):
        self.connected = connected

    def all_connected(self) -> bool:
        return self.connected


class FakeClient:
    room = "4821"
    seat = 1


def playing_game() -> Game:
    """真实发牌 + 电脑A 出了一张单牌（保证所有手牌互不重复）。"""
    game = Game(rng=random.Random(5))
    game.start_round(rng=random.Random(5))
    game.current_player_index = 0
    game.bid(0, True)
    table_card = game.players[1].hand[0]
    game.players[1].hand.remove(table_card)
    game.players[2].passed = True
    game.pass_count = 1
    game.last_play = [table_card]
    game.last_combo = identify(game.last_play)
    game.last_play_player = 1
    game.played_cards = list(game.last_play)
    game.current_player_index = 0
    return game


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", default=".qa/ui")
    parser.add_argument("--size", default="1280x800")
    args = parser.parse_args()
    os.makedirs(args.out, exist_ok=True)
    width, height = (int(part) for part in args.size.lower().split("x"))

    app = GameApp()
    if (width, height) != (1280, 800):
        app.window = pygame.display.set_mode((width, height), pygame.RESIZABLE)

    def shot(name: str, window: bool = False) -> None:
        app.draw()
        target = app.window if window else app.screen
        suffix = "" if not window else f"-window{width}x{height}"
        pygame.image.save(target, os.path.join(args.out, f"{name}{suffix}.png"))

    # 1) 主菜单
    app.screen_name = "menu"
    app.error = ""
    shot("01-menu")

    # 2) 加入房间
    app.on_button("menu_join")
    app.inputs["join_room"].value = "4821"
    app.focus_key = "join_room"
    shot("02-join")

    # 3) 房间等待（房主）
    app.mode = "host"
    app.screen_name = "room"
    app.focus_key = None
    app.host_ip = "192.168.1.23"
    app.room = {
        "room": "4821",
        "seats": [
            {"seat": 0, "name": "房主", "connected": True},
            {"seat": 1, "name": "小明", "connected": True},
            {"seat": 2, "name": "玩家3", "connected": False},
        ],
    }
    app.server = FakeServer(False)
    shot("03-room-host")
    app.room["seats"][2] = {"seat": 2, "name": "小红", "connected": True}
    app.server = FakeServer(True)
    shot("04-room-host-ready")

    # 4) 房间等待（客户端）
    app.mode = "client"
    app.room["seats"][2] = {"seat": 2, "name": "玩家3", "connected": False}
    app.client = FakeClient()
    shot("05-room-client")

    # 5) 叫地主
    app.mode = "offline"
    app.seat = 0
    app.server = None
    app.client = None
    app.screen_name = "game"
    app.game = Game(rng=random.Random(5))
    app.game.start_round(rng=random.Random(5))
    app.game.current_player_index = 0
    app.selected = []
    shot("06-game-bidding")

    # 6) 出牌中（选了两张牌）
    app.game = playing_game()
    app.selected = list(app.game.players[0].hand[-2:])
    shot("07-game-playing")

    # 7) 20 张手牌（地主），对手快走完
    app.game = playing_game()
    app.game.players[1].hand = hand("4")
    app.game.players[2].hand = hand("5 5")
    app.game.current_player_index = 0
    app.selected = []
    shot("08-game-endgame")

    # 8) 结算（离线）
    app.game.phase = Phase.FINISHED
    app.game.winner = "farmer"
    app.game.landlord_index = 0
    app.game.winner_seat = 1
    app.game.multiplier = 4
    shot("09-game-finished")

    # 9) 管理员登录
    app.admin_mode = False
    app.open_admin_login()
    app.inputs["admin_user"].value = "admin"
    app.inputs["admin_pass"].value = "******"
    app.admin_error = "未配置管理员账号（设置 DOUDIZHU_ADMIN_USER / DOUDIZHU_ADMIN_PASSWORD）"
    shot("10-admin-login")
    app.close_admin_login()

    # 10) 选牌浮层
    app.admin_mode = True
    app.game.phase = Phase.FINISHED
    app.open_card_pick()
    app.admin_picked = hand("3 3 3 4 5 6 7 8 9 10 J Q K A 2 w W")
    shot("11-card-picker")

    # 11) 窗口缩放验证（非 1280x800 时同时保存窗口画面）
    app.show_card_pick = False
    app.admin_mode = False
    app.screen_name = "menu"
    app.on_button("menu_offline")
    app.game = Game(rng=random.Random(5))
    app.game.start_round(rng=random.Random(5))
    app.game.current_player_index = 0
    app.game.bid(0, True)
    app.game = playing_game()
    app.selected = list(app.game.players[0].hand[-2:])
    if (width, height) != (1280, 800):
        shot("12-game-scaled", window=True)
    else:
        shot("12-game-1280x800")

    app.shutdown()
    print(f"screens saved to {os.path.abspath(args.out)}")


if __name__ == "__main__":
    main()
