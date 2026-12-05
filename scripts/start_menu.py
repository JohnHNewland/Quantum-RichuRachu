import pygame

if __package__:
    from . import display
else:
    import display


WINDOW_SIZE = display.DEFAULT_WINDOW_SIZE
TARGET_FRAME_RATE = display.TARGET_FRAME_RATE
BACKGROUND_COLOR = (13, 18, 30)
TEXT_COLOR = (239, 242, 247)
BUTTON_COLOR = (39, 51, 72)
BUTTON_HOVER_COLOR = (58, 76, 105)
ACCENT_COLOR = (115, 199, 255)
MENU_SIDE_MARGIN = 24
MAX_BUTTON_WIDTH = 360
MIN_BUTTON_HEIGHT = 44
MAX_BUTTON_HEIGHT = 64
BUTTON_HEIGHT_DIVISOR = 9
BUTTON_VERTICAL_GAP = 12
MIN_TITLE_FONT_SIZE = 36
MAX_TITLE_FONT_SIZE = 76
TITLE_FONT_HEIGHT_DIVISOR = 8
MIN_BUTTON_FONT_SIZE = 24
MAX_BUTTON_FONT_SIZE = 38
BUTTON_FONT_HEIGHT_DIVISOR = 16
MIN_SETTINGS_FONT_SIZE = 36
MAX_SETTINGS_FONT_SIZE = 48
SETTINGS_FONT_HEIGHT_DIVISOR = 14
TITLE_HEIGHT_DIVISOR = 4
SETTINGS_HEADING_GAP = 32
BUTTON_CORNER_RADIUS = 12
LEFT_MOUSE_BUTTON = 1


def _button_layout(size, page, fullscreen):
    width, height = size
    button_width = min(MAX_BUTTON_WIDTH, max(1, width - 2 * MENU_SIDE_MARGIN))
    button_height = min(MAX_BUTTON_HEIGHT, max(MIN_BUTTON_HEIGHT, height // BUTTON_HEIGHT_DIVISOR))
    center_x = width // 2
    center_y = height // 2

    if page == "settings":
        labels = {
            "display": f"Display: {'Fullscreen' if fullscreen else 'Windowed'}",
            "back": "Back",
        }
        positions = {
            "display": center_y - button_height,
            "back": center_y + button_height // 2,
        }
    else:
        labels = {"start": "Start Game", "settings": "Settings", "exit": "Exit"}
        positions = {
            "start": center_y - button_height - BUTTON_VERTICAL_GAP,
            "settings": center_y + button_height // 2,
            "exit": center_y + button_height + button_height // 2 + BUTTON_VERTICAL_GAP,
        }

    buttons = {
        name: pygame.Rect(center_x - button_width // 2, y, button_width, button_height)
        for name, y in positions.items()
    }
    return labels, buttons


def _draw_menu(screen, page, fullscreen):
    width, height = screen.get_size()
    screen.fill(BACKGROUND_COLOR)
    title_font = pygame.font.SysFont(
        display.UI_FONT_NAME,
        max(MIN_TITLE_FONT_SIZE, min(MAX_TITLE_FONT_SIZE, height // TITLE_FONT_HEIGHT_DIVISOR)),
    )
    button_font = pygame.font.SysFont(
        display.UI_FONT_NAME,
        max(MIN_BUTTON_FONT_SIZE, min(MAX_BUTTON_FONT_SIZE, height // BUTTON_FONT_HEIGHT_DIVISOR)),
    )
    settings_font = pygame.font.SysFont(
        display.UI_FONT_NAME,
        max(
            MIN_SETTINGS_FONT_SIZE,
            min(MAX_SETTINGS_FONT_SIZE, height // SETTINGS_FONT_HEIGHT_DIVISOR),
        ),
    )

    title = title_font.render("Quantum Richu-Rachu", True, TEXT_COLOR)
    title_rect = title.get_rect(center=(width // 2, height // TITLE_HEIGHT_DIVISOR))
    screen.blit(title, title_rect)

    if page == "settings":
        heading = settings_font.render("Settings", True, ACCENT_COLOR)
        screen.blit(
            heading,
            heading.get_rect(center=(width // 2, title_rect.bottom + SETTINGS_HEADING_GAP)),
        )

    labels, buttons = _button_layout(screen.get_size(), page, fullscreen)
    mouse_position = pygame.mouse.get_pos()
    for name, rect in buttons.items():
        color = BUTTON_HOVER_COLOR if rect.collidepoint(mouse_position) else BUTTON_COLOR
        pygame.draw.rect(screen, color, rect, border_radius=BUTTON_CORNER_RADIUS)
        label = button_font.render(labels[name], True, TEXT_COLOR)
        screen.blit(label, label.get_rect(center=rect.center))

    pygame.display.flip()
    return buttons


def run():
    pygame.init()
    fullscreen = True
    screen = pygame.display.set_mode((0, 0), pygame.FULLSCREEN)
    pygame.display.set_caption("Quantum Richu-Rachu")
    clock = pygame.time.Clock()
    page = "main"
    start_game = False
    running = True

    while running:
        buttons = _draw_menu(screen, page, fullscreen)
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.KEYDOWN:
                if page == "settings":
                    if event.key == pygame.K_ESCAPE:
                        page = "main"
                    elif event.key == pygame.K_f:
                        fullscreen = not fullscreen
                        if fullscreen:
                            screen = pygame.display.set_mode((0, 0), pygame.FULLSCREEN)
                        else:
                            screen = pygame.display.set_mode(WINDOW_SIZE, pygame.RESIZABLE)
                elif event.key == pygame.K_RETURN:
                    start_game = True
                    running = False
                elif event.key == pygame.K_s:
                    page = "settings"
                elif event.key == pygame.K_ESCAPE:
                    running = False
            elif event.type == pygame.MOUSEBUTTONDOWN and event.button == LEFT_MOUSE_BUTTON:
                if page == "settings":
                    if buttons["display"].collidepoint(event.pos):
                        fullscreen = not fullscreen
                        if fullscreen:
                            screen = pygame.display.set_mode((0, 0), pygame.FULLSCREEN)
                        else:
                            screen = pygame.display.set_mode(WINDOW_SIZE, pygame.RESIZABLE)
                    elif buttons["back"].collidepoint(event.pos):
                        page = "main"
                elif buttons["start"].collidepoint(event.pos):
                    start_game = True
                    running = False
                elif buttons["settings"].collidepoint(event.pos):
                    page = "settings"
                elif buttons["exit"].collidepoint(event.pos):
                    running = False
        clock.tick(TARGET_FRAME_RATE)

    pygame.quit()
    if start_game:
        display.run(fullscreen=fullscreen)