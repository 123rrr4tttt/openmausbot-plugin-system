"""Authoritative Concept Architecture Workbench target catalog for `openmausbot-plugins`.

Connects AST-scanned entrypoints and the custom `omb.plugin-spec.v1` EntryShape
to `concept_workbench` (`shapes / scan / sync / check / verify`) and `functorial_kit`,
including behavioral witnesses for `theory-geometry/1` (G1–G6 1-morphisms & 2-cell squares).
"""
from __future__ import annotations

import hashlib
from pathlib import Path
import sys
import tempfile
from typing import Any, Dict

PROJECT_ROOT = Path(__file__).resolve().parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from omb_plugins.core.paths import ensure_workbench_paths  # noqa: E402

ensure_workbench_paths()

from concept_workbench.cell_rule import cell_entry_shape  # type: ignore  # noqa: E402
from concept_workbench.entry_shapes import (  # type: ignore  # noqa: E402
    EntryShapeRegistry,
    local_relation_entry_shape,
    python_entry_shape,
)
from concept_workbench.python_methods import python_method_entry_shape  # type: ignore  # noqa: E402
from concept_workbench.python_wiring import (  # type: ignore  # noqa: E402
    PythonAssemblyContext,
    PythonProjectDefinition,
    PythonProjectInvoker,
    PythonProjectWitness,
    compile_python_project,
    select_python_entry,
)
from functorial_kit import ContributionCatalog  # type: ignore  # noqa: E402
from functorial_kit.core.failure import Failure  # type: ignore  # noqa: E402

from omb_plugins.core.plugin_functor import (  # noqa: E402
    PROVIDER_HOSTILE_SCHEMA_KEYWORDS,
    PluginFailure,
    ProviderSafeSchemaResult,
)
from omb_plugins.workbench_adapter import (  # noqa: E402
    OmbPluginAssemblyContext,
    OmbPluginBinding,
    OmbPluginSource,
    OmbPluginWitness,
    compile_omb_plugin,
    omb_plugin_entry_shape,
    select_omb_plugin_entry,
)
from omb_plugins.probe.plugin import PROBE_CONTEXT_FORMAT, build_probe_plugin_spec  # noqa: E402


# 1. Explicit EntryShapeRegistry (built-in Workbench shapes + `omb.plugin-spec.v1`)
entry_shape_registry = EntryShapeRegistry()
for _shape in (
    python_entry_shape(),
    cell_entry_shape(),
    local_relation_entry_shape(),
    python_method_entry_shape(),
    omb_plugin_entry_shape(),
):
    _reg = entry_shape_registry.register(_shape)
    if isinstance(_reg, Failure):
        raise ValueError(f"EntryShape registration failed: {_reg.message}")


# 2. Witness callbacks for scanned `python.sync-function.v1` contributions
def _sanitizer_context() -> PythonAssemblyContext[Dict[str, Any], ProviderSafeSchemaResult]:
    from omb_plugins.core.plugin_functor import sanitize_schema_for_providers

    return PythonAssemblyContext(sanitize_schema_for_providers)


def _sanitizer_witness(
    invoker: PythonProjectInvoker[Dict[str, Any], ProviderSafeSchemaResult],
) -> None:
    res = invoker.invoke(
        {
            "type": "object",
            "additionalProperties": False,
            "properties": {
                "site": {"type": "string", "maxLength": 64},
                "files": {"type": "array", "maxItems": 5, "items": {"type": "string"}},
            },
        }
    )
    props = res.provider_schema["properties"]
    if "additionalProperties" in res.provider_schema:
        raise AssertionError("additionalProperties was not stripped")
    if "maxLength" in props["site"] or "maxItems" in props["files"]:
        raise AssertionError("maxLength/maxItems were not stripped")
    if not res.extracted_constraints:
        raise AssertionError("constraints were not preserved in extracted_constraints")


def _mcp_rpc_context() -> PythonAssemblyContext[Dict[str, Any], Any]:
    from omb_plugins.probe.mcp_entry import handle_rpc_message

    return PythonAssemblyContext(handle_rpc_message)


def _mcp_rpc_witness(invoker: PythonProjectInvoker[Dict[str, Any], Any]) -> None:
    resp = invoker.invoke({"jsonrpc": "2.0", "id": 1, "method": "tools/list"})
    tools = resp["result"]["tools"]
    if not isinstance(tools, list) or not tools:
        raise AssertionError("MCP tools/list must expose a non-empty tool list")
    spec = build_probe_plugin_spec()
    expected_names = [op.name for op in spec.operations]
    actual_names = [str(tool.get("name") or "") for tool in tools]
    if actual_names != expected_names:
        raise AssertionError(
            f"MCP tools/list mismatch spec.operations: actual={actual_names!r}, expected={expected_names!r}"
        )
    if len(set(actual_names)) != len(actual_names):
        raise AssertionError(f"duplicate tool names exposed over MCP: {actual_names!r}")
    for tool in tools:
        if not tool.get("description") or not isinstance(tool.get("inputSchema"), dict):
            raise AssertionError(f"malformed MCP tool descriptor: {tool!r}")


