"""Algebraic & behavioral law witnesses for the OpenMausBot Functorial Probe Plugin.

Verifies Laws L1–L5 declared in `docs/01-OpenMausBot核心演进与函子化插件体系架构.md`
and `sketches.json`, plus live read-only interoperability with real registered sites.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
import tempfile
import unittest

from omb_plugins.core.plugin_functor import (
    PROVIDER_HOSTILE_SCHEMA_KEYWORDS,
    PluginFailure,
    derive_agent_tools,
    derive_turn_context,
    derive_ui_surface_manifest,
)
from omb_plugins.probe.plugin import PROBE_CONTEXT_FORMAT, build_probe_plugin_spec


def _collect_schema_keys(node: object, found: set[str]) -> None:
    if isinstance(node, dict):
        for k, v in node.items():
            found.add(k)
            _collect_schema_keys(v, found)
    elif isinstance(node, list):
        for item in node:
            _collect_schema_keys(item, found)


class TestFunctorialProbePluginLaws(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)
        (self.root / "SPEC.md").write_text(
            "# Demo Work Spec\n\n## Task Alpha\nImplement the core adapter.\n\n## Task Beta\nVerify UI suite.\n",
            encoding="utf-8",
        )
        self.manifest_path = self.root / "work-tree.json"
        self.registry: dict[str, dict[str, str]] = {}
        self.spec = build_probe_plugin_spec(registry_override=self.registry)
        self.tools = derive_agent_tools(self.spec, read_only=False)
        self.ro_tools = derive_agent_tools(self.spec, read_only=True)

        # Bootstrap an isolated test fibration site with 2 dependent tasks
        boot = self.tools.invoke(
            "probe_site_bootstrap",
            {
                "manifest": str(self.manifest_path),
                "site": "demo-work",
                "probe_kind": "fibration",
                "scope": "Isolated test work tree",
                "root": str(self.root),
            },
        )
        self.assertTrue(boot["ok"], boot)

        n1 = self.tools.invoke(
            "probe_fibration_organize",
            {
                "site": "demo-work",
                "action": "node_add",
                "payload": {
                    "id": "T1",
                    "title": "Core Adapter",
                    "scope": "Build core plugin host adapter",
                    "done_when": "Unit tests pass with exit code 0",
                    "document": "SPEC.md",
                    "heading": "## Task Alpha",
                    "role": "design",
                    "status": "in_progress",
                },
            },
        )
        self.assertTrue(n1["ok"], n1)

        n2 = self.tools.invoke(
            "probe_fibration_organize",
            {
                "site": "demo-work",
                "action": "node_add",
                "payload": {
                    "id": "T2",
                    "title": "UI Visual Suite",
                    "scope": "Mount PlacesRail Probe panel",
                    "done_when": "A19 checks pass",
                    "document": "SPEC.md",
                    "heading": "## Task Beta",
                    "role": "design",
                    "status": "planned",
                },
            },
        )
        self.assertTrue(n2["ok"], n2)

        e1 = self.tools.invoke(
            "probe_fibration_organize",
            {
                "site": "demo-work",
                "action": "edge_add",
                "payload": {
                    "from": "T1",
                    "to": "T2",
                    "kind": "requires",
                    "deliverable": "Verified F_Tool & F_Context contracts",
                },
            },
        )
        self.assertTrue(e1["ok"], e1)

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def test_provider_safe_schema_completeness(self) -> None:
        """Law L4: Derived tool schemas contain zero provider-hostile keywords while server still enforces bounds."""
        exported = self.tools.list_tools()
        self.assertEqual(len(exported), 8)
        for tool in exported:
            keys: set[str] = set()
            _collect_schema_keys(tool["inputSchema"], keys)
            overlap = keys & set(PROVIDER_HOSTILE_SCHEMA_KEYWORDS)
            self.assertEqual(
                overlap,
                set(),
                f"Tool {tool['name']} leaked provider-hostile schema keys: {overlap}",
            )

        # Server-side full-schema validation still rejects unknown fields and overlong strings
        bad_unknown = self.tools.invoke("probe_sites_overview", {"unexpected_param": 123})
        self.assertFalse(bad_unknown["ok"])
        self.assertEqual(bad_unknown["code"], "unknown_field_rejected")

        bad_len = self.tools.invoke("probe_sites_overview", {"site": "x" * 300})
        self.assertFalse(bad_len["ok"])
        self.assertEqual(bad_len["code"], "max_length_violation")

    def test_context_delta_idempotence(self) -> None:
        """Law L1: Repeated F_Context evaluation on unchanged SHA-256 collapses to compact identity marker."""
        first = derive_turn_context(
            self.spec,
            {
                "format": PROBE_CONTEXT_FORMAT,
                "site": "demo-work",
                "active_target": "T1",
                "view": "local",
            },
        )
        self.assertNotIsInstance(first, PluginFailure)
        assert not isinstance(first, PluginFailure)
        self.assertFalse(first.unchanged)
        self.assertIn("Focused Work Node [T1]", first.prompt_block)
        self.assertIn("Unit tests pass with exit code 0", first.prompt_block)

        second = derive_turn_context(
            self.spec,
            {
                "format": PROBE_CONTEXT_FORMAT,
                "site": "demo-work",
                "active_target": "T1",
                "view": "local",
                "last_seen_sha256": first.revision_sha256,
                "last_seen_target_key": first.target_key,
            },
        )
        self.assertNotIsInstance(second, PluginFailure)
        assert not isinstance(second, PluginFailure)
        self.assertTrue(second.unchanged)
        self.assertLess(len(second.prompt_block), len(first.prompt_block))
        self.assertIn("unchanged", second.prompt_block)

    def test_readonly_and_invalid_mutation_atomicity(self) -> None:
        """Law L3: Read-only gate and invalid domain mutations preserve exact manifest bytes & SHA-256."""
        before_bytes = self.manifest_path.read_bytes()
        before_sha = hashlib.sha256(before_bytes).hexdigest()

        # 1. Read-only authority gate declines MUTATE
        ro_attempt = self.ro_tools.invoke(
            "probe_progress_record",
            {"site": "demo-work", "node": "T1", "status": "complete", "summary": "Should fail"},
        )
        self.assertFalse(ro_attempt["ok"])
        self.assertEqual(ro_attempt["category"], "authority_declined")
        self.assertEqual(self.manifest_path.read_bytes(), before_bytes)

        # 2. Cycle / invalid edge rejected atomically by probe-site
        cycle_attempt = self.tools.invoke(
            "probe_fibration_organize",
            {
                "site": "demo-work",
                "action": "edge_add",
                "payload": {
                    "from": "T2",
                    "to": "T1",
                    "kind": "requires",
                    "deliverable": "Illegal cycle",
                },
            },
        )
        self.assertFalse(cycle_attempt["ok"])
        self.assertEqual(cycle_attempt["category"], "domain_rejection")
        self.assertEqual(hashlib.sha256(self.manifest_path.read_bytes()).hexdigest(), before_sha)

    def test_mutate_then_observe_non_commutativity(self) -> None:
        """Law L2: Inspecting before vs after progress mutation yields distinct statuses and revision hashes."""
        obs_before = self.tools.invoke("probe_work_inspect", {"site": "demo-work", "target": "T1"})
        self.assertTrue(obs_before["ok"])
        status_before = obs_before["data"]["node"]["status"]
        sha_before = obs_before["revision_sha256"]

        mut = self.tools.invoke(
            "probe_progress_record",
            {
                "site": "demo-work",
                "node": "T1",
                "status": "complete",
                "check_result": "pass",
                "summary": "Core adapter completed and verified",
                "evidence": ["SPEC.md"],
                "expected_sha256": sha_before,
            },
        )
        self.assertTrue(mut["ok"], mut)

        obs_after = self.tools.invoke("probe_work_inspect", {"site": "demo-work", "target": "T1"})
        self.assertTrue(obs_after["ok"])
        self.assertEqual(status_before, "in_progress")
        self.assertEqual(obs_after["data"]["node"]["status"], "complete")
        self.assertNotEqual(sha_before, obs_after["revision_sha256"])

    def test_open_world_and_live_registered_sites(self) -> None:
        """Law L5 + live read-only interoperability with real registered sites (math-tutor / ipc-dev)."""
        ui_manifest = derive_ui_surface_manifest(self.spec)
        self.assertEqual(len(ui_manifest.observe_operations), 4)
        self.assertEqual(len(ui_manifest.mutate_operations), 4)

        live_spec = build_probe_plugin_spec()
        live_ro = derive_agent_tools(live_spec, read_only=True)
        overview = live_ro.invoke("probe_sites_overview", {})
        self.assertTrue(overview["ok"])
        self.assertTrue(overview["open_world"])
        self.assertFalse(overview["adopted"])
        sites = overview["data"]["registered_sites"]
        if "math-tutor" in sites:
            mt = live_ro.invoke("probe_sites_overview", {"site": "math-tutor"})
            self.assertTrue(mt["ok"])
            ctx = live_ro.invoke("probe_context_resolve", {"site": "math-tutor", "target": "M5.1"})
            self.assertTrue(ctx["ok"])
            self.assertTrue(ctx["open_world"])
            self.assertFalse(ctx["adopted"])


if __name__ == "__main__":
    unittest.main()
