import os
import unittest

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame

from doudizhu import ai
from doudizhu.game import Phase
from doudizhu.ui import theme
from doudizhu.ui.app import GameApp


class UISmokeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = GameApp()

    @classmethod
    def tearDownClass(cls):
        cls.app.shutdown()

    def setUp(self):
        self.app = type(self).app

    def test_01_draw_all_screens(self):
        app = self.app
        for screen in ("menu", "join", "room", "game"):
            app.screen_name = screen
            app.draw()
        app.screen_name = "menu"
        app.error = ""
        app.draw()

    def test_02_offline_round_through_ui(self):
        app = self.app
        app.on_button("menu_offline")
        self.assertEqual(app.screen_name, "game")
        self.assertIs(app.game.phase, Phase.WAITING)
        app.draw()

        app.on_button("game_start")
        self.assertIs(app.game.phase, Phase.BIDDING)

        steps = 0
        while app.game.phase is not Phase.FINISHED and steps < 1500:
            steps += 1
            app.update(0.1)
            app.draw()
            game = app.game
            if game.phase is Phase.BIDDING and game.current_player_index == app.seat:
                app.on_button("bid_yes")
            elif game.phase is Phase.PLAYING and game.current_player_index == app.seat:
                cards = ai.choose_play(game, app.seat)
                if cards:
                    app.selected = list(cards)
                    app.on_button("play")
                else:
                    app.on_button("pass")
        self.assertIs(app.game.phase, Phase.FINISHED, f"steps={steps}")
        self.assertIn(app.game.winner, ("landlord", "farmer"))
        app.draw()  # 结算浮层

        app.on_button("restart")
        self.assertIs(app.game.phase, Phase.BIDDING)
        app.draw()
        app.selected = list(app.game.players[app.seat].hand[:1])
        app.on_button("hint")
        app.on_button("leave_game")
        self.assertEqual(app.screen_name, "menu")

    def test_03_admin_login_and_pick(self):
        app = self.app
        app.on_button("menu_offline")
        app.open_admin_login()
        app.inputs["admin_user"].value = "boss"
        app.inputs["admin_pass"].value = "secret"
        os.environ["DOUDIZHU_ADMIN_USER"] = "boss"
        os.environ["DOUDIZHU_ADMIN_PASSWORD"] = "secret"
        try:
            app.submit_admin_login()
            self.assertTrue(app.admin_mode)
            app.open_card_pick()
            app.draw()
            app.admin_picked = list(app.game.players[0].hand[:5]) if app.game.players[0].hand else []
            app.confirm_card_pick()
            app.on_button("admin_open")
            app.close_admin_login()
            app.leave_game()
            self.assertFalse(app.admin_mode)
        finally:
            del os.environ["DOUDIZHU_ADMIN_USER"]
            del os.environ["DOUDIZHU_ADMIN_PASSWORD"]

    def test_04_window_scaling_and_mouse_mapping(self):
        app = self.app
        app.screen_name = "menu"
        app.error = ""
        app.window = pygame.display.set_mode((theme.W, theme.H), pygame.RESIZABLE)
        app.draw()
        self.assertEqual(app.to_logical((0, 0)), (0, 0))
        self.assertEqual(app.to_logical((640, 400)), (640, 400))

        # 缩放到 1024×640（0.8 倍）
        app.window = pygame.display.set_mode((1024, 640), pygame.RESIZABLE)
        app.draw()
        self.assertEqual(app.to_logical((512, 320)), (640, 400))
        self.assertEqual(app.to_logical((0, 0)), (0, 0))
        self.assertIsNone(app.to_logical((-5, 10)))
        self.assertEqual(app.to_logical((512, 321)), (640, 401))

        # 16:10 以外的窗口：左右留黑边，黑边区域点击无效
        app.window = pygame.display.set_mode((1280, 700), pygame.RESIZABLE)
        app.draw()
        self.assertIsNone(app.to_logical((20, 100)))
        self.assertEqual(app.to_logical((80 + 560, 350)), (640, 400))

        # 过小的 VIDEORESIZE 会被夹到最小尺寸
        app.handle_event(pygame.event.Event(pygame.VIDEORESIZE, {"w": 500, "h": 400, "size": (500, 400)}))
        self.assertEqual(app.window.get_size(), (theme.MIN_W, theme.MIN_H))

        app.window = pygame.display.set_mode((theme.W, theme.H), pygame.RESIZABLE)
        app.draw()
        self.assertEqual(app.to_logical((640, 400)), (640, 400))


if __name__ == "__main__":
    unittest.main()