_sanitizer_candidate = select_python_entry(
    PROJECT_ROOT, "omb_plugins/core/plugin_functor.py", "sanitize_schema_for_providers"
)
_sanitizer_native = compile_python_project(
    PythonProjectDefinition(
        id="omb.core.schema-sanitizer",
        owner="omb_plugins.core",
        candidate=_sanitizer_candidate,
        meaning="Provider-safe JSON Schema transformation for PATCH-003",
        input_description="Authored JSON Schema with strict bounds",
        output_description="Sanitized provider schema + extracted constraint annotations",
        witnesses=(
            PythonProjectWitness(
                name="strips-hostile-keywords-and-retains-constraints",
                context=_sanitizer_context,
                check=_sanitizer_witness,
            ),
        ),
    )
)
if isinstance(_sanitizer_native, Failure):
    raise ValueError(f"Failed to compile omb.core.schema-sanitizer: {_sanitizer_native.message}")

_mcp_candidate = select_python_entry(
    PROJECT_ROOT, "omb_plugins/probe/mcp_entry.py", "handle_rpc_message"
)
_mcp_native = compile_python_project(
    PythonProjectDefinition(
        id="omb.probe.mcp-rpc-entry",
        owner="omb_plugins.probe",
        candidate=_mcp_candidate,
        meaning="Stdio JSON-RPC MCP transport derived from PROBE_PLUGIN_SPEC",
        input_description="JSON-RPC 2.0 request envelope",
        output_description="JSON-RPC 2.0 response envelope",
        witnesses=(
            PythonProjectWitness(
                name="lists-derived-tools-matching-spec",
                context=_mcp_rpc_context,
                check=_mcp_rpc_witness,
            ),
        ),
    )
)
if isinstance(_mcp_native, Failure):
    raise ValueError(f"Failed to compile omb.probe.mcp-rpc-entry: {_mcp_native.message}")


# 3. Scanned `omb.plugin-spec.v1` contribution (`omb.probe`) with L1–L5 & `theory-geometry/1` witnesses
def _probe_plugin_context() -> OmbPluginAssemblyContext:
    from omb_plugins.probe.plugin import build_probe_plugin_spec as factory

    return OmbPluginAssemblyContext(spec_factory=factory)


