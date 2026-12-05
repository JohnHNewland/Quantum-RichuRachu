import hashlib
import math

import pygame


try:
    from .board import BOARD_CELLS, CELL_COLORS, GRID_SIZE
    from .player import PLAYER_ORDER
except ImportError:
    from board import BOARD_CELLS, CELL_COLORS, GRID_SIZE
    from player import PLAYER_ORDER


DEFAULT_WINDOW_SIZE = (960, 640)
TARGET_FRAME_RATE = 60
UI_FONT_NAME = "DejaVu Sans"
BOARD_MARGIN_RATIO = 0.09
CELL_EDGE_CLEARANCE_RATIO = 0.07
MIN_CELL_RADIUS = 2
BACKGROUND_COLOR = (0, 0, 0)


# Global cell indexes use alphabetical labels in row-major order (top to bottom, left to right).
def _index_to_letters(index):
    label = ""
    while index >= 0:
        index, remainder = divmod(index, 26)
        label = chr(ord("A") + remainder) + label
        index -= 1
    return label


_board_coordinates = {
    coordinate
    for coordinates in BOARD_CELLS.values()
    for coordinate in coordinates
}
BOARD_CELL_INDEX = {
    coordinate: _index_to_letters(index)
    for index, coordinate in enumerate(
        sorted(_board_coordinates, key=lambda coordinate: (coordinate[1], coordinate[0]))
    )
}
BOARD_CELL_HASHES = {
    coordinate: hashlib.sha256(f"{coordinate[0]},{coordinate[1]}".encode()).hexdigest()
    for coordinate in _board_coordinates
}


def grid_metrics(size):
    width, height = size
    board_span_ratio = 1 - 2 * BOARD_MARGIN_RATIO
    spacing = min(width, height) * board_span_ratio / (GRID_SIZE - 1)
    first_x = width // 2 - spacing * (GRID_SIZE - 1) / 2
    first_y = height // 2 - spacing * (GRID_SIZE - 1) / 2
    return spacing, first_x, first_y


def cell_radius(spacing):
    return max(MIN_CELL_RADIUS, round(spacing * (0.5 - CELL_EDGE_CLEARANCE_RATIO)))


def draw_sector(screen, color, center, radius, start_angle, end_angle, width=0):
    sweep = end_angle - start_angle
    if sweep <= 0:
        return
    if sweep >= 2 * math.pi - 1e-6:
        pygame.draw.circle(screen, color, center, radius, width)
        return

    steps = max(2, math.ceil(32 * sweep / (2 * math.pi)))
    points = [center]
    for index in range(steps + 1):
        angle = start_angle + sweep * index / steps
        x = round(center[0] + radius * math.cos(angle))
        y = round(center[1] + radius * math.sin(angle))
        points.append((x, y))
    pygame.draw.polygon(screen, color, points, width)


def grid_to_screen(size, coordinate):
    spacing, first_x, first_y = grid_metrics(size)
    x, y = coordinate
    return round(first_x + x * spacing), round(first_y + y * spacing)


def draw_board(screen):
    spacing, first_x, first_y = grid_metrics(screen.get_size())
    radius = cell_radius(spacing)
    screen.fill(BACKGROUND_COLOR)
    for color_name, coordinates in BOARD_CELLS.items():
        field_color = CELL_COLORS[color_name]
        if color_name != "track":
            field_color = tuple(channel // 2 for channel in field_color)
        for x, y in coordinates:
            pixel_x = round(first_x + x * spacing)
            pixel_y = round(first_y + y * spacing)
            pygame.draw.circle(screen, field_color, (pixel_x, pixel_y), radius)

def run(fullscreen=True, players=PLAYER_ORDER):
    if __package__:
        from .game import run_game
    else:
        from game import run_game

    run_game(fullscreen=fullscreen, players=players)