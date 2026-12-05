# Instructions on building the game client

UV:
Windows - powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"
Linux - curl -LsSf https://astral.sh/uv/install.sh | sh
1. In terminal, run `uv sync` - it creates .venv with the libraries asked in pyproject.toml.
2. Afterwards - run the main.py script - it creates the window with the game.
3. Activate the .venv with `source .venv/bin/activate` from the repo directory.
4. `python3 scripts/main.py` - runs the game.