def _probe_laws_witness(binding: OmbPluginBinding) -> None:
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        (root / "DOC.md").write_text(
            "# Doc\n\n## Alpha\nBody.\n\n## Beta\nLeft wing.\n\n## Gamma\nRight wing.\n\n## Apex\nPushout.\n",
            encoding="utf-8",
        )
        mpath = root / "site.json"
        reg: dict[str, dict[str, str]] = {}
        tools = binding.tools(read_only=False, registry_override=reg)
        ro_tools = binding.tools(read_only=True, registry_override=reg)

        # Law L4: Zero provider-hostile schema keys across all 8 derived tools
        for tool in tools.list_tools():
            raw = str(tool["inputSchema"])
            for bad in PROVIDER_HOSTILE_SCHEMA_KEYWORDS:
                if f"'{bad}'" in raw:
                    raise AssertionError(f"hostile schema key {bad} leaked in {tool['name']}")

        boot = tools.invoke(
            "probe_site_bootstrap",
            {
                "manifest": str(mpath),
                "site": "w-site",
                "probe_kind": "fibration",
                "fibration_kind": "knowledge",
                "root": str(root),
            },
        )
        if not boot["ok"]:
            raise AssertionError(f"bootstrap failed: {boot}")

        for nid, heading in (("N1", "## Alpha"), ("N2", "## Beta"), ("N3", "## Gamma"), ("N4", "## Apex")):
            add = tools.invoke(
                "probe_fibration_organize",
                {
                    "site": "w-site",
                    "action": "node_add",
                    "payload": {
                        "id": nid,
                        "title": f"Node {nid}",
                        "scope": f"Scope {nid}",
                        "done_when": "Tests pass",
                        "document": "DOC.md",
                        "heading": heading,
                        "role": "formal",
                        "status": "in_progress",
                    },
                },
            )
            if not add["ok"]:
                raise AssertionError(f"node_add {nid} failed: {add}")

        # Law L1: Context delta idempotence
        c1 = binding.turn_context(
            {"format": PROBE_CONTEXT_FORMAT, "site": "w-site", "active_target": "N1"},
            registry_override=reg,
        )
        if isinstance(c1, PluginFailure) or c1.unchanged:
            raise AssertionError("first turn_context must emit full bounded block")
        c2 = binding.turn_context(
            {
                "format": PROBE_CONTEXT_FORMAT,
                "site": "w-site",
                "active_target": "N1",
                "last_seen_sha256": c1.revision_sha256,
                "last_seen_target_key": c1.target_key,
            },
            registry_override=reg,
        )
        if isinstance(c2, PluginFailure) or not c2.unchanged:
            raise AssertionError("second turn_context on unchanged sha256 must fold idempotently")

        # Theory-Geometry/1 lifecycle witness (init -> put_morphism -> put_square -> show/decompose/path -> ro gate)
        g_init = tools.invoke(
            "probe_fibration_organize",
            {
                "site": "w-site",
                "action": "geometry_init",
                "payload": {"attach": True, "site": "w-site"},
            },
        )
        if not g_init["ok"]:
            raise AssertionError(f"geometry_init failed: {g_init}")
        gstore_path = Path(g_init["data"]["store"])

        for mid, src, dst, op, op_data in (
            (
                "GM-N1-N2-G1",
                "N1",
                "N2",
                "G1",
                {"fission_locus": "Strict equality lifts to 2-simplex homotopy witness", "truncation_locus": "hom_spaces"},
            ),
            (
                "GM-N1-N3-G2",
                "N1",
                "N3",
                "G2",
                {"inverted_class": "Covering sieves J_cov", "adjunction_pattern": "left_exact_sheafification", "left_exact": True},
            ),
            ("GM-N2-N4-G5", "N2", "N4", "G5", {"wing_role": "left_wing"}),
            ("GM-N3-N4-G5", "N3", "N4", "G5", {"wing_role": "right_wing"}),
        ):
            pm = tools.invoke(
                "probe_fibration_organize",
                {
                    "site": "w-site",
                    "action": "geometry_put_morphism",
                    "payload": {
                        "id": mid,
                        "source": src,
                        "target": dst,
                        "operator": op,
                        "title": f"{src}->{dst} ({op})",
                        "operator_data": op_data,
                    },
                },
            )
            if not pm["ok"]:
                raise AssertionError(f"geometry_put_morphism {mid} failed: {pm}")

        psq = tools.invoke(
            "probe_fibration_organize",
            {
                "site": "w-site",
                "action": "geometry_put_square",
                "payload": {
                    "id": "SQ-01-DEMO",
                    "title": "Demo Amalgamation Square",
                    "amalgamation_kind": "pushout",
                    "base": "N1",
                    "wings": ["N2", "N3"],
                    "apex": "N4",
                    "wing_morphisms": {
                        "base_to_wings": ["GM-N1-N2-G1", "GM-N1-N3-G2"],
                        "wings_to_apex": ["GM-N2-N4-G5", "GM-N3-N4-G5"],
                    },
                    "interaction_law": {
                        "status": "invertible_mate",
                        "name": "Beck-Chevalley mate compatibility",
                        "comparison_direction": "p_! q^* => g^* f_!",
                        "invertibility_conditions": "Pullback stability",
                        "obstruction_invariant": "Fails without pullback stability (CE-DEMO)",
                    },
                },
            },
        )
        if not psq["ok"]:
            raise AssertionError(f"geometry_put_square failed: {psq}")

        plan_geom = tools.invoke(
            "probe_work_plan",
            {"site": "w-site", "target": "N4", "geometry_action": "both"},
        )
        if not plan_geom["ok"] or "geometry_decompose" not in plan_geom["data"] or "geometry_path" not in plan_geom["data"]:
            raise AssertionError(f"geometry decompose/path missing in probe_work_plan: {plan_geom}")

        ctx_geom = binding.turn_context(
            {"format": PROBE_CONTEXT_FORMAT, "site": "w-site", "active_target": "N4"},
            registry_override=reg,
        )
        if isinstance(ctx_geom, PluginFailure) or "SQ-01-DEMO" not in ctx_geom.prompt_block:
            raise AssertionError(f"F_Context failed to inject SQ-01-DEMO summary: {ctx_geom}")

        # Law L3: Read-only atomicity on both manifest and theory-geometry sidecar store
        before_m = hashlib.sha256(mpath.read_bytes()).hexdigest()
        before_g = hashlib.sha256(gstore_path.read_bytes()).hexdigest()
        denied = ro_tools.invoke(
            "probe_progress_record",
            {"site": "w-site", "node": "N1", "status": "mastered"},
        )
        denied_geom = ro_tools.invoke(
            "probe_fibration_organize",
            {
                "site": "w-site",
                "action": "geometry_put_morphism",
                "payload": {"id": "GM-ILLEGAL", "source": "N1", "target": "N4", "operator": "G5", "operator_data": {}},
            },
        )
        if denied["ok"] or denied["category"] != "authority_declined":
            raise AssertionError("read-only toolset failed to decline progress mutation")
        if denied_geom["ok"] or denied_geom["category"] != "authority_declined":
            raise AssertionError("read-only toolset failed to decline geometry mutation")
        if hashlib.sha256(mpath.read_bytes()).hexdigest() != before_m:
            raise AssertionError("read-only rejection mutated manifest bytes")
        if hashlib.sha256(gstore_path.read_bytes()).hexdigest() != before_g:
            raise AssertionError("read-only rejection mutated geometry store bytes")

        # Law L2 & L5: Non-commutative mutate-then-observe + open_world/adopted flags + UI snapshot
        prog = tools.invoke(
            "probe_progress_record",
            {"site": "w-site", "node": "N1", "status": "mastered", "evidence": ["DOC.md"]},
        )
        if not prog["ok"] or not prog["open_world"] or prog["adopted"]:
            raise AssertionError(f"progress_record violated L2/L5: {prog}")
        after_m = hashlib.sha256(mpath.read_bytes()).hexdigest()
        if before_m == after_m:
            raise AssertionError("mutation did not advance manifest_sha256")

        spec_inst = binding.build_spec(registry_override=reg)
        ui_snap = spec_inst.ui_snapshot_builder("w-site")
        if isinstance(ui_snap, PluginFailure):
            raise AssertionError(f"ui_snapshot_builder failed: {ui_snap}")
        tg_detail = ui_snap["sites"]["w-site"].get("theory_geometry_detail")
        if not tg_detail or tg_detail.get("open_world") is not True or tg_detail.get("adopted") is not False:
            raise AssertionError(f"ui_snapshot missing honest theory_geometry_detail: {tg_detail}")


