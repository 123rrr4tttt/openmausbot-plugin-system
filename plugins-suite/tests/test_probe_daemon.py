"""Unit, SSE real-time hot-reload, and loopback HTTP tests for `omb_plugins.probe.daemon`."""
from __future__ import annotations

import hashlib
import inspect
import json
import os
from pathlib import Path
import queue
import re
import subprocess
import sys
import tempfile
import threading
import time
from typing import Any, Dict, Tuple
import unittest
from unittest import mock
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from omb_plugins.core.plugin_functor import derive_agent_tools
import omb_plugins.probe.daemon as daemon_mod
from omb_plugins.probe.daemon import (
    DEFAULT_PROBE_DAEMON_PORT,
    ProbeDaemonServer,
    build_standalone_studio_html,
    handle_probe_http_request,
    refresh_static_ui_bundle,
)
from omb_plugins.probe.plugin import (
    _compute_site_revision_sha256,
    build_probe_plugin_spec,
    dispatch_command,
)


def _start_sse_reader(
    url: str,
) -> Tuple[Any, "queue.Queue[Tuple[str, Any]]", threading.Thread]:
    """Open an SSE stream and push `(kind, payload)` items into a thread-safe queue."""
    resp = urlopen(url, timeout=5.0)
    out_q: "queue.Queue[Tuple[str, Any]]" = queue.Queue()

    def _reader() -> None:
        event_name = "message"
        data_lines: list[str] = []
        try:
            while True:
                raw_line = resp.readline()
                if not raw_line:
                    break
                line = raw_line.decode("utf-8").rstrip("\r\n")
                if line == "":
                    if data_lines:
                        raw_data = "\n".join(data_lines)
                        parsed = json.loads(raw_data)
                        out_q.put((event_name, parsed))
                    event_name = "message"
                    data_lines = []
                elif line.startswith(":"):
                    out_q.put((":comment", line))
                elif line.startswith("event:"):
                    event_name = line.split(":", 1)[1].strip()
                elif line.startswith("data:"):
                    data_lines.append(line.split(":", 1)[1].strip())
        except Exception:
            return

    t = threading.Thread(target=_reader, name="test-sse-reader", daemon=True)
    t.start()
    return resp, out_q, t


def _next_non_comment_event(
    ev_q: "queue.Queue[Tuple[str, Any]]",
    timeout: float = 2.0,
) -> Tuple[str, Dict[str, Any]]:
    deadline = time.monotonic() + timeout
    while True:
        remaining = max(0.01, deadline - time.monotonic())
        kind, payload = ev_q.get(timeout=remaining)
        if kind != ":comment":
            return kind, payload


