import os
import unittest
from unittest.mock import patch

import pygame

from scripts import start_menu


class StartMenuTests(unittest.TestCase):
    def setUp(self):
        pygame.quit()
        self.video_driver = patch.dict(os.environ, {"SDL_VIDEODRIVER": "dummy"})
        self.video_driver.start()

    def tearDown(self):
        pygame.quit()
        self.video_driver.stop()

    def test_start_launches_game_loop(self):
        events = [pygame.event.Event(pygame.KEYDOWN, key=pygame.K_RETURN)]
        with patch("scripts.start_menu.pygame.event.get", side_effect=[events]), patch.object(
            start_menu.display, "run"
        ) as game_loop:
            start_menu.run()

        game_loop.assert_called_once_with(fullscreen=True)

    def test_settings_can_toggle_fullscreen_off_before_start(self):
        events = [
            pygame.event.Event(pygame.KEYDOWN, key=pygame.K_s),
            pygame.event.Event(pygame.KEYDOWN, key=pygame.K_f),
            pygame.event.Event(pygame.KEYDOWN, key=pygame.K_ESCAPE),
            pygame.event.Event(pygame.KEYDOWN, key=pygame.K_RETURN),
        ]
        with patch("scripts.start_menu.pygame.event.get", side_effect=[[event] for event in events]), patch.object(
            start_menu.display, "run"
        ) as game_loop:
            start_menu.run()

        game_loop.assert_called_once_with(fullscreen=False)

    def test_exit_button_closes_without_starting_game(self):
        def click_exit():
            size = pygame.display.get_surface().get_size()
            _, buttons = start_menu._button_layout(size, "main", True)
            return [
                pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=buttons["exit"].center)
            ]

        with patch("scripts.start_menu.pygame.event.get", side_effect=click_exit), patch.object(
            start_menu.display, "run"
        ) as game_loop:
            start_menu.run()

        game_loop.assert_not_called()
        self.assertFalse(pygame.get_init())


if __name__ == "__main__":
    unittest.main()