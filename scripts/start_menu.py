if __package__:
    from .game import run_game
else:
    from game import run_game


def run():
    run_game(choose_players=True)
