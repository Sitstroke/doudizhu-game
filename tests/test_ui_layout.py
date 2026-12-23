import os
import unittest

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame

from doudizhu.ui import admin_view, draw, layout, theme


class UILayoutTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        pygame.init()
        pygame.display.set_mode((theme.W, theme.H))

    def test_panels_inside_screen_and_disjoint(self):
        panels = [layout.LEFT_PANEL, layout.RIGHT_PANEL, layout.SELF_PANEL, layout.RESULT_PANEL]
        screen = pygame.Rect(0, 0, theme.W, theme.H)
        for rect in panels:
            self.assertTrue(screen.contains(rect), rect)
        for i, a in enumerate(panels[:3]):
            for b in panels[:3][i + 1:]:
                self.assertFalse(a.colliderect(b), (a, b))

    def test_hand_positions_never_overflow(self):
        screen = pygame.Rect(0, 0, theme.W, theme.H)
        for count in range(1, 21):
            positions = layout.hand_positions(count)
            self.assertEqual(len(positions), count)
            for x, y in positions:
                rect = pygame.Rect(x, y, *layout.HAND_SIZE)
                self.assertTrue(screen.contains(rect), (count, rect))
                self.assertFalse(rect.colliderect(layout.SELF_PANEL), (count, rect))
                # 选中抬起后仍在屏幕内
                self.assertGreaterEqual(y - 26, 0)

    def test_opponent_and_bottom_cards_layout(self):
        screen = pygame.Rect(0, 0, theme.W, theme.H)
        for count in range(1, 21):
            for x, y in layout.opponent_row_positions(count):
                rect = pygame.Rect(x, y, *layout.HAND_SIZE)
                self.assertTrue(screen.contains(rect))
                self.assertFalse(rect.colliderect(layout.LEFT_PANEL))
                self.assertFalse(rect.colliderect(layout.RIGHT_PANEL))
            for x, y in layout.opponent_col_positions(count):
                rect = pygame.Rect(x, y, *layout.HAND_SIZE)
                self.assertTrue(screen.contains(rect), rect)
                self.assertFalse(rect.colliderect(layout.RIGHT_PANEL))

        for x, y in layout.bottom_card_positions(3):
            rect = pygame.Rect(x, y, *layout.BOTTOM_CARD_SIZE)
            self.assertTrue(screen.contains(rect))
            for hx, hy in layout.opponent_row_positions(20):
                self.assertFalse(rect.colliderect(pygame.Rect(hx, hy, *layout.HAND_SIZE)))

    def test_last_play_and_controls(self):
        screen = pygame.Rect(0, 0, theme.W, theme.H)
        for count in range(1, 21):
            for x, y in layout.last_play_positions(count):
                self.assertTrue(screen.contains(pygame.Rect(x, y, *layout.HAND_SIZE)))
        controls = layout.control_rects(3)
        self.assertEqual(len(controls), 3)
        for i, rect in enumerate(controls):
            self.assertTrue(screen.contains(rect), rect)
            for other in controls[i + 1:]:
                self.assertFalse(rect.colliderect(other))
            for x, y in layout.hand_positions(20):
                self.assertFalse(rect.colliderect(pygame.Rect(x, y, *layout.HAND_SIZE)))

    def test_overlay_layouts_inside_panels(self):
        cards = admin_view.picker_layout()
        self.assertEqual(len(cards), 54)
        self.assertEqual(len({card for card, _ in cards}), 54)
        for i, (card, rect) in enumerate(cards):
            self.assertTrue(admin_view.PICK_PANEL.contains(rect), (card, rect))
            for _other, other_rect in cards[i + 1:]:
                self.assertFalse(rect.colliderect(other_rect), (card, other_rect))
        self.assertTrue(admin_view.PICK_PANEL.contains(admin_view.PICK_OK_RECT))
        self.assertTrue(admin_view.PICK_PANEL.contains(admin_view.PICK_CANCEL_RECT))

        self.assertTrue(admin_view.LOGIN_PANEL.contains(admin_view.LOGIN_USER_RECT))
        self.assertTrue(admin_view.LOGIN_PANEL.contains(admin_view.LOGIN_PASS_RECT))
        self.assertTrue(admin_view.LOGIN_PANEL.contains(admin_view.LOGIN_OK_RECT))
        self.assertTrue(admin_view.LOGIN_PANEL.contains(admin_view.LOGIN_CANCEL_RECT))
        self.assertFalse(admin_view.LOGIN_USER_RECT.colliderect(admin_view.LOGIN_PASS_RECT))

    def test_vector_graphics_are_drawn(self):
        for kind in ("♠", "♥", "♣", "♦"):
            surface = draw.suit_surface(kind, 32, (255, 255, 255))
            self.assertEqual(surface.get_size(), (32, 32))
            self.assertGreater(pygame.mask.from_surface(surface).count(), 10, kind)
        crown = draw.crown_surface(24)
        self.assertEqual(crown.get_size(), (24, 24))
        self.assertGreater(pygame.mask.from_surface(crown).count(), 10)
        chip = draw.chip_surface(24)
        self.assertEqual(chip.get_size(), (24, 24))
        panel = pygame.Surface((theme.W, theme.H))
        draw.draw_panel(panel, pygame.Rect(20, 20, 200, 100))
        self.assertGreater(pygame.mask.from_surface(panel).count(), 100)


if __name__ == "__main__":
    unittest.main()
