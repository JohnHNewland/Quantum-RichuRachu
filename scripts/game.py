from .board import CELL_TYPES


class Game:
    def __init__(self):
        # Access by coordinate and player color. A mass of 1.0 displays as 100%.
        self.probabilities = {
            cell: {
                "green": 0.0,
                "blue": 0.0,
                "red": 0.0,
                "yellow": 0.0,
            }
            for cell in CELL_TYPES
        }