class TestProbeDaemon(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)
        (self.root / "NOTE.md").write_text(
            "# Demo\n\n## Sec Base {#sec-base}\nBase content.\n\n## Sec Apex {#sec-apex}\nApex content.\n",
            encoding="utf-8",
        )
        self.manifest = self.root / "probe-manifest.json"
        self.ui_dir = self.root / "isolated-ui-suite"
        self.ui_dir.mkdir(parents=True, exist_ok=True)
        self.index_html = self.ui_dir / "index.html"
        self.index_html.write_text(
            "<!doctype html><html><body><div id='app'>Studio v1</div>\n"
            "  <script>\n"
            "    const STUDIO_VERSION = 1;\n"
            "  </script>\n"
            "</body></html>\n",
            encoding="utf-8",
        )
        self.registry = {"demo-site": {"manifest": str(self.manifest)}}

        spec = build_probe_plugin_spec(registry_override=self.registry)
        self.tools = derive_agent_tools(spec, read_only=False)
        boot = self.tools.invoke(
            "probe_site_bootstrap",
            {
                "manifest": str(self.manifest),
                "site": "demo-site",
                "probe_kind": "fibration",
                "fibration_kind": "development",
                "scope": "Daemon test site",
                "root": str(self.root),
            },
        )
        self.assertTrue(boot["ok"], boot)
        for nid, heading, status in (
            ("D1", "## Sec Base", "planned"),
            ("D2", "## Sec Apex", "planned"),
        ):
            add = self.tools.invoke(
                "probe_fibration_organize",
                {
                    "site": "demo-site",
                    "action": "node_add",
                    "payload": {
                        "id": nid,
                        "title": f"Daemon node {nid}",
                        "scope": "Verify loopback daemon",
                        "done_when": "HTTP snapshot and SSE pass",
                        "document": "NOTE.md",
                        "heading": f"{heading} {{#sec-{'base' if nid == 'D1' else 'apex'}}}",
                        "role": "design",
                        "status": status,
                    },
                },
            )
            self.assertTrue(add["ok"], add)
        edge = self.tools.invoke(
            "probe_fibration_organize",
            {
                "site": "demo-site",
                "action": "edge_add",
                "payload": {
                    "from": "D1",
                    "to": "D2",
                    "kind": "requires",
                    "deliverable": "Base witness",
                },
            },
        )
        self.assertTrue(edge["ok"], edge)

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def test_default_port_and_auto_bundle_defaults(self) -> None:
        """Daemon defaults to port 17790 and `auto_bundle=False` in programmatic/unit-test construction."""
        self.assertEqual(DEFAULT_PROBE_DAEMON_PORT, 17790)
        sig = inspect.signature(ProbeDaemonServer.__init__)
        self.assertEqual(sig.parameters["port"].default, 17790)
        self.assertIs(sig.parameters["auto_bundle"].default, False)

    def test_live_math_tutor_snapshot_and_geometry_routes(self) -> None:
        """Live `math-tutor` snapshot carries 25 nodes, 35 1-cells, and 8 2-cell squares."""
        status, snap = handle_probe_http_request("GET", "/api/probe/snapshot?site=math-tutor")
        self.assertEqual(status, 200)
        self.assertTrue(snap["ok"])
        mt = snap["snapshot"]["sites"]["math-tutor"]
        self.assertEqual(len(mt["nodes"]), 25)
        tg = mt["theory_geometry_detail"]
        self.assertEqual(len(tg["morphisms"]), 35)
        self.assertEqual(len(tg["pushout_squares"]), 8)

        g_status, g_res = handle_probe_http_request(
            "POST",
            "/api/probe/geometry",
            json.dumps({"site": "math-tutor", "op": "decompose", "target": "F0.4"}).encode("utf-8"),
        )
        self.assertEqual(g_status, 200)
        self.assertTrue(g_res["ok"])
        self.assertIn("decomposition_tree", g_res["data"])

    def test_loopback_http_server_cors_and_read_only_fallback(self) -> None:
        """Loopback server serves CORS `*`, OPTIONS preflight, read-only 403, and optimistic SHA-256."""
        ro_srv = ProbeDaemonServer(
            port=0,
            read_only=True,
            registry_override=self.registry,
            ui_suite_dir=self.ui_dir,
        )
        t_ro = threading.Thread(target=ro_srv.serve_forever, daemon=True)
        t_ro.start()
        try:
            opt_req = Request(f"{ro_srv.base_url}/api/probe/events", method="OPTIONS")
            with urlopen(opt_req) as opt_resp:
                self.assertEqual(opt_resp.status, 204)
                self.assertEqual(opt_resp.headers.get("Access-Control-Allow-Origin"), "*")

            with urlopen(f"{ro_srv.base_url}/api/probe/snapshot") as resp:
                self.assertEqual(resp.headers.get("Access-Control-Allow-Origin"), "*")
                body = json.loads(resp.read().decode("utf-8"))
                self.assertTrue(body["ok"])
                self.assertTrue(body["read_only"])
                self.assertEqual(body["surface"]["mutate_operations"], [])

            req = Request(
                f"{ro_srv.base_url}/api/probe/progress",
                data=json.dumps({"site": "demo-site", "node": "D1", "status": "in_progress"}).encode("utf-8"),
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            with self.assertRaises(HTTPError) as ctx:
                urlopen(req)
            self.assertEqual(ctx.exception.code, 403)
            self.assertEqual(ctx.exception.headers.get("Access-Control-Allow-Origin"), "*")
        finally:
            ro_srv.shutdown()

        rw_srv = ProbeDaemonServer(
            port=0,
            read_only=False,
            registry_override=self.registry,
            ui_suite_dir=self.ui_dir,
        )
        t_rw = threading.Thread(target=rw_srv.serve_forever, daemon=True)
        t_rw.start()
        try:
            with urlopen(f"{rw_srv.base_url}/api/probe/snapshot") as resp:
                sha1 = json.loads(resp.read().decode("utf-8"))["snapshot"]["sites"]["demo-site"]["manifest_sha256"]

            req_ok = Request(
                f"{rw_srv.base_url}/api/probe/progress",
                data=json.dumps({
                    "site": "demo-site",
                    "node": "D1",
                    "status": "complete",
                    "check_result": "pass",
                    "summary": "Verified",
                    "evidence": ["NOTE.md"],
                    "expected_sha256": sha1,
                }).encode("utf-8"),
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            with urlopen(req_ok) as resp2:
                out2 = json.loads(resp2.read().decode("utf-8"))
                self.assertTrue(out2["ok"])
                self.assertNotEqual(out2["revision_sha256"], sha1)
        finally:
            rw_srv.shutdown()

    def test_get_root_and_studio_html_hosting(self) -> None:
        """`GET /` and `GET /studio` dynamically serve `index.html` with `no-store` and CORS `*`."""
        srv = ProbeDaemonServer(
            port=0,
            read_only=True,
            registry_override=self.registry,
            ui_suite_dir=self.ui_dir,
        )
        t = threading.Thread(target=srv.serve_forever, daemon=True)
        t.start()
        try:
            for route in ("/", "/studio"):
                with urlopen(f"{srv.base_url}{route}") as resp:
                    self.assertEqual(resp.status, 200)
                    self.assertIn("text/html", resp.headers.get("Content-Type", ""))
                    self.assertEqual(resp.headers.get("Cache-Control"), "no-store")
                    self.assertEqual(resp.headers.get("Access-Control-Allow-Origin"), "*")
                    html = resp.read().decode("utf-8")
                    self.assertIn("Studio v1", html)

            # Live edit to index.html is reflected immediately on the next GET /studio without restart
            self.index_html.write_text(
                self.index_html.read_text(encoding="utf-8").replace("Studio v1", "Studio v2 Hot"),
                encoding="utf-8",
            )
            with urlopen(f"{srv.base_url}/studio") as resp2:
                self.assertIn("Studio v2 Hot", resp2.read().decode("utf-8"))

            # Live data JSON route also works for relative `./live-data.json` fetches
            with urlopen(f"{srv.base_url}/live-data.json") as d_resp:
                self.assertEqual(d_resp.headers.get("Access-Control-Allow-Origin"), "*")
                bundle = json.loads(d_resp.read().decode("utf-8"))
                self.assertIn("demo-site", bundle["snapshot"]["sites"])
        finally:
            srv.shutdown()

    def test_sse_hello_and_subsecond_hot_push_across_manifest_geometry_context_and_ui(self) -> None:
        """SSE pushes `hello`, `site_updated` (manifest + theory-geometry + context-sheaf), `ui_updated`, and shuts down cleanly."""
        # Attach both theory-geometry/1 and context-sheaf/1 sidecar stores to isolated demo-site
        geom_init = dispatch_command(
            self.manifest,
            {
                "command": "probe.geometry.init",
                "store": str(self.root / "theory-geometry-store.json"),
                "attach": True,
                "site": "demo-site",
            },
            read_only=False,
        )
        self.assertEqual(geom_init["schema"], "theory-geometry/1")
        ctx_init = dispatch_command(
            self.manifest,
            {
                "command": "probe.context.init",
                "store": str(self.root / "context-sheaf-store.json"),
                "attach": True,
                "site": "demo-site",
            },
            read_only=False,
        )
        self.assertEqual(ctx_init["schema"], "context-sheaf/1")

        srv = ProbeDaemonServer(
            port=0,
            read_only=False,
            registry_override=self.registry,
            ui_suite_dir=self.ui_dir,
            poll_interval=0.04,
            auto_bundle=True,  # Safe: writes strictly inside isolated temp `self.ui_dir`!
            keepalive_interval=0.12,
        )
        t = threading.Thread(target=srv.serve_forever, daemon=True)
        t.start()
        sse_resp = None
        try:
            sse_resp, ev_q, _ = _start_sse_reader(f"{srv.base_url}/api/probe/events")
            self.assertIn("text/event-stream", sse_resp.headers.get("Content-Type", ""))
            self.assertEqual(sse_resp.headers.get("Access-Control-Allow-Origin"), "*")

            # 1. Immediate `hello` handshake
            ev_name, hello = _next_non_comment_event(ev_q, timeout=1.5)
            self.assertEqual(ev_name, "hello")
            self.assertFalse(hello["read_only"])
            initial_site_sha = hello["sites"]["demo-site"]
            initial_ui_sha = hello["ui_sha256"]
            self.assertEqual(len(initial_site_sha), 64)
            self.assertEqual(len(initial_ui_sha), 64)

            # Verify `: keepalive` comment arrives during idle interval
            saw_keepalive = False
            deadline = time.monotonic() + 0.5
            while time.monotonic() < deadline:
                kind, _ = ev_q.get(timeout=0.35)
                if kind == ":comment":
                    saw_keepalive = True
                    break
            self.assertTrue(saw_keepalive, "Expected SSE `: keepalive` heartbeat comment")

            # 2. Mutate site manifest -> sub-second `site_updated` + isolated bundle refresh
            t0 = time.monotonic()
            mut = self.tools.invoke(
                "probe_progress_record",
                {
                    "site": "demo-site",
                    "node": "D1",
                    "status": "complete",
                    "check_result": "pass",
                    "summary": "Hot manifest update",
                    "evidence": ["NOTE.md"],
                },
            )
            self.assertTrue(mut["ok"], mut)
            ev1_name, ev1 = _next_non_comment_event(ev_q, timeout=1.5)
            elapsed_manifest_ms = (time.monotonic() - t0) * 1000.0
            self.assertEqual(ev1_name, "site_updated")
            self.assertLess(elapsed_manifest_ms, 800.0)
            self.assertEqual(ev1["site"], "demo-site")
            self.assertNotEqual(ev1["revision_sha256"], initial_site_sha)
            self.assertIn("attention", ev1)
            snap1 = json.loads(urlopen(f"{srv.base_url}/api/probe/snapshot?site={ev1['site']}", timeout=5).read().decode("utf-8"))
            d1_nodes = [n for n in snap1["snapshot"]["sites"][ev1["site"]]["nodes"] if n["id"] == "D1"]
            self.assertEqual(d1_nodes[0]["status"], "complete")
            self.assertIn("updated_at", ev1)

            # Isolated auto-bundle wrote live-data.json & Probe-Topological-Studio.html
            live_json_file = self.ui_dir / "live-data.json"
            studio_bundle_file = self.ui_dir / "Probe-Topological-Studio.html"
            self.assertTrue(live_json_file.is_file())
            self.assertTrue(studio_bundle_file.is_file())
            self.assertIn("window.__PROBE_STUDIO_INLINE_DATA__ =", studio_bundle_file.read_text(encoding="utf-8"))

            # 3. Mutate `theory-geometry-store.json` sidecar -> sub-second `site_updated`
            t1 = time.monotonic()
            g_put = dispatch_command(
                self.manifest,
                {
                    "command": "probe.geometry.put_morphism",
                    "morphism": {
                        "id": "GM-D1-D2-G1",
                        "source": "D1",
                        "target": "D2",
                        "operator": "G1",
                        "geometric_kind": "detruncation_lift",
                        "directionality": "directed",
                        "bridge_scope": "inter_node",
                        "title": "Hot G1 lift",
                        "base_edge_ref": {"from": "D1", "to": "D2", "kind": "requires"},
                        "operator_data": {
                            "source_truncation": "0",
                            "target_truncation": "infinity",
                            "truncation_locus": "hom_spaces",
                            "fission_locus": "strict equality splits into 2-simplex witness",
                        },
                        "anchors": ["NOTE.md#sec-base"],
                        "verified": True,
                    },
                },
                read_only=False,
            )
            self.assertEqual(g_put["morphism"]["id"], "GM-D1-D2-G1")
            ev2_name, ev2 = _next_non_comment_event(ev_q, timeout=1.5)
            elapsed_geom_ms = (time.monotonic() - t1) * 1000.0
            self.assertEqual(ev2_name, "site_updated")
            self.assertLess(elapsed_geom_ms, 800.0)
            self.assertNotEqual(ev2["revision_sha256"], ev1["revision_sha256"])
            self.assertIn("attention", ev2)
            snap2 = json.loads(urlopen(f"{srv.base_url}/api/probe/snapshot?site={ev2['site']}", timeout=5).read().decode("utf-8"))
            self.assertEqual(len(snap2["snapshot"]["sites"][ev2["site"]]["theory_geometry_detail"]["morphisms"]), 1)

            # 4. Mutate `context-sheaf-store.json` sidecar -> sub-second `site_updated`
            ctx_put = self.tools.invoke(
                "probe_local_organize",
                {
                    "site": "demo-site",
                    "action": "context_put",
                    "payload": {
                        "patch": {
                            "id": "CTX-HOT-1",
                            "title": "Hot context patch",
                            "status": "active",
                            "covered_nodes": ["D1"],
                            "summary": "Context sheaf sidecar update witness",
                            "project_anchors": ["NOTE.md"],
                        }
                    },
                },
            )
            self.assertTrue(ctx_put["ok"], ctx_put)
            ev3_name, ev3 = _next_non_comment_event(ev_q, timeout=1.5)
            self.assertEqual(ev3_name, "site_updated")
            self.assertNotEqual(ev3["revision_sha256"], ev2["revision_sha256"])

            # 5. Modify `index.html` -> sub-second `ui_updated`
            self.index_html.write_text(
                self.index_html.read_text(encoding="utf-8").replace(
                    "const STUDIO_VERSION = 1;",
                    "const STUDIO_VERSION = 2; /*</script> safe check*/",
                ),
                encoding="utf-8",
            )
            ev4_name, ev4 = _next_non_comment_event(ev_q, timeout=1.5)
            self.assertEqual(ev4_name, "ui_updated")
            self.assertNotEqual(ev4["ui_sha256"], initial_ui_sha)
            self.assertIn("const STUDIO_VERSION = 2;", studio_bundle_file.read_text(encoding="utf-8"))

            # 6. Verify `shutdown()` completes rapidly WITHOUT deadlocking while SSE stream is open!
            t_shut = time.monotonic()
            srv.shutdown()
            self.assertLess(time.monotonic() - t_shut, 1.5)
        finally:
            srv.shutdown()
            if sse_resp is not None:
                try:
                    sse_resp.close()
                except Exception:
                    pass

    def test_serve_probe_hot_cli_flags(self) -> None:
        """`scripts/serve_probe_hot.py --help` exposes `--port`, `--read-only`, and `--no-auto-bundle`."""
        script = Path(__file__).resolve().parent.parent / "scripts" / "serve_probe_hot.py"
        self.assertTrue(script.is_file())
        proc = subprocess.run(
            [sys.executable, str(script), "--help"],
            capture_output=True,
            text=True,
            check=True,
            timeout=10,
        )
        for flag in ("--port", "--read-only", "--no-auto-bundle", "17790"):
            self.assertIn(flag, proc.stdout)

    def test_shared_kernel_bundle_sha256_in_sync(self) -> None:
        """`ui-suite/probe-manifold-kernel.js` `@source-sha256` matches `shared/probe-manifold/*.ts` (`docs/14` §4.2)."""
        repo_root = Path(__file__).resolve().parent.parent
        kernel_dir = repo_root / "openmausbot-src" / "shared" / "probe-manifold"
        bundle_path = repo_root / "ui-suite" / "probe-manifold-kernel.js"
        self.assertTrue(kernel_dir.is_dir(), f"Missing kernel source dir: {kernel_dir}")
        self.assertTrue(bundle_path.is_file(), f"Missing kernel IIFE bundle: {bundle_path}")

        ts_files = sorted(
            f for f in os.listdir(kernel_dir) if f.endswith(".ts") and not f.endswith(".test.ts")
        )
        self.assertGreaterEqual(len(ts_files), 5)
        hasher = hashlib.sha256()
        for fname in ts_files:
            hasher.update(f"{fname}\n".encode("utf-8"))
            hasher.update((kernel_dir / fname).read_bytes())
            hasher.update(b"\n")
        expected_sha = hasher.hexdigest()

        first_line = bundle_path.read_text(encoding="utf-8").splitlines()[0]
        m = re.match(r"^/\*\s*@source-sha256:\s*([0-9a-f]{64})\s*\*/$", first_line)
        self.assertIsNotNone(m, f"Missing `@source-sha256` banner on first line: {first_line!r}")
        assert m is not None
        self.assertEqual(m.group(1), expected_sha)

    def test_stat_shutter_zero_idle_io_and_diagnostic_solidity_sidecar_hot_push(self) -> None:
        """`stat(st_mtime_ns, st_size)` shutter skips idle manifest reads & detects `diagnostic_solidity` updates."""
        diag_init = dispatch_command(
            self.manifest,
            {
                "command": "probe.diagnose.init",
                "store": str(self.root / "diagnostic-solidity-store.json"),
                "scale": "intrinsic-math-l0",
                "attach": True,
            },
            read_only=False,
        )
        self.assertIn("diagnostic_solidity", diag_init)

        srv = ProbeDaemonServer(
            port=0,
            read_only=False,
            registry_override=self.registry,
            ui_suite_dir=self.ui_dir,
            poll_interval=10.0,  # Manual `poll_once()` control for deterministic shutter assertions
            auto_bundle=False,
        )
        t = threading.Thread(target=srv.serve_forever, daemon=True)
        t.start()
        sse_resp = None
        try:
            sse_resp, ev_q, _ = _start_sse_reader(f"{srv.base_url}/api/probe/events")
            ev_name, hello = _next_non_comment_event(ev_q, timeout=1.5)
            self.assertEqual(ev_name, "hello")
            initial_sha = hello["sites"]["demo-site"]

            # Idle polls must hit the `stat(st_mtime_ns, st_size)` shutter with ZERO `load_site_manifest` calls!
            hits_before = srv.stat_shutter_hits
            with mock.patch.object(
                daemon_mod,
                "load_site_manifest",
                wraps=daemon_mod.load_site_manifest,
            ) as spy_load:
                for _ in range(4):
                    res = srv.poll_once()
                    self.assertEqual(res["changed_sites"], [])
                self.assertEqual(spy_load.call_count, 0)
            self.assertEqual(srv.stat_shutter_hits - hits_before, 4)

            # Mutating ONLY the `diagnostic_solidity` sidecar advances composite `revision_sha256` & pushes SSE
            diag_rec = dispatch_command(
                self.manifest,
                {
                    "command": "probe.diagnose.record",
                    "node": "D1",
                    "depth": "L1",
                    "state": "solid",
                    "summary": "Verified L1 solidity witness",
                },
                read_only=False,
            )
            self.assertTrue(diag_rec)
            new_comp_sha = _compute_site_revision_sha256(self.manifest)
            self.assertNotEqual(new_comp_sha, initial_sha)

            poll_res = srv.poll_once()
            self.assertEqual(poll_res["changed_sites"], ["demo-site"])
            ev_u_name, ev_u = _next_non_comment_event(ev_q, timeout=1.5)
            self.assertEqual(ev_u_name, "site_updated")
            self.assertEqual(ev_u["revision_sha256"], new_comp_sha)
            self.assertIn("attention", ev_u)
            snap_u = json.loads(urlopen(f"{srv.base_url}/api/probe/snapshot?site={ev_u['site']}", timeout=5).read().decode("utf-8"))
            self.assertIn("diagnostic_solidity_detail", snap_u["snapshot"]["sites"][ev_u["site"]])
        finally:
            srv.shutdown()
            if sse_resp is not None:
                try:
                    sse_resp.close()
                except Exception:
                    pass

    def test_incremental_site_snapshot_cache_rebuilds_only_mutated_site(self) -> None:
        """`(site, revision_sha256)` cache serves unchanged sites in O(1) and rebuilds only mutated sites (Law L2)."""
        peer_manifest = self.root / "peer-manifest.json"
        self.registry["peer-site"] = {"manifest": str(peer_manifest)}
        boot_peer = self.tools.invoke(
            "probe_site_bootstrap",
            {
                "manifest": str(peer_manifest),
                "site": "peer-site",
                "probe_kind": "fibration",
                "fibration_kind": "development",
                "scope": "Peer site for incremental cache test",
                "root": str(self.root),
            },
        )
        self.assertTrue(boot_peer["ok"], boot_peer)
        add_p1 = self.tools.invoke(
            "probe_fibration_organize",
            {
                "site": "peer-site",
                "action": "node_add",
                "payload": {
                    "id": "P1",
                    "title": "Peer node P1",
                    "scope": "Unchanged peer",
                    "done_when": "Cache hit verified",
                    "document": "NOTE.md",
                    "heading": "## Sec Base {#sec-base}",
                    "role": "design",
                    "status": "planned",
                },
            },
        )
        self.assertTrue(add_p1["ok"], add_p1)

        srv = ProbeDaemonServer(
            port=0,
            read_only=False,
            registry_override=self.registry,
            ui_suite_dir=self.ui_dir,
            poll_interval=10.0,
        )
        t = threading.Thread(target=srv.serve_forever, daemon=True)
        t.start()
        try:
            # 1st snapshot request populates cache for both sites (2 misses, 0 hits)
            with urlopen(f"{srv.base_url}/api/probe/snapshot") as r1:
                b1 = json.loads(r1.read().decode("utf-8"))
            self.assertEqual(set(b1["snapshot"]["sites"].keys()), {"demo-site", "peer-site"})
            self.assertEqual(srv.snapshot_cache_misses, 2)
            self.assertEqual(srv.snapshot_cache_hits, 0)

            # 2nd snapshot request with zero mutations hits cache for both sites (2 hits, 0 new misses)
            with urlopen(f"{srv.base_url}/api/probe/snapshot") as r2:
                b2 = json.loads(r2.read().decode("utf-8"))
            self.assertEqual(srv.snapshot_cache_misses, 2)
            self.assertEqual(srv.snapshot_cache_hits, 2)
            self.assertEqual(
                b2["snapshot"]["sites"]["demo-site"]["revision_sha256"],
                b1["snapshot"]["sites"]["demo-site"]["revision_sha256"],
            )

            # Mutate ONLY `demo-site`: next full snapshot hits cache for `peer-site` (+1 hit) and rebuilds ONLY `demo-site` (+1 miss)
            mut = self.tools.invoke(
                "probe_progress_record",
                {
                    "site": "demo-site",
                    "node": "D1",
                    "status": "complete",
                    "check_result": "pass",
                    "summary": "Incremental cache invalidation check",
                    "evidence": ["NOTE.md"],
                },
            )
            self.assertTrue(mut["ok"], mut)

            with urlopen(f"{srv.base_url}/api/probe/snapshot") as r3:
                b3 = json.loads(r3.read().decode("utf-8"))
            self.assertEqual(srv.snapshot_cache_misses, 3)
            self.assertEqual(srv.snapshot_cache_hits, 3)
            d1_after = [n for n in b3["snapshot"]["sites"]["demo-site"]["nodes"] if n["id"] == "D1"][0]
            self.assertEqual(d1_after["status"], "complete")
        finally:
            srv.shutdown()

    def test_probe_manifold_kernel_route_and_optional_standalone_inlining(self) -> None:
        """`GET /probe-manifold-kernel.js` & optional offline kernel inlining work cleanly in isolated `ui_dir`."""
        srv = ProbeDaemonServer(
            port=0,
            read_only=True,
            registry_override=self.registry,
            ui_suite_dir=self.ui_dir,
            poll_interval=10.0,
        )
        t = threading.Thread(target=srv.serve_forever, daemon=True)
        t.start()
        try:
            # 1. Before kernel file exists in isolated `ui_dir` -> clean 404 JSON
            with self.assertRaises(HTTPError) as missing_ctx:
                urlopen(f"{srv.base_url}/probe-manifold-kernel.js")
            self.assertEqual(missing_ctx.exception.code, 404)

            # 2. Place kernel bundle in isolated `ui_dir` -> 200 `application/javascript` with CORS `*` & `no-store`
            sample_kernel = (
                "/* @source-sha256: " + ("f" * 64) + " */\n"
                "window.ProbeManifoldKernel = { PROBE_MANIFOLD_KERNEL_VERSION: '2.0.0' };\n"
            )
            kernel_file = self.ui_dir / "probe-manifold-kernel.js"
            kernel_file.write_text(sample_kernel, encoding="utf-8")

            with urlopen(f"{srv.base_url}/probe-manifold-kernel.js") as k_resp:
                self.assertEqual(k_resp.status, 200)
                self.assertIn("application/javascript", k_resp.headers.get("Content-Type", ""))
                self.assertEqual(k_resp.headers.get("Cache-Control"), "no-store")
                self.assertEqual(k_resp.headers.get("Access-Control-Allow-Origin"), "*")
                self.assertIn("ProbeManifoldKernel", k_resp.read().decode("utf-8"))

            # 3. `refresh_static_ui_bundle` inlines BOTH `probe-manifold-kernel.js` and `live-data.json`
            #    whether `index.html` uses `<script src="./probe-manifold-kernel.js"></script>` or bare `<script>`
            self.index_html.write_text(
                "<!doctype html><html><head>\n"
                '  <script src="./probe-manifold-kernel.js"></script>\n'
                "</head><body>\n"
                "  <script>\n"
                "    const READY = Boolean(window.ProbeManifoldKernel);\n"
                "  </script>\n"
                "</body></html>\n",
                encoding="utf-8",
            )
            out_json = self.ui_dir / "live-data.json"
            out_studio = self.ui_dir / "Probe-Topological-Studio.html"
            refresh_static_ui_bundle(
                out_json,
                studio_html_path=out_studio,
                index_html_path=self.index_html,
                registry_override=self.registry,
            )
            standalone_html = out_studio.read_text(encoding="utf-8")
            self.assertIn('data-probe-inline-kernel="true"', standalone_html)
            self.assertNotIn('src="./probe-manifold-kernel.js"', standalone_html)
            self.assertIn("window.ProbeManifoldKernel =", standalone_html)
            self.assertIn("window.__PROBE_STUDIO_INLINE_DATA__ =", standalone_html)

            # Idempotence check: re-running `build_standalone_studio_html` on already-bundled HTML leaves 1 kernel block
            rebuilt = build_standalone_studio_html(
                standalone_html,
                {"ok": True},
                kernel_js=sample_kernel,
            )
            self.assertEqual(rebuilt.count('data-probe-inline-kernel="true"'), 1)
        finally:
            srv.shutdown()


if __name__ == "__main__":
    unittest.main()
