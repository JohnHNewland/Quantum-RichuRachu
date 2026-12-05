# Instructions on building the game client

UV:
Windows - powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"
Linux - curl -LsSf https://astral.sh/uv/install.sh | sh
1. In terminal, run `uv sync` - it creates .venv with the libraries asked in pyproject.toml.
2. Activate the .venv with `source .venv/bin/activate` from the repo directory.
3. `python3 scripts/main.py` - runs the game.


PIP:
1. Run `python3 -m venv .venv`
2. Then activate the empty .venv via `source .venv/bin/activate`
3. Then install libraries from the requirements.txt via: `python3 -m pip install -r requirements.txt`
4. Run the game via `python3 scripts/main.py`