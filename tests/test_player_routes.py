import unittest

import pygame

from debug.route_visualization import draw_route
from scripts.display import BOARD_CELL_HASHES, BOARD_CELL_INDEX, BOARD_CELLS, draw_board
from scripts.player import (
    MAIN_TRACK_COORDINATES,
    PLAYER_COORDINATES,
    PLAYER_GLOBAL_HASHES,
    PLAYER_GLOBAL_INDEXES,
    PLAYER_HOME_LANES,
    PLAYER_START_OFFSETS,
)


class PlayerRouteTests(unittest.TestCase):
    def test_board_cells_have_unique_alphabetical_row_major_indexes(self):
        board_coordinates = {
            coordinate
            for coordinates in BOARD_CELLS.values()
            for coordinate in coordinates
        }
        row_major_coordinates = sorted(board_coordinates, key=lambda coordinate: (coordinate[1], coordinate[0]))

        self.assertEqual(set(BOARD_CELL_INDEX), board_coordinates)
        self.assertEqual(len(set(BOARD_CELL_INDEX.values())), len(BOARD_CELL_INDEX))
        self.assertEqual(
            [BOARD_CELL_INDEX[coordinate] for coordinate in row_major_coordinates[:4]],
            ["A", "B", "C", "D"],
        )
        for position, label in {0: "A", 25: "Z", 26: "AA", 51: "AZ", 52: "BA", 96: "CS"}.items():
            self.assertEqual(BOARD_CELL_INDEX[row_major_coordinates[position]], label)

    def test_board_coordinate_hashes_are_stable_and_unique(self):
        board_coordinates = {
            coordinate
            for coordinates in BOARD_CELLS.values()
            for coordinate in coordinates
        }

        self.assertEqual(set(BOARD_CELL_HASHES), board_coordinates)
        self.assertEqual(len(set(BOARD_CELL_HASHES.values())), len(board_coordinates))
        self.assertEqual(
            BOARD_CELL_HASHES[(0, 6)],
            "272f4c9ea6eecffeb390b073584702240b57abe97f30d1ef36fd641c63e623b8",
        )

    def test_each_player_route_maps_contiguous_steps_to_board_indexes(self):
        self.assertEqual(len(MAIN_TRACK_COORDINATES), 56)
        self.assertEqual(len(set(MAIN_TRACK_COORDINATES)), len(MAIN_TRACK_COORDINATES))

        for color, coordinates in PLAYER_COORDINATES.items():
            with self.subTest(color=color):
                indexes = PLAYER_GLOBAL_INDEXES[color]
                self.assertEqual(len(coordinates), 62)
                self.assertEqual(len(set(coordinates)), len(coordinates))
                self.assertEqual(
                    coordinates[0],
                    MAIN_TRACK_COORDINATES[PLAYER_START_OFFSETS[color]],
                )
                self.assertEqual(
                    indexes,
                    tuple(BOARD_CELL_INDEX[coordinate] for coordinate in coordinates),
                )
                self.assertTrue(all(isinstance(index, str) for index in indexes))
                self.assertEqual(
                    PLAYER_GLOBAL_HASHES[color],
                    tuple(BOARD_CELL_HASHES[coordinate] for coordinate in coordinates),
                )
                self.assertEqual(coordinates[56:], PLAYER_HOME_LANES[color])
                self.assertEqual(coordinates[-1], PLAYER_HOME_LANES[color][-1])
                for coordinate in coordinates:
                    self.assertIn(coordinate, BOARD_CELL_INDEX)
                for current, following in zip(coordinates, coordinates[1:]):
                    self.assertEqual(
                        abs(current[0] - following[0]) + abs(current[1] - following[1]),
                        1,
                    )

    def test_player_routes_are_rotated_clockwise_by_90_degrees(self):
        colors = ("green", "blue", "red", "yellow", "green")

        for current_color, next_color in zip(colors, colors[1:]):
            with self.subTest(current_color=current_color, next_color=next_color):
                rotated_route = tuple(
                    (14 - y, x) for x, y in PLAYER_COORDINATES[current_color]
                )
                self.assertEqual(rotated_route, PLAYER_COORDINATES[next_color])

    def test_route_visualization_renders_for_each_player(self):
        pygame.font.init()
        screen = pygame.Surface((800, 600))

        for color in PLAYER_COORDINATES:
            with self.subTest(color=color):
                draw_route(screen, color)
                self.assertEqual(screen.get_at((0, 0)), (0, 0, 0, 255))

        draw_board(screen)
        self.assertEqual(screen.get_at((0, 0)), (0, 0, 0, 255))


if __name__ == "__main__":
    unittest.main()