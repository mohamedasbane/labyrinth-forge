"""Core maze generation, solving, terminal rendering, and hex export."""

from collections import deque
import random
import sys
import time
from typing import Deque, Dict, List, Optional, Set, Tuple

THEME_NAMES = ["Classic", "Cyberpunk", "Inferno", "Ocean", "Emerald"]

COLOR_THEMES: List[Dict[str, str]] = [
    {
        "WALL": "\033[90m",
        "START": "\033[1;32m",
        "END": "\033[1;31m",
        "PATH": "\033[36m",
        "BLOCK": "\033[1;33m",
        "RESET": "\033[0m",
    },
    {
        "WALL": "\033[35m",
        "START": "\033[1;92m",
        "END": "\033[1;91m",
        "PATH": "\033[96m",
        "BLOCK": "\033[1;95m",
        "RESET": "\033[0m",
    },
    {
        "WALL": "\033[33m",
        "START": "\033[1;92m",
        "END": "\033[1;91m",
        "PATH": "\033[93m",
        "BLOCK": "\033[1;31m",
        "RESET": "\033[0m",
    },
    {
        "WALL": "\033[94m",
        "START": "\033[1;96m",
        "END": "\033[1;93m",
        "PATH": "\033[97m",
        "BLOCK": "\033[1;34m",
        "RESET": "\033[0m",
    },
    {
        "WALL": "\033[32m",
        "START": "\033[1;97m",
        "END": "\033[1;91m",
        "PATH": "\033[92m",
        "BLOCK": "\033[1;36m",
        "RESET": "\033[0m",
    },
]

_JUNCTION_CHARS: Dict[Tuple[bool, bool, bool, bool], str] = {
    (False, False, False, False): " ",
    (True, False, False, False): "╵",
    (False, True, False, False): "╶",
    (False, False, True, False): "╷",
    (False, False, False, True): "╴",
    (True, False, True, False): "│",
    (False, True, False, True): "─",
    (False, True, True, False): "┌",
    (False, False, True, True): "┐",
    (True, True, False, False): "└",
    (True, False, False, True): "┘",
    (True, True, True, False): "├",
    (True, False, True, True): "┤",
    (False, True, True, True): "┬",
    (True, True, False, True): "┴",
    (True, True, True, True): "┼",
}


