"""Wave 2 single-source kernel & dual-end parity gate witnesses (`docs/14` & `PATCHSET_LEDGER.md`)."""
from __future__ import annotations

import hashlib
from pathlib import Path
import re
import subprocess
import unittest

from omb_plugins.probe.daemon import build_standalone_studio_html

PROJECT_ROOT = Path(__file__).resolve().parent.parent
KERNEL_DIR = PROJECT_ROOT / "openmausbot-src" / "shared" / "probe-manifold"
KERNEL_BUNDLE = PROJECT_ROOT / "ui-suite" / "probe-manifold-kernel.js"
BUILD_SCRIPT = PROJECT_ROOT / "scripts" / "build_probe_manifold_kernel.mjs"
DRAWER_TSX = PROJECT_ROOT / "openmausbot-src" / "src" / "components" / "ProbeManifoldDrawer.tsx"
PILL_TSX = PROJECT_ROOT / "openmausbot-src" / "src" / "components" / "PluginContextPill.tsx"
UI_INDEX_HTML = PROJECT_ROOT / "ui-suite" / "index.html"


def _compute_kernel_source_sha256() -> str:
    files = sorted(
        f.name
        for f in KERNEL_DIR.iterdir()
        if f.is_file() and f.name.endswith(".ts") and not f.name.endswith(".test.ts")
    )
    h = hashlib.sha256()
    for fname in files:
        h.update(f"{fname}\n".encode("utf-8"))
        h.update((KERNEL_DIR / fname).read_bytes())
        h.update(b"\n")
    return h.hexdigest()


