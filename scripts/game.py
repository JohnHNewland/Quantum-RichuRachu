import math

import pygame

if __package__:
    from .board import CELL_COLORS, GRID_SIZE
    from .display import (
        DEFAULT_WINDOW_SIZE,
        TARGET_FRAME_RATE,
        UI_FONT_NAME,
        cell_radius,
        draw_board,
        draw_sector,
        grid_metrics,
        grid_to_screen,
    )
    from .player import ROUTES
    from .step import (
        HOME_CELLS,
        UNIT_PROBABILITY,
        PLAYER_ORDER,
        PROBABILITY_TOLERANCE,
        Game as ProbabilityGame,
    )
else:
    from board import CELL_COLORS, GRID_SIZE
    from display import (
        DEFAULT_WINDOW_SIZE,
        TARGET_FRAME_RATE,
        UI_FONT_NAME,
        cell_radius,
        draw_board,
        draw_sector,
        grid_metrics,
        grid_to_screen,
    )
    from player import ROUTES
    from step import (
        HOME_CELLS,
        UNIT_PROBABILITY,
        PLAYER_ORDER,
        PROBABILITY_TOLERANCE,
        Game as ProbabilityGame,
    )


GUIDE_HEIGHT = 76
GUIDE_COLOR = (160, 160, 160)
LAYER_BORDER_COLOR = (22, 22, 22)
LAYER_BORDER_WIDTH = 1
WHITE = (255, 255, 255)
FINISHED_DIE_COLOR = (255, 215, 0)
PLAYER_NAMES = {
    "red": "Sarkanais",
    "green": "Zaļais",
    "blue": "Zilais",
    "yellow": "Dzeltenais",
}


class Game(ProbabilityGame):
    def __init__(self, players=PLAYER_ORDER):
        players = tuple(players)
        if (
            len(players) not in (2, 3, 4)
            or len(set(players)) != len(players)
            or any(color not in PLAYER_ORDER for color in players)
        ):
            raise ValueError("players must contain 2, 3, or 4 unique colors")

        super().__init__()
        self.players = players
        for color in PLAYER_ORDER:
            if color not in self.players:
                for probabilities in self.board.values():
                    probabilities[color] = 0.0
                self.locked_steps[color].clear()

        self.turn_index = 0
        self.turn_count = 0
        self.last_action = None
        self.last_measurement = None

    @property
    def current_player(self):
        return self.players[self.turn_index]

    @property
    def winner(self):
        for color in self.players:
            if self.home_mass(color) > PROBABILITY_TOLERANCE:
                continue
            first_final_step = self._final_step_start(color)
            route = ROUTES[color]
            if all(
                abs(self.board[route[step]][color] - UNIT_PROBABILITY)
                <= PROBABILITY_TOLERANCE
                for step in range(first_final_step, len(route))
            ) and all(
                self.board[route[step]][color] <= PROBABILITY_TOLERANCE
                for step in range(first_final_step)
            ):
                return color
        return None

    def can_release_home_die(self):
        color = self.current_player
        spawn_cell = ROUTES[color][0]
        return (
            self.board[spawn_cell][color] <= PROBABILITY_TOLERANCE
            and self.has_die_available(color)
        )

    def release_home_die_for_current_player(self):
        if self.winner is not None or not self.can_release_home_die():
            return False

        color = self.current_player
        home_cell = HOME_CELLS[color][0]
        released_mass = min(UNIT_PROBABILITY, self.home_mass(color))
        if not self.release_die_from_home(color, home_cell):
            return False
        self.last_action = (color, "home", released_mass)
        self.turn_index = (self.turn_index + 1) % len(self.players)
        self.turn_count += 1
        return True

    @property
    def probabilities(self):
        """Probability mass at each board coordinate, grouped by player."""
        return self.board

    def step_current_player(self, cell):
        if self.winner is not None:
            return False

        color = self.current_player
        if cell in HOME_CELLS[color]:
            return self.release_home_die_for_current_player()

        step = self.steps[color].get(cell)
        if step is None:
            return False

        probability = self.field(color)[step]
        if probability <= PROBABILITY_TOLERANCE:
            return False

        if not self.step_from(color, cell):
            return False
        self.last_action = (color, step, probability)
        self.turn_index = (self.turn_index + 1) % len(self.players)
        self.turn_count += 1
        return True

    def measure_all(self, rng=None):
        self.last_measurement = super().measure_all(rng)
        self.turn_index = (self.turn_index + 1) % len(self.players)
        self.turn_count += 1
        return self.last_measurement


