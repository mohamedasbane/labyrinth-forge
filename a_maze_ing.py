"""CLI entry point for the A-Maze-ing maze generator."""

import argparse
import random
import sys
from typing import Any, Dict, NoReturn, Optional, Tuple

from mazegen.maze_generator import COLOR_THEMES, THEME_NAMES, MazeGenerator


def error_exit(msg: str) -> NoReturn:
    """Print an error message to stderr and terminate the program."""
    print(f"Error: {msg}", file=sys.stderr)
    sys.exit(1)


def parse_tuple(value: str, line_num: int) -> Tuple[int, int]:
    """Parse a comma-separated x,y string into an integer tuple."""
    parts = value.split(",")
    if len(parts) != 2:
        error_exit(f"Line {line_num}: ENTRY/EXIT must be in x,y format")
    try:
        return int(parts[0].strip()), int(parts[1].strip())
    except ValueError:
        error_exit(f"Line {line_num}: ENTRY/EXIT must contain integers")


def parse_bool(value: str, key: str, line_num: int) -> bool:
    """Parse a true/false string value."""
    lower = value.lower()
    if lower == "true":
        return True
    if lower == "false":
        return False
    error_exit(f"Line {line_num}: {key} must be true or false")


def parse_config(config_file_path: str) -> Dict[str, Any]:
    """Read, validate, and return maze configuration from a file."""
    required_keys = [
        "WIDTH",
        "HEIGHT",
        "ENTRY",
        "EXIT",
        "PERFECT",
        "OUTPUT_FILE",
    ]
    config: Dict[str, Any] = {"ANIMATE": True, "DELAY": 0.03}

    try:
        file = open(config_file_path, "r", encoding="utf-8")
    except FileNotFoundError:
        error_exit(f"Configuration file '{config_file_path}' not found")
    except PermissionError:
        error_exit(f"No permission to read '{config_file_path}'")
    except OSError as exc:
        error_exit(f"Cannot read '{config_file_path}': {exc}")

    with file:
        for line_num, line in enumerate(file, start=1):
            line = line.strip()

            if not line or line.startswith("#"):
                continue

            if "=" not in line:
                error_exit(f"Line {line_num}: Missing '='")

            key, value = line.split("=", 1)
            key = key.strip().upper()
            value = value.strip()

            if key in ("WIDTH", "HEIGHT"):
                try:
                    config[key] = int(value)
                except ValueError:
                    error_exit(f"Line {line_num}: {key} must be an integer")

            elif key in ("ENTRY", "EXIT"):
                config[key] = parse_tuple(value, line_num)

            elif key in ("PERFECT", "ANIMATE"):
                config[key] = parse_bool(value, key, line_num)

            elif key == "DELAY":
                try:
                    delay = float(value)
                    if delay < 0:
                        error_exit(f"Line {line_num}: DELAY must be >= 0")
                    config[key] = delay
                except ValueError:
                    error_exit(f"Line {line_num}: DELAY must be a number")

            elif key == "OUTPUT_FILE":
                if not value:
                    error_exit(f"Line {line_num}: OUTPUT_FILE cannot be empty")
                config[key] = value

            elif key == "SEED":
                try:
                    config[key] = int(value)
                except ValueError:
                    error_exit(f"Line {line_num}: SEED must be an integer")

            else:
                print(
                    f"Warning line {line_num}: Unknown key '{key}'",
                    file=sys.stderr,
                )

    missing = [k for k in required_keys if k not in config]
    if missing:
        error_exit("Missing required keys: " + ", ".join(missing))

    width = config["WIDTH"]
    height = config["HEIGHT"]
    entry = config["ENTRY"]
    exit_ = config["EXIT"]

    if width <= 2 or height <= 2:
        error_exit("WIDTH and HEIGHT must be greater than 2")

    if width > 100 or height > 100:
        error_exit("Maze too large (max 100x100)")

    ex, ey = entry
    ox, oy = exit_

    if not (0 <= ex < width and 0 <= ey < height):
        error_exit("ENTRY is outside the maze")

    if not (0 <= ox < width and 0 <= oy < height):
        error_exit("EXIT is outside the maze")

    if entry == exit_:
        error_exit("ENTRY and EXIT cannot be the same")

    return config


def create_new_maze(
    config: Dict[str, Any],
    seed: Optional[int] = None,
    animate: bool = True,
    unicode_walls: bool = True,
) -> MazeGenerator:
    """Generate, solve, and return a new maze using the given configuration."""
    effective_seed = seed if seed is not None else random.randint(0, 999999)
    delay = float(config.get("DELAY", 0.03))

    maze = MazeGenerator(
        width=config["WIDTH"],
        height=config["HEIGHT"],
        entry=config["ENTRY"],
        exit=config["EXIT"],
        perfect=config["PERFECT"],
        seed=effective_seed,
    )
    maze.generate_maze(
        animate=animate,
        delay=delay,
        unicode_walls=unicode_walls,
    )
    maze.solve_maze(
        animate=animate,
        delay=delay,
        unicode_walls=unicode_walls,
    )
    maze.path = set(maze.get_shortest_path())
    return maze


