if __package__:
    from .board import CELL_TYPES
    from .player import PLAYER_ORDER
else:
    from board import CELL_TYPES
    from player import PLAYER_ORDER


class Game:
    def __init__(self):
        # Access by coordinate and player color. A mass of 1.0 displays as 100%.
        self.board = {
            cell: {color: 0.0 for color in PLAYER_ORDER}
            for cell in CELL_TYPES
        }