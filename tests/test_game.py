import os
import subprocess
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

import pygame

from scripts.game import Game, board_cell_at, draw_game, format_probability, run_game
from scripts.player import ROUTES
from scripts.step import DIE_FACE_COUNT, PLAYER_ORDER


class GameTests(unittest.TestCase):
    def test_game_imports_when_scripts_directory_is_on_python_path(self):
        project_root = Path(__file__).resolve().parents[1]
        result = subprocess.run(
            [
                sys.executable,
                "-c",
                "import sys; sys.path.insert(0, 'scripts'); import game; game.Game()",
            ],
            cwd=project_root,
            env={**os.environ, "SDL_VIDEODRIVER": "dummy"},
            capture_output=True,
            text=True,
        )

        self.assertEqual(result.returncode, 0, result.stderr)

    def test_all_four_players_start_with_probability_at_their_route_start(self):
        game = Game()

        self.assertEqual(tuple(game.dice), PLAYER_ORDER)
        for color in PLAYER_ORDER:
            with self.subTest(color=color):
                self.assertEqual(game.field(color)[0], 1.0)
                self.assertEqual(sum(game.field(color)), 1.0)

    def test_adding_dice_is_not_limited_by_an_undocumented_fixed_cap(self):
        game = Game()

        for _ in range(len(PLAYER_ORDER)):
            game.add_die("red")

        self.assertEqual(len(game.dice["red"]), len(PLAYER_ORDER) + 1)
        self.assertEqual(sum(game.field("red")), len(PLAYER_ORDER) + 1)

    def test_clicking_active_players_cell_steps_probability_and_rotates_turn(self):
        game = Game()
        red_start = ROUTES["red"][0]

        self.assertTrue(game.step_current_player(red_start))

        self.assertEqual(game.current_player, "green")
        self.assertEqual(game.field("red")[0], 0.0)
        for step in range(1, DIE_FACE_COUNT + 1):
            self.assertAlmostEqual(game.field("red")[step], 1 / 6)
        self.assertEqual(game.field("green")[0], 1.0)

    def test_clicking_cell_without_active_probability_does_not_advance_turn(self):
        game = Game()

        self.assertFalse(game.step_current_player(ROUTES["green"][0]))
        self.assertFalse(game.step_current_player((7, 7)))

        self.assertEqual(game.current_player, "red")
        self.assertEqual(game.turn_count, 0)

    def test_measurement_samples_once_per_die_and_localizes_each_outcome(self):
        game = Game()
        game.add_die("red")
        red_route = ROUTES["red"]
        game.board[red_route[0]]["red"] = 0.0
        game.board[red_route[1]]["red"] = 0.5
        game.board[red_route[2]]["red"] = 1.5
        red_weights = game.field("red")
        red_die_weights = game.dice["red"]

        with patch(
            "scripts.step.random.choices",
            side_effect=[[1], [2], [3], [4], [5]],
        ) as choices:
            measured = game.measure_all()

        self.assertEqual(measured, {"red": [1, 2], "green": [3], "blue": [4], "yellow": [5]})
        self.assertEqual(len(choices.call_args_list), 5)
        self.assertEqual(choices.call_args_list[0].kwargs["k"], 1)
        self.assertEqual(choices.call_args_list[0].kwargs["weights"], red_die_weights[0])
        self.assertEqual(choices.call_args_list[1].kwargs["weights"], red_die_weights[1])
        self.assertEqual(sum(red_weights), 2)
        for color in PLAYER_ORDER:
            with self.subTest(color=color):
                dice = game.dice[color]
                self.assertEqual(len(dice), 2 if color == "red" else 1)
                for die in dice:
                    self.assertAlmostEqual(sum(die), 1.0)
                    self.assertEqual(sum(probability > 0 for probability in die), 1)

    def test_probability_format_shows_two_decimal_places(self):
        self.assertEqual(format_probability(1 / 6), "16.67%")

    def test_valid_board_click_maps_to_global_grid_coordinate(self):
        size = (1280, 900)
        coordinate = ROUTES["blue"][0]

        self.assertEqual(board_cell_at((1100, 450), size), None)
        self.assertEqual(board_cell_at((693, 82), size), coordinate)

    def test_board_and_probability_markers_render_headlessly(self):
        with patch.dict(os.environ, {"SDL_VIDEODRIVER": "dummy"}):
            pygame.init()
            screen = pygame.Surface((1280, 900))
            draw_game(screen, Game())
            self.assertEqual(screen.get_at((0, 0)), (0, 0, 0, 255))
            pygame.quit()

    def test_game_loop_closes_cleanly_on_window_close(self):
        with patch.dict(os.environ, {"SDL_VIDEODRIVER": "dummy"}):
            close_event = pygame.event.Event(pygame.QUIT)
            with patch("scripts.game.pygame.event.get", return_value=[close_event]):
                run_game(fullscreen=False)

        self.assertFalse(pygame.get_init())

    def test_measure_hotkey_measures_all_teams(self):
        with patch.dict(os.environ, {"SDL_VIDEODRIVER": "dummy"}):
            events = [
                pygame.event.Event(pygame.KEYDOWN, key=pygame.K_m),
                pygame.event.Event(pygame.QUIT),
            ]
            with patch("scripts.game.pygame.event.get", return_value=events), patch.object(
                Game, "measure_all"
            ) as measure:
                run_game(fullscreen=False)

        measure.assert_called_once_with()


if __name__ == "__main__":
    unittest.main()