def board_cell_at(position, screen_size):
    spacing, first_x, first_y = grid_metrics(screen_size)
    grid_x = round((position[0] - first_x) / spacing)
    grid_y = round((position[1] - first_y) / spacing)
    if not 0 <= grid_x < GRID_SIZE or not 0 <= grid_y < GRID_SIZE:
        return None

    center = grid_to_screen(screen_size, (grid_x, grid_y))
    radius = cell_radius(spacing)
    if (position[0] - center[0]) ** 2 + (position[1] - center[1]) ** 2 > radius ** 2:
        return None
    return grid_x, grid_y


def draw_outer_edge(screen, color, center, radius, start_turn, mass):
    if mass >= 1.0 - PROBABILITY_TOLERANCE:
        pygame.draw.circle(screen, color, center, radius, 2)
        return

    bounds = pygame.Rect(0, 0, 2 * radius, 2 * radius)
    bounds.center = center
    # Pygame arcs run counterclockwise, opposite to the filled slices.
    pygame.draw.arc(
        screen, color, bounds, -math.tau * (start_turn + mass), -math.tau * start_turn, 2
    )


def draw_game(screen, game):
    screen.fill((0, 0, 0))
    board = screen.subsurface(board_rect(screen))
    draw_board(board)

    if game is None:
        draw_guide(screen, "Kvantu rači", "2, 3 vai 4 — spēlētāju skaits un spēles sākums   ·   Esc — iziet")
        return

    spacing, _, _ = grid_metrics(board.get_size())
    radius = cell_radius(spacing)
    pie_radius = max(1, radius - 1)

    for color, cells in HOME_CELLS.items():
        home_mass = game.home_mass(color)
        for index, cell in enumerate(cells):
            mass = min(1.0, home_mass - index)
            if mass <= PROBABILITY_TOLERANCE:
                break
            center = grid_to_screen(board.get_size(), cell)
            draw_sector(
                board,
                CELL_COLORS[color],
                center,
                pie_radius,
                -math.pi / 2,
                math.tau * (mass - 0.25),
            )

    winner = game.winner
    current_player = game.current_player
    locked_cells = {
        ROUTES[color][step]
        for color in game.players
        for step in game.locked_steps[color]
    }
    home_cells = {cell for cells in HOME_CELLS.values() for cell in cells}
    for coordinate, player_probabilities in game.board.items():
        if coordinate in home_cells:
            continue
        visible_values = [
            (color, probability)
            for color, probability in player_probabilities.items()
            if probability > PROBABILITY_TOLERANCE
        ]
        if not visible_values:
            continue

        # Layers are drawn bottom-to-top, so larger masses must come first.
        visible_values.sort(key=lambda value: value[1], reverse=True)
        total_probability = sum(probability for _, probability in visible_values)
        center = grid_to_screen(board.get_size(), coordinate)
        layers = math.ceil(total_probability - PROBABILITY_TOLERANCE)
        offset = min(pie_radius / 3, spacing / (3 * max(1, layers - 1)))

        # Draw from bottom to top so each circle overlaps the one below it.
        for layer in range(layers):
            shift = round(layer * offset)
            layer_center = center[0], center[1] - shift
            layer_mass = min(1.0, total_probability - layer)
            start_turn = -0.25
            if layer > 0 and layer_mass < 1.0:
                # Center a partial top layer around twelve o'clock.
                start_turn -= layer_mass / 2
            mass_start = 0.0
            for color, probability in visible_values:
                mass_end = mass_start + probability
                sector_start = max(mass_start, layer) - layer
                sector_end = min(mass_end, layer + 1) - layer
                if sector_end > sector_start:
                    draw_sector(
                        board,
                        CELL_COLORS[color],
                        layer_center,
                        pie_radius,
                        math.tau * (sector_start + start_turn),
                        math.tau * (sector_end + start_turn),
                    )
                mass_start = mass_end

            if layers > 1:
                draw_sector(
                    board,
                    LAYER_BORDER_COLOR,
                    layer_center,
                    pie_radius,
                    math.tau * start_turn,
                    math.tau * (start_turn + layer_mass),
                    width=LAYER_BORDER_WIDTH,
                )
                if layer == layers - 1:
                    draw_outer_edge(
                        board, LAYER_BORDER_COLOR, layer_center, pie_radius, start_turn, layer_mass
                    )

        highlight = None
        if coordinate in locked_cells:
            highlight = FINISHED_DIE_COLOR
        elif winner is None and player_probabilities[current_player] > PROBABILITY_TOLERANCE:
            highlight = WHITE

        if highlight is not None:
            draw_outer_edge(board, highlight, layer_center, radius + 2, start_turn, layer_mass)

    if winner is None:
        player = PLAYER_NAMES[current_player]
        draw_guide(
            screen,
            f"Gājiens: {player.lower()} spēlētājs",
            "Klikšķis — pārvietot figūru   ·   A — iziet no mājām   ·   M — veikt mērījumu   ·   Esc — iziet",
        )
    else:
        draw_guide(
            screen,
            f"Uzvarēja {PLAYER_NAMES[winner].lower()} spēlētājs.",
            "R — spēlēt vēlreiz   ·   2, 3 vai 4 — sākt ar citu spēlētāju skaitu   ·   Esc — iziet",
        )


