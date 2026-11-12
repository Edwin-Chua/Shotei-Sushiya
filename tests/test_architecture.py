"""Protect package boundaries and launch paths after the source migration."""
import ast
import importlib
from pathlib import Path
import pkgutil
import unittest

from game.app.constants import ASSETS_DIR, ROOT_DIR
from game.app.session import GameState


class ArchitectureTests(unittest.TestCase):
    def test_all_runtime_modules_import(self):
        # This also catches screen cycles and imports left behind by a split.
        for name in ("game", "dev"):
            package = importlib.import_module(name)
            for module in pkgutil.walk_packages(package.__path__, name + "."):
                with self.subTest(module=module.name):
                    importlib.import_module(module.name)

    def test_asset_root_does_not_depend_on_package_depth(self):
        self.assertEqual(ROOT_DIR, Path(__file__).resolve().parents[1])
        self.assertTrue((ASSETS_DIR / "data" / "scene1_outline.json").is_file())
        self.assertTrue((ASSETS_DIR / "data" / "farm_obstacles.json").is_file())

    def test_shared_features_do_not_import_locations_or_screens(self):
        forbidden = ("game.locations", "game.screens", "dev", "tools", "main")
        for path in (ROOT_DIR / "game" / "shared").rglob("*.py"):
            for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
                modules = []
                if isinstance(node, ast.ImportFrom):
                    modules = [node.module or ""]
                elif isinstance(node, ast.Import):
                    modules = [alias.name for alias in node.names]
                for module in modules:
                    with self.subTest(path=path, module=module):
                        self.assertFalse(any(module == prefix or module.startswith(prefix + ".")
                                             for prefix in forbidden))

    def test_no_imports_use_removed_packages(self):
        for folder in ("game", "dev", "tools", "tests"):
            for path in (ROOT_DIR / folder).rglob("*.py"):
                for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
                    modules = []
                    if isinstance(node, ast.ImportFrom):
                        modules = [node.module or ""]
                    elif isinstance(node, ast.Import):
                        modules = [alias.name for alias in node.names]
                    for module in modules:
                        with self.subTest(path=path, module=module):
                            self.assertNotIn(module.split(".")[0], {"core", "ui", "scenes"})

    def test_new_sessions_have_independent_inventory(self):
        first, second = GameState(), GameState()
        first.inventory.eggs = 3
        self.assertEqual(second.inventory.eggs, 0)


if __name__ == "__main__":
    unittest.main()
