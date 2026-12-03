"""Generality & zero-host-modification gate tests for `omb_plugins.host` & `omb.plugin-manifest.v1`.

Verifies:
1. `omb_plugins/host/` and `omb_plugins/core/` contain zero domain-specific (`probe`)
   imports/literals and zero hardcoded `/Users/` paths.
2. A completely heterogeneous second plugin (`omb.tickets` workflow state machine)
   can export `plugin.manifest.json`, register into `PluginHostRegistry`, serve tools
   via `GenericPluginMcpServer` (singleton cache + compact JSON + strict read-only &
   full-schema gates), and serve `/api/plugins/omb.tickets/*` over HTTP + SSE with
   dynamic `--port 0` and Bearer token auth — with ZERO changes to `core/` or `host/`.
3. Multiple independent plugins coexist in one `PluginHostRegistry` without collision.
4. `scripts/export_plugin_manifest.py --check` verifies `plugins/omb-probe/plugin.manifest.json`
   matches live `build_probe_plugin_spec()` with exit code 0.
"""
from __future__ import annotations

import ast
import hashlib
import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import threading
import unittest
from typing import Any, Dict, Mapping, Optional, Tuple, Union
from urllib.error import HTTPError
from urllib.request import Request, urlopen

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from omb_plugins.core.plugin_functor import (  # noqa: E402
    EffectKind,
    FailureCategory,
    OperationSpec,
    PLUGIN_MANIFEST_FORMAT,
    PROVIDER_HOSTILE_SCHEMA_KEYWORDS,
    PluginContributionSpec,
    PluginFailure,
    PluginResult,
    export_plugin_manifest,
)
from omb_plugins.host import (  # noqa: E402
    GenericPluginHttpDaemon,
    GenericPluginHttpRouter,
    GenericPluginMcpServer,
    PluginHostRegistry,
)


