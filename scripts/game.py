from .board import CELL_TYPES
from .player import ROUTES


class Game:
    def __init__(self):
        # A mass of 1.0 represents 100% of one piece.
        self.board = {cell: dict.fromkeys(ROUTES, 0.0) for cell in CELL_TYPES}
