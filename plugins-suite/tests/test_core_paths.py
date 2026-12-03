"""Unit tests for `omb_plugins.core.paths` and `omb_plugins/core/` purity invariants."""
from __future__ import annotations

import ast
from pathlib import Path
import tempfile
import unittest

from omb_plugins.core.paths import (
    ensure_probe_tooling_paths,
    ensure_sys_path,
    ensure_workbench_paths,
    resolve_functorial_kit_paths,
    resolve_plugins_root,
    resolve_probe_site_paths,
    resolve_workbench_root,
)

REPO_ROOT = Path(__file__).resolve().parent.parent
FORBIDDEN_CORE_IMPORTS = frozenset(
    {
        "concept_workbench",
        "functorial_kit",
        "probe_site",
        "anima_env",
        "omb_plugins.probe",
    }
)


class TestCorePurityAndPaths(unittest.TestCase):
    def test_core_package_has_zero_external_imports_and_zero_user_paths(self) -> None:
        """`omb_plugins/core/` must remain stdlib-only with zero external repo imports or user home paths."""
        core_dir = REPO_ROOT / "omb_plugins" / "core"
        py_files = sorted(core_dir.glob("*.py"))
        self.assertTrue(py_files, "Expected Python modules in omb_plugins/core/")
        self.assertFalse(
            (core_dir / "workbench_shape.py").exists(),
            "workbench_shape.py must be moved out of omb_plugins/core/",
        )

        for py_file in py_files:
            source = py_file.read_text(encoding="utf-8")
            self.assertNotIn("/Users/", source, f"Hardcoded user path in {py_file.name}")
            tree = ast.parse(source, filename=str(py_file))
            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    for alias in node.names:
                        top = alias.name.split(".")[0]
                        self.assertNotIn(top, FORBIDDEN_CORE_IMPORTS, f"{py_file.name} imports {alias.name}")
                        self.assertFalse(
                            alias.name.startswith("omb_plugins.probe"),
                            f"{py_file.name} reverse-depends on {alias.name}",
                        )
                elif isinstance(node, ast.ImportFrom) and node.module:
                    top = node.module.split(".")[0]
                    self.assertNotIn(top, FORBIDDEN_CORE_IMPORTS, f"{py_file.name} imports from {node.module}")
                    self.assertFalse(
                        node.module.startswith("omb_plugins.probe"),
                        f"{py_file.name} reverse-depends on {node.module}",
                    )

    def test_env_overrides_take_precedence(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp).resolve()
            custom_plugins = base / "custom-plugins"
            custom_wb = base / "custom-wb"
            custom_kit = base / "custom-kit" / "python"
            custom_probe = base / "custom-probe"
            custom_anima = base / "custom-anima"
            for d in (custom_plugins, custom_wb, custom_kit, custom_probe, custom_anima):
                d.mkdir(parents=True, exist_ok=True)

            env = {
                "OMB_PLUGINS_ROOT": str(custom_plugins),
                "OMB_WORKBENCH_ROOT": str(custom_wb),
                "OMB_FUNCTORIAL_KIT_PATH": str(custom_kit.parent),
                "PROBE_SITE_ROOT": str(custom_probe),
                "ANIMA_ENV_ROOT": str(custom_anima),
            }

            self.assertEqual(resolve_plugins_root(env), custom_plugins)
            self.assertEqual(resolve_workbench_root(env), custom_wb)
            kit_paths = resolve_functorial_kit_paths(env)
            self.assertIn(custom_kit.parent, kit_paths)
            self.assertIn(custom_kit, kit_paths)
            probe_paths = resolve_probe_site_paths(env)
            self.assertEqual(probe_paths[:2], (custom_probe, custom_anima))

    def test_relative_fallback_resolves_workspace_without_env(self) -> None:
        empty_env: dict[str, str] = {}
        plugins_root = resolve_plugins_root(empty_env)
        self.assertEqual(plugins_root, REPO_ROOT.resolve())

        wb_root = resolve_workbench_root(empty_env)
        if (REPO_ROOT.parent / "concept-architecture-workbench").is_dir():
            self.assertEqual(wb_root, (REPO_ROOT.parent / "concept-architecture-workbench").resolve())
            probe_paths = resolve_probe_site_paths(empty_env)
            self.assertIn((wb_root / "tooling" / "probe-site").resolve(), probe_paths)
            self.assertIn((wb_root / "tooling" / "anima-env").resolve(), probe_paths)

    def test_ensure_sys_path_is_idempotent_and_skips_missing(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp).resolve()
            first = base / "a"
            second = base / "b"
            missing = base / "does-not-exist"
            first.mkdir()
            second.mkdir()

            fake_sys_path = ["/existing"]
            added1 = ensure_sys_path([first, missing, second, first], sys_path=fake_sys_path)
            self.assertEqual(added1, (first, second))
            self.assertEqual(fake_sys_path, [str(first), str(second), "/existing"])

            added2 = ensure_sys_path([first, second], sys_path=fake_sys_path)
            self.assertEqual(added2, (first, second))
            self.assertEqual(fake_sys_path, [str(first), str(second), "/existing"])

            wb_sys: list[str] = []
            ensure_workbench_paths({}, sys_path=wb_sys)
            self.assertIn(str(REPO_ROOT.resolve()), wb_sys)

            probe_sys: list[str] = []
            ensure_probe_tooling_paths({}, sys_path=probe_sys)
            self.assertIn(str(REPO_ROOT.resolve()), probe_sys)


if __name__ == "__main__":
    unittest.main()
