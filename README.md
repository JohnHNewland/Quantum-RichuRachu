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

## Build the LaTeX presentation

The [presentation template](presentation/main.tex) uses Beamer and Latvian
Babel. Install a LaTeX distribution with both packages and make sure
`latexmk` is available on your PATH.

### From the terminal

Run these commands from the repository root.

```sh
cd presentation
latexmk -pdf -outdir=build main.tex
```

Open `presentation/build/main.pdf` from the repository root. You can edit
`main.tex` in any text editor and rerun the build.

### In VS Code

1. Open the repository folder in VS Code and install [LaTeX Workshop](https://marketplace.visualstudio.com/items?itemName=James-Yu.latex-workshop).
2. Open `presentation/main.tex`. Replace the author and course placeholders,
   then edit the slide content inside the `frame` environments.
3. Open the Command Palette and run **LaTeX Workshop: Build LaTeX project**.
4. Run **LaTeX Workshop: View LaTeX PDF** to preview the result.