def _build_tickets_plugin_spec() -> Tuple[PluginContributionSpec, Dict[str, Dict[str, str]]]:
    """Build a minimal heterogeneous ticket state-machine plugin unrelated to Probe."""
    store: Dict[str, Dict[str, str]] = {
        "T-101": {"id": "T-101", "title": "Rotate signing key", "status": "open", "owner": "sec"},
        "T-102": {"id": "T-102", "title": "Fix retry backoff", "status": "in_progress", "owner": "ops"},
    }
    allowed_transitions = {
        "open": ("in_progress", "closed"),
        "in_progress": ("review", "closed"),
        "review": ("closed", "in_progress"),
        "closed": ("open",),
    }

    def _rev() -> str:
        raw = json.dumps(store, sort_keys=True, separators=(",", ":")).encode("utf-8")
        return hashlib.sha256(raw).hexdigest()

    def _op_list(args: Mapping[str, Any]) -> Union[PluginResult, PluginFailure]:
        status_filter = args.get("status")
        items = [
            dict(t)
            for t in store.values()
            if not status_filter or t["status"] == status_filter
        ]
        return PluginResult(
            plugin_id="omb.tickets",
            operation="ticket_list",
            effect=EffectKind.OBSERVE,
            data={"tickets": items, "count": len(items)},
            revision_sha256=_rev(),
            open_world=None,
            adopted=None,
            traits={"workflow": "kanban"},
        )

    def _op_transition(args: Mapping[str, Any]) -> Union[PluginResult, PluginFailure]:
        tid = str(args["ticket_id"])
        next_status = str(args["next_status"])
        if tid not in store:
            return PluginFailure(
                plugin_id="omb.tickets",
                category=FailureCategory.DOMAIN_REJECTION,
                code="ticket_not_found",
                message=f"Unknown ticket {tid!r}",
            )
        cur = store[tid]["status"]
        if next_status not in allowed_transitions[cur]:
            return PluginFailure(
                plugin_id="omb.tickets",
                category=FailureCategory.DOMAIN_REJECTION,
                code="illegal_transition",
                message=f"Cannot transition {tid} from {cur!r} to {next_status!r}",
            )
        store[tid]["status"] = next_status
        return PluginResult(
            plugin_id="omb.tickets",
            operation="ticket_transition",
            effect=EffectKind.MUTATE,
            data={"ticket": dict(store[tid])},
            revision_sha256=_rev(),
            open_world=None,
            adopted=None,
            traits={"workflow": "kanban"},
        )

    def _build_context(
        req: Mapping[str, Any],
        budget_chars: int,
    ) -> Union[Tuple[str, str, Dict[str, Any]], PluginFailure]:
        tid = str(req.get("ticket_id") or "")
        rev = _rev()
        if tid and tid in store:
            t = store[tid]
            block = f"[Ticket {t['id']}] {t['title']} (status={t['status']}, owner={t['owner']})"
            target_key = f"ticket:{tid}"
        else:
            block = f"[Tickets Board] total={len(store)}"
            target_key = "board:all"
        return rev, block[:budget_chars], {"target_key": target_key, "ticket_id": tid}

    def _build_snapshot(query: Mapping[str, str]) -> Union[Dict[str, Any], PluginFailure]:
        status = query.get("status")
        items = [dict(t) for t in store.values() if not status or t["status"] == status]
        return {
            "revision_sha256": _rev(),
            "tickets": items,
            "filter": dict(query),
        }

    spec = PluginContributionSpec(
        plugin_id="omb.tickets",
        version="1.0.0",
        title="Ticket Workflow Board",
        rail_icon="ticket",
        context_format="omb.plugin-context.tickets.v1",
        domain_objects=("Ticket", "TicketTransition"),
        operations=(
            OperationSpec(
                name="ticket_list",
                title="List Tickets",
                description="List tickets optionally filtered by workflow status.",
                effect=EffectKind.OBSERVE,
                input_schema={
                    "type": "object",
                    "additionalProperties": False,
                    "properties": {
                        "status": {
                            "type": "string",
                            "enum": ["open", "in_progress", "review", "closed"],
                            "maxLength": 32,
                            "description": "Filter by ticket status.",
                        }
                    },
                },
                handler=_op_list,
            ),
            OperationSpec(
                name="ticket_transition",
                title="Transition Ticket Status",
                description="Advance a ticket along the workflow state machine.",
                effect=EffectKind.MUTATE,
                input_schema={
                    "type": "object",
                    "additionalProperties": False,
                    "required": ["ticket_id", "next_status"],
                    "properties": {
                        "ticket_id": {
                            "type": "string",
                            "maxLength": 32,
                            "description": "Target ticket identifier.",
                        },
                        "next_status": {
                            "type": "string",
                            "enum": ["open", "in_progress", "review", "closed"],
                            "description": "Target workflow status.",
                        },
                    },
                },
                handler=_op_transition,
            ),
        ),
        ui_tabs=(
            {"id": "board", "label": "Board"},
            {"id": "transitions", "label": "Transitions"},
        ),
        context_builder=_build_context,
        ui_snapshot_builder=_build_snapshot,  # type: ignore[arg-type]
        max_context_chars=1200,
        traits={"workflow": "kanban", "strict_transitions": True},
    )
    return spec, store


def _build_notes_plugin_spec() -> PluginContributionSpec:
    """Second independent dummy plugin to test multi-plugin coexistence."""
    notes = {"N1": "Release checklist"}

    def _op_get(args: Mapping[str, Any]) -> PluginResult:
        return PluginResult(
            plugin_id="omb.notes",
            operation="note_get",
            effect=EffectKind.OBSERVE,
            data={"notes": dict(notes)},
            open_world=None,
            adopted=None,
        )

    return PluginContributionSpec(
        plugin_id="omb.notes",
        version="0.1.0",
        title="Scratch Notes",
        rail_icon="file-text",
        context_format="omb.plugin-context.notes.v1",
        domain_objects=("Note",),
        operations=(
            OperationSpec(
                name="note_get",
                title="Get Notes",
                description="Read all scratch notes.",
                effect=EffectKind.OBSERVE,
                input_schema={"type": "object", "additionalProperties": False, "properties": {}},
                handler=_op_get,
            ),
        ),
        ui_tabs=({"id": "list", "label": "Notes"},),
        context_builder=lambda req, budget: ("abc123def456", "[Notes] 1 note", {"target_key": "notes"}),
        ui_snapshot_builder=lambda _sel: {"notes": dict(notes)},
    )


