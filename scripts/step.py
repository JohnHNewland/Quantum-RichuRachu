try:
    from .board import CELL_TYPES
    from .player import ROUTES
except ImportError:
    from board import CELL_TYPES
    from player import ROUTES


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


class Game:
    def __init__(self):
        self.steps = {
            color: {cell: step for step, cell in route.items()}
            for color, route in ROUTES.items()
        }

        # One die per player, at that player's route start.
        self.dice = {}
        for color in PLAYER_ORDER:
            die = [0.0] * len(ROUTES[color])
            die[0] = 1.0
            self.dice[color] = [die]

    def field(self, color):
        """Return this player's combined probability field in route order."""
        result = [0.0] * len(ROUTES[color])
        for die in self.dice[color]:
            for step, probability in enumerate(die):
                result[step] += probability
        return result

    @property
    def board(self):
        """Combined probability at each shared board cell, grouped by player."""
        result = {cell: dict.fromkeys(PLAYER_ORDER, 0.0) for cell in CELL_TYPES}

        for color in PLAYER_ORDER:
            for step, cell in ROUTES[color].items():
                result[cell][color] = self.field(color)[step]

        return result

    def add_die(self, color, cell=None):
        """Add a die at the player's start, or at a specified route cell."""
        if color not in self.dice:
            raise ValueError(f"Unknown player: {color}")
        if len(self.dice[color]) >= MAX_DICE:
            raise ValueError(f"{color} already has {MAX_DICE} dice")

        step = 0 if cell is None else self.steps[color].get(cell)
        if step is None:
            raise ValueError(f"{cell} is not on {color}'s route")

        die = [0.0] * len(ROUTES[color])
        die[step] = 1.0
        self.dice[color].append(die)

    def step_from(self, color, cell):
        """Step all of this player's probability at a shared board cell."""
        if color not in self.dice:
            raise ValueError(f"Unknown player: {color}")

        step = self.steps[color].get(cell)
        if step is None:
            raise ValueError(f"{cell} is not on {color}'s route")

        route_length = len(ROUTES[color])

        for die in self.dice[color]:
            probability = die[step]
            die[step] = 0.0

            for roll in range(1, 7):
                destination = min(step + roll, route_length - 1)
                die[destination] += probability / 6

    def localize(self, color, n):
        """Replace this player's dice with n dice matching their combined field."""
        self.dice[color] = split_field(self.field(color), n)

    def probabilities_at(self, cell):
        """Return values in red, green, blue, yellow order."""
        return tuple(self.board[cell][color] for color in PLAYER_ORDER)