class MazeGenerator:
    """Generate, solve, display, and export ASCII or Unicode mazes."""

    def __init__(
        self,
        width: int,
        height: int,
        entry: Tuple[int, int],
        exit: Tuple[int, int],
        perfect: bool = True,
        seed: Optional[int] = None,
    ) -> None:
        """Initialize the maze grid and validate parameters."""
        if width <= 0 or height <= 0:
            raise ValueError("Invalid maze size")

        self.width = width
        self.height = height
        self.entry = entry
        self.exit = exit
        self.perfect = perfect
        self.seed = seed
        self._rng = (
            random.Random(seed) if seed is not None else random.Random()
        )

        ex, ey = entry
        ox, oy = exit

        if not (0 <= ex < width and 0 <= ey < height):
            raise ValueError("ENTRY out of bounds")
        if not (0 <= ox < width and 0 <= oy < height):
            raise ValueError("EXIT out of bounds")
        if entry == exit:
            raise ValueError("ENTRY and EXIT cannot be the same")

        self.colors: Dict[str, str] = COLOR_THEMES[0]
        self.path: Set[Tuple[int, int]] = set()
        self.filled_cells: Set[Tuple[int, int]] = set()
        self.has_42_pattern: bool = False

        self.grid: List[List[Dict[str, bool]]] = [
            [self.create_cell() for _ in range(width)] for _ in range(height)
        ]

        self.add_42_pattern()

    def create_cell(self) -> Dict[str, bool]:
        """Create a single maze cell with all walls intact."""
        return {"N": True, "E": True, "S": True, "W": True, "visited": False}

    def get_unvisited_neighbors(self, x: int, y: int) -> List[Tuple[int, int]]:
        """Return all unvisited neighboring cells of (x, y)."""
        neighbors: List[Tuple[int, int]] = []
        if y > 0 and not self.grid[y - 1][x]["visited"]:
            neighbors.append((x, y - 1))
        if x < self.width - 1 and not self.grid[y][x + 1]["visited"]:
            neighbors.append((x + 1, y))
        if y < self.height - 1 and not self.grid[y + 1][x]["visited"]:
            neighbors.append((x, y + 1))
        if x > 0 and not self.grid[y][x - 1]["visited"]:
            neighbors.append((x - 1, y))
        return neighbors

    def remove_wall(self, x1: int, y1: int, x2: int, y2: int) -> None:
        """Remove the wall between two adjacent cells."""
        if x2 == x1 + 1:
            self.grid[y1][x1]["E"] = False
            self.grid[y2][x2]["W"] = False
        elif x2 == x1 - 1:
            self.grid[y1][x1]["W"] = False
            self.grid[y2][x2]["E"] = False
        elif y2 == y1 + 1:
            self.grid[y1][x1]["S"] = False
            self.grid[y2][x2]["N"] = False
        elif y2 == y1 - 1:
            self.grid[y1][x1]["N"] = False
            self.grid[y2][x2]["S"] = False

    def _braid_maze(
        self,
        braid_ratio: float = 0.15,
        animate: bool = False,
        delay: float = 0.05,
        unicode_walls: bool = True,
    ) -> None:
        """Open a subset of internal walls to add loops in imperfect mazes."""
        candidates: List[Tuple[int, int, int, int]] = []
        for y in range(self.height):
            for x in range(self.width):
                if (x, y) in self.filled_cells:
                    continue
                if (
                    x + 1 < self.width
                    and (x + 1, y) not in self.filled_cells
                    and self.grid[y][x]["E"]
                ):
                    candidates.append((x, y, x + 1, y))
                if (
                    y + 1 < self.height
                    and (x, y + 1) not in self.filled_cells
                    and self.grid[y][x]["S"]
                ):
                    candidates.append((x, y, x, y + 1))

        if not candidates:
            return

        to_open = max(1, int(len(candidates) * braid_ratio))
        for x1, y1, x2, y2 in self._rng.sample(
            candidates, min(to_open, len(candidates))
        ):
            self.remove_wall(x1, y1, x2, y2)
            if animate:
                self._render_frame(delay, unicode_walls)

    def _render_frame(self, delay: float, unicode_walls: bool) -> None:
        """Render a single animation frame without full-screen flicker."""
        sys.stdout.write("\033[H")
        self.display_maze(unicode_walls=unicode_walls)
        sys.stdout.flush()
        if delay > 0:
            time.sleep(delay)

    def generate_maze(
        self,
        animate: bool = False,
        delay: float = 0.05,
        unicode_walls: bool = True,
    ) -> None:
        """Generate the maze using iterative depth-first search (backtracker).

        When ``self.perfect`` is False, additional internal walls are opened
        after tree generation to introduce loops and alternate paths.
        """
        if animate:
            sys.stdout.write("\033[2J\033[H")
            sys.stdout.flush()

        stack: List[Tuple[int, int]] = [self.entry]
        x, y = self.entry
        self.grid[y][x]["visited"] = True

        while stack:
            x, y = stack[-1]
            neighbors = [
                n
                for n in self.get_unvisited_neighbors(x, y)
                if n not in self.filled_cells
            ]

            if neighbors:
                nx, ny = self._rng.choice(neighbors)
                self.remove_wall(x, y, nx, ny)
                self.grid[ny][nx]["visited"] = True
                stack.append((nx, ny))

                if animate:
                    self._render_frame(delay, unicode_walls)
            else:
                stack.pop()

        if not self.perfect:
            self._braid_maze(
                animate=animate,
                delay=delay,
                unicode_walls=unicode_walls,
            )

    def solve_maze(
        self,
        animate: bool = False,
        delay: float = 0.05,
        unicode_walls: bool = True,
    ) -> bool:
        """Solve the maze using iterative depth-first search."""
        if animate:
            sys.stdout.write("\033[2J\033[H")
            sys.stdout.flush()

        self.path = {self.entry}
        visited: Set[Tuple[int, int]] = {self.entry}
        current_path: List[Tuple[int, int]] = [self.entry]
        # Stack entries: (x, y, next_move_index)
        stack: List[Tuple[int, int, int]] = [(self.entry[0], self.entry[1], 0)]

        directions: List[Tuple[str, int, int]] = [
            ("N", 0, -1),
            ("E", 1, 0),
            ("S", 0, 1),
            ("W", -1, 0),
        ]

        while stack:
            x, y, move_idx = stack[-1]

            if animate and move_idx == 0:
                self.path = set(current_path)
                self._render_frame(delay, unicode_walls)

            if (x, y) == self.exit:
                self.path = set(current_path)
                return True

            advanced = False
            cell = self.grid[y][x]
            while move_idx < len(directions):
                direction, dx, dy = directions[move_idx]
                move_idx += 1
                nx, ny = x + dx, y + dy
                if (
                    0 <= nx < self.width
                    and 0 <= ny < self.height
                    and not cell[direction]
                    and (nx, ny) not in visited
                    and (nx, ny) not in self.filled_cells
                ):
                    stack[-1] = (x, y, move_idx)
                    visited.add((nx, ny))
                    current_path.append((nx, ny))
                    stack.append((nx, ny, 0))
                    advanced = True
                    break

            if not advanced:
                stack.pop()
                current_path.pop()
                if animate:
                    self.path = set(current_path)
                    self._render_frame(delay, unicode_walls)

        self.path = set()
        return False

    def add_42_pattern(self) -> None:
        """Add the centered 42 blocked-cell emblem if space allows."""
        if self.width < 12 or self.height < 7:
            return

        mid_x = self.width // 2 - 4
        mid_y = self.height // 2 - 2

        pattern_42 = [
            (1, 0), (5, 0), (6, 0), (7, 0),
            (1, 1), (7, 1),
            (1, 2), (2, 2), (3, 2), (5, 2), (6, 2), (7, 2),
            (3, 3), (5, 3),
            (3, 4), (5, 4), (6, 4), (7, 4),
        ]

        cells: Set[Tuple[int, int]] = set()
        for dx, dy in pattern_42:
            x = mid_x + dx
            y = mid_y + dy
            if 0 <= x < self.width and 0 <= y < self.height:
                cells.add((x, y))

        if self.entry in cells or self.exit in cells:
            return

        self.filled_cells.update(cells)
        self.has_42_pattern = True

    def _has_h_wall(self, x: int, y: int) -> bool:
        """Return True if a horizontal wall segment exists at grid row y."""
        if x < 0 or x >= self.width:
            return False
        if y == 0:
            return self.grid[0][x]["N"]
        if y == self.height:
            return self.grid[self.height - 1][x]["S"]
        return self.grid[y - 1][x]["S"] or self.grid[y][x]["N"]

    def _has_v_wall(self, x: int, y: int) -> bool:
        """Return True if a vertical wall segment exists at grid column x."""
        if y < 0 or y >= self.height:
            return False
        if x == 0:
            return self.grid[y][0]["W"]
        if x == self.width:
            return self.grid[y][self.width - 1]["E"]
        return self.grid[y][x - 1]["E"] or self.grid[y][x]["W"]

    def render_maze(self, unicode_walls: bool = True) -> str:
        """Return the formatted terminal representation of the maze."""
        c = self.colors
        block_color = c.get("BLOCK", c["PATH"])
        lines: List[str] = []

        if not unicode_walls:
            lines.append(c["WALL"] + "+" + "---+" * self.width + c["RESET"])
            for y in range(self.height):
                line1 = c["WALL"] + "|" + c["RESET"]
                line2 = c["WALL"] + "+" + c["RESET"]
                for x in range(self.width):
                    if (x, y) in self.filled_cells:
                        line1 += block_color + " # " + c["RESET"]
                    elif (x, y) == self.entry:
                        line1 += c["START"] + " S " + c["RESET"]
                    elif (x, y) == self.exit:
                        line1 += c["END"] + " E " + c["RESET"]
                    elif (x, y) in self.path:
                        line1 += c["PATH"] + " . " + c["RESET"]
                    else:
                        line1 += "   "

                    line1 += (
                        c["WALL"] + "|" + c["RESET"]
                        if self.grid[y][x]["E"]
                        else " "
                    )
                    line2 += (
                        c["WALL"] + "---+" + c["RESET"]
                        if self.grid[y][x]["S"]
                        else c["WALL"] + "   +" + c["RESET"]
                    )
                lines.append(line1)
                lines.append(line2)
            return "\n".join(lines)

        for y in range(self.height + 1):
            border_parts: List[str] = []
            for x in range(self.width + 1):
                up = self._has_v_wall(x, y - 1)
                right = self._has_h_wall(x, y)
                down = self._has_v_wall(x, y)
                left = self._has_h_wall(x - 1, y)
                junction = _JUNCTION_CHARS[(up, right, down, left)]
                border_parts.append(c["WALL"] + junction + c["RESET"])
                if x < self.width:
                    seg = "───" if self._has_h_wall(x, y) else "   "
                    border_parts.append(c["WALL"] + seg + c["RESET"])
            lines.append("".join(border_parts))

            if y < self.height:
                row_parts: List[str] = [c["WALL"] + "│" + c["RESET"]]
                for x in range(self.width):
                    if (x, y) in self.filled_cells:
                        row_parts.append(block_color + "███" + c["RESET"])
                    elif (x, y) == self.entry:
                        row_parts.append(c["START"] + " S " + c["RESET"])
                    elif (x, y) == self.exit:
                        row_parts.append(c["END"] + " E " + c["RESET"])
                    elif (x, y) in self.path:
                        row_parts.append(c["PATH"] + " • " + c["RESET"])
                    else:
                        row_parts.append("   ")

                    row_parts.append(
                        c["WALL"] + "│" + c["RESET"]
                        if self.grid[y][x]["E"]
                        else " "
                    )
                lines.append("".join(row_parts))

        return "\n".join(lines)

    def display_maze(self, unicode_walls: bool = True) -> None:
        """Print the maze to the terminal."""
        print(self.render_maze(unicode_walls=unicode_walls))

    def write_output(self, filename: str) -> None:
        """Write the maze hex layout, coordinates, and shortest path."""
        try:
            def cell_to_hex(cell: Dict[str, bool]) -> str:
                value = 0
                if cell["N"]:
                    value += 8
                if cell["E"]:
                    value += 4
                if cell["S"]:
                    value += 2
                if cell["W"]:
                    value += 1
                return f"{value:X}"

            path_list = self.get_shortest_path()
            directions: List[str] = []

            for i in range(len(path_list) - 1):
                x1, y1 = path_list[i]
                x2, y2 = path_list[i + 1]
                if x2 == x1 + 1:
                    directions.append("E")
                elif x2 == x1 - 1:
                    directions.append("W")
                elif y2 == y1 + 1:
                    directions.append("S")
                elif y2 == y1 - 1:
                    directions.append("N")

            with open(filename, "w", encoding="utf-8") as f:
                for y in range(self.height):
                    row_hex = "".join(
                        cell_to_hex(self.grid[y][x]) for x in range(self.width)
                    )
                    f.write(row_hex + "\n")

                f.write("\n")
                f.write(f"{self.entry[0]},{self.entry[1]}\n")
                f.write(f"{self.exit[0]},{self.exit[1]}\n")
                f.write("".join(directions) + "\n")

        except OSError as exc:
            print(f"Error: Cannot write output file '{filename}': {exc}")

    def get_shortest_path(self) -> List[Tuple[int, int]]:
        """Return the shortest path from entry to exit using BFS."""
        queue: Deque[Tuple[Tuple[int, int], List[Tuple[int, int]]]] = deque(
            [(self.entry, [self.entry])]
        )
        visited: Set[Tuple[int, int]] = {self.entry}

        while queue:
            (x, y), path = queue.popleft()

            if (x, y) == self.exit:
                return path

            moves = {
                "N": (x, y - 1),
                "E": (x + 1, y),
                "S": (x, y + 1),
                "W": (x - 1, y),
            }

            for d, (nx, ny) in moves.items():
                if (
                    0 <= nx < self.width
                    and 0 <= ny < self.height
                    and not self.grid[y][x][d]
                    and (nx, ny) not in visited
                    and (nx, ny) not in self.filled_cells
                ):
                    visited.add((nx, ny))
                    queue.append(((nx, ny), path + [(nx, ny)]))

        return []
