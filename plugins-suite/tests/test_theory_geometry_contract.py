"""Contract & Functorial Law Witnesses for `theory-geometry/1` and `omb.probe`.

Verifies:
1. All 4 live registered Probe sites (`math-tutor`, `ipc-dev`, `omb-evolution`, `omb-host-src`)
   pass `probe.check` with zero errors, including the upgraded 25-node / 54-edge /
   35 1-cell (`G1–G6`) / 8 2-cell (`SQ-01..SQ-08`) `math-tutor` geometry complex.
2. Read-only `probe.geometry.check / show / decompose / path` zero-error contracts on
   `math-tutor`, plus clean `not_a_fibration_site` rejection on non-fibration `omb-host-src`.
3. Functorial Plugin Laws L1–L5 across `(F_Tool, F_Context, F_UI)` and `theory-geometry/1`
   on isolated temporary fixtures (no mutation to real registered sites).
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from typing import Any, Dict, Set

_REPO_ROOT = Path(__file__).resolve().parent.parent
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

from omb_plugins.core.paths import ensure_probe_tooling_paths, resolve_plugins_root  # noqa: E402

PROJECT_ROOT = resolve_plugins_root()
ensure_probe_tooling_paths()

from anima_env.errors import AnimaError  # type: ignore  # noqa: E402
from probe_site.registry import load_registry  # type: ignore  # noqa: E402
from probe_site.server import dispatch_command  # type: ignore  # noqa: E402

from omb_plugins.core.plugin_functor import (  # noqa: E402
    PROVIDER_HOSTILE_SCHEMA_KEYWORDS,
    EffectKind,
    FailureCategory,
    PluginFailure,
    derive_agent_tools,
    derive_turn_context,
    derive_ui_surface_manifest,
    sanitize_schema_for_providers,
    validate_against_full_schema,
)
from omb_plugins.probe.plugin import (  # noqa: E402
    PROBE_CONTEXT_FORMAT,
    _compute_site_revision_sha256,
    build_probe_plugin_spec,
)


def _collect_schema_keys(node: Any, found: Set[str]) -> None:
    if isinstance(node, dict):
        for k, v in node.items():
            found.add(k)
            _collect_schema_keys(v, found)
    elif isinstance(node, list):
        for item in node:
            _collect_schema_keys(item, found)


def _sha256_bytes(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


class TestFourSitesLiveContracts(unittest.TestCase):
    """Read-only contract checks against the four live registered Probe sites."""

    @classmethod
    def setUpClass(cls) -> None:
        cls.reg = load_registry(include_legacy=True).get("sites", {})
        cls.expected_sites = ("math-tutor", "ipc-dev", "omb-evolution", "omb-host-src")
        for s in cls.expected_sites:
            assert s in cls.reg, f"Missing expected registered site: {s}"

    def _manifest_for(self, site: str) -> Path:
        p = Path(self.reg[site]["manifest"]).expanduser().resolve()
        self.assertTrue(p.is_file(), f"Manifest missing for {site}: {p}")
        return p

    def test_four_sites_probe_check_zero_errors(self) -> None:
        """All 4 sites pass `probe.check` and CLI `probe-site check` with exit code 0."""
        # 1. math-tutor (upgraded 25 nodes, 54 edges, 16 docs, 35 1-cells, 8 2-cells)
        mt_chk = dispatch_command(self._manifest_for("math-tutor"), {"command": "probe.check"}, read_only=True)
        self.assertTrue(mt_chk["ok"], mt_chk)
        self.assertEqual(mt_chk["probe_kind"], "fibration")
        self.assertEqual(mt_chk["schema"], "universal-tree/1")
        self.assertEqual(mt_chk["nodes"], 25)
        self.assertEqual(mt_chk["edges"], 54)
        self.assertGreaterEqual(mt_chk["documents"], 16)
        self.assertTrue(mt_chk["context_sheaf"]["ok"])
        self.assertTrue(mt_chk["diagnostic_solidity"]["ok"])

        tg = mt_chk["theory_geometry"]
        self.assertTrue(tg["ok"])
        self.assertTrue(tg["strict_ok"])
        self.assertEqual(tg["schema"], "theory-geometry/1")
        self.assertEqual(tg["morphisms_count"], 35)
        self.assertEqual(tg["pushout_squares_count"], 8)
        self.assertEqual(
            tg["operator_counts"],
            {"G1": 5, "G2": 5, "G3": 3, "G4": 2, "G5": 16, "G6": 4},
        )
        self.assertEqual(tg["tagged_manifest_edge_coverage"]["percent"], 100.0)
        self.assertEqual(tg["unverified_morita_bridges_count"], 0)
        self.assertTrue(tg["open_world"])
        self.assertEqual(tg["truncation_level"], 0)
        self.assertFalse(tg["adopted"])

        # 2. ipc-dev (fibration without theory_geometry sidecar)
        ipc_chk = dispatch_command(self._manifest_for("ipc-dev"), {"command": "probe.check"}, read_only=True)
        self.assertTrue(ipc_chk["ok"], ipc_chk)
        self.assertEqual(ipc_chk["probe_kind"], "fibration")
        self.assertEqual(ipc_chk["schema"], "relative-development-tree/1")
        self.assertGreaterEqual(ipc_chk["nodes"], 91)
        self.assertGreaterEqual(ipc_chk["edges"], 196)
        self.assertGreaterEqual(ipc_chk["documents"], 82)

        # 3. omb-evolution (fibration + context_sheaf)
        omb_chk = dispatch_command(self._manifest_for("omb-evolution"), {"command": "probe.check"}, read_only=True)
        self.assertTrue(omb_chk["ok"], omb_chk)
        self.assertEqual(omb_chk["probe_kind"], "fibration")
        self.assertEqual(omb_chk["schema"], "probe-site/1")
        self.assertGreaterEqual(omb_chk["nodes"], 6)
        self.assertGreaterEqual(omb_chk["edges"], 8)
        self.assertTrue(omb_chk["context_sheaf"]["ok"])
        self.assertTrue(omb_chk["context_sheaf"]["open_world"])
        self.assertFalse(omb_chk["context_sheaf"]["adopted"])

        # 4. omb-host-src (cover localization site; geometry commands cleanly rejected)
        host_manifest = self._manifest_for("omb-host-src")
        host_chk = dispatch_command(host_manifest, {"command": "probe.check"}, read_only=True)
        self.assertTrue(host_chk["ok"], host_chk)
        self.assertEqual(host_chk["probe_kind"], "cover")
        self.assertGreaterEqual(host_chk["locals"], 6)
        self.assertGreaterEqual(host_chk["covers"], 3)
        self.assertEqual(host_chk["stale_observations"], [])
        self.assertTrue(host_chk["open_world"])

        with self.assertRaises(AnimaError) as ctx:
            dispatch_command(host_manifest, {"command": "probe.geometry.check"}, read_only=True)
        self.assertEqual(ctx.exception.code, "not_a_fibration_site")

        # 5. Subprocess CLI `probe-site --site <name> check` across all 4 sites
        for site in self.expected_sites:
            proc = subprocess.run(
                ["probe-site", "--site", site, "check"],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(
                proc.returncode,
                0,
                f"probe-site --site {site} check failed: stdout={proc.stdout!r}, stderr={proc.stderr!r}",
            )
            self.assertIn("OK", proc.stdout)

    def test_math_tutor_geometry_check_show_decompose_path(self) -> None:
        """Verify `probe.geometry.check / show / decompose / path` on live `math-tutor`."""
        mt = self._manifest_for("math-tutor")

        # check
        gchk = dispatch_command(mt, {"command": "probe.geometry.check"}, read_only=True)
        self.assertTrue(gchk["ok"], gchk)
        self.assertTrue(gchk["strict_ok"], gchk)
        self.assertEqual(gchk["doctrine_nodes_count"], 25)
        self.assertEqual(gchk["morphisms_count"], 35)
        self.assertEqual(gchk["pushout_squares_count"], 8)
        self.assertEqual(gchk["structural_errors"], [])
        self.assertEqual(gchk["broken_anchors"], [])
        self.assertEqual(gchk["base_edge_drift_advisories"], [])
        self.assertEqual(gchk["unverified_morita_bridges"], [])
        self.assertEqual(
            gchk["interaction_law_status_counts"],
            {
                "strict_commuting": 1,
                "invertible_mate": 4,
                "lax_cofiber_gap": 3,
                "oplax_cofiber_gap": 0,
                "obstruction_open": 0,
            },
        )
        self.assertTrue(gchk["open_world"])
        self.assertEqual(gchk["truncation_level"], 0)
        self.assertFalse(gchk["adopted"])

        # show (full store, operator families, node, item id)
        store_view = dispatch_command(mt, {"command": "probe.geometry.show"}, read_only=True)
        self.assertEqual(store_view["kind"], "store")
        self.assertEqual(len(store_view["doctrine_nodes"]), 25)
        self.assertEqual(store_view["morphisms_count"], 35)
        self.assertEqual(store_view["pushout_squares_count"], 8)
        self.assertEqual(len(store_view["pedagogical_templates"]), 6)
        self.assertTrue(store_view["open_world"])
        self.assertFalse(store_view["adopted"])

        sq_ids = [sq["id"] for sq in store_view["pushout_squares"]]
        for i in range(1, 9):
            prefix = f"SQ-{i:02d}-"
            self.assertTrue(
                any(sid.startswith(prefix) for sid in sq_ids),
                f"Expected square prefix {prefix} in {sq_ids}",
            )

        for op, expected_n in {"G1": 5, "G2": 5, "G3": 3, "G4": 2, "G5": 16, "G6": 4}.items():
            op_view = dispatch_command(
                mt, {"command": "probe.geometry.show", "operator": op}, read_only=True
            )
            self.assertEqual(len(op_view["morphisms"]), expected_n, op)
            self.assertTrue(op_view["open_world"])
            self.assertFalse(op_view["adopted"])

        m63_view = dispatch_command(
            mt, {"command": "probe.geometry.show", "node": "M6.3"}, read_only=True
        )
        self.assertEqual(m63_view["kind"], "node")
        self.assertEqual(m63_view["doctrine_node"]["doctrine_family"], "lean4-combinatorial-compilation")
        self.assertTrue(m63_view["pushout_squares_as_apex"])
        self.assertTrue(m63_view["open_world"])
        self.assertFalse(m63_view["adopted"])

        sq1_view = dispatch_command(
            mt, {"command": "probe.geometry.show", "id": "SQ-01-INFTY-TOPOS"}, read_only=True
        )
        self.assertEqual(sq1_view["kind"], "pushout_square")
        self.assertEqual(sq1_view["pushout_square"]["amalgamation_kind"], "pushout")
        self.assertTrue(sq1_view["open_world"])
        self.assertFalse(sq1_view["adopted"])

        # decompose (M6.3 iterated pushout + M5.1 + F0.4)
        decomp = dispatch_command(
            mt,
            {"command": "probe.geometry.decompose", "target": "M6.3", "depth": "L2"},
            read_only=True,
        )
        self.assertEqual(decomp["schema"], "theory-geometry/1")
        self.assertEqual(decomp["targets"], ["M6.3"])
        self.assertTrue(decomp["diagnostic_solidity_available"])
        self.assertGreaterEqual(len(decomp["stages"]), 2)
        self.assertEqual(decomp["decomposition_tree"][0]["kind"], "pushout_decomposition")
        self.assertTrue(decomp["open_world"])
        self.assertEqual(decomp["truncation_level"], 0)
        self.assertFalse(decomp["adopted"])

        decomp_solid = dispatch_command(
            mt,
            {
                "command": "probe.geometry.decompose",
                "target": "F0.4",
                "depth": "L1",
                "stop_at_solid": True,
            },
            read_only=True,
        )
        self.assertTrue(decomp_solid["stop_at_solid"])
        self.assertTrue(decomp_solid["open_world"])
        self.assertFalse(decomp_solid["adopted"])

        # path (M5.1 and M6.3 diagnostic-coupled geometry paths)
        for target in ("M5.1", "M6.3"):
            gpath = dispatch_command(
                mt,
                {"command": "probe.geometry.path", "target": target, "depth": "L2"},
                read_only=True,
            )
            self.assertEqual(gpath["schema"], "theory-geometry/1")
            self.assertEqual(gpath["mode"], "diagnostic_coupled")
            self.assertTrue(gpath["diagnostic_solidity_available"])
            self.assertGreater(len(gpath["steps"]), 0)
            self.assertEqual(gpath["theory_geometry_coupling"]["morphisms_count"], 35)
            self.assertEqual(gpath["theory_geometry_coupling"]["pushout_squares_count"], 8)
            self.assertTrue(gpath["open_world"])
            self.assertEqual(gpath["truncation_level"], 0)
            self.assertFalse(gpath["adopted"])

    def test_live_ui_snapshot_and_live_data_preserve_new_geometry_and_open_world(self) -> None:
        """F_UI snapshot & refreshed `ui-suite/live-data.json` preserve all 4 sites & L5 flags."""
        spec = build_probe_plugin_spec()
        snap = spec.ui_snapshot_builder(None)
        self.assertNotIsInstance(snap, PluginFailure)
        assert isinstance(snap, dict)
        sites = snap["sites"]
        for s in self.expected_sites:
            self.assertIn(s, sites)
            self.assertTrue(sites[s]["open_world"])
            self.assertFalse(sites[s]["adopted"])

        mt_snap = sites["math-tutor"]
        self.assertEqual(len(mt_snap["nodes"]), 25)
        self.assertEqual(len(mt_snap["edges"]), 54)
        self.assertEqual(mt_snap["check"]["theory_geometry"]["morphisms_count"], 35)
        self.assertEqual(mt_snap["check"]["theory_geometry"]["pushout_squares_count"], 8)

        live_data_path = PROJECT_ROOT / "ui-suite" / "live-data.json"
        if live_data_path.is_file():
            live_bundle = json.loads(live_data_path.read_text(encoding="utf-8"))
            mt_live = live_bundle["snapshot"]["sites"]["math-tutor"]
            self.assertEqual(len(mt_live["nodes"]), 25)
            self.assertEqual(len(mt_live["edges"]), 54)
            tg_detail = mt_live.get("theory_geometry_detail") or {}
            self.assertEqual(len(tg_detail.get("doctrine_nodes", {})), 25)
            self.assertEqual(len(tg_detail.get("morphisms", [])), 35)
            self.assertEqual(len(tg_detail.get("pushout_squares", [])), 8)
            self.assertTrue(tg_detail.get("open_world"))
            self.assertEqual(tg_detail.get("truncation_level"), 0)
            self.assertFalse(tg_detail.get("adopted"))


class TestTheoryGeometryFunctorialLaws(unittest.TestCase):
    """Laws L1–L5 witnesses on an isolated temporary fibration + `theory-geometry/1` site."""

    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)
        (self.root / "DOC.md").write_text(
            "# Geometry Spec\n\n"
            "## Base {#sec-base}\nBase node.\n\n"
            "## Wing A {#sec-wing-a}\nLeft wing.\n\n"
            "## Wing B {#sec-wing-b}\nRight wing.\n\n"
            "## Apex {#sec-apex}\nPushout apex.\n",
            encoding="utf-8",
        )
        self.manifest_path = self.root / "site.json"
        self.geom_store_path = self.root / "theory-geometry-store.json"
        self.registry: Dict[str, Dict[str, Any]] = {}
        self.spec = build_probe_plugin_spec(registry_override=self.registry)
        self.tools = derive_agent_tools(self.spec, read_only=False)
        self.ro_tools = derive_agent_tools(self.spec, read_only=True)

        boot = self.tools.invoke(
            "probe_site_bootstrap",
            {
                "manifest": str(self.manifest_path),
                "site": "iso-geom",
                "probe_kind": "fibration",
                "fibration_kind": "knowledge",
                "scope": "Isolated L1-L5 geometry law witness site",
                "root": str(self.root),
            },
        )
        self.assertTrue(boot["ok"], boot)

        for nid, title, heading, status in (
            ("N_BASE", "Base Theory", "## Base {#sec-base}", "familiar"),
            ("N_LEFT", "Left Wing", "## Wing A {#sec-wing-a}", "in_progress"),
            ("N_RIGHT", "Right Wing", "## Wing B {#sec-wing-b}", "in_progress"),
            ("N_APEX", "Apex Pushout", "## Apex {#sec-apex}", "not_started"),
        ):
            res = self.tools.invoke(
                "probe_fibration_organize",
                {
                    "site": "iso-geom",
                    "action": "node_add",
                    "payload": {
                        "id": nid,
                        "title": title,
                        "scope": f"Scope for {nid}",
                        "done_when": f"Verify {nid}",
                        "document": "DOC.md",
                        "heading": heading,
                        "role": "formal",
                        "status": status,
                    },
                },
            )
            self.assertTrue(res["ok"], res)

        for src, dst, tag in (
            ("N_BASE", "N_LEFT", "[G1] Base lift"),
            ("N_BASE", "N_RIGHT", "[G2] Base localization"),
            ("N_LEFT", "N_APEX", "[G5] Left amalgamation leg"),
            ("N_RIGHT", "N_APEX", "[G5] Right amalgamation leg"),
        ):
            edge_res = self.tools.invoke(
                "probe_fibration_organize",
                {
                    "site": "iso-geom",
                    "action": "edge_add",
                    "payload": {"from": src, "to": dst, "kind": "requires", "deliverable": tag},
                },
            )
            self.assertTrue(edge_res["ok"], edge_res)

        init_geom = dispatch_command(
            self.manifest_path,
            {"command": "probe.geometry.init", "attach": True, "site": "iso-geom"},
            read_only=False,
        )
        self.assertEqual(init_geom["schema"], "theory-geometry/1")

        # Register 4 typed morphisms + 1 acyclic pushout square
        morphisms = [
            {
                "id": "GM-BASE-LEFT-G1",
                "source": "N_BASE",
                "target": "N_LEFT",
                "operator": "G1",
                "geometric_kind": "detruncation_lift",
                "directionality": "directed",
                "bridge_scope": "inter_node",
                "title": "Detruncation lift",
                "base_edge_ref": {"from": "N_BASE", "to": "N_LEFT", "kind": "requires"},
                "operator_data": {
                    "source_truncation": "0",
                    "target_truncation": "infinity",
                    "truncation_locus": "hom_spaces",
                    "fission_locus": "strict equality splits into 2-simplex witness",
                },
                "anchors": ["DOC.md#sec-base"],
                "verified": True,
            },
            {
                "id": "GM-BASE-RIGHT-G2",
                "source": "N_BASE",
                "target": "N_RIGHT",
                "operator": "G2",
                "geometric_kind": "reflective_localization",
                "directionality": "adjunction_pair",
                "bridge_scope": "inter_node",
                "title": "Reflective localization",
                "base_edge_ref": {"from": "N_BASE", "to": "N_RIGHT", "kind": "requires"},
                "operator_data": {
                    "inverted_class": "Cech covers",
                    "adjunction_pattern": "left_exact_sheafification",
                    "left_exact": True,
                    "descent_obstruction": "triple overlap cocycle",
                },
                "anchors": ["DOC.md#sec-wing-a"],
                "verified": True,
            },
            {
                "id": "GM-LEFT-APEX-G5",
                "source": "N_LEFT",
                "target": "N_APEX",
                "operator": "G5",
                "geometric_kind": "amalgamation_leg",
                "directionality": "directed",
                "bridge_scope": "inter_node",
                "title": "Left leg",
                "base_edge_ref": {"from": "N_LEFT", "to": "N_APEX", "kind": "requires"},
                "operator_data": {"wing_role": "left_wing", "interaction_contribution": "homotopy coherence"},
                "anchors": ["DOC.md#sec-apex"],
                "verified": True,
            },
            {
                "id": "GM-RIGHT-APEX-G5",
                "source": "N_RIGHT",
                "target": "N_APEX",
                "operator": "G5",
                "geometric_kind": "amalgamation_leg",
                "directionality": "directed",
                "bridge_scope": "inter_node",
                "title": "Right leg",
                "base_edge_ref": {"from": "N_RIGHT", "to": "N_APEX", "kind": "requires"},
                "operator_data": {"wing_role": "right_wing", "interaction_contribution": "descent"},
                "anchors": ["DOC.md#sec-apex"],
                "verified": True,
            },
        ]
        for m in morphisms:
            dispatch_command(
                self.manifest_path,
                {"command": "probe.geometry.put_morphism", "morphism": m},
                read_only=False,
            )

        sq = {
            "id": "SQ-01-ISO",
            "title": "Isolated test pushout square",
            "amalgamation_kind": "pushout",
            "base": "N_BASE",
            "wings": ["N_LEFT", "N_RIGHT"],
            "apex": "N_APEX",
            "wing_morphisms": {
                "base_to_wings": ["GM-BASE-LEFT-G1", "GM-BASE-RIGHT-G2"],
                "wings_to_apex": ["GM-LEFT-APEX-G5", "GM-RIGHT-APEX-G5"],
            },
            "interaction_law": {
                "status": "strict_commuting",
                "name": "Commuting square",
                "comparison_direction": "left * right ~ apex",
            },
            "anchors": ["DOC.md#sec-apex"],
        }
        dispatch_command(
            self.manifest_path,
            {"command": "probe.geometry.put_square", "square": sq},
            read_only=False,
        )

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def test_l1_context_delta_sha256_watermark_idempotence(self) -> None:
        """Law L1: Unchanged (target, sha256) collapses idempotently; target or sha change expands."""
        before_sha = _compute_site_revision_sha256(self.manifest_path)

        c1 = derive_turn_context(
            self.spec,
            {
                "format": PROBE_CONTEXT_FORMAT,
                "site": "iso-geom",
                "active_target": "N_APEX",
                "view": "local",
                "focus": "SQ-01-ISO",
            },
        )
        self.assertNotIsInstance(c1, PluginFailure)
        assert not isinstance(c1, PluginFailure)
        self.assertFalse(c1.unchanged)
        self.assertEqual(c1.revision_sha256, before_sha)
        self.assertLessEqual(len(c1.prompt_block), self.spec.max_context_chars)
        self.assertIn("open_world=true", c1.prompt_block)
        self.assertIn("adopted=false", c1.prompt_block)

        # Repeated evaluation with matching SHA-256 and target_key folds idempotently
        c2 = derive_turn_context(
            self.spec,
            {
                "format": PROBE_CONTEXT_FORMAT,
                "site": "iso-geom",
                "active_target": "N_APEX",
                "view": "local",
                "focus": "SQ-01-ISO",
                "last_seen_sha256": c1.revision_sha256,
                "last_seen_target_key": c1.target_key,
            },
        )
        self.assertNotIsInstance(c2, PluginFailure)
        assert not isinstance(c2, PluginFailure)
        self.assertTrue(c2.unchanged)
        self.assertEqual(c2.revision_sha256, c1.revision_sha256)
        self.assertLess(len(c2.prompt_block), len(c1.prompt_block))
        self.assertIn("unchanged", c2.prompt_block)
        self.assertEqual(_compute_site_revision_sha256(self.manifest_path), before_sha)

        # Target switch breaks fold even with same SHA-256
        c3 = derive_turn_context(
            self.spec,
            {
                "format": PROBE_CONTEXT_FORMAT,
                "site": "iso-geom",
                "active_target": "N_LEFT",
                "view": "local",
                "focus": "SQ-01-ISO",
                "last_seen_sha256": c1.revision_sha256,
                "last_seen_target_key": c1.target_key,
            },
        )
        self.assertNotIsInstance(c3, PluginFailure)
        assert not isinstance(c3, PluginFailure)
        self.assertFalse(c3.unchanged)

    def test_l2_ordered_composition_and_staleness_conflict(self) -> None:
        """Law L2: Mutate-then-observe is non-commutative; stale SHA-256 triggers conflict."""
        obs1 = self.tools.invoke("probe_work_inspect", {"site": "iso-geom", "target": "N_APEX"})
        self.assertTrue(obs1["ok"])
        sha1 = obs1["revision_sha256"]
        self.assertEqual(obs1["data"]["node"]["status"], "not_started")

        mut = self.tools.invoke(
            "probe_progress_record",
            {
                "site": "iso-geom",
                "node": "N_APEX",
                "status": "mastered",
                "check_result": "pass",
                "summary": "Verified SQ-01-ISO pushout",
                "evidence": ["DOC.md"],
                "expected_sha256": sha1,
            },
        )
        self.assertTrue(mut["ok"], mut)
        sha2 = mut["revision_sha256"]
        self.assertNotEqual(sha1, sha2)

        obs2 = self.tools.invoke("probe_work_inspect", {"site": "iso-geom", "target": "N_APEX"})
        self.assertTrue(obs2["ok"])
        self.assertEqual(obs2["data"]["node"]["status"], "mastered")
        self.assertEqual(obs2["revision_sha256"], sha2)

        # Stale expected_sha256 is rejected with STALENESS_CONFLICT and zero mutation
        stale = self.tools.invoke(
            "probe_progress_record",
            {
                "site": "iso-geom",
                "node": "N_APEX",
                "status": "needs_review",
                "expected_sha256": sha1,
            },
        )
        self.assertFalse(stale["ok"])
        self.assertEqual(stale["category"], FailureCategory.STALENESS_CONFLICT.value)
        self.assertEqual(stale["code"], "manifest_sha256_mismatch")
        self.assertEqual(_compute_site_revision_sha256(self.manifest_path), sha2)

        # Geometry put_morphism -> decompose non-commutativity
        decomp_before = dispatch_command(
            self.manifest_path,
            {"command": "probe.geometry.decompose", "target": "N_APEX"},
            read_only=True,
        )
        self.assertEqual(decomp_before["decomposition_tree"][0]["squares"][0]["square_id"], "SQ-01-ISO")
        self.assertEqual(
            dispatch_command(self.manifest_path, {"command": "probe.geometry.check"}, read_only=True)["morphisms_count"],
            4,
        )
        dispatch_command(
            self.manifest_path,
            {
                "command": "probe.geometry.put_morphism",
                "morphism": {
                    "id": "GM-INTRA-APEX-G4",
                    "source": "N_APEX",
                    "target": "N_APEX",
                    "operator": "G4",
                    "geometric_kind": "syntax_semantics_adjunction",
                    "directionality": "adjunction_pair",
                    "bridge_scope": "intra_node_dual_presentation",
                    "title": "Intra-node dual presentation",
                    "operator_data": {
                        "syntax_side": "2LTT syntax",
                        "semantics_side": "Pushout semantics",
                        "translation_dictionary": {"term": "morphism"},
                        "erasure_boundary": "Prop erased",
                    },
                    "anchors": ["DOC.md#sec-apex"],
                    "verified": True,
                },
            },
            read_only=False,
        )
        gchk_after = dispatch_command(
            self.manifest_path, {"command": "probe.geometry.check"}, read_only=True
        )
        self.assertEqual(gchk_after["morphisms_count"], 5)
        show_after = dispatch_command(
            self.manifest_path, {"command": "probe.geometry.show", "node": "N_APEX"}, read_only=True
        )
        self.assertEqual(len(show_after["adjunction_duals"]), 1)

    def test_l3_readonly_effect_isolation_and_failure_atomicity(self) -> None:
        """Law L3: Read-only gates & invalid domain mutations preserve exact disk bytes."""
        manifest_sha = _sha256_bytes(self.manifest_path)
        store_sha = _sha256_bytes(self.geom_store_path)

        # 1. Every MUTATE tool in DerivedAgentToolset is declined in read_only=True mode
        mutate_ops = [op for op in self.spec.operations if op.effect == EffectKind.MUTATE]
        self.assertGreaterEqual(len(mutate_ops), 4)
        sample_args: Dict[str, Dict[str, Any]] = {
            "probe_site_bootstrap": {"manifest": str(self.root / "new.json")},
            "probe_fibration_organize": {"site": "iso-geom", "action": "node_add", "payload": {}},
            "probe_progress_record": {"site": "iso-geom", "node": "N_APEX", "status": "mastered"},
            "probe_local_organize": {"site": "iso-geom", "action": "local_add", "payload": {}},
        }
        for op in mutate_ops:
            res = self.ro_tools.invoke(op.name, sample_args.get(op.name, {"site": "iso-geom"}))
            self.assertFalse(res["ok"], f"{op.name} succeeded in read_only mode")
            self.assertEqual(res["category"], FailureCategory.AUTHORITY_DECLINED.value, op.name)

        self.assertEqual(_sha256_bytes(self.manifest_path), manifest_sha)
        self.assertEqual(_sha256_bytes(self.geom_store_path), store_sha)

        # 2. Controlled geometry mutation commands rejected in probe_site read_only=True mode
        for cmd in (
            {"command": "probe.geometry.init", "overwrite": True},
            {"command": "probe.geometry.put_morphism", "morphism": {"id": "X"}},
            {"command": "probe.geometry.put_square", "square": {"id": "SQ-X"}},
        ):
            with self.assertRaises(AnimaError) as ctx:
                dispatch_command(self.manifest_path, cmd, read_only=True)
            self.assertEqual(ctx.exception.code, "read_only_server")

        self.assertEqual(_sha256_bytes(self.manifest_path), manifest_sha)
        self.assertEqual(_sha256_bytes(self.geom_store_path), store_sha)

        # 3. Cyclic 2-cell square rejected atomically without mutating store
        with self.assertRaises(AnimaError) as cyc_ctx:
            dispatch_command(
                self.manifest_path,
                {
                    "command": "probe.geometry.put_square",
                    "square": {
                        "id": "SQ-CYCLE",
                        "title": "Illegal cyclic square",
                        "amalgamation_kind": "pushout",
                        "base": "N_APEX",
                        "wings": ["N_LEFT", "N_RIGHT"],
                        "apex": "N_BASE",
                        "wing_morphisms": {},
                        "interaction_law": {
                            "status": "strict_commuting",
                            "name": "Cycle",
                            "comparison_direction": "illegal",
                        },
                    },
                },
                read_only=False,
            )
        self.assertEqual(cyc_ctx.exception.code, "cyclic_pushout_square")
        self.assertEqual(_sha256_bytes(self.manifest_path), manifest_sha)
        self.assertEqual(_sha256_bytes(self.geom_store_path), store_sha)

    def test_l4_cross_engine_schema_sanitization_on_theory_geometry_payloads(self) -> None:
        """Law L4: Zero provider-hostile keys in exported schemas while server validation enforces bounds."""
        for tool in self.tools.list_tools():
            keys: Set[str] = set()
            _collect_schema_keys(tool["inputSchema"], keys)
            overlap = keys & set(PROVIDER_HOSTILE_SCHEMA_KEYWORDS)
            self.assertEqual(overlap, set(), f"{tool['name']} leaked {overlap}")

        # Complex nested theory-geometry/1 parameter schema
        geom_param_schema: Dict[str, Any] = {
            "$schema": "https://json-schema.org/draft/2020-12/schema",
            "type": "object",
            "additionalProperties": False,
            "required": ["site", "wings"],
            "properties": {
                "site": {
                    "type": "string",
                    "minLength": 2,
                    "maxLength": 64,
                    "pattern": "^[a-z0-9-]+$",
                    "description": "Target site id",
                },
                "wings": {
                    "type": "array",
                    "minItems": 2,
                    "maxItems": 4,
                    "items": {"type": "string", "maxLength": 32},
                    "description": "Pushout wings",
                },
                "interaction_law": {
                    "type": "object",
                    "additionalProperties": False,
                    "properties": {
                        "status": {"type": "string", "enum": ["strict_commuting", "invertible_mate", "lax_cofiber_gap"]},
                        "name": {"type": "string", "maxLength": 120},
                    },
                },
            },
        }
        sanitized = sanitize_schema_for_providers(geom_param_schema)
        leaked: Set[str] = set()
        _collect_schema_keys(sanitized.provider_schema, leaked)
        self.assertEqual(leaked & set(PROVIDER_HOSTILE_SCHEMA_KEYWORDS), set())
        self.assertGreaterEqual(len(sanitized.extracted_constraints), 7)
        self.assertIn("Constraints:", sanitized.provider_schema["properties"]["site"]["description"])
        self.assertIn("Constraints:", sanitized.provider_schema["properties"]["wings"]["description"])

        # Server-side validator still rejects unknown fields, overlong strings, and over-limit arrays
        err_unknown = validate_against_full_schema(
            "omb.probe", geom_param_schema, {"site": "math-tutor", "wings": ["F0.2", "F0.3"], "extra": 1}
        )
        self.assertIsNotNone(err_unknown)
        assert err_unknown is not None
        self.assertEqual(err_unknown.code, "unknown_field_rejected")

        err_items = validate_against_full_schema(
            "omb.probe", geom_param_schema, {"site": "math-tutor", "wings": ["A", "B", "C", "D", "E"]}
        )
        self.assertIsNotNone(err_items)
        assert err_items is not None
        self.assertEqual(err_items.code, "max_items_violation")

        err_len = validate_against_full_schema(
            "omb.probe", geom_param_schema, {"site": "x" * 100, "wings": ["F0.2", "F0.3"]}
        )
        self.assertIsNotNone(err_len)
        assert err_len is not None
        self.assertEqual(err_len.code, "max_length_violation")

    def test_l5_open_world_and_adoption_flags_preserved(self) -> None:
        """Law L5: `open_world=true, adopted=false` preserved across F_Tool, F_Context, F_UI & geometry."""
        ui_manifest = derive_ui_surface_manifest(self.spec)
        self.assertEqual(ui_manifest.format, "omb.plugin.ui-surface.v1")
        self.assertGreaterEqual(len(ui_manifest.observe_operations), 4)
        self.assertGreaterEqual(len(ui_manifest.mutate_operations), 4)

        for op_name, args in (
            ("probe_sites_overview", {"site": "iso-geom"}),
            ("probe_work_plan", {"site": "iso-geom", "target": "N_APEX"}),
            ("probe_work_inspect", {"site": "iso-geom", "target": "N_APEX"}),
            ("probe_context_resolve", {"site": "iso-geom", "target": "N_APEX"}),
        ):
            res = self.ro_tools.invoke(op_name, args)
            self.assertTrue(res["ok"], res)
            self.assertTrue(res["open_world"], op_name)
            self.assertFalse(res["adopted"], op_name)

        ctx = derive_turn_context(
            self.spec,
            {"format": PROBE_CONTEXT_FORMAT, "site": "iso-geom", "active_target": "N_APEX"},
        )
        self.assertNotIsInstance(ctx, PluginFailure)
        assert not isinstance(ctx, PluginFailure)
        self.assertTrue(ctx.metadata["open_world"])
        self.assertFalse(ctx.metadata["adopted"])

        snap = self.spec.ui_snapshot_builder("iso-geom")
        self.assertIsInstance(snap, dict)
        assert isinstance(snap, dict)
        site_entry = snap["sites"]["iso-geom"]
        self.assertTrue(site_entry["open_world"])
        self.assertFalse(site_entry["adopted"])

        geom_check = dispatch_command(
            self.manifest_path, {"command": "probe.geometry.check"}, read_only=True
        )
        self.assertTrue(geom_check["open_world"])
        self.assertEqual(geom_check["truncation_level"], 0)
        self.assertFalse(geom_check["adopted"])


if __name__ == "__main__":
    unittest.main()