def _probe_structural_contract_witness(binding: OmbPluginBinding) -> None:
    """Site-agnostic structural witness: F_Tool / F_UI parity and read-only overview invariants."""
    spec = binding.build_spec()
    if not spec.operations:
        raise AssertionError("PluginContributionSpec must declare at least one operation")

    declared_names = [op.name for op in spec.operations]
    exposed_names = [tool["name"] for tool in binding.tools(read_only=True).list_tools()]
    if exposed_names != declared_names:
        raise AssertionError(
            f"F_Tool exposed names {exposed_names!r} diverge from declared operations {declared_names!r}"
        )

    surface = binding.ui_surface()
    if surface.plugin_id != spec.plugin_id or surface.context_format != spec.context_format:
        raise AssertionError(f"F_UI surface metadata diverged from spec: {surface!r}")
    if set(surface.observe_operations) & set(surface.mutate_operations):
        raise AssertionError("F_UI observe_operations and mutate_operations must be disjoint")
    if not surface.observe_operations or not surface.mutate_operations:
        raise AssertionError("F_UI surface must partition declared observe and mutate operations")

    ro_tools = binding.tools(read_only=True, registry_override={})
    overview = ro_tools.invoke("probe_sites_overview", {})
    if not overview.get("ok"):
        raise AssertionError(f"probe_sites_overview failed on empty isolated registry: {overview}")
    if overview.get("open_world") is not True or overview.get("adopted") is not False:
        raise AssertionError(f"probe_sites_overview violated open_world/adopted invariants: {overview}")
    reg_sites = (overview.get("data") or {}).get("registered_sites")
    if not isinstance(reg_sites, dict):
        raise AssertionError(f"registered_sites must be a mapping, got: {type(reg_sites)!r}")


_probe_candidate = select_omb_plugin_entry(
    PROJECT_ROOT, "omb_plugins/probe/plugin.py", "build_probe_plugin_spec"
)
_probe_native = compile_omb_plugin(
    OmbPluginSource(
        id="omb.probe",
        owner="omb_plugins.probe",
        candidate=_probe_candidate,
        spec=build_probe_plugin_spec(),
        depends_on=("omb.core.schema-sanitizer",),
        witnesses=(
            OmbPluginWitness(
                name="laws-L1-to-L5-end-to-end",
                context=_probe_plugin_context,
                check=_probe_laws_witness,
            ),
            OmbPluginWitness(
                name="site-agnostic-structural-contracts",
                context=_probe_plugin_context,
                check=_probe_structural_contract_witness,
            ),
        ),
    )
)
if isinstance(_probe_native, Failure):
    raise ValueError(f"Failed to compile omb.probe: {_probe_native.message}")


native_contributions = (
    _sanitizer_native,
    _mcp_native,
    _probe_native,
)

contribution_catalog = ContributionCatalog(
    tuple(item.projection for item in native_contributions)
)
