import random

if __package__:
    from .board import HOME_CELLS
    from .game_state import Game as BoardGame
    from .player import PLAYER_ORDER, ROUTES
else:
    from board import HOME_CELLS
    from game_state import Game as BoardGame
    from player import PLAYER_ORDER, ROUTES


DIE_FACE_COUNT = 6
MAX_DICE = 4
STARTING_DICE_COUNT = MAX_DICE
STARTING_TRACK_DICE = 1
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
        if not STARTING_TRACK_DICE <= STARTING_DICE_COUNT <= MAX_DICE:
            raise ValueError(
                f"STARTING_DICE_COUNT must be between {STARTING_TRACK_DICE} and {MAX_DICE}"
            )
        self.locked_steps = {color: set() for color in PLAYER_ORDER}
        for color in PLAYER_ORDER:
            self.board[HOME_CELLS[color][0]][color] = float(
                STARTING_DICE_COUNT - STARTING_TRACK_DICE
            )
            self.board[ROUTES[color][0]][color] = float(STARTING_TRACK_DICE)

    def home_mass(self, color):
        return self.board[HOME_CELLS[color][0]][color]

    def has_die_available(self, color):
        return self.home_mass(color) > PROBABILITY_TOLERANCE

    def field(self, color):
        """Return this player's probability field in route order."""
        return [self.board[cell][color] for cell in ROUTES[color].values()]

    def _final_step_start(self, color):
        dice_count = round(sum(self.field(color)) + self.home_mass(color))
        return max(0, len(ROUTES[color]) - dice_count)

    def _unlocked_field(self, color):
        field = self.field(color)
        for step in self.locked_steps[color]:
            field[step] -= UNIT_PROBABILITY
            if abs(field[step]) <= PROBABILITY_TOLERANCE:
                field[step] = 0.0
        return field

    @property
    def steps(self):
        return {
            color: {cell: step for step, cell in ROUTES[color].items()}
            for color in PLAYER_ORDER
        }

    @property
    def dice(self):
        dice = {}
        for color in PLAYER_ORDER:
            count = round(sum(self.field(color)) + self.home_mass(color))
            dice[color] = self.localize(color, count) if count else []
        return dice

    def add_die(self, color, cell=None):
        """Move up to one piece of mass from home to a route cell."""
        if color not in ROUTES:
            raise ValueError(f"Unknown player: {color}")
        if cell is None:
            cell = ROUTES[color][0]
        if cell not in ROUTES[color].values():
            raise ValueError(f"{cell} is not on {color}'s route")
        if not self.has_die_available(color):
            raise ValueError(f"{color} has no mass at home")

        home = self.board[HOME_CELLS[color][0]]
        released_mass = min(UNIT_PROBABILITY, home[color])
        home[color] -= released_mass
        self._arrive(color, cell, released_mass)

    def release_die_from_home(self, color, cell):
        if color not in ROUTES:
            raise ValueError(f"Unknown player: {color}")
        spawn_cell = ROUTES[color][0]
        if (
            cell not in HOME_CELLS[color]
            or not self.has_die_available(color)
            or self.board[spawn_cell][color] > PROBABILITY_TOLERANCE
        ):
            return False
        self.add_die(color)
        return True

    def step_from(self, color, cell):
        """Step all of this player's probability at a shared board cell."""
        if color not in ROUTES:
            raise ValueError(f"Unknown player: {color}")
        route = ROUTES[color]
        step = list(route.values()).index(cell)

        locked_probability = (
            UNIT_PROBABILITY if step in self.locked_steps[color] else 0.0
        )
        movable_probability = self.board[cell][color] - locked_probability
        if movable_probability <= PROBABILITY_TOLERANCE:
            return False

        share = movable_probability / DIE_FACE_COUNT
        self.board[cell][color] = locked_probability
        finish_step = len(route) - 1
        arrivals = {}
        for roll in range(1, DIE_FACE_COUNT + 1):
            destination_step = step + roll
            if destination_step > finish_step:
                overshoot = destination_step - finish_step
                destination_step = finish_step - overshoot
            destination = route[destination_step]
            arrivals[destination] = arrivals.get(destination, 0.0) + share
        for destination, arriving_mass in arrivals.items():
            self._arrive(color, destination, arriving_mass)
        return True

    def _arrive(self, color, cell, arriving_mass):
        masses = self.board[cell]
        for opponent, mass in masses.items():
            if opponent == color or mass <= 0:
                continue
            captured_mass = min(mass, mass * arriving_mass)
            masses[opponent] -= captured_mass
            self.board[HOME_CELLS[opponent][0]][opponent] += captured_mass
        masses[color] += arriving_mass

    def _sample_measurement(self, color, sampler):
        if color not in ROUTES:
            raise ValueError(f"Unknown player: {color}")

        locked_steps = sorted(self.locked_steps[color])
        field = self._unlocked_field(color) + [self.home_mass(color)]
        total = sum(field)
        if any(probability < 0 for probability in field):
            raise ValueError("Probabilities cannot be negative")
        if total <= PROBABILITY_TOLERANCE:
            return locked_steps

        die_count = round(total)
        if abs(total - die_count) > PROBABILITY_TOLERANCE:
            raise ValueError(f"Field total must be a whole number of dice; got {total}")
        dice = split_field(field, die_count)
        return locked_steps + [
            sampler.choices(list(range(len(die))), weights=die, k=1)[0]
            for die in dice
        ]

    def _resolve_final_positions(self, color, measured_steps):
        route_length = len(ROUTES[color])
        first_final_step = self._final_step_start(color)
        locked_steps = sorted(self.locked_steps[color])
        resolved_steps = list(locked_steps)
        occupied_steps = set(locked_steps)

        for step in measured_steps[len(locked_steps):]:
            if step < first_final_step or step == route_length:
                resolved_steps.append(step)
                continue

            destination = next(
                (
                    candidate
                    for candidate in range(step, first_final_step - 1, -1)
                    if candidate not in occupied_steps
                ),
                None,
            )
            if destination is None:
                destination = next(
                    (
                        candidate
                        for candidate in range(route_length - 1, first_final_step - 1, -1)
                        if candidate not in occupied_steps
                    ),
                    None,
                )
            if destination is None:
                raise ValueError("No unoccupied final route position is available")
            resolved_steps.append(destination)
            occupied_steps.add(destination)

        return resolved_steps

    def _lock_measured_finish_steps(self, color, measured_steps):
        first_final_step = self._final_step_start(color)
        locked_steps = self.locked_steps[color]
        for step in range(len(ROUTES[color]) - 1, first_final_step - 1, -1):
            if step in locked_steps:
                continue
            if step not in measured_steps:
                break
            locked_steps.add(step)

    def _apply_measurement(self, color, measured_steps):
        route = ROUTES[color]
        resolved_steps = self._resolve_final_positions(color, measured_steps)
        cells = list(route.values()) + [HOME_CELLS[color][0]]
        for cell in cells:
            self.board[cell][color] = 0.0
        for step in resolved_steps:
            self.board[cells[step]][color] += UNIT_PROBABILITY
        self._lock_measured_finish_steps(color, resolved_steps)
        return resolved_steps

    def measure(self, color, rng=None):
        """Sample each of this player's dice and localize the measured field."""
        sampler = rng if rng is not None else random
        measured_steps = self._sample_measurement(color, sampler)
        return self._apply_measurement(color, measured_steps)

    def measure_all(self, rng=None):
        """Measure every player's dice independently and return route steps."""
        sampler = rng if rng is not None else random
        measured_steps = {
            color: self._sample_measurement(color, sampler)
            for color in PLAYER_ORDER
        }
        for color, steps in measured_steps.items():
            measured_steps[color] = self._apply_measurement(color, steps)
        return measured_steps

    def localize(self, color, n):
        """Return n unit distributions without changing the shared field."""
        locked_steps = sorted(self.locked_steps[color])
        unlocked_count = n - len(locked_steps)
        if unlocked_count < 0:
            raise ValueError("The die count cannot be smaller than the locked die count")

        dice = []
        for step in locked_steps:
            die = [0.0] * (len(ROUTES[color]) + 1)
            die[step] = UNIT_PROBABILITY
            dice.append(die)
        if unlocked_count:
            field = self._unlocked_field(color) + [self.home_mass(color)]
            dice.extend(split_field(field, unlocked_count))
        return dice

    def probabilities_at(self, cell):
        """Return values in clockwise player order."""
        return tuple(self.board[cell][color] for color in PLAYER_ORDER)
