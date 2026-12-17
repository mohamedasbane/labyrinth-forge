*Built as part of the 1337 / 42 curriculum by masbane & yjamili.*

# Labyrinth Forge

> Configurable Python maze generator & solver supporting perfect/braided DFS carving, BFS shortest-path search, flicker-free Unicode/ASCII terminal animations, and compact hex map export.

Packaged as a reusable `mazegen` library, **Labyrinth Forge** generates deterministic or randomized **perfect** (single-path spanning tree) and **braided** (looped) mazes, embeds the signature centered **42 emblem**, solves via iterative DFS and BFS shortest-path search, renders live flicker-free ANSI animations, and exports compact hexadecimal wall maps.

---

## Features

- **Perfect & Braided Generation**: Iterative randomized DFS backtracker with optional wall braiding (`PERFECT=False`) to introduce loops and multiple routes.
- **42 Emblem Pattern**: Automatically embeds a centered `42` blocked-cell emblem on mazes of at least `12×7` cells (and safely skips it if `ENTRY` or `EXIT` overlaps the emblem).
- **Iterative Solvers (Safe up to 100×100)**:
  - Iterative DFS for visual backtracking exploration (`solve_maze`)
  - Breadth-First Search (BFS) for guaranteed shortest path (`get_shortest_path`)
- **Dual Terminal Renderer**: Switch live between crisp Unicode box-drawing walls (`┌───┐`, `███`, `•`) and classic ASCII (`+---+`, `#`, `.`) across 5 ANSI color themes (`Classic`, `Cyberpunk`, `Inferno`, `Ocean`, `Emerald`).
- **Hexadecimal Export**: Writes a compact 4-bit wall-encoded grid (`N=8, E=4, S=2, W=1`), entry/exit coordinates, and `NESW` shortest-path directions.

---

## Quick Start

```bash
# Interactive terminal mode (animated generation & solving)
python3 a_maze_ing.py config.txt

# Disable animation or start in classic ASCII mode
python3 a_maze_ing.py config.txt --no-animate --ascii

# Headless generate, display once, and export to OUTPUT_FILE
python3 a_maze_ing.py config.txt --export-only
```

Or via `Makefile`:

```bash
make run      # Launch interactive mode with config.txt
make export   # Generate once and export maze.txt
make test     # Run unit test suite
make lint     # Run flake8 + mypy
make build    # Build distributable mazegen wheel
```

---

## Interactive Controls

| Key | Action |
| --- | ------ |
| `R` | Regenerate a fresh maze with a new random seed |
| `P` | Toggle shortest-path overlay |
| `C` | Cycle ANSI color theme |
| `U` | Toggle Unicode box-drawing vs classic ASCII walls |
| `S` | Save current maze to `OUTPUT_FILE` |
| `Q` | Save and quit |

---

## Configuration (`config.txt`)

Lines use `KEY=VALUE` syntax; blank lines and `#` comments are ignored.

```ini
WIDTH=15
HEIGHT=15
ENTRY=0,0
EXIT=14,14
OUTPUT_FILE=maze.txt
PERFECT=True
ANIMATE=True
DELAY=0.03
# SEED=42
```

| Key | Required | Description |
| --- | -------- | ----------- |
| `WIDTH`, `HEIGHT` | Yes | Grid dimensions (`3` to `100`) |
| `ENTRY`, `EXIT` | Yes | Distinct `(x,y)` coordinates inside the grid |
| `PERFECT` | Yes | `True` for a spanning tree; `False` for a braided maze with loops |
| `OUTPUT_FILE` | Yes | Destination path for hex maze export |
| `SEED` | No | Integer seed for reproducible generation |
| `ANIMATE` | No | Enable live terminal animation (`True` by default) |
| `DELAY` | No | Frame delay in seconds (`0.03` by default) |

---

## Using `mazegen` as a Python Library

```python
from mazegen import MazeGenerator

maze = MazeGenerator(
    width=20,
    height=15,
    entry=(0, 0),
    exit=(19, 14),
    perfect=False,
    seed=42,
)
maze.generate_maze()
path = maze.get_shortest_path()
maze.path = set(path)
maze.display_maze(unicode_walls=True)
maze.write_output("maze.txt")
```

---

## Project Structure

```text
a_maze_ing/
├── a_maze_ing.py            # CLI parser & interactive terminal UI
├── config.txt               # Default maze configuration
├── mazegen/
│   ├── __init__.py          # Public package exports
│   └── maze_generator.py    # MazeGenerator, DFS/BFS solvers, renderer & exporter
├── tests/
│   └── test_maze.py         # Automated unit tests
├── setup.py                 # Package metadata
└── Makefile                 # run, export, test, lint, build targets
```
