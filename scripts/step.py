from .game import Game as BoardGame
from .player import ROUTES


PLAYER_ORDER = ("red", "green", "blue", "yellow")
MAX_DICE = 4
EPSILON = 1e-12


def split_field(field, n):
    """Split a combined field into n distributions, each totaling 1."""
    if not 1 <= n <= MAX_DICE:
        raise ValueError(f"n must be between 1 and {MAX_DICE}")
    if any(value < 0 for value in field):
        raise ValueError("Probabilities cannot be negative")
    if abs(sum(field) - n) > EPSILON:
        raise ValueError(f"Field total must equal {n}; got {sum(field)}")

    dice = [[0.0] * len(field) for _ in range(n)]
    die_index = 0
    capacity = 1.0

    for step, probability in enumerate(field):
        remaining = probability
        while remaining > EPSILON:
            amount = min(remaining, capacity)
            dice[die_index][step] += amount
            remaining -= amount
            capacity -= amount

            if capacity <= EPSILON:
                die_index += 1
                capacity = 1.0

    return dice


class Game(BoardGame):
    def __init__(self):
        super().__init__()
        for color in PLAYER_ORDER:
            self.probabilities[ROUTES[color][0]][color] = 1.0

    def field(self, color):
        """Return this player's probability field in route order."""
        return [self.probabilities[cell][color] for cell in ROUTES[color].values()]

    @property
    def board(self):
        return self.probabilities

    def add_die(self, color, cell=None):
        """Add one piece's mass at the player's start or a specified route cell."""
        if color not in ROUTES:
            raise ValueError(f"Unknown player: {color}")
        if sum(self.field(color)) >= MAX_DICE - EPSILON:
            raise ValueError(f"{color} already has {MAX_DICE} dice")

        if cell is None:
            cell = ROUTES[color][0]
        if cell not in ROUTES[color].values():
            raise ValueError(f"{cell} is not on {color}'s route")
        self.probabilities[cell][color] += 1.0

    def step_from(self, color, cell):
        """Step all of this player's probability at a shared board cell."""
        if color not in ROUTES:
            raise ValueError(f"Unknown player: {color}")
        route = ROUTES[color]
        step = list(route.values()).index(cell)

        share = self.probabilities[cell][color] / 6
        self.probabilities[cell][color] = 0.0
        for roll in range(1, 7):
            destination = route[min(step + roll, len(route) - 1)]
            self.probabilities[destination][color] += share

    def localize(self, color, n):
        """Return n unit distributions without changing the shared field."""
        return split_field(self.field(color), n)

    def probabilities_at(self, cell):
        """Return values in red, green, blue, yellow order."""
        return tuple(self.probabilities[cell][color] for color in PLAYER_ORDER)
