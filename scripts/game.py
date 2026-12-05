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
        DIE_FACE_COUNT,
        MAX_DICE,
        PLAYER_ORDER,
        PROBABILITY_TOLERANCE,
        UNIT_PROBABILITY,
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
        DIE_FACE_COUNT,
        MAX_DICE,
        PLAYER_ORDER,
        PROBABILITY_TOLERANCE,
        UNIT_PROBABILITY,
        Game as ProbabilityGame,
    )


SIDEBAR_WIDTH = 330
SIDEBAR_MARGIN = 24
SIDEBAR_TOP = 32
SIDEBAR_PLAYER_LIST_OFFSET = 42
SIDEBAR_PLAYER_ROW_SPACING = 34
SIDEBAR_SECTION_GAP = 40
SIDEBAR_CONTENT_MARGIN = 40
PLAYER_TEXT_OFFSET = 24
MEASURE_BUTTON_WIDTH = SIDEBAR_WIDTH - 2 * SIDEBAR_CONTENT_MARGIN
MEASURE_BUTTON_HEIGHT = 48
BUTTON_LABEL_HORIZONTAL_PADDING = 12
MEASURE_BUTTON_TOP = (
    SIDEBAR_TOP
    + SIDEBAR_PLAYER_LIST_OFFSET
    + len(PLAYER_ORDER) * SIDEBAR_PLAYER_ROW_SPACING
    + SIDEBAR_SECTION_GAP
)
ADD_DIE_BUTTON_TOP = MEASURE_BUTTON_TOP + MEASURE_BUTTON_HEIGHT + 12
PROBABILITY_DECIMAL_PLACES = 2
MIN_DIE_MARKER_RADIUS = 6
BASE_PROBABILITY_FONT_SIZE = 11
PROBABILITY_FONT_SCALE = 0.22
PROBABILITY_CELL_WIDTH_RATIO = 0.9
MIN_TITLE_FONT_SIZE = 30
MAX_TITLE_FONT_SIZE = 52
TITLE_FONT_HEIGHT_DIVISOR = 18
MIN_BODY_FONT_SIZE = 22
MAX_BODY_FONT_SIZE = 32
BODY_FONT_HEIGHT_DIVISOR = 28
MIN_SMALL_FONT_SIZE = 18
MAX_SMALL_FONT_SIZE = 25
SMALL_FONT_HEIGHT_DIVISOR = 36
ACTIVE_MARKER_OUTLINE_PADDING = 3
ACTIVE_MARKER_OUTLINE_WIDTH = 2
PLAYER_ICON_RADIUS = 8
PLAYER_ICON_CENTER_OFFSET = 9
TEXT_LEFT = 26
TITLE_POSITION = (24, 18)
TURN_LABEL_TOP = 62
FOOTER_INSTRUCTION_OFFSET = 76
FOOTER_RULE_OFFSET = 48
STATUS_MESSAGE_OFFSET = 110
HOVER_TEXT_TOP = 102
WHITE = (255, 255, 255)
TITLE_COLOR = (240, 240, 245)
PANEL_TEXT_COLOR = (220, 220, 225)
PLAYER_TEXT_COLOR = (235, 235, 240)
RULE_TEXT_COLOR = (190, 190, 200)
MEASURE_BUTTON_COLOR = (48, 69, 96)
ADD_DIE_BUTTON_COLOR = (48, 96, 69)
DISABLED_BUTTON_COLOR = (56, 56, 62)
MEASURE_BUTTON_CORNER_RADIUS = 8
STATUS_MESSAGE_COLOR = (255, 220, 120)
LEFT_MOUSE_BUTTON = 1


class Game(ProbabilityGame):
    def __init__(self):
        super().__init__()
        self.turn_index = 0
        self.turn_count = 0
        self.last_action = None
        self.last_measurement = None

    @property
    def current_player(self):
        return PLAYER_ORDER[self.turn_index]

    def can_add_die(self):
        color = self.current_player
        spawn_cell = ROUTES[color][0]
        return (
            self.board[spawn_cell][color] <= PROBABILITY_TOLERANCE
            and sum(self.field(color)) < MAX_DICE - PROBABILITY_TOLERANCE
        )

    def add_die_for_current_player(self):
        color = self.current_player
        if not self.can_add_die():
            return False

        super().add_die(color)
        self.turn_index = (self.turn_index + 1) % len(PLAYER_ORDER)
        self.turn_count += 1
        return True

    @property
    def probabilities(self):
        """Probability mass at each board coordinate, grouped by player."""
        return self.board

    def step_current_player(self, cell):
        color = self.current_player
        step = self.steps[color].get(cell)
        if step is None:
            return False

        probability = self.field(color)[step]
        if probability <= PROBABILITY_TOLERANCE:
            return False

        self.step_from(color, cell)
        self.last_action = (color, step, probability)
        self.turn_index = (self.turn_index + 1) % len(PLAYER_ORDER)
        self.turn_count += 1
        return True

    def measure_all(self, rng=None):
        self.last_measurement = super().measure_all(rng)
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


def measure_button_rect(screen_size):
    width, _ = screen_size
    panel_x = max(width - SIDEBAR_WIDTH, SIDEBAR_MARGIN)
    button_width = min(MEASURE_BUTTON_WIDTH, max(1, width - 2 * SIDEBAR_MARGIN))
    return pygame.Rect(panel_x, MEASURE_BUTTON_TOP, button_width, MEASURE_BUTTON_HEIGHT)


def add_die_button_rect(screen_size):
    measure_button = measure_button_rect(screen_size)
    return pygame.Rect(
        measure_button.x,
        ADD_DIE_BUTTON_TOP,
        measure_button.width,
        MEASURE_BUTTON_HEIGHT,
    )


def button_label_font(text, font_size, button_rect):
    available_width = max(1, button_rect.width - 2 * BUTTON_LABEL_HORIZONTAL_PADDING)
    while font_size > 1:
        font = pygame.font.SysFont(UI_FONT_NAME, font_size)
        if font.size(text)[0] <= available_width:
            return font
        font_size -= 1
    return pygame.font.SysFont(UI_FONT_NAME, font_size)


def format_probability(probability):
    return f"{probability:.{PROBABILITY_DECIMAL_PLACES}%}"


def probability_label_font(text, spacing, font_cache):
    available_width = max(1, round(spacing * PROBABILITY_CELL_WIDTH_RATIO))
    font_size = max(BASE_PROBABILITY_FONT_SIZE, round(spacing * PROBABILITY_FONT_SCALE))
    while font_size > 1:
        font = font_cache.get(font_size)
        if font is None:
            font = pygame.font.SysFont(UI_FONT_NAME, font_size)
            font_cache[font_size] = font
        if font.size(text)[0] <= available_width:
            return font
        font_size -= 1
    font = font_cache.get(font_size)
    if font is None:
        font = pygame.font.SysFont(UI_FONT_NAME, font_size)
        font_cache[font_size] = font
    return font


MEASURED_MESSAGE = (
    f"Measured every die; each is now localized at {format_probability(UNIT_PROBABILITY)}."
)


def draw_game(screen, game, message=""):
    draw_board(screen)
    width, height = screen.get_size()
    spacing, _, _ = grid_metrics(screen.get_size())
    probability_fonts = {}
    radius = cell_radius(spacing)

    for coordinate, player_probabilities in game.board.items():
        visible_values = [
            (color, probability)
            for color, probability in player_probabilities.items()
            if probability > PROBABILITY_TOLERANCE
        ]
        if not visible_values:
            continue

        total_probability = sum(probability for _, probability in visible_values)
        scale = 1 / total_probability if total_probability > 1 else 1
        center = grid_to_screen(screen.get_size(), coordinate)
        angle = -math.pi / 2
        for color, probability in visible_values:
            next_angle = angle + 2 * math.pi * probability * scale
            draw_sector(
                screen,
                CELL_COLORS[color],
                center,
                max(1, radius - 1),
                angle,
                next_angle,
            )
            angle = next_angle

        pygame.draw.circle(screen, (20, 20, 20), center, radius, 1)
        active_probability = player_probabilities[game.current_player]
        if active_probability > PROBABILITY_TOLERANCE:
            pygame.draw.circle(
                screen,
                WHITE,
                center,
                radius + ACTIVE_MARKER_OUTLINE_PADDING,
                ACTIVE_MARKER_OUTLINE_WIDTH,
            )

        label_color = (
            game.current_player
            if active_probability > PROBABILITY_TOLERANCE
            else visible_values[0][0]
            if len(visible_values) == 1
            else None
        )
        if label_color is not None:
            probability = player_probabilities[label_color]
            label_text = format_probability(probability)
            probability_font = probability_label_font(label_text, spacing, probability_fonts)
            label = probability_font.render(label_text, True, WHITE)
            screen.blit(label, label.get_rect(center=center))

    title_font = pygame.font.SysFont(
        UI_FONT_NAME, max(MIN_TITLE_FONT_SIZE, min(MAX_TITLE_FONT_SIZE, height // TITLE_FONT_HEIGHT_DIVISOR))
    )
    body_font_size = max(MIN_BODY_FONT_SIZE, min(MAX_BODY_FONT_SIZE, height // BODY_FONT_HEIGHT_DIVISOR))
    body_font = pygame.font.SysFont(UI_FONT_NAME, body_font_size)
    small_font_size = max(MIN_SMALL_FONT_SIZE, min(MAX_SMALL_FONT_SIZE, height // SMALL_FONT_HEIGHT_DIVISOR))
    small_font = pygame.font.SysFont(UI_FONT_NAME, small_font_size)
    screen.blit(title_font.render("Quantum Richu-Rachu", True, TITLE_COLOR), TITLE_POSITION)

    active_color = game.current_player
    turn_label = f"{active_color.upper()} TO MOVE  |  Turn {game.turn_count // len(PLAYER_ORDER) + 1}"
    screen.blit(body_font.render(turn_label, True, CELL_COLORS[active_color]), (TEXT_LEFT, TURN_LABEL_TOP))

    panel_x = max(width - SIDEBAR_WIDTH, SIDEBAR_MARGIN)
    panel_y = SIDEBAR_TOP
    screen.blit(body_font.render("Players", True, PANEL_TEXT_COLOR), (panel_x, panel_y))
    for index, color in enumerate(PLAYER_ORDER):
        y = panel_y + SIDEBAR_PLAYER_LIST_OFFSET + index * SIDEBAR_PLAYER_ROW_SPACING
        pygame.draw.circle(
            screen,
            CELL_COLORS[color],
            (panel_x + PLAYER_ICON_CENTER_OFFSET, y + PLAYER_ICON_CENTER_OFFSET),
            PLAYER_ICON_RADIUS,
        )
        dice_count = len(game.dice[color])
        player_text = f"{color.title()}  ({dice_count} {'die' if dice_count == 1 else 'dice'})"
        screen.blit(small_font.render(player_text, True, PLAYER_TEXT_COLOR), (panel_x + PLAYER_TEXT_OFFSET, y))

    measure_button = measure_button_rect(screen.get_size())
    pygame.draw.rect(
        screen,
        MEASURE_BUTTON_COLOR,
        measure_button,
        border_radius=MEASURE_BUTTON_CORNER_RADIUS,
    )
    measure_label_font = button_label_font("Measure all dice (M)", body_font_size, measure_button)
    measure_label = measure_label_font.render("Measure all dice (M)", True, TITLE_COLOR)
    screen.blit(measure_label, measure_label.get_rect(center=measure_button.center))

    add_die_button = add_die_button_rect(screen.get_size())
    add_die_available = game.can_add_die()
    pygame.draw.rect(
        screen,
        ADD_DIE_BUTTON_COLOR if add_die_available else DISABLED_BUTTON_COLOR,
        add_die_button,
        border_radius=MEASURE_BUTTON_CORNER_RADIUS,
    )
    add_die_label_font = button_label_font("Add die (A)", small_font_size, add_die_button)
    add_die_label = add_die_label_font.render("Add die (A)", True, TITLE_COLOR)
    screen.blit(add_die_label, add_die_label.get_rect(center=add_die_button.center))

    instruction = "Click a highlighted cell to move, or press A to add a die (skips your turn)."
    screen.blit(
        small_font.render(instruction, True, PANEL_TEXT_COLOR),
        (TEXT_LEFT, height - FOOTER_INSTRUCTION_OFFSET),
    )
    rule = (
        f"Adding a die requires your spawn to be clear. Each move spreads it across 1–{DIE_FACE_COUNT} steps."
    )
    screen.blit(
        small_font.render(rule, True, RULE_TEXT_COLOR),
        (TEXT_LEFT, height - FOOTER_RULE_OFFSET),
    )

    if message:
        message_surface = small_font.render(message, True, STATUS_MESSAGE_COLOR)
        screen.blit(message_surface, (TEXT_LEFT, height - STATUS_MESSAGE_OFFSET))

    hover_cell = board_cell_at(pygame.mouse.get_pos(), screen.get_size())
    if hover_cell in game.steps[active_color]:
        step = game.steps[active_color][hover_cell]
        die_probabilities = [die[step] for die in game.dice[active_color]]
        if any(probability > PROBABILITY_TOLERANCE for probability in die_probabilities):
            hover_values = ", ".join(
                f"Die {die_index + 1} {format_probability(probability)}"
                for die_index, probability in enumerate(die_probabilities)
                if probability > PROBABILITY_TOLERANCE
            )
            hover_text = f"Step {step}: {hover_values}"
            screen.blit(small_font.render(hover_text, True, WHITE), (TEXT_LEFT, HOVER_TEXT_TOP))


def run_game(fullscreen=True):
    pygame.init()
    if fullscreen:
        screen = pygame.display.set_mode((0, 0), pygame.FULLSCREEN)
    else:
        screen = pygame.display.set_mode(DEFAULT_WINDOW_SIZE)
    pygame.display.set_caption("Quantum Richu-Rachu")

    game = Game()
    message = "Choose one of the active player's outlined cells."
    clock = pygame.time.Clock()
    running = True
    screen_changed = True

    while running:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                running = False
            elif event.type == pygame.KEYDOWN and event.key == pygame.K_m:
                game.measure_all()
                message = MEASURED_MESSAGE
                screen_changed = True
            elif event.type == pygame.KEYDOWN and event.key == pygame.K_a:
                active_color = game.current_player
                if game.add_die_for_current_player():
                    message = f"{active_color.title()} added a die; turn passed."
                elif sum(game.field(active_color)) >= MAX_DICE - PROBABILITY_TOLERANCE:
                    message = f"{active_color.title()} already has the maximum of {MAX_DICE} dice."
                else:
                    message = f"Move {active_color.title()}'s dice off spawn before adding one."
                screen_changed = True
            elif event.type == pygame.MOUSEMOTION:
                screen_changed = True
            elif event.type == pygame.MOUSEBUTTONDOWN and event.button == LEFT_MOUSE_BUTTON:
                active_color = game.current_player
                if measure_button_rect(screen.get_size()).collidepoint(event.pos):
                    game.measure_all()
                    message = MEASURED_MESSAGE
                elif add_die_button_rect(screen.get_size()).collidepoint(event.pos):
                    if game.add_die_for_current_player():
                        message = f"{active_color.title()} added a die; turn passed."
                    elif sum(game.field(active_color)) >= MAX_DICE - PROBABILITY_TOLERANCE:
                        message = f"{active_color.title()} already has the maximum of {MAX_DICE} dice."
                    else:
                        message = f"Move {active_color.title()}'s dice off spawn before adding one."
                else:
                    cell = board_cell_at(event.pos, screen.get_size())
                    if cell is not None and game.step_current_player(cell):
                        color, step, probability = game.last_action
                        destination = min(step + DIE_FACE_COUNT, len(ROUTES[color]) - 1)
                        message = (
                            f"{color.title()} moved {format_probability(probability)} from step {step} "
                            f"across steps {step + 1}–{destination}."
                        )
                    else:
                        message = f"No {active_color.title()} probability at that cell."
                screen_changed = True

        if screen_changed:
            draw_game(screen, game, message)
            pygame.display.flip()
            screen_changed = False
        clock.tick(TARGET_FRAME_RATE)

    pygame.quit()