def board_rect(screen):
    width, height = screen.get_size()
    return pygame.Rect(0, 0, width, max(1, height - GUIDE_HEIGHT))


def draw_guide(screen, heading, controls):
    width, height = screen.get_size()
    size = 20
    font = pygame.font.SysFont(UI_FONT_NAME, size)
    while size > 1 and font.size(controls)[0] > width - 24:
        size -= 1
        font = pygame.font.SysFont(UI_FONT_NAME, size)

    for text, bottom_margin in ((heading, 52), (controls, 24)):
        label = font.render(text, True, GUIDE_COLOR)
        screen.blit(label, label.get_rect(center=(width // 2, height - bottom_margin)))


def run_game(fullscreen=True, players=PLAYER_ORDER, choose_players=False):
    pygame.init()
    if fullscreen:
        screen = pygame.display.set_mode((0, 0), pygame.FULLSCREEN)
    else:
        screen = pygame.display.set_mode(DEFAULT_WINDOW_SIZE)
    pygame.display.set_caption("Kvantu rači")

    game = None if choose_players else Game(players)
    clock = pygame.time.Clock()
    running = True
    screen_changed = True

    while running:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
                break
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    running = False
                    break
                if game is None or game.winner is not None:
                    if pygame.K_2 <= event.key <= pygame.K_4:
                        player_count = event.key - pygame.K_0
                        game = Game(PLAYER_ORDER[:player_count])
                    elif game is not None and event.key == pygame.K_r:
                        game = Game(game.players)
                elif event.key == pygame.K_a:
                    game.release_home_die_for_current_player()
                elif event.key == pygame.K_m:
                    game.measure_all()
                screen_changed = True
            elif (
                event.type == pygame.MOUSEBUTTONDOWN
                and event.button == 1
                and game is not None
                and game.winner is None
            ):
                board_area = board_rect(screen)
                if board_area.collidepoint(event.pos):
                    cell = board_cell_at(event.pos, board_area.size)
                    if game.step_current_player(cell):
                        screen_changed = True

        if running and screen_changed:
            draw_game(screen, game)
            pygame.display.flip()
            screen_changed = False
        clock.tick(TARGET_FRAME_RATE)

    pygame.quit()