def clear_screen() -> None:
    """Clear the terminal screen using ANSI escape codes."""
    sys.stdout.write("\033[2J\033[H")
    sys.stdout.flush()


def interactive_mode(
    config: Dict[str, Any],
    animate: bool = True,
    unicode_walls: bool = True,
) -> None:
    """Run the maze generator in interactive terminal mode."""
    seed: Optional[int] = config.get("SEED")
    maze = create_new_maze(
        config,
        seed=seed,
        animate=animate,
        unicode_walls=unicode_walls,
    )

    show_path = True
    current_color_index = 0
    status_msg = ""

    while True:
        clear_screen()

        shortest_path = maze.get_shortest_path()
        maze.path = set(shortest_path) if show_path else set()
        theme_idx = current_color_index % len(COLOR_THEMES)
        maze.colors = COLOR_THEMES[theme_idx]

        mode_label = "Perfect" if maze.perfect else "Braided (loops)"
        emblem = "42 ON" if maze.has_42_pattern else "42 OFF"
        style = "Unicode" if unicode_walls else "ASCII"
        print("=" * 64)
        print("  A-MAZE-ING Maze Generator")
        print(
            f"  {maze.width}x{maze.height} | {mode_label} | "
            f"Seed: {maze.seed} | Path: {len(shortest_path)} steps | "
            f"{emblem}"
        )
        print(f"  Theme: {THEME_NAMES[theme_idx]} | Style: {style}")
        print("=" * 64)

        maze.display_maze(unicode_walls=unicode_walls)

        if status_msg:
            print(f"\n> {status_msg}")
            status_msg = ""

        print("\n" + "-" * 64)
        print("CONTROLS:")
        print("  [R] Regenerate new maze   [P] Toggle shortest path")
        print("  [C] Cycle color theme     [U] Toggle Unicode/ASCII walls")
        print("  [S] Save maze now         [Q] Save and quit")
        print("-" * 64)

        try:
            choice = input("Choice: ").strip().upper()

            if choice == "R":
                seed = random.randint(0, 999999)
                maze = create_new_maze(
                    config,
                    seed=seed,
                    animate=animate,
                    unicode_walls=unicode_walls,
                )
                show_path = True
                status_msg = f"Generated new maze with seed {maze.seed}."

            elif choice == "P":
                show_path = not show_path

            elif choice == "C":
                current_color_index += 1

            elif choice == "U":
                unicode_walls = not unicode_walls

            elif choice == "S":
                maze.write_output(config["OUTPUT_FILE"])
                status_msg = f"Saved maze to '{config['OUTPUT_FILE']}'."

            elif choice == "Q":
                maze.write_output(config["OUTPUT_FILE"])
                print(f"Saved maze to '{config['OUTPUT_FILE']}'.")
                break

            else:
                status_msg = f"Unknown command '{choice}'."

        except (KeyboardInterrupt, EOFError):
            maze.write_output(config["OUTPUT_FILE"])
            print(f"\nSaved maze to '{config['OUTPUT_FILE']}'.")
            break


def build_arg_parser() -> argparse.ArgumentParser:
    """Create the CLI argument parser."""
    parser = argparse.ArgumentParser(
        description="A-Maze-ing: configurable terminal maze generator & solver"
    )
    parser.add_argument("config_file", help="Path to configuration file")
    parser.add_argument(
        "--no-animate",
        action="store_true",
        help="Disable generation and solving animations",
    )
    parser.add_argument(
        "--ascii",
        action="store_true",
        help="Start in classic ASCII wall mode instead of Unicode box-drawing",
    )
    parser.add_argument(
        "--export-only",
        action="store_true",
        help="Generate, print once, export to OUTPUT_FILE, and exit",
    )
    return parser


def main() -> None:
    """Program entry point."""
    args = build_arg_parser().parse_args()
    config = parse_config(args.config_file)
    animate = bool(config.get("ANIMATE", True)) and not args.no_animate
    unicode_walls = not args.ascii

    if args.export_only:
        maze = create_new_maze(
            config,
            seed=config.get("SEED"),
            animate=False,
            unicode_walls=unicode_walls,
        )
        maze.display_maze(unicode_walls=unicode_walls)
        maze.write_output(config["OUTPUT_FILE"])
        print(
            f"\nExported {maze.width}x{maze.height} maze (seed={maze.seed}, "
            f"shortest path={len(maze.get_shortest_path())} steps) -> "
            f"{config['OUTPUT_FILE']}"
        )
        return

    interactive_mode(config, animate=animate, unicode_walls=unicode_walls)


if __name__ == "__main__":
    main()
