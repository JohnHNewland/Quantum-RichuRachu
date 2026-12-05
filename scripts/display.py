import hashlib

import pygame


try:
    from .board import BOARD_CELLS, CELL_COLORS, GRID_SIZE
except ImportError:
    from board import BOARD_CELLS, CELL_COLORS, GRID_SIZE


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