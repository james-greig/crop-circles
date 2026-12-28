"""No function or class is defined twice at the top of a file: the second quietly replaces the first, and code that used the
first then does something else (it happened twice in one day in vectorise.py, and only the real formations showed it)."""

import ast
import collections
import unittest
from pathlib import Path

SRC = Path(__file__).resolve().parents[1] / "src"


class NamesOnce(unittest.TestCase):
    def test_no_name_is_defined_twice(self):
        twice = []
        for path in sorted(SRC.rglob("*.py")):
            names = collections.Counter(n.name for n in ast.parse(path.read_text(encoding="utf-8")).body
                                        if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)))
            twice += [f"{path.relative_to(SRC)}: {name}" for name, n in names.items() if n > 1]
        self.assertEqual(twice, [])


if __name__ == "__main__":
    unittest.main()