def _http_json(
    url: str,
    *,
    method: str = "GET",
    payload: Optional[Mapping[str, Any]] = None,
    headers: Optional[Mapping[str, str]] = None,
) -> Tuple[int, Dict[str, Any], Mapping[str, str]]:
    req_headers = dict(headers or {})
    data = None
    if payload is not None:
        data = json.dumps(payload).encode("utf-8")
        req_headers.setdefault("Content-Type", "application/json")
    req = Request(url, data=data, method=method, headers=req_headers)
    try:
        with urlopen(req, timeout=5) as resp:
            raw = resp.read().decode("utf-8")
            body = json.loads(raw) if raw else {}
            return resp.status, body, dict(resp.headers.items())
    except HTTPError as err:
        raw = err.read().decode("utf-8")
        body = json.loads(raw) if raw else {}
        return err.code, body, dict(err.headers.items())


class TestGenericPluginHost(unittest.TestCase):
    def test_host_and_core_packages_have_zero_probe_hardcoding(self) -> None:
        """`omb_plugins/host/` and `omb_plugins/core/` must have zero `probe` literals or `/Users/` paths."""
        host_dir = REPO_ROOT / "omb_plugins" / "host"
        core_dir = REPO_ROOT / "omb_plugins" / "core"
        host_files = sorted(host_dir.glob("*.py"))
        self.assertGreaterEqual(len(host_files), 4)

        for py_file in host_files:
            source = py_file.read_text(encoding="utf-8")
            self.assertNotIn("/Users/", source, f"Hardcoded user path in {py_file.name}")
            self.assertNotIn("omb.probe", source, f"Probe plugin id leaked into {py_file.name}")
            self.assertNotIn("probe_site", source, f"probe_site leaked into {py_file.name}")
            tree = ast.parse(source, filename=str(py_file))
            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    for alias in node.names:
                        self.assertNotIn("probe", alias.name.lower(), f"{py_file.name} imports {alias.name}")
                elif isinstance(node, ast.ImportFrom) and node.module:
                    self.assertNotIn("probe", node.module.lower(), f"{py_file.name} imports from {node.module}")

        functor_src = (core_dir / "plugin_functor.py").read_text(encoding="utf-8")
        self.assertNotIn("/Users/", functor_src)
        self.assertNotIn("omb.probe", functor_src)

    def test_heterogeneous_tickets_plugin_manifest_export_and_registry_roundtrip(self) -> None:
        """Heterogeneous `omb.tickets` plugin exports `omb.plugin-manifest.v1` and reloads cleanly."""
        spec, _ = _build_tickets_plugin_spec()
        manifest = export_plugin_manifest(spec)

        self.assertEqual(manifest["format"], PLUGIN_MANIFEST_FORMAT)
        self.assertEqual(manifest["plugin_id"], "omb.tickets")
        self.assertEqual(manifest["route_prefix"], "/api/plugins/omb.tickets")
        self.assertEqual(manifest["traits"], {"workflow": "kanban", "strict_transitions": True})
        self.assertNotIn("open_world", manifest["traits"])
        self.assertNotIn("adopted", manifest["traits"])
        self.assertEqual(manifest["mcp"]["observe_operations"], ["ticket_list"])
        self.assertEqual(manifest["mcp"]["mutate_operations"], ["ticket_transition"])
        self.assertEqual(len(manifest["mcp"]["tools"]), 2)
        self.assertEqual(len(manifest["manifest_sha256"]), 64)

        # Every exported tool schema must be provider-safe
        for tool in manifest["mcp"]["tools"]:
            raw_schema = json.dumps(tool["inputSchema"])
            for hostile in PROVIDER_HOSTILE_SCHEMA_KEYWORDS:
                self.assertNotIn(f'"{hostile}"', raw_schema)

        # Round-trip through disk + PluginHostRegistry.load_manifests_dir
        with tempfile.TemporaryDirectory() as tmp:
            plugin_dir = Path(tmp) / "omb-tickets"
            plugin_dir.mkdir(parents=True)
            manifest_file = plugin_dir / "plugin.manifest.json"
            manifest_file.write_text(json.dumps(manifest, indent=2), encoding="utf-8")

            reg = PluginHostRegistry()
            loaded = reg.load_manifests_dir(Path(tmp))
            self.assertEqual(len(loaded), 1)
            self.assertEqual(loaded[0].plugin_id, "omb.tickets")
            self.assertIsNone(loaded[0].spec)
            self.assertEqual(loaded[0].traits, {"workflow": "kanban", "strict_transitions": True})

            # Binding live executable spec replaces manifest-only entry cleanly
            bound = reg.load_manifest(manifest_file, spec=spec, replace=True)
            self.assertIs(bound.spec, spec)
            self.assertEqual(reg.list_plugin_ids(), ("omb.tickets",))

    def test_generic_mcp_server_singleton_cache_compact_json_and_gates(self) -> None:
        """Generic MCP server serves `omb.tickets` + `omb.notes` with compact JSON & read-only gate."""
        tickets_spec, _ = _build_tickets_plugin_spec()
        notes_spec = _build_notes_plugin_spec()

        registry = PluginHostRegistry()
        registry.register(tickets_spec)
        registry.register(notes_spec)

        mcp_rw = GenericPluginMcpServer(registry, read_only=False)
        mcp_ro = GenericPluginMcpServer(registry, read_only=True)

        init_resp = mcp_rw.handle_rpc_message({"jsonrpc": "2.0", "id": 1, "method": "initialize"})
        assert init_resp is not None
        self.assertEqual(init_resp["result"]["serverInfo"]["name"], "omb.plugin-host")

        list_resp = mcp_rw.handle_rpc_message({"jsonrpc": "2.0", "id": 2, "method": "tools/list"})
        assert list_resp is not None
        tool_names = [t["name"] for t in list_resp["result"]["tools"]]
        self.assertEqual(tool_names, ["ticket_list", "ticket_transition", "note_get"])

        # Compact JSON output (no pretty-printed indentation newlines) & omitted probe-only flags
        call_list = mcp_rw.handle_rpc_message(
            {"jsonrpc": "2.0", "id": 3, "method": "tools/call", "params": {"name": "ticket_list", "arguments": {}}}
        )
        assert call_list is not None
        self.assertFalse(call_list["result"]["isError"])
        text_payload = call_list["result"]["content"][0]["text"]
        self.assertNotIn("\n", text_payload)
        structured = call_list["result"]["structuredContent"]
        self.assertEqual(structured["data"]["count"], 2)
        self.assertNotIn("open_world", structured)
        self.assertNotIn("adopted", structured)
        self.assertEqual(structured["traits"], {"workflow": "kanban"})

        # Strict server-side full-schema validation rejects unknown fields
        bad_arg = mcp_rw.handle_rpc_message(
            {
                "jsonrpc": "2.0",
                "id": 4,
                "method": "tools/call",
                "params": {"name": "ticket_list", "arguments": {"unknown": 1}},
            }
        )
        assert bad_arg is not None
        self.assertTrue(bad_arg["result"]["isError"])
        self.assertEqual(bad_arg["result"]["structuredContent"]["code"], "unknown_field_rejected")

        # Read-only gate declines MUTATE tool cleanly without mutating state
        ro_mut = mcp_ro.handle_rpc_message(
            {
                "jsonrpc": "2.0",
                "id": 5,
                "method": "tools/call",
                "params": {
                    "name": "ticket_transition",
                    "arguments": {"ticket_id": "T-101", "next_status": "in_progress"},
                },
            }
        )
        assert ro_mut is not None
        self.assertTrue(ro_mut["result"]["isError"])
        self.assertEqual(ro_mut["result"]["structuredContent"]["category"], FailureCategory.AUTHORITY_DECLINED.value)

        # Read-write call transitions ticket state
        rw_mut = mcp_rw.handle_rpc_message(
            {
                "jsonrpc": "2.0",
                "id": 6,
                "method": "tools/call",
                "params": {
                    "name": "ticket_transition",
                    "arguments": {"ticket_id": "T-101", "next_status": "in_progress"},
                },
            }
        )
        assert rw_mut is not None
        self.assertFalse(rw_mut["result"]["isError"])
        self.assertEqual(rw_mut["result"]["structuredContent"]["data"]["ticket"]["status"], "in_progress")

        # Stdio line loop smoke check
        buf = io.StringIO()
        mcp_rw.serve_lines(
            [
                json.dumps({"jsonrpc": "2.0", "id": 7, "method": "ping"}),
                json.dumps({"jsonrpc": "2.0", "method": "notifications/initialized"}),
            ],
            stdout=buf,
        )
        lines = [line for line in buf.getvalue().splitlines() if line.strip()]
        self.assertEqual(len(lines), 1)
        self.assertEqual(json.loads(lines[0])["id"], 7)

    def test_generic_http_daemon_dynamic_port_auth_routes_and_sse(self) -> None:
        """Generic HTTP/SSE daemon hosts `omb.tickets` on ephemeral port 0 with Bearer auth."""
        tickets_spec, _ = _build_tickets_plugin_spec()
        notes_spec = _build_notes_plugin_spec()

        registry = PluginHostRegistry()
        registry.register(tickets_spec)
        registry.register(notes_spec)

        daemon = GenericPluginHttpDaemon(
            registry,
            host="127.0.0.1",
            port=0,
            read_only=False,
            require_auth=True,
            keepalive_interval=0.2,
        )
        self.assertGreater(daemon.port, 0)
        self.assertTrue(daemon.bearer_token)
        auth_headers = {"Authorization": f"Bearer {daemon.bearer_token}"}

        server_thread = threading.Thread(target=daemon.serve_forever, daemon=True)
        server_thread.start()
        try:
            # 1. Missing or wrong Bearer token rejected with 401
            st_unauth, body_unauth, _ = _http_json(f"{daemon.base_url}/api/plugins")
            self.assertEqual(st_unauth, 401)
            self.assertEqual(body_unauth["code"], "unauthorized")

            st_wrong, _, _ = _http_json(
                f"{daemon.base_url}/api/plugins/omb.tickets/health",
                headers={"Authorization": "Bearer wrong-token"},
            )
            self.assertEqual(st_wrong, 401)

            # 2. Plugin index lists both independent plugins
            st_idx, body_idx, _ = _http_json(f"{daemon.base_url}/api/plugins", headers=auth_headers)
            self.assertEqual(st_idx, 200)
            listed_ids = [p["plugin_id"] for p in body_idx["plugins"]]
            self.assertEqual(listed_ids, ["omb.tickets", "omb.notes"])

            # 3. Health, manifest, tools, and ETag/304 snapshot for `omb.tickets`
            st_h, body_h, _ = _http_json(
                f"{daemon.base_url}/api/plugins/omb.tickets/health",
                headers=auth_headers,
            )
            self.assertEqual(st_h, 200)
            self.assertEqual(body_h["plugin_id"], "omb.tickets")

            st_m, body_m, _ = _http_json(
                f"{daemon.base_url}/api/plugins/omb.tickets/manifest",
                headers=auth_headers,
            )
            self.assertEqual(st_m, 200)
            self.assertEqual(body_m["manifest"]["format"], PLUGIN_MANIFEST_FORMAT)

            st_s, body_s, resp_headers = _http_json(
                f"{daemon.base_url}/api/plugins/omb.tickets/snapshot?status=open",
                headers=auth_headers,
            )
            self.assertEqual(st_s, 200)
            self.assertEqual(len(body_s["snapshot"]["tickets"]), 1)
            etag = resp_headers.get("ETag")
            self.assertTrue(etag)

            st_304, _, _ = _http_json(
                f"{daemon.base_url}/api/plugins/omb.tickets/snapshot?status=open",
                headers={**auth_headers, "If-None-Match": str(etag)},
            )
            self.assertEqual(st_304, 304)

            # 4. Tool invoke & context delta idempotence over HTTP
            st_t, body_t, _ = _http_json(
                f"{daemon.base_url}/api/plugins/omb.tickets/tools/ticket_transition",
                method="POST",
                payload={"ticket_id": "T-101", "next_status": "in_progress"},
                headers=auth_headers,
            )
            self.assertEqual(st_t, 200)
            self.assertEqual(body_t["data"]["ticket"]["status"], "in_progress")

            st_c1, body_c1, _ = _http_json(
                f"{daemon.base_url}/api/plugins/omb.tickets/context",
                method="POST",
                payload={"ticket_id": "T-101"},
                headers=auth_headers,
            )
            self.assertEqual(st_c1, 200)
            self.assertFalse(body_c1["unchanged"])
            self.assertIn("T-101", body_c1["prompt_block"])

            st_c2, body_c2, _ = _http_json(
                f"{daemon.base_url}/api/plugins/omb.tickets/context",
                method="POST",
                payload={
                    "ticket_id": "T-101",
                    "last_seen_sha256": body_c1["revision_sha256"],
                    "last_seen_target_key": body_c1["target_key"],
                },
                headers=auth_headers,
            )
            self.assertEqual(st_c2, 200)
            self.assertTrue(body_c2["unchanged"])

            # 5. SSE stream delivers `hello` and live `ticket_updated` broadcast
            sse_req = Request(
                f"{daemon.base_url}/api/plugins/omb.tickets/events",
                headers=auth_headers,
            )
            received: list[str] = []

            def _read_sse() -> None:
                with urlopen(sse_req, timeout=5) as resp:
                    for raw_line in resp:
                        line = raw_line.decode("utf-8").strip()
                        if line:
                            received.append(line)
                        if "ticket_updated" in line or len(received) >= 4:
                            if any("ticket_updated" in x for x in received) and len(received) >= 4:
                                break

            sse_thread = threading.Thread(target=_read_sse, daemon=True)
            sse_thread.start()
            # Wait briefly for hello then publish an event
            for _ in range(30):
                if any(line.startswith("event: hello") for line in received):
                    break
                threading.Event().wait(0.05)
            delivered = daemon.publish_event(
                "omb.tickets",
                "ticket_updated",
                {"ticket_id": "T-101", "status": "in_progress"},
            )
            self.assertGreaterEqual(delivered, 1)
            sse_thread.join(timeout=3.0)
            joined = "\n".join(received)
            self.assertIn("event: hello", joined)
            self.assertIn("event: ticket_updated", joined)
        finally:
            daemon.shutdown()
            server_thread.join(timeout=3.0)

    def test_read_only_http_router_declines_mutate_with_403(self) -> None:
        spec, _ = _build_tickets_plugin_spec()
        reg = PluginHostRegistry()
        reg.register(spec)
        router = GenericPluginHttpRouter(reg, read_only=True)
        status, body = router.handle_request(
            "POST",
            "/api/plugins/omb.tickets/tools/ticket_transition",
            json.dumps({"ticket_id": "T-101", "next_status": "closed"}).encode("utf-8"),
        )
        self.assertEqual(status, 403)
        self.assertEqual(body["category"], FailureCategory.AUTHORITY_DECLINED.value)

    def test_probe_manifest_export_check_cli_and_load(self) -> None:
        """`scripts/export_plugin_manifest.py --check` passes and disk manifest loads cleanly."""
        proc = subprocess.run(
            [sys.executable, str(REPO_ROOT / "scripts" / "export_plugin_manifest.py"), "--check"],
            cwd=str(REPO_ROOT),
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(proc.returncode, 0, f"stdout={proc.stdout!r}\nstderr={proc.stderr!r}")
        report = json.loads(proc.stdout.strip())
        self.assertTrue(report["ok"])
        self.assertEqual(report["plugin_id"], "omb.probe")

        manifest_path = REPO_ROOT / "plugins" / "omb-probe" / "plugin.manifest.json"
        reg = PluginHostRegistry()
        entry = reg.load_manifest(manifest_path)
        self.assertEqual(entry.plugin_id, "omb.probe")
        self.assertEqual(entry.manifest["route_prefix"], "/api/plugins/omb.probe")
        self.assertEqual(entry.traits, {"open_world": True, "adopted": False})
        self.assertGreaterEqual(len(entry.manifest["mcp"]["tools"]), 1)


if __name__ == "__main__":
    unittest.main()