class TestWave2SingleSourceGate(unittest.TestCase):
    def test_kernel_bundle_source_sha256_and_check_cli(self) -> None:
        """Canonical composite SHA-256 over `shared/probe-manifold/*.ts` matches IIFE header & `--check`."""
        expected_sha = _compute_kernel_source_sha256()
        self.assertTrue(KERNEL_BUNDLE.is_file(), f"Missing bundle: {KERNEL_BUNDLE}")
        first_line = KERNEL_BUNDLE.read_text(encoding="utf-8").splitlines()[0]
        m = re.match(r"^/\*\s*@source-sha256:\s*([0-9a-f]{64})\s*\*/$", first_line)
        self.assertIsNotNone(m, f"Unexpected bundle header line: {first_line!r}")
        assert m is not None
        self.assertEqual(m.group(1), expected_sha)

        proc = subprocess.run(
            ["node", str(BUILD_SCRIPT), "--check"],
            cwd=str(PROJECT_ROOT),
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(proc.returncode, 0, proc.stderr or proc.stdout)
        self.assertIn(expected_sha, proc.stdout)

    def test_tsx_drawer_and_pill_use_single_source_kernel_and_9_plus_1_panel(self) -> None:
        """`ProbeManifoldDrawer.tsx` & `PluginContextPill.tsx` import single-source kernel with zero duplicates."""
        drawer = DRAWER_TSX.read_text(encoding="utf-8")
        pill = PILL_TSX.read_text(encoding="utf-8")

        self.assertIn("../../shared/probe-manifold/index", drawer)
        for sym in (
            "PROBE_MANIFOLD_KERNEL_VERSION",
            "createManifoldPhysicsWorld",
            "solveArcSplines",
            "solveMoritaLoopPorts",
            "buildSquareMembrane",
            "buildOpenCoverHull",
            "buildChromaticPalette",
            "expandOrthogonalParams",
            "retractToOrthogonalBasis",
        ):
            self.assertIn(sym, drawer, f"ProbeManifoldDrawer.tsx missing kernel symbol {sym}")

        # 9+1 two-tier orthogonal panel markers
        self.assertIn("9+1", drawer)
        self.assertIn("细项微调", drawer)
        self.assertIn("probe-fine-override-dot", drawer)
        self.assertIn("MANIFOLD_STORAGE_KEY", drawer)

        # Duplicate solver elimination
        self.assertNotIn("customOffsets", drawer)
        self.assertNotIn("FORCE_LAW", drawer)

        # Pill delegates turn context formatting to the pure kernel
        self.assertIn("../../shared/probe-manifold/index", pill)
        self.assertIn("formatProbeTurnContext", pill)
        self.assertIn("SQUARE_LAW_SPEC", pill)

    def test_html_studio_shell_uses_single_source_kernel_and_standalone_inlines_cleanly(self) -> None:
        """`ui-suite/index.html` delegates to `window.ProbeManifoldKernel` and standalone packaging inlines it."""
        html = UI_INDEX_HTML.read_text(encoding="utf-8")
        self.assertIn("./probe-manifold-kernel.js", html)
        self.assertIn("/probe-manifold-kernel.js", html)
        self.assertIn("window.ProbeManifoldKernel", html)

        for sym in (
            "PROBE_MANIFOLD_KERNEL_VERSION",
            "createManifoldPhysicsWorld",
            "solveArcSplines",
            "solveMoritaLoopPorts",
            "buildSquareMembrane",
            "buildOpenCoverHull",
            "buildChromaticPalette",
            "expandOrthogonalParams",
            "loadManifoldParamsFromStorage",
            "saveManifoldParamsToStorage",
            "buildManifoldDeepLink",
            "细项微调",
        ):
            self.assertTrue(sym in html, f"ui-suite/index.html missing single-source symbol {sym}")

        self.assertNotIn("customOffsets", html)
        self.assertNotIn("FORCE_LAW", html)

        # Verify standalone offline packaging against current index.html + kernel bundle
        kernel_js = KERNEL_BUNDLE.read_text(encoding="utf-8")
        expected_sha = _compute_kernel_source_sha256()
        standalone = build_standalone_studio_html(
            html,
            {"ok": True, "probe_test": "</script>safe"},
            kernel_js=kernel_js,
        )
        self.assertIn('data-probe-inline-kernel="true"', standalone)
        self.assertIn(f"@source-sha256: {expected_sha}", standalone)
        self.assertIn("window.__PROBE_STUDIO_INLINE_DATA__", standalone)
        self.assertNotIn('<script src="./probe-manifold-kernel.js"></script>', standalone)
        self.assertNotIn("</script>safe", standalone)

    def test_host_intersection_kernels_and_contracts_present(self) -> None:
        """`PATCH-004` / `PATCH-005` host contracts & intersection kernels are wired in `openmausbot-src`."""
        src_root = PROJECT_ROOT / "openmausbot-src"
        shared_plugin_ctx = (src_root / "shared" / "plugin-context.ts").read_text(encoding="utf-8")
        server_plugin_ctx = (src_root / "server" / "plugin-context.ts").read_text(encoding="utf-8")
        shared_surface = (src_root / "shared" / "data-surface.ts").read_text(encoding="utf-8")
        places_rail = (src_root / "src" / "components" / "PlacesRail.tsx").read_text(encoding="utf-8")
        composer = (src_root / "src" / "components" / "Composer.tsx").read_text(encoding="utf-8")
        data_chip = (src_root / "src" / "components" / "DataResultChip.tsx").read_text(encoding="utf-8")

        self.assertIn("omb.probe", shared_plugin_ctx)
        self.assertIn("omb.data", shared_plugin_ctx)
        self.assertIn("pluginContexts", server_plugin_ctx)
        self.assertIn("PROBE_SURFACE_ID", shared_surface)
        self.assertIn("PluginSurfaceSlot", places_rail)
        self.assertIn("PluginContextPill", composer)
        self.assertIn("isImeComposingEvent", composer)
        self.assertIn("PluginResultChip", data_chip)

    def test_wave21_reading_density_and_studio_bundle_parity(self) -> None:
        """Wave 2.1 (`docs/16`): `readingDensity=1.00`, LOD anti-overlap, camera toggle & disk studio parity."""
        drawer = DRAWER_TSX.read_text(encoding="utf-8")
        html = UI_INDEX_HTML.read_text(encoding="utf-8")
        studio_path = PROJECT_ROOT / "ui-suite" / "Probe-Topological-Studio.html"
        self.assertTrue(studio_path.is_file(), f"Missing standalone bundle: {studio_path}")
        studio = studio_path.read_text(encoding="utf-8")
        expected_sha = _compute_kernel_source_sha256()

        # Both TSX and HTML call the same Wave 2.1 single-source kernel APIs
        wave21_syms = (
            "readingDensity",
            "spreadToReadingDensity",
            "computeTargetPackingFraction",
            "computeReadableLabelVisibility",
            "computeReadableViewportCamera",
            "buildManifoldDeepLink",
            "阅读密度",
            "标准基线",
            "阅读视距",
            "全局全览",
        )
        for sym in wave21_syms:
            self.assertIn(sym, drawer, f"ProbeManifoldDrawer.tsx missing Wave 2.1 symbol {sym}")
            self.assertIn(sym, html, f"ui-suite/index.html missing Wave 2.1 symbol {sym}")
        self.assertIn("readingDensityToSpread", drawer)

        # Kernel version 2.1.0 & standalone dual-inlined Studio HTML parity on disk
        index_ts = (KERNEL_DIR / "index.ts").read_text(encoding="utf-8")
        self.assertIn('PROBE_MANIFOLD_KERNEL_VERSION = "2.1.0"', index_ts)
        self.assertIn('data-probe-inline-kernel="true"', studio)
        self.assertIn(f"@source-sha256: {expected_sha}", studio)
        self.assertIn("window.__PROBE_STUDIO_INLINE_DATA__", studio)
        self.assertNotIn('<script src="./probe-manifold-kernel.js"></script>', studio)
        self.assertIn("ipc-dev", studio)

        # omb-host-src-manifest.json tracks Wave 2.1 kernel & drawer with zero stale observations
        host_manifest = (PROJECT_ROOT / "omb-host-src-manifest.json").read_text(encoding="utf-8")
        self.assertIn("L_MANIFOLD_KERNEL", host_manifest)
        self.assertIn("src/components/ProbeManifoldDrawer.tsx", host_manifest)


if __name__ == "__main__":
    unittest.main()
