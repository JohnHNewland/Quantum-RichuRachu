import random

if __package__:
    from .game_state import Game as BoardGame
    from .player import PLAYER_ORDER, ROUTES
else:
    from game_state import Game as BoardGame
    from player import PLAYER_ORDER, ROUTES


DIE_FACE_COUNT = 6
MAX_DICE = 4
UNIT_PROBABILITY = 1.0
PROBABILITY_TOLERANCE = 1e-12


def split_field(field, n):
    """Split a combined field into n distributions, each totaling 1."""
    if n < 1:
        raise ValueError("n must be a positive number of dice")
    if any(value < 0 for value in field):
        raise ValueError("Probabilities cannot be negative")
    if abs(sum(field) - n) > PROBABILITY_TOLERANCE:
        raise ValueError(f"Field total must equal {n}; got {sum(field)}")

    dice = [[0.0] * len(field) for _ in range(n)]
    die_index = 0
    capacity = UNIT_PROBABILITY

    for step, probability in enumerate(field):
        remaining = probability
        while remaining > PROBABILITY_TOLERANCE:
            amount = min(remaining, capacity)
            dice[die_index][step] += amount
            remaining -= amount
            capacity -= amount

            if capacity <= PROBABILITY_TOLERANCE:
                die_index += 1
                capacity = UNIT_PROBABILITY

    return dice


class Game(BoardGame):
    def __init__(self):
        super().__init__()
        for color in PLAYER_ORDER:
            self.board[ROUTES[color][0]][color] = UNIT_PROBABILITY

    def field(self, color):
        """Return this player's probability field in route order."""
        return [self.board[cell][color] for cell in ROUTES[color].values()]

    @property
    def steps(self):
        return {
            color: {cell: step for step, cell in ROUTES[color].items()}
            for color in PLAYER_ORDER
        }

    @property
    def dice(self):
        return {
            color: self.localize(color, round(sum(self.field(color))))
            if sum(self.field(color)) > PROBABILITY_TOLERANCE
            else []
            for color in PLAYER_ORDER
        }

    def add_die(self, color, cell=None):
        """Add one piece's mass at the player's start or a specified route cell."""
        if color not in ROUTES:
            raise ValueError(f"Unknown player: {color}")
        if cell is None:
            cell = ROUTES[color][0]
        if cell not in ROUTES[color].values():
            raise ValueError(f"{cell} is not on {color}'s route")
        if sum(self.field(color)) >= MAX_DICE - PROBABILITY_TOLERANCE:
            raise ValueError(f"{color} already has the maximum of {MAX_DICE} dice")
        self.board[cell][color] += UNIT_PROBABILITY

    def step_from(self, color, cell):
        """Step all of this player's probability at a shared board cell."""
        if color not in ROUTES:
            raise ValueError(f"Unknown player: {color}")
        route = ROUTES[color]
        step = list(route.values()).index(cell)

        share = self.board[cell][color] / DIE_FACE_COUNT
        self.board[cell][color] = 0.0
        for roll in range(1, DIE_FACE_COUNT + 1):
            destination = route[min(step + roll, len(route) - 1)]
            self.board[destination][color] += share

    def _sample_measurement(self, color, sampler):
        if color not in ROUTES:
            raise ValueError(f"Unknown player: {color}")

        field = self.field(color)
        total = sum(field)
        if any(probability < 0 for probability in field):
            raise ValueError("Probabilities cannot be negative")
        if total <= PROBABILITY_TOLERANCE:
            return []

        die_count = round(total)
        if abs(total - die_count) > PROBABILITY_TOLERANCE:
            raise ValueError(f"Field total must be a whole number of dice; got {total}")
        dice = self.localize(color, die_count)
        return [
            sampler.choices(list(range(len(die))), weights=die, k=1)[0]
            for die in dice
        ]

    def _apply_measurement(self, color, measured_steps):
        route = ROUTES[color]
        for cell in route.values():
            self.board[cell][color] = 0.0
        for step in measured_steps:
            self.board[route[step]][color] += UNIT_PROBABILITY

    def measure(self, color, rng=None):
        """Sample each of this player's dice and localize the measured field."""
        sampler = rng if rng is not None else random
        measured_steps = self._sample_measurement(color, sampler)
        self._apply_measurement(color, measured_steps)
        return measured_steps

    def measure_all(self, rng=None):
        """Measure every player's dice independently and return route steps."""
        sampler = rng if rng is not None else random
        measured_steps = {
            color: self._sample_measurement(color, sampler)
            for color in PLAYER_ORDER
        }
        for color, steps in measured_steps.items():
            self._apply_measurement(color, steps)
        return measured_steps

    def localize(self, color, n):
        """Return n unit distributions without changing the shared field."""
        return split_field(self.field(color), n)

    def probabilities_at(self, cell):
        """Return values in clockwise player order."""
        return tuple(self.board[cell][color] for color in PLAYER_ORDER)
