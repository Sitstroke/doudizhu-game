import os
import tempfile
import unittest

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame

from doudizhu.ui import assets, draw, icons, theme


class UIAssetTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        pygame.init()
        pygame.display.set_mode((theme.W, theme.H))

    def tearDown(self):
        os.environ.pop("DOUDIZHU_ASSETS_DIR", None)
        assets.clear_asset_cache()
        draw.clear_draw_cache()

    def test_required_assets_exist(self):
        for name, filename in assets.ICON_FILES.items():
            self.assertTrue(os.path.exists(assets.asset_path("icons", filename)), name)
        self.assertTrue(os.path.exists(assets.asset_path("textures", "felt.jpg")))
        self.assertTrue(os.path.isdir(os.path.dirname(assets.title_font_path() or "")))
        self.assertIsNotNone(assets.title_font_path())
        self.assertTrue(os.path.exists(assets.asset_path("fonts", "SmileySans-Oblique-OFL.txt")))

    def test_credits_cover_all_sources(self):
        credits_path = assets.asset_path("CREDITS.md")
        with open(credits_path, encoding="utf-8") as handle:
            credits = handle.read()
        for needle in ("ambientcg.com/a/Fabric086", "kenney.nl/assets/board-game-icons", "atelier-anchor/smiley-sans", "CC0", "SIL Open Font License"):
            self.assertIn(needle, credits)
        for name in ("Kenney-Board-Game-Icons-License.txt", "SmileySans-Oblique-OFL.txt"):
            self.assertTrue(os.path.exists(assets.asset_path("icons", name)) or os.path.exists(assets.asset_path("fonts", name)), name)

    def test_icons_load_and_tint(self):
        for name in assets.ICON_FILES:
            image = assets.icon(name, 24, (232, 194, 106))
            self.assertIsNotNone(image, name)
            self.assertEqual(image.get_size(), (24, 24), name)
        self.assertIsNotNone(assets.felt_texture())

    def test_fallback_when_assets_missing(self):
        with tempfile.TemporaryDirectory() as empty:
            os.environ["DOUDIZHU_ASSETS_DIR"] = empty
            assets.clear_asset_cache()
            draw.clear_draw_cache()
            self.assertIsNone(assets.title_font_path())
            self.assertIsNone(assets.felt_texture())
            self.assertIsNone(assets.icon("landlord", 24, theme.GOLD))
            self.assertIsNone(assets.icon("play", 24, theme.TEXT))

            # 矢量回退仍然可用
            spade = icons.get_icon("suit_spades", 24, theme.GOLD)
            self.assertIsNotNone(spade)
            self.assertEqual(spade.get_size(), (24, 24))
            crown = icons.get_icon("landlord", 24, theme.GOLD)
            self.assertIsNotNone(crown)
            self.assertEqual(crown.get_size(), (24, 24))
            self.assertIsNone(icons.get_icon("play", 24, theme.TEXT))

            # 没有字体/贴图时主循环仍能构造界面与背景
            fonts = theme.Fonts()
            self.assertIsNone(fonts.title_path)
            self.assertIsNotNone(fonts.get(24, title=True))
            background = draw.table_background()
            self.assertEqual(background.get_size(), (theme.W, theme.H))


if __name__ == "__main__":
    unittest.main()
