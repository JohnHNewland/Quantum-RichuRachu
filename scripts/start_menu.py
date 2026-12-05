import pygame

if __package__:
    from . import display
    from .board import CELL_COLORS
    from .player import PLAYER_ORDER
else:
    import display
    from board import CELL_COLORS
    from player import PLAYER_ORDER


WINDOW_SIZE = display.DEFAULT_WINDOW_SIZE
TARGET_FRAME_RATE = display.TARGET_FRAME_RATE
BACKGROUND_COLOR = (13, 18, 30)
TEXT_COLOR = (239, 242, 247)
BUTTON_COLOR = (39, 51, 72)
BUTTON_HOVER_COLOR = (58, 76, 105)
DISABLED_COLOR = (44, 48, 56)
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
PLAYER_BUTTON_GAP = 10
PLAYER_BUTTON_MIN_HEIGHT = 36
PLAYER_BUTTON_MAX_HEIGHT = 56
PLAYER_SELECTOR_MAX_WIDTH = 700
PLAYER_COUNT_GAP = 28
PLAYER_COLOR_ICON_RADIUS = 15
SETTINGS_DISPLAY_BUTTON_WIDTH = 600


def _button_layout(size, page, fullscreen, player_count=4, selected_colors=None):
    width, height = size
    button_width = min(MAX_BUTTON_WIDTH, max(1, width - 2 * MENU_SIDE_MARGIN))
    button_height = min(MAX_BUTTON_HEIGHT, max(MIN_BUTTON_HEIGHT, height // BUTTON_HEIGHT_DIVISOR))
    center_x = width // 2
    center_y = height // 2

    if page == "play_game":
        if selected_colors is None:
            selected_colors = PLAYER_ORDER
        setup_height = min(PLAYER_BUTTON_MAX_HEIGHT, max(PLAYER_BUTTON_MIN_HEIGHT, height // 14))
        setup_width = min(PLAYER_SELECTOR_MAX_WIDTH, max(1, width - 2 * MENU_SIDE_MARGIN))
        labels = {}
        buttons = {}

        count_width = (setup_width - 2 * PLAYER_COUNT_GAP) // 3
        count_y = center_y - 28
        for index, count in enumerate((2, 3, 4)):
            name = f"count_{count}"
            labels[name] = f"{count} spēlētāji"
            x = center_x - setup_width // 2 + index * (count_width + PLAYER_COUNT_GAP)
            buttons[name] = pygame.Rect(x, count_y, count_width, setup_height)

        color_width = (setup_width - PLAYER_BUTTON_GAP) // 2
        color_top = count_y + setup_height + 22
        for index, color in enumerate(PLAYER_ORDER):
            name = f"color_{color}"
            labels[name] = ""
            row, column = divmod(index, 2)
            x = center_x - setup_width // 2 + column * (color_width + PLAYER_BUTTON_GAP)
            y = color_top + row * (setup_height + 14)
            buttons[name] = pygame.Rect(x, y, color_width, setup_height)

        labels["start"] = "Sākt spēli"
        start_y = color_top + 2 * setup_height + 14 + 24
        buttons["start"] = pygame.Rect(
            center_x - button_width // 2, start_y, button_width, setup_height
        )
        labels["back"] = "Atpakaļ"
        buttons["back"] = pygame.Rect(
            center_x - button_width // 2,
            start_y + setup_height + PLAYER_BUTTON_GAP,
            button_width,
            setup_height,
        )
        return labels, buttons

    if page == "settings":
        labels = {
            "display": (
                f"Attēlojums: {'Pilnekrāna režīms' if fullscreen else 'Loga režīms'}"
            ),
            "back": "Atpakaļ",
        }
        display_button_width = min(
            max(1, width - 2 * MENU_SIDE_MARGIN),
            max(button_width, SETTINGS_DISPLAY_BUTTON_WIDTH),
        )
        positions = {
            "display": center_y - button_height,
            "back": center_y + button_height // 2,
        }
        return labels, {
            "display": pygame.Rect(
                center_x - display_button_width // 2,
                positions["display"],
                display_button_width,
                button_height,
            ),
            "back": pygame.Rect(
                center_x - button_width // 2,
                positions["back"],
                button_width,
                button_height,
            ),
        }
    else:
        labels = {
            "play_game": "Spēlēt",
            "settings": "Iestatījumi",
            "exit": "Iziet",
        }
        menu_items = ("play_game", "settings", "exit")
        menu_gap = BUTTON_VERTICAL_GAP
        menu_top = center_y - (len(menu_items) * button_height + (len(menu_items) - 1) * menu_gap) // 2
        positions = {
            name: menu_top + index * (button_height + menu_gap)
            for index, name in enumerate(menu_items)
        }

    buttons = {
        name: pygame.Rect(center_x - button_width // 2, y, button_width, button_height)
        for name, y in positions.items()
    }
    return labels, buttons


def _draw_menu(screen, page, fullscreen, player_count=4, selected_colors=None):
    width, height = screen.get_size()
    screen.fill(BACKGROUND_COLOR)
    if selected_colors is None:
        selected_colors = set(PLAYER_ORDER)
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
    title_center_y = height // (8 if page == "play_game" else TITLE_HEIGHT_DIVISOR)
    title_rect = title.get_rect(center=(width // 2, title_center_y))
    screen.blit(title, title_rect)

    if page in ("settings", "play_game"):
        heading_text = "Iestatījumi" if page == "settings" else "Spēlēt"
        heading = settings_font.render(heading_text, True, ACCENT_COLOR)
        screen.blit(
            heading,
            heading.get_rect(center=(width // 2, title_rect.bottom + SETTINGS_HEADING_GAP)),
        )

    labels, buttons = _button_layout(
        screen.get_size(), page, fullscreen, player_count, selected_colors
    )
    button_font = pygame.font.SysFont(
        display.UI_FONT_NAME,
        max(MIN_BUTTON_FONT_SIZE, min(MAX_BUTTON_FONT_SIZE, height // BUTTON_FONT_HEIGHT_DIVISOR)),
    )
    mouse_position = pygame.mouse.get_pos()
    for name, rect in buttons.items():
        disabled_start = (
            page == "play_game"
            and name == "start"
            and len(selected_colors) != player_count
        )
        if page == "play_game" and name.startswith("count_"):
            color = ACCENT_COLOR if name == f"count_{player_count}" else BUTTON_COLOR
        else:
            color = BUTTON_HOVER_COLOR if rect.collidepoint(mouse_position) else BUTTON_COLOR
        if disabled_start:
            color = DISABLED_COLOR
        pygame.draw.rect(screen, color, rect, border_radius=BUTTON_CORNER_RADIUS)
        is_selected_count = page == "play_game" and name == f"count_{player_count}"
        text_color = BACKGROUND_COLOR if is_selected_count else TEXT_COLOR
        if page == "play_game" and name.startswith("color_"):
            player_color = name.removeprefix("color_")
            pygame.draw.circle(
                screen,
                CELL_COLORS[player_color],
                rect.center,
                PLAYER_COLOR_ICON_RADIUS,
            )
            if player_color in selected_colors:
                pygame.draw.rect(
                    screen,
                    CELL_COLORS[player_color],
                    rect,
                    width=3,
                    border_radius=BUTTON_CORNER_RADIUS,
                )
        else:
            label_font = button_font
            if page == "settings" and name == "display":
                available_width = max(1, rect.width - 2 * MENU_SIDE_MARGIN)
                font_size = max(
                    MIN_BUTTON_FONT_SIZE,
                    min(MAX_BUTTON_FONT_SIZE, height // BUTTON_FONT_HEIGHT_DIVISOR),
                )
                while True:
                    label_font = pygame.font.SysFont(display.UI_FONT_NAME, font_size)
                    if (
                        label_font.size(labels[name])[0] <= available_width
                        or font_size == 1
                    ):
                        break
                    font_size -= 1
            label = label_font.render(labels[name], True, text_color)
            screen.blit(label, label.get_rect(center=rect.center))

    if page == "play_game":
        count_y = height // 2 - 12
        if player_count == 4:
            instructions = (
                "Izvēlēti 4 spēlētāji.",
                "Varat izvēlēties 2 vai 3 spēlētājus un to krāsas.",
            )
        else:
            instructions = (
                f"Izvēlieties krāsas {player_count} spēlētājiem.",
                f"Krāsu izvēle: {len(selected_colors)}/{player_count}.",
            )
        instruction_font = pygame.font.SysFont(display.UI_FONT_NAME, MIN_BUTTON_FONT_SIZE - 4)
        instruction_center_y = count_y - 48
        for index, instruction in enumerate(instructions):
            instruction_surface = instruction_font.render(instruction, True, TEXT_COLOR)
            instruction_position = instruction_center_y + (index - 0.5) * 26
            screen.blit(
                instruction_surface,
                instruction_surface.get_rect(center=(width // 2, round(instruction_position))),
            )

    pygame.display.flip()
    return buttons


def run():
    pygame.init()
    fullscreen = True
    screen = pygame.display.set_mode((0, 0), pygame.FULLSCREEN)
    pygame.display.set_caption("Quantum Richu-Rachu")
    clock = pygame.time.Clock()
    page = "main"
    player_count = 4
    selected_colors = set(PLAYER_ORDER)
    start_game = False
    running = True

    while running:
        buttons = _draw_menu(screen, page, fullscreen, player_count, selected_colors)
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.KEYDOWN:
                if page == "play_game":
                    if event.key == pygame.K_ESCAPE:
                        page = "main"
                    elif event.key == pygame.K_RETURN and len(selected_colors) == player_count:
                        start_game = True
                        running = False
                    elif pygame.K_2 <= event.key <= pygame.K_4:
                        new_player_count = event.key - pygame.K_0
                        if new_player_count != player_count:
                            player_count = new_player_count
                            selected_colors = (
                                set(PLAYER_ORDER) if player_count == 4 else set()
                            )
                elif page == "settings":
                    if event.key == pygame.K_ESCAPE:
                        page = "main"
                    elif event.key == pygame.K_f:
                        fullscreen = not fullscreen
                        if fullscreen:
                            screen = pygame.display.set_mode((0, 0), pygame.FULLSCREEN)
                        else:
                            screen = pygame.display.set_mode(WINDOW_SIZE, pygame.RESIZABLE)
                elif event.key == pygame.K_RETURN:
                    page = "play_game"
                elif event.key == pygame.K_s:
                    page = "settings"
                elif event.key == pygame.K_p:
                    page = "play_game"
                elif event.key == pygame.K_ESCAPE:
                    running = False
            elif event.type == pygame.MOUSEBUTTONDOWN and event.button == LEFT_MOUSE_BUTTON:
                if page == "play_game":
                    selected_count = next(
                        (
                            count
                            for count in (2, 3, 4)
                            if buttons[f"count_{count}"].collidepoint(event.pos)
                        ),
                        None,
                    )
                    if selected_count is not None:
                        if selected_count != player_count:
                            player_count = selected_count
                            selected_colors = (
                                set(PLAYER_ORDER) if player_count == 4 else set()
                            )
                    elif buttons["start"].collidepoint(event.pos):
                        if len(selected_colors) == player_count:
                            start_game = True
                            running = False
                    elif buttons["back"].collidepoint(event.pos):
                        page = "main"
                    else:
                        for color in PLAYER_ORDER:
                            if buttons[f"color_{color}"].collidepoint(event.pos):
                                if player_count == 4:
                                    break
                                if color in selected_colors:
                                    selected_colors.remove(color)
                                elif len(selected_colors) < player_count:
                                    selected_colors.add(color)
                                break
                elif page == "settings":
                    if buttons["display"].collidepoint(event.pos):
                        fullscreen = not fullscreen
                        if fullscreen:
                            screen = pygame.display.set_mode((0, 0), pygame.FULLSCREEN)
                        else:
                            screen = pygame.display.set_mode(WINDOW_SIZE, pygame.RESIZABLE)
                    elif buttons["back"].collidepoint(event.pos):
                        page = "main"
                elif buttons["play_game"].collidepoint(event.pos):
                    page = "play_game"
                elif buttons["settings"].collidepoint(event.pos):
                    page = "settings"
                elif buttons["exit"].collidepoint(event.pos):
                    running = False
        clock.tick(TARGET_FRAME_RATE)

    pygame.quit()
    if start_game:
        players = tuple(color for color in PLAYER_ORDER if color in selected_colors)
        if players == PLAYER_ORDER:
            display.run(fullscreen=fullscreen)
        else:
            display.run(fullscreen=fullscreen, players=players)