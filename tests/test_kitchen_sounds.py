"""Every sound the kitchen plays has an entry in sounds.py.

sounds.play() looks a name up in ONE_SHOTS and sounds.Loop() in LOOPS, so a
name missing from them crashes the game the first time it plays. This reads
the source rather than importing it, so it needs no audio device.
"""

import ast
import pathlib
import re
import unittest

KITCHEN = pathlib.Path(__file__).resolve().parents[1] / "game" / "locations" / "kitchen"


def table_names(table):
    tree = ast.parse((KITCHEN / "sounds.py").read_text(encoding="utf-8"))
    for node in tree.body:
        if isinstance(node, ast.Assign) and getattr(node.targets[0], "id", None) == table:
            return {key.value for key in node.value.keys}
    raise AssertionError(f"{table} not found in sounds.py")


def used_names(pattern):
    names = set()
    for path in KITCHEN.rglob("*.py"):
        names |= set(re.findall(pattern, path.read_text(encoding="utf-8")))
    return names


class SoundNamesTest(unittest.TestCase):
    def test_every_one_shot_has_an_entry(self):
        missing = used_names(r'sounds\.play\("([a-z_]+)"') - table_names("ONE_SHOTS")
        self.assertEqual(missing, set())

    def test_every_loop_has_an_entry(self):
        missing = used_names(r'sounds\.Loop\("([a-z_]+)"') - table_names("LOOPS")
        self.assertEqual(missing, set())


if __name__ == "__main__":
    unittest.main()
