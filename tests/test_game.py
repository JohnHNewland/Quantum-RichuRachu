import os
import subprocess
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

import pygame

from scripts.board import CELL_COLORS, HOME_CELLS
from scripts.display import DEFAULT_WINDOW_SIZE, cell_radius, grid_metrics, grid_to_screen
from scripts.game import (
    BUTTON_LABEL_HORIZONTAL_PADDING,
    PROBABILITY_CELL_WIDTH_RATIO,
    Game,
    board_cell_at,
    button_label_font,
    draw_game,
    format_probability,
    measure_button_rect,
    probability_label_font,
    release_die_button_rect,
    run_game,
    winner_button_rects,
)
from scripts.player import ROUTES
from scripts.step import (
    DIE_FACE_COUNT,
    MAX_DICE,
    PLAYER_ORDER,
    STARTING_DICE_COUNT,
    STARTING_TRACK_DICE,
)


class GameTests(unittest.TestCase):
    def game_with_dice_count(self, dice_count):
        with patch("scripts.step.STARTING_DICE_COUNT", dice_count):
            return Game()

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

    def test_each_player_starts_with_one_die_on_track(self):
        game = Game()

        self.assertEqual(tuple(game.dice), PLAYER_ORDER)
        for color in PLAYER_ORDER:
            with self.subTest(color=color):
                self.assertEqual(game.field(color)[0], STARTING_TRACK_DICE)
                self.assertEqual(
                    game.home_dice[color],
                    HOME_CELLS[color][
                        len(HOME_CELLS[color]) - STARTING_DICE_COUNT + STARTING_TRACK_DICE:
                    ],
                )
                self.assertEqual(len(game.dice[color]), STARTING_DICE_COUNT)
                for die in game.dice[color]:
                    self.assertEqual(sum(die), 1.0)

    def test_starting_dice_count_can_be_lower_than_the_maximum(self):
        with patch("scripts.step.STARTING_DICE_COUNT", 2):
            game = Game()

        for color in PLAYER_ORDER:
            with self.subTest(color=color):
                self.assertEqual(len(game.dice[color]), 2)
                self.assertEqual(len(game.home_dice[color]), 1)
                self.assertEqual(game.field(color)[0], STARTING_TRACK_DICE)

    def test_starting_dice_count_cannot_exceed_the_maximum(self):
        with patch("scripts.step.STARTING_DICE_COUNT", MAX_DICE + 1):
            with self.assertRaises(ValueError):
                Game()

    def test_player_wins_when_all_dice_occupy_distinct_final_positions(self):
        game = Game()
        route = ROUTES["red"]
        game.home_dice["red"].clear()
        for cell in route.values():
            game.board[cell]["red"] = 0.0
        for step in range(max(route) - MAX_DICE + 1, max(route) + 1):
            game.board[route[step]]["red"] = 1.0

        self.assertEqual(game.winner, "red")
        self.assertFalse(game.step_current_player(route[max(route)]))

    def test_final_positions_scale_to_the_current_dice_count(self):
        with patch("scripts.step.STARTING_DICE_COUNT", 2):
            game = Game()

        route = ROUTES["red"]
        game.home_dice["red"].clear()
        for cell in route.values():
            game.board[cell]["red"] = 0.0
        game.board[route[max(route) - 1]]["red"] = 1.0
        game.board[route[max(route)]]["red"] = 1.0

        self.assertEqual(game.winner, "red")

    def test_partial_finish_probability_is_not_a_win(self):
        game = Game()
        route = ROUTES["red"]
        game.home_dice["red"].clear()
        for cell in route.values():
            game.board[cell]["red"] = 0.0
        game.board[route[max(route)]]["red"] = MAX_DICE - 0.5
        game.board[route[max(route) - 1]]["red"] = 0.5

        self.assertIsNone(game.winner)

    def test_winning_requires_all_four_dice(self):
        game = Game()
        route = ROUTES["red"]
        game.home_dice["red"].clear()
        for cell in route.values():
            game.board[cell]["red"] = 0.0
        game.board[route[max(route)]]["red"] = 2.0

        self.assertIsNone(game.winner)

    def test_starting_dice_can_fill_the_house_without_exceeding_the_maximum(self):
        game = self.game_with_dice_count(MAX_DICE)

        self.assertEqual(len(game.dice["red"]), MAX_DICE)
        self.assertEqual(
            len(game.home_dice["red"]),
            MAX_DICE - STARTING_TRACK_DICE,
        )
        self.assertTrue(set(game.home_dice["red"]).issubset(HOME_CELLS["red"]))

    def test_release_home_die_action_moves_die_to_free_spawn_without_creating_dice(self):
        game = self.game_with_dice_count(2)
        spawn_cell = ROUTES["red"][0]
        home_cell = game.home_dice["red"][0]
        game.step_from("red", spawn_cell)
        starting_dice_count = len(game.dice["red"])

        self.assertTrue(game.can_release_home_die())
        self.assertTrue(game.release_home_die_for_current_player())

        self.assertNotIn(home_cell, game.home_dice["red"])
        self.assertEqual(len(game.dice["red"]), starting_dice_count)
        self.assertEqual(game.board[spawn_cell]["red"], 1.0)
        self.assertEqual(game.current_player, "yellow")
        self.assertEqual(game.turn_count, 1)

    def test_release_home_die_action_does_not_release_when_spawn_is_occupied(self):
        game = self.game_with_dice_count(2)
        home_cell = game.home_dice["red"][0]

        self.assertGreater(game.board[ROUTES["red"][0]]["red"], 0.0)
        self.assertFalse(game.can_release_home_die())
        self.assertFalse(game.release_home_die_for_current_player())

        self.assertIn(home_cell, game.home_dice["red"])
        self.assertEqual(len(game.dice["red"]), 2)
        self.assertEqual(game.current_player, "red")
        self.assertEqual(game.turn_count, 0)

    def test_release_home_die_clears_probability_residue_at_an_empty_spawn(self):
        game = self.game_with_dice_count(2)
        spawn_cell = ROUTES["red"][0]
        game.board[spawn_cell]["red"] = 1e-13
        game.board[spawn_cell]["blue"] = 1e-13

        self.assertTrue(game.release_home_die_for_current_player())

        self.assertEqual(game.board[spawn_cell]["red"], 1.0)
        self.assertEqual(game.board[spawn_cell]["blue"], 0.0)

    def test_empty_house_cannot_create_a_die(self):
        game = Game()
        starting_dice_count = len(game.dice["red"])

        self.assertEqual(game.home_dice["red"], [])
        self.assertFalse(game.can_release_home_die())
        self.assertFalse(game.release_home_die_for_current_player())

        self.assertEqual(len(game.dice["red"]), starting_dice_count)
        self.assertEqual(game.home_dice["red"], [])
        self.assertEqual(game.current_player, "red")
        self.assertEqual(game.turn_count, 0)

    def test_player_turn_order_is_clockwise(self):
        game = self.game_with_dice_count(2)
        clockwise_order = ("red", "yellow", "green", "blue")

        for color, next_color in zip(clockwise_order, clockwise_order[1:] + clockwise_order[:1]):
            with self.subTest(color=color):
                self.assertEqual(game.current_player, color)
                game.step_from(color, ROUTES[color][0])
                self.assertTrue(game.step_current_player(game.home_dice[color][0]))
                self.assertEqual(game.current_player, next_color)

    def test_selected_players_alone_start_and_take_turns(self):
        game = Game(("green", "blue"))

        self.assertEqual(game.players, ("green", "blue"))
        self.assertEqual(game.current_player, "green")
        for color in ("red", "yellow"):
            self.assertEqual(sum(game.field(color)) + game.home_mass(color), 0)
        self.assertTrue(game.step_current_player(ROUTES["green"][0]))
        self.assertEqual(game.current_player, "blue")

    def test_clicking_a_home_die_does_not_release_when_spawn_is_occupied(self):
        game = self.game_with_dice_count(2)
        red_home = game.home_dice["red"][0]
        red_spawn = ROUTES["red"][0]
        game.board[red_spawn]["red"] = 0.25
        game.board[ROUTES["red"][1]]["red"] = 0.75

        self.assertFalse(game.step_current_player(red_home))

        self.assertEqual(game.home_dice["red"][0], red_home)
        self.assertEqual(game.board[red_spawn]["red"], 0.25)
        self.assertEqual(game.current_player, "red")
        self.assertEqual(game.turn_count, 0)

    def test_clicking_a_home_die_does_not_release_when_another_color_occupies_spawn(self):
        game = self.game_with_dice_count(2)
        red_home = game.home_dice["red"][0]
        red_spawn = ROUTES["red"][0]
        blue_spawn = ROUTES["blue"][0]
        game.board[red_spawn]["red"] = 0.0
        game.board[blue_spawn]["blue"] = 0.0
        game.board[red_spawn]["blue"] = 1.0

        self.assertFalse(game.step_current_player(red_home))

        self.assertIn(red_home, game.home_dice["red"])
        self.assertEqual(game.board[red_spawn]["blue"], 1.0)
        self.assertEqual(game.current_player, "red")
        self.assertEqual(game.turn_count, 0)

    def test_clicking_a_home_die_releases_it_and_advances_turn(self):
        game = self.game_with_dice_count(2)
        red_home = game.home_dice["red"][0]
        game.step_from("red", ROUTES["red"][0])

        self.assertTrue(game.step_current_player(red_home))

        self.assertEqual(game.current_player, "yellow")
        self.assertEqual(len(game.home_dice["red"]), 0)
        self.assertEqual(game.field("red")[0], 1.0)
        self.assertEqual(game.last_action, ("red", "home", 1.0))

    def test_each_house_die_releases_to_its_own_color_route(self):
        game = self.game_with_dice_count(MAX_DICE)

        for color in PLAYER_ORDER:
            spawn_cell = ROUTES[color][0]
            for home_cell in tuple(game.home_dice[color]):
                game.step_from(color, spawn_cell)
                self.assertTrue(game.release_die_from_home(color, home_cell))

            self.assertEqual(game.home_dice[color], [])
            self.assertEqual(game.board[spawn_cell][color], 1.0)
            self.assertEqual(sum(game.field(color)), MAX_DICE)

    def test_clicking_active_players_track_cell_spreads_spawn_die(self):
        game = Game()
        red_start = ROUTES["red"][0]

        self.assertTrue(game.step_current_player(red_start))

        self.assertEqual(game.current_player, "yellow")
        self.assertEqual(game.field("red")[0], 0.0)
        for step in range(1, DIE_FACE_COUNT + 1):
            self.assertAlmostEqual(game.field("red")[step], STARTING_TRACK_DICE / DIE_FACE_COUNT)
        self.assertEqual(
            len(game.home_dice["red"]),
            STARTING_DICE_COUNT - STARTING_TRACK_DICE,
        )

    def test_overshooting_the_finish_reflects_probability_back_along_the_route(self):
        game = Game()
        route = ROUTES["red"]
        finish_step = max(route)
        starting_step = finish_step - 2
        for cell in route.values():
            game.board[cell]["red"] = 0.0
        game.board[route[starting_step]]["red"] = 1.0

        game.step_from("red", route[starting_step])

        expected_steps = (finish_step - 1, finish_step, finish_step - 1,
                          finish_step - 2, finish_step - 3, finish_step - 4)
        field = game.field("red")
        for step in route:
            with self.subTest(step=step):
                self.assertAlmostEqual(field[step], expected_steps.count(step) / DIE_FACE_COUNT)

    def test_a_die_at_the_finish_reflects_overshoots_back_on_the_track(self):
        game = Game()
        route = ROUTES["red"]
        finish_step = max(route)
        for cell in route.values():
            game.board[cell]["red"] = 0.0
        game.board[route[finish_step]]["red"] = 1.0

        game.step_from("red", route[finish_step])

        expected_steps = tuple(finish_step - roll for roll in range(1, DIE_FACE_COUNT + 1))
        field = game.field("red")
        for step in route:
            with self.subTest(step=step):
                self.assertAlmostEqual(field[step], expected_steps.count(step) / DIE_FACE_COUNT)

    def test_measured_dice_in_locked_final_positions_cannot_move(self):
        game = Game()
        route = ROUTES["red"]
        game.home_dice["red"].clear()
        for cell in route.values():
            game.board[cell]["red"] = 0.0
        for step in (10, 20, max(route) - 1, max(route)):
            game.board[route[step]]["red"] = 1.0
        game.measure("red")

        self.assertEqual(game.locked_steps["red"], {max(route) - 1, max(route)})
        before = game.field("red")
        self.assertFalse(game.step_current_player(route[max(route) - 1]))

        self.assertEqual(game.field("red"), before)
        self.assertEqual(game.current_player, "red")
        self.assertEqual(game.turn_count, 0)

    def test_clicking_finished_die_does_not_report_missing_probability(self):
        game = Game()
        route = ROUTES["red"]
        finish_step = max(route)
        game.home_dice["red"].clear()
        for cell in route.values():
            game.board[cell]["red"] = 0.0
        game.board[route[10]]["red"] = 1.0
        game.board[route[finish_step]]["red"] = 1.0
        game.locked_steps["red"].add(finish_step)
        click_finished_die = pygame.event.Event(
            pygame.MOUSEBUTTONDOWN,
            button=1,
            pos=grid_to_screen(DEFAULT_WINDOW_SIZE, route[finish_step]),
        )
        quit_event = pygame.event.Event(pygame.QUIT)
        messages = []

        with patch.dict(os.environ, {"SDL_VIDEODRIVER": "dummy"}):
            with patch("scripts.game.pygame.event.get", return_value=[click_finished_die, quit_event]), patch(
                "scripts.game.Game", return_value=game
            ), patch(
                "scripts.game.draw_game",
                side_effect=lambda screen, rendered_game, message: messages.append(message),
            ):
                run_game(fullscreen=False)

        self.assertIn("finished", messages[-1].lower())
        self.assertNotIn("no red probability", messages[-1].lower())

    def test_finished_die_has_a_distinct_visual_marker(self):
        screen_size = (1280, 900)
        with patch.dict(os.environ, {"SDL_VIDEODRIVER": "dummy"}):
            pygame.init()
            try:
                game = Game()
                route = ROUTES["red"]
                finish_step = max(route)
                game.board[route[0]]["red"] = 0.0
                game.board[route[finish_step]]["red"] = 1.0
                game.locked_steps["red"].add(finish_step)
                screen = pygame.Surface(screen_size)
                finish_center = grid_to_screen(screen_size, route[finish_step])

                with patch(
                    "scripts.game.pygame.draw.circle", wraps=pygame.draw.circle
                ) as draw_circle:
                    draw_game(screen, game)

                self.assertTrue(
                    any(
                        call.args[1] == (255, 215, 0)
                        and call.args[2] == finish_center
                        for call in draw_circle.call_args_list
                    )
                )
            finally:
                pygame.quit()

    def test_measurement_places_colliding_finish_dice_in_distinct_final_positions(self):
        game = Game()
        route = ROUTES["red"]
        game.home_dice["red"].clear()
        for cell in route.values():
            game.board[cell]["red"] = 0.0
        game.board[route[0]]["red"] = MAX_DICE

        with patch("scripts.step.random.choices", return_value=[max(route)]):
            measured_steps = game.measure("red")

        self.assertEqual(
            measured_steps,
            [max(route), max(route) - 1, max(route) - 2, max(route) - 3],
        )
        self.assertEqual(game.winner, "red")

    def test_clicking_cell_without_active_probability_does_not_advance_turn(self):
        game = Game()

        self.assertFalse(game.step_current_player(ROUTES["green"][0]))
        self.assertFalse(game.step_current_player((7, 7)))

        self.assertEqual(game.current_player, "red")
        self.assertEqual(game.turn_count, 0)

    def test_measurement_skips_the_active_players_turn(self):
        game = Game()

        with patch("scripts.step.random.choices", return_value=[0]):
            game.measure_all()

        self.assertEqual(game.current_player, "yellow")
        self.assertEqual(game.turn_count, 1)

    def test_measurement_samples_once_per_die_and_localizes_each_outcome(self):
        game = Game()
        for color in PLAYER_ORDER:
            game.home_dice[color].clear()
            for cell in ROUTES[color].values():
                game.board[cell][color] = 0.0
            game.board[ROUTES[color][1]][color] = MAX_DICE
        red_route = ROUTES["red"]
        for cell in red_route.values():
            game.board[cell]["red"] = 0.0
        game.board[red_route[0]]["red"] = 0.0
        game.board[red_route[1]]["red"] = 0.5
        game.board[red_route[2]]["red"] = 1.5
        red_weights = game.field("red")
        red_die_weights = game.dice["red"]

        with patch(
            "scripts.step.random.choices",
            side_effect=[[1], [2]] + [[1] for _ in range(3 * MAX_DICE)],
        ) as choices:
            measured = game.measure_all()

        self.assertEqual(
            measured,
            {
                "red": [1, 2],
                "yellow": [1] * MAX_DICE,
                "green": [1] * MAX_DICE,
                "blue": [1] * MAX_DICE,
            },
        )
        self.assertEqual(len(choices.call_args_list), 2 + 3 * MAX_DICE)
        self.assertEqual(choices.call_args_list[0].kwargs["k"], 1)
        self.assertEqual(choices.call_args_list[0].kwargs["weights"], red_die_weights[0])
        self.assertEqual(choices.call_args_list[1].kwargs["weights"], red_die_weights[1])
        self.assertEqual(sum(red_weights), 2)
        for color in PLAYER_ORDER:
            with self.subTest(color=color):
                dice = game.dice[color]
                self.assertEqual(len(dice), 2 if color == "red" else MAX_DICE)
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
            try:
                screen_size = (1280, 900)
                screen = pygame.Surface(screen_size)
                game = self.game_with_dice_count(2)
                draw_game(screen, game)
                self.assertEqual(screen.get_at((0, 0)), (0, 0, 0, 255))
                for color in PLAYER_ORDER:
                    with self.subTest(color=color):
                        home_center = grid_to_screen(screen_size, game.home_dice[color][0])
                        self.assertEqual(screen.get_at(home_center)[:3], (255, 255, 255))
            finally:
                pygame.quit()

    def test_dice_sharing_a_cell_render_as_one_combined_marker(self):
        screen_size = (1280, 900)
        with patch.dict(os.environ, {"SDL_VIDEODRIVER": "dummy"}):
            pygame.init()
            try:
                game = Game()
                game.home_dice["red"].clear()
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

    def test_measure_hotkey_measures_all_teams_and_advances_turn(self):
        game = Game()
        with patch.dict(os.environ, {"SDL_VIDEODRIVER": "dummy"}):
            events = [
                pygame.event.Event(pygame.KEYDOWN, key=pygame.K_m),
                pygame.event.Event(pygame.QUIT),
            ]
            with patch("scripts.game.pygame.event.get", return_value=events), patch(
                "scripts.game.Game", return_value=game
            ), patch("scripts.step.random.choices", return_value=[0]):
                run_game(fullscreen=False)

        self.assertEqual(game.current_player, "yellow")
        self.assertEqual(game.turn_count, 1)

    def test_measure_button_advances_turn(self):
        game = Game()
        measure_click = pygame.event.Event(
            pygame.MOUSEBUTTONDOWN,
            button=1,
            pos=measure_button_rect(DEFAULT_WINDOW_SIZE).center,
        )
        quit_event = pygame.event.Event(pygame.QUIT)

        with patch.dict(os.environ, {"SDL_VIDEODRIVER": "dummy"}):
            with patch("scripts.game.pygame.event.get", return_value=[measure_click, quit_event]), patch(
                "scripts.game.Game", return_value=game
            ), patch("scripts.step.random.choices", return_value=[0]):
                run_game(fullscreen=False)

        self.assertEqual(game.current_player, "yellow")
        self.assertEqual(game.turn_count, 1)

    def test_clicking_a_home_die_releases_it_in_the_game_loop(self):
        game = self.game_with_dice_count(2)
        home_cell = game.home_dice["red"][0]
        game.step_from("red", ROUTES["red"][0])
        click_home = pygame.event.Event(
            pygame.MOUSEBUTTONDOWN,
            button=1,
            pos=grid_to_screen(DEFAULT_WINDOW_SIZE, home_cell),
        )
        quit_event = pygame.event.Event(pygame.QUIT)

        with patch.dict(os.environ, {"SDL_VIDEODRIVER": "dummy"}):
            with patch("scripts.game.pygame.event.get", return_value=[click_home, quit_event]), patch(
                "scripts.game.Game", return_value=game
            ):
                run_game(fullscreen=False)

        self.assertEqual(
            len(game.home_dice["red"]),
            STARTING_DICE_COUNT - STARTING_TRACK_DICE,
        )
        self.assertEqual(game.field("red")[0], 1.0)
        self.assertEqual(game.current_player, "yellow")

    def test_winner_can_replay_and_reset_to_starting_positions(self):
        winner_game = Game()
        red_route = ROUTES["red"]
        winner_game.home_dice["red"].clear()
        for cell in red_route.values():
            winner_game.board[cell]["red"] = 0.0
        for step in range(max(red_route) - MAX_DICE + 1, max(red_route) + 1):
            winner_game.board[red_route[step]]["red"] = 1.0
        screen_size = DEFAULT_WINDOW_SIZE
        replay_click = pygame.event.Event(
            pygame.MOUSEBUTTONDOWN,
            button=1,
            pos=winner_button_rects(screen_size)["replay"].center,
        )
        quit_event = pygame.event.Event(pygame.QUIT)

        replayed_game = Game()
        with patch.dict(os.environ, {"SDL_VIDEODRIVER": "dummy"}):
            with patch("scripts.game.pygame.event.get", return_value=[replay_click, quit_event]), patch(
                "scripts.game.Game", side_effect=[winner_game, replayed_game]
            ) as game_factory:
                run_game(fullscreen=False)

        self.assertEqual(game_factory.call_count, 2)
        for color in PLAYER_ORDER:
            self.assertEqual(
                replayed_game.home_dice[color],
                HOME_CELLS[color][
                    len(HOME_CELLS[color]) - STARTING_DICE_COUNT + STARTING_TRACK_DICE:
                ],
            )
            self.assertEqual(replayed_game.field(color)[0], 1.0)

    def test_release_die_button_moves_home_die_to_spawn_and_skips_the_turn(self):
        game = self.game_with_dice_count(2)
        spawn_cell = ROUTES["red"][0]
        game.step_from("red", spawn_cell)
        click_release_die = pygame.event.Event(
            pygame.MOUSEBUTTONDOWN,
            button=1,
            pos=release_die_button_rect(DEFAULT_WINDOW_SIZE).center,
        )
        quit_event = pygame.event.Event(pygame.QUIT)

        with patch.dict(os.environ, {"SDL_VIDEODRIVER": "dummy"}):
            with patch("scripts.game.pygame.event.get", return_value=[click_release_die, quit_event]), patch(
                "scripts.game.Game", return_value=game
            ):
                run_game(fullscreen=False)

        self.assertEqual(len(game.dice["red"]), 2)
        self.assertEqual(len(game.home_dice["red"]), 0)
        self.assertEqual(game.board[spawn_cell]["red"], 1.0)
        self.assertEqual(game.current_player, "yellow")
        self.assertEqual(game.turn_count, 1)

    def test_release_die_hotkey_moves_home_die_to_spawn_and_skips_the_turn(self):
        game = self.game_with_dice_count(2)
        spawn_cell = ROUTES["red"][0]
        game.step_from("red", spawn_cell)
        release_die = pygame.event.Event(pygame.KEYDOWN, key=pygame.K_a)
        quit_event = pygame.event.Event(pygame.QUIT)

        with patch.dict(os.environ, {"SDL_VIDEODRIVER": "dummy"}):
            with patch("scripts.game.pygame.event.get", return_value=[release_die, quit_event]), patch(
                "scripts.game.Game", return_value=game
            ):
                run_game(fullscreen=False)

        self.assertEqual(len(game.dice["red"]), 2)
        self.assertEqual(len(game.home_dice["red"]), 0)
        self.assertEqual(game.board[spawn_cell]["red"], 1.0)
        self.assertEqual(game.field("red")[0], 1.0)
        self.assertEqual(game.current_player, "yellow")
        self.assertEqual(game.turn_count, 1)

    def test_winner_quit_button_exits_the_game(self):
        winner_game = Game()
        red_route = ROUTES["red"]
        winner_game.home_dice["red"].clear()
        for cell in red_route.values():
            winner_game.board[cell]["red"] = 0.0
        for step in range(max(red_route) - MAX_DICE + 1, max(red_route) + 1):
            winner_game.board[red_route[step]]["red"] = 1.0
        quit_click = pygame.event.Event(
            pygame.MOUSEBUTTONDOWN,
            button=1,
            pos=winner_button_rects(DEFAULT_WINDOW_SIZE)["quit"].center,
        )

        with patch.dict(os.environ, {"SDL_VIDEODRIVER": "dummy"}):
            with patch("scripts.game.pygame.event.get", return_value=[quit_click]), patch(
                "scripts.game.Game", return_value=winner_game
            ):
                run_game(fullscreen=False)

        self.assertFalse(pygame.get_init())


if __name__ == "__main__":
    unittest.main()