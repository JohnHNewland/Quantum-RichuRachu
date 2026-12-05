import pygame

if __package__:
    from .board import CELL_COLORS, GRID_SIZE
    from .display import (
        DEFAULT_WINDOW_SIZE,
        TARGET_FRAME_RATE,
        cell_radius,
        draw_board,
        grid_metrics,
        grid_to_screen,
    )
    from .player import ROUTES
    from .step import (
        DIE_FACE_COUNT,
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
        cell_radius,
        draw_board,
        grid_metrics,
        grid_to_screen,
    )
    from player import ROUTES
    from step import (
        DIE_FACE_COUNT,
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
MEASURE_BUTTON_TOP = (
    SIDEBAR_TOP
    + SIDEBAR_PLAYER_LIST_OFFSET
    + len(PLAYER_ORDER) * SIDEBAR_PLAYER_ROW_SPACING
    + SIDEBAR_SECTION_GAP
)
PROBABILITY_DECIMAL_PLACES = 2
MIN_DIE_MARKER_RADIUS = 6
MIN_PROBABILITY_FONT_SIZE = 11
PROBABILITY_FONT_SCALE = 0.22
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


def format_probability(probability):
    return f"{probability:.{PROBABILITY_DECIMAL_PLACES}%}"


MEASURED_MESSAGE = (
    f"Measured every die; each is now localized at {format_probability(UNIT_PROBABILITY)}."
)


def draw_game(screen, game, message=""):
    draw_board(screen)
    width, height = screen.get_size()
    spacing, _, _ = grid_metrics(screen.get_size())
    probability_font = pygame.font.Font(
        None, max(MIN_PROBABILITY_FONT_SIZE, round(spacing * PROBABILITY_FONT_SCALE))
    )

    for color in PLAYER_ORDER:
        dice = game.dice[color]
        die_count = len(dice)
        die_radius = max(MIN_DIE_MARKER_RADIUS, round(cell_radius(spacing) / (die_count + 1)))
        for die in dice:
            for step, coordinate in ROUTES[color].items():
                probability = die[step]
                if probability <= PROBABILITY_TOLERANCE:
                    continue

                marker_center = grid_to_screen(screen.get_size(), coordinate)
                if color == game.current_player:
                    pygame.draw.circle(
                        screen,
                        WHITE,
                        marker_center,
                        die_radius + ACTIVE_MARKER_OUTLINE_PADDING,
                        ACTIVE_MARKER_OUTLINE_WIDTH,
                    )
                pygame.draw.circle(screen, CELL_COLORS[color], marker_center, die_radius)
                label = probability_font.render(format_probability(probability), True, WHITE)
                screen.blit(label, label.get_rect(center=marker_center))

    title_font = pygame.font.Font(
        None, max(MIN_TITLE_FONT_SIZE, min(MAX_TITLE_FONT_SIZE, height // TITLE_FONT_HEIGHT_DIVISOR))
    )
    body_font = pygame.font.Font(
        None, max(MIN_BODY_FONT_SIZE, min(MAX_BODY_FONT_SIZE, height // BODY_FONT_HEIGHT_DIVISOR))
    )
    small_font = pygame.font.Font(
        None, max(MIN_SMALL_FONT_SIZE, min(MAX_SMALL_FONT_SIZE, height // SMALL_FONT_HEIGHT_DIVISOR))
    )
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
    measure_label = body_font.render("Measure all dice (M)", True, TITLE_COLOR)
    screen.blit(measure_label, measure_label.get_rect(center=measure_button.center))

    instruction = "Click a highlighted cell to step its probability."
    screen.blit(
        small_font.render(instruction, True, PANEL_TEXT_COLOR),
        (TEXT_LEFT, height - FOOTER_INSTRUCTION_OFFSET),
    )
    rule = f"Each click spreads it equally across the next 1–{DIE_FACE_COUNT} route steps."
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
            elif event.type == pygame.MOUSEMOTION:
                screen_changed = True
            elif event.type == pygame.MOUSEBUTTONDOWN and event.button == LEFT_MOUSE_BUTTON:
                active_color = game.current_player
                if measure_button_rect(screen.get_size()).collidepoint(event.pos):
                    game.measure_all()
                    message = MEASURED_MESSAGE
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
