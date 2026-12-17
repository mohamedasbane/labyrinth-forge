"""Unit tests for the A-Maze-ing maze generator and config parser."""

import tempfile
import unittest
from pathlib import Path

from a_maze_ing import parse_config
from mazegen import MazeGenerator


class TestMazeGenerator(unittest.TestCase):
    """Tests for maze generation, solving, braiding, and export."""

    def test_perfect_maze_is_solvable_and_deterministic(self) -> None:
        m1 = MazeGenerator(15, 15, (0, 0), (14, 14), perfect=True, seed=42)
        m1.generate_maze(animate=False)
        m2 = MazeGenerator(15, 15, (0, 0), (14, 14), perfect=True, seed=42)
        m2.generate_maze(animate=False)

        self.assertTrue(m1.has_42_pattern)
        self.assertEqual(m1.grid, m2.grid)
        self.assertTrue(m1.solve_maze(animate=False))

        path = m1.get_shortest_path()
        self.assertGreater(len(path), 0)
        self.assertEqual(path[0], (0, 0))
        self.assertEqual(path[-1], (14, 14))
        self.assertTrue(set(path).isdisjoint(m1.filled_cells))

    def test_imperfect_maze_has_more_open_passages(self) -> None:
        perfect = MazeGenerator(15, 15, (0, 0), (14, 14), perfect=True, seed=7)
        perfect.generate_maze(animate=False)

        braided = MazeGenerator(
            15, 15, (0, 0), (14, 14), perfect=False, seed=7
        )
        braided.generate_maze(animate=False)

        def open_walls(maze: MazeGenerator) -> int:
            return sum(
                not cell[d]
                for row in maze.grid
                for cell in row
                for d in ("N", "E", "S", "W")
            )

        self.assertGreater(open_walls(braided), open_walls(perfect))
        self.assertTrue(braided.solve_maze(animate=False))

    def test_42_pattern_skipped_when_entry_collides(self) -> None:
        # Center of 15x15 puts (4, 5) inside the 42 pattern
        maze = MazeGenerator(15, 15, (4, 5), (14, 14), perfect=True, seed=1)
        self.assertFalse(maze.has_42_pattern)
        self.assertEqual(len(maze.filled_cells), 0)
        maze.generate_maze(animate=False)
        self.assertTrue(maze.solve_maze(animate=False))

    def test_large_maze_iterative_dfs_no_recursion_error(self) -> None:
        maze = MazeGenerator(45, 45, (0, 0), (44, 44), perfect=True, seed=1337)
        maze.generate_maze(animate=False)
        self.assertTrue(maze.solve_maze(animate=False))
        path = maze.get_shortest_path()
        self.assertEqual(path[0], (0, 0))
        self.assertEqual(path[-1], (44, 44))

    def test_write_output_and_render_modes(self) -> None:
        maze = MazeGenerator(12, 8, (0, 0), (11, 7), perfect=True, seed=99)
        maze.generate_maze(animate=False)
        maze.path = set(maze.get_shortest_path())

        ascii_view = maze.render_maze(unicode_walls=False)
        unicode_view = maze.render_maze(unicode_walls=True)
        self.assertIn("+---+", ascii_view)
        self.assertIn("───", unicode_view)

        with tempfile.TemporaryDirectory() as tmp:
            out_path = Path(tmp) / "maze.txt"
            maze.write_output(str(out_path))
            lines = out_path.read_text(encoding="utf-8").splitlines()
            self.assertEqual(len(lines), 8 + 1 + 3)
            self.assertEqual(len(lines[0]), 12)
            self.assertEqual(lines[9], "0,0")
            self.assertEqual(lines[10], "11,7")
            self.assertTrue(all(ch in "NESW" for ch in lines[11]))

    def test_parse_config(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            cfg_path = Path(tmp) / "cfg.txt"
            cfg_path.write_text(
                "WIDTH=16\nHEIGHT=12\nENTRY=0,0\nEXIT=15,11\n"
                "PERFECT=False\nOUTPUT_FILE=out.txt\nSEED=42\n"
                "ANIMATE=False\nDELAY=0.01\n",
                encoding="utf-8",
            )
            cfg = parse_config(str(cfg_path))
            self.assertEqual(cfg["WIDTH"], 16)
            self.assertEqual(cfg["HEIGHT"], 12)
            self.assertFalse(cfg["PERFECT"])
            self.assertFalse(cfg["ANIMATE"])
            self.assertEqual(cfg["SEED"], 42)


if __name__ == "__main__":
    unittest.main()
