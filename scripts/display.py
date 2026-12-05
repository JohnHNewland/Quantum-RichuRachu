import hashlib

import pygame


GRID_SIZE = 15
CELL_COLORS = {
    "track": (175, 175, 175),
    "green": (49, 157, 83),
    "blue": (51, 137, 207),
    "yellow": (242, 190, 38),
    "red": (220, 55, 48),
}
# Keys are global (x, y) grid coordinates: x is the column, y is the row.
BOARD_CELLS = {
    "track": [
        (6, 0), (7, 0),
        (6, 1), (8, 1),
        (6, 2), (8, 2),
        (6, 3), (8, 3),
        (6, 4), (8, 4),
        (6, 5), (8, 5),
        (1, 6), (2, 6), (3, 6), (4, 6), (5, 6), (6, 6),
        (8, 6), (9, 6), (10, 6), (11, 6), (12, 6), (13, 6), (14, 6),
        (0, 7), (7, 7), (14, 7),
        (0, 8), (1, 8), (2, 8), (3, 8), (4, 8), (5, 8), (6, 8),
        (8, 8), (9, 8), (10, 8), (11, 8), (12, 8), (13, 8),
        (6, 9), (8, 9),
        (6, 10), (8, 10),
        (6, 11), (8, 11),
        (6, 12), (8, 12),
        (6, 13), (8, 13),
        (7, 14), (8, 14),
    ],
    "green": [
        (1, 3), (2, 3), (1, 4), (2, 4),
        (0, 6),
        (1, 7), (2, 7), (3, 7), (4, 7), (5, 7), (6, 7),
    ],
    "blue": [
        (8, 0),
        (7, 1), (10, 1), (11, 1),
        (7, 2), (10, 2), (11, 2),
        (7, 3),
        (7, 4),
        (7, 5),
        (7, 6),
    ],
    "yellow": [
        (7, 8), (7, 9), (7, 10), (7, 11),
        (3, 12), (4, 12), (7, 12),
        (3, 13), (4, 13), (7, 13),
        (6, 14),
    ],
    "red": [
        (8, 7), (9, 7), (10, 7), (11, 7), (12, 7), (13, 7),
        (14, 8),
        (12, 10), (13, 10), (12, 11), (13, 11),
    ],
}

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


def draw_board(screen):
    width, height = screen.get_size()
    spacing = min(width, height) * 0.82 / (GRID_SIZE - 1)
    radius = max(2, round(spacing * 0.43))
    center_x, center_y = width // 2, height // 2
    first_x = center_x - spacing * (GRID_SIZE - 1) / 2
    first_y = center_y - spacing * (GRID_SIZE - 1) / 2
    screen.fill((0, 0, 0))
    for color_name, coordinates in BOARD_CELLS.items():
        for x, y in coordinates:
            pixel_x = round(first_x + x * spacing)
            pixel_y = round(first_y + y * spacing)
            pygame.draw.circle(screen, CELL_COLORS[color_name], (pixel_x, pixel_y), radius)

def run():
    pygame.init()
    screen = pygame.display.set_mode((1920, 1080))
    pygame.display.set_caption("Quantum Richu Rachu")
    draw_board(screen)
    pygame.display.flip()

    clock = pygame.time.Clock()
    running = True
    while running:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
        clock.tick(60)

    pygame.quit()