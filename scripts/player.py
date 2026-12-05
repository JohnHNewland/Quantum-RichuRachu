try:
    from .display import BOARD_CELL_HASHES, BOARD_CELL_INDEX
except ImportError:
    from display import BOARD_CELL_HASHES, BOARD_CELL_INDEX


# Shared track order, starting at green's start and proceeding around the board.
MAIN_TRACK_COORDINATES = (
    (0, 6), (1, 6), (2, 6), (3, 6), (4, 6), (5, 6), (6, 6),
    (6, 5), (6, 4), (6, 3), (6, 2), (6, 1), (6, 0), (7, 0),
    (8, 0), (8, 1), (8, 2), (8, 3), (8, 4), (8, 5), (8, 6),
    (9, 6), (10, 6), (11, 6), (12, 6), (13, 6), (14, 6), (14, 7),
    (14, 8), (13, 8), (12, 8), (11, 8), (10, 8), (9, 8), (8, 8),
    (8, 9), (8, 10), (8, 11), (8, 12), (8, 13), (8, 14), (7, 14),
    (6, 14), (6, 13), (6, 12), (6, 11), (6, 10), (6, 9), (6, 8),
    (5, 8), (4, 8), (3, 8), (2, 8), (1, 8), (0, 8), (0, 7),
)

PLAYER_START_OFFSETS = {
    "green": 0,
    "blue": 14,
    "red": 28,
    "yellow": 42,
}
PLAYER_HOME_LANES = {
    "green": ((1, 7), (2, 7), (3, 7), (4, 7), (5, 7), (6, 7)),
    "blue": ((7, 1), (7, 2), (7, 3), (7, 4), (7, 5), (7, 6)),
    "red": ((13, 7), (12, 7), (11, 7), (10, 7), (9, 7), (8, 7)),
    "yellow": ((7, 13), (7, 12), (7, 11), (7, 10), (7, 9), (7, 8)),
}


def _route_coordinates(start_offset, home_lane):
    track = MAIN_TRACK_COORDINATES[start_offset:] + MAIN_TRACK_COORDINATES[:start_offset]
    return track + home_lane


# Each tuple position is a player's route step (0 through 61); each value is a global coordinate.
PLAYER_COORDINATES = {
    color: _route_coordinates(PLAYER_START_OFFSETS[color], PLAYER_HOME_LANES[color])
    for color in PLAYER_START_OFFSETS
}
# Row-major alphabetical global cell indexes for the corresponding PLAYER_COORDINATES entries.
PLAYER_GLOBAL_INDEXES = {
    color: tuple(BOARD_CELL_INDEX[coordinate] for coordinate in coordinates)
    for color, coordinates in PLAYER_COORDINATES.items()
}
# Stable coordinate hashes in each player's route order.
PLAYER_GLOBAL_HASHES = {
    color: tuple(BOARD_CELL_HASHES[coordinate] for coordinate in coordinates)
    for color, coordinates in PLAYER_COORDINATES.items()
}