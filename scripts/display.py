import pygame


GRID_SIZE = 15
TRACK_COLOR = (175, 175, 175)
HOME_CELLS = (
    (((3, 1), (3, 2), (4, 1), (4, 2)), (49, 157, 83)),
    (((1, 10), (1, 11), (2, 10), (2, 11)), (51, 137, 207)),
    (((12, 3), (12, 4), (13, 3), (13, 4)), (242, 190, 38)),
    (((10, 12), (10, 13), (11, 12), (11, 13)), (220, 55, 48)),
)
LANE_CELLS = (
    ((((0, 8),) + tuple((row, 7) for row in range(1, 7))), (51, 137, 207)),
    ((((6, 0),) + tuple((7, column) for column in range(1, 7))), (49, 157, 83)),
    ((((8, 14),) + tuple((7, column) for column in range(8, 14))), (220, 55, 48)),
    ((((14, 6),) + tuple((row, 7) for row in range(8, 14))), (242, 190, 38)),
)


def draw_board(screen):
    width, height = screen.get_size()
    spacing = min(width, height) * 0.82 / (GRID_SIZE - 1)
    radius = max(2, round(spacing * 0.43))
    center_x, center_y = width // 2, height // 2
    first_x = center_x - spacing * (GRID_SIZE - 1) / 2
    first_y = center_y - spacing * (GRID_SIZE - 1) / 2
    grid = [
        [TRACK_COLOR if 6 <= row <= 8 or 6 <= column <= 8 else None for column in range(GRID_SIZE)]
        for row in range(GRID_SIZE)
    ]

    for cells, color in HOME_CELLS + LANE_CELLS:
        for row, column in cells:
            grid[row][column] = color

    screen.fill((0, 0, 0))
    for row, cells in enumerate(grid):
        for column, color in enumerate(cells):
            if color is not None:
                x = round(first_x + column * spacing)
                y = round(first_y + row * spacing)
                pygame.draw.circle(screen, color, (x, y), radius)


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