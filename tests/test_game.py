import os
import subprocess
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

import pygame

from scripts.board import CELL_COLORS
from scripts.display import cell_radius, grid_metrics, grid_to_screen
from scripts.game import (
    BUTTON_LABEL_HORIZONTAL_PADDING,
    PROBABILITY_CELL_WIDTH_RATIO,
    Game,
    add_die_button_rect,
    board_cell_at,
    button_label_font,
    draw_game,
    format_probability,
    measure_button_rect,
    probability_label_font,
    run_game,
)
from scripts.player import ROUTES
from scripts.step import DIE_FACE_COUNT, MAX_DICE, PLAYER_ORDER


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

    def test_adding_dice_stops_at_four_per_player(self):
        game = Game()

        for _ in range(MAX_DICE - 1):
            game.add_die("red")

        self.assertEqual(len(game.dice["red"]), MAX_DICE)
        self.assertEqual(sum(game.field("red")), MAX_DICE)
        with self.assertRaises(ValueError):
            game.add_die("red")

    def test_add_die_action_requires_an_empty_spawn_and_skips_the_turn(self):
        game = Game()

        self.assertFalse(game.add_die_for_current_player())
        self.assertEqual(game.current_player, "red")
        self.assertEqual(game.turn_count, 0)
        self.assertEqual(sum(game.field("red")), 1.0)

        for color in PLAYER_ORDER:
            self.assertTrue(game.step_current_player(ROUTES[color][0]))

        self.assertEqual(game.current_player, "red")
        self.assertTrue(game.add_die_for_current_player())
        self.assertEqual(game.current_player, "yellow")
        self.assertEqual(game.turn_count, len(PLAYER_ORDER) + 1)
        self.assertEqual(sum(game.field("red")), 2.0)
        self.assertGreater(game.board[ROUTES["red"][0]]["red"], 0.0)

    def test_player_turn_order_is_clockwise(self):
        game = Game()
        clockwise_order = ("red", "yellow", "green", "blue")

        for color, next_color in zip(clockwise_order, clockwise_order[1:] + clockwise_order[:1]):
            with self.subTest(color=color):
                self.assertEqual(game.current_player, color)
                self.assertTrue(game.step_current_player(ROUTES[color][0]))
                self.assertEqual(game.current_player, next_color)

    def test_clicking_active_players_cell_steps_probability_and_rotates_turn(self):
        game = Game()
        red_start = ROUTES["red"][0]

        self.assertTrue(game.step_current_player(red_start))

        self.assertEqual(game.current_player, "yellow")
        self.assertEqual(game.field("red")[0], 0.0)
        for step in range(1, DIE_FACE_COUNT + 1):
            self.assertAlmostEqual(game.field("red")[step], 1 / 6)
        self.assertEqual(game.field("yellow")[0], 1.0)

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

        self.assertEqual(measured, {"red": [1, 2], "yellow": [3], "green": [4], "blue": [5]})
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

    def test_probability_labels_fit_within_their_grid_cells(self):
        pygame.font.init()
        for screen_size in ((960, 640), (1280, 900), (1920, 1080)):
            spacing, _, _ = grid_metrics(screen_size)
            font_cache = {}
            for probability in (0.2824, 1, 1.5, 2):
                text = format_probability(probability)
                font = probability_label_font(text, spacing, font_cache)
                self.assertLessEqual(
                    font.size(text)[0], round(spacing * PROBABILITY_CELL_WIDTH_RATIO)
                )

    def test_action_button_labels_fit_at_fullscreen_sizes(self):
        pygame.font.init()
        for size in ((400, 225), (960, 640), (1920, 1080)):
            with self.subTest(size=size):
                buttons = (
                    ("Measure all dice (M)", 32, measure_button_rect(size)),
                    ("Add die (A)", 25, add_die_button_rect(size)),
                )
                for label, font_size, button in buttons:
                    font = button_label_font(label, font_size, button)
                    self.assertLessEqual(
                        font.size(label)[0], button.width - 2 * BUTTON_LABEL_HORIZONTAL_PADDING
                    )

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

    def test_dice_sharing_a_cell_render_as_one_combined_marker(self):
        screen_size = (1280, 900)
        with patch.dict(os.environ, {"SDL_VIDEODRIVER": "dummy"}):
            pygame.init()
            try:
                game = Game()
                game.add_die("red")
                red_route = ROUTES["red"]
                for cell in red_route.values():
                    game.board[cell]["red"] = 0.0
                game.board[red_route[1]]["red"] = 0.5
                game.board[red_route[2]]["red"] = 1.5
                screen = pygame.Surface(screen_size)
                shared_center = grid_to_screen(screen_size, red_route[2])

                with patch(
                    "scripts.game.pygame.draw.circle", wraps=pygame.draw.circle
                ) as draw_circle:
                    draw_game(screen, game)

                markers = [
                    call
                    for call in draw_circle.call_args_list
                    if call.args[1] == CELL_COLORS["red"]
                    and call.args[2] == shared_center
                    and call.args[3] < cell_radius(grid_metrics(screen_size)[0])
                ]
                self.assertEqual(len(markers), 1)
            finally:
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

    def test_add_die_hotkey_uses_the_current_player_action(self):
        with patch.dict(os.environ, {"SDL_VIDEODRIVER": "dummy"}):
            events = [
                pygame.event.Event(pygame.KEYDOWN, key=pygame.K_a),
                pygame.event.Event(pygame.QUIT),
            ]
            with patch("scripts.game.pygame.event.get", return_value=events), patch.object(
                Game, "add_die_for_current_player", return_value=False
            ) as add_die:
                run_game(fullscreen=False)

        add_die.assert_called_once_with()

    def test_add_die_button_uses_the_current_player_action(self):
        with patch.dict(os.environ, {"SDL_VIDEODRIVER": "dummy"}):
            events = [
                pygame.event.Event(
                    pygame.MOUSEBUTTONDOWN,
                    button=1,
                    pos=add_die_button_rect((960, 640)).center,
                ),
                pygame.event.Event(pygame.QUIT),
            ]
            with patch("scripts.game.pygame.event.get", return_value=events), patch.object(
                Game, "add_die_for_current_player", return_value=False
            ) as add_die:
                run_game(fullscreen=False)

        add_die.assert_called_once_with()


if __name__ == "__main__":
    unittest.main()