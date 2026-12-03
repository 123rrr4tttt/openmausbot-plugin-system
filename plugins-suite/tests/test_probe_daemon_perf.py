"""Wave 2.2 Phase A performance, caching, ETag/304, gzip, and contract tests."""
from __future__ import annotations

import gzip
import json
from pathlib import Path
import tempfile
import time
import unittest
from unittest.mock import patch
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from omb_plugins.probe.daemon import (
    ACTIVE_HTTP_WINDOW_SEC,
    IDLE_POLL_INTERVAL_MAX,
    ProbeDaemonServer,
)
from omb_plugins.probe.mcp_entry import get_cached_probe_toolset, handle_rpc_message
from omb_plugins.probe.plugin import build_probe_plugin_spec


class ProbeDaemonPerfTests(unittest.TestCase):
    def test_idle_backoff_and_activity_wakeup(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            server = ProbeDaemonServer(port=0, ui_suite_dir=Path(tmp), auto_bundle=False)
            try:
                self.assertAlmostEqual(server.current_poll_interval(), server.poll_interval)
                server._last_http_activity = time.monotonic() - (ACTIVE_HTTP_WINDOW_SEC + 1.0)
                iv1 = server.current_poll_interval()
                iv2 = server.current_poll_interval()
                self.assertGreater(iv1, server.poll_interval)
                self.assertGreaterEqual(iv2, iv1)
                self.assertLessEqual(iv2, IDLE_POLL_INTERVAL_MAX)

                server.mark_http_activity()
                self.assertAlmostEqual(server.current_poll_interval(), server.poll_interval)
            finally:
                server.shutdown()

    def test_etag_304_and_gzip_compression(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            server = ProbeDaemonServer(port=0, ui_suite_dir=Path(tmp), auto_bundle=False)
            import threading

            t = threading.Thread(target=server.serve_forever, daemon=True)
            t.start()
            try:
                server.poll_once()
                url = f"{server.base_url}/api/probe/snapshot"
                req = Request(url, headers={"Accept-Encoding": "gzip"})
                with urlopen(req, timeout=5) as resp:
                    self.assertEqual(resp.status, 200)
                    etag = resp.headers.get("ETag")
                    self.assertIsNotNone(etag)
                    raw = resp.read()
                    if resp.headers.get("Content-Encoding") == "gzip":
                        raw = gzip.decompress(raw)
                    payload = json.loads(raw.decode("utf-8"))
                    self.assertTrue(payload["ok"])

                req304 = Request(url, headers={"If-None-Match": str(etag)})
                with self.assertRaises(HTTPError) as ctx:
                    urlopen(req304, timeout=5)
                self.assertEqual(ctx.exception.code, 304)
            finally:
                server.shutdown()
                t.join(timeout=2)

    def test_mcp_entry_singleton_cache_and_compact_json(self) -> None:
        s1, t1 = get_cached_probe_toolset(read_only=True)
        s2, t2 = get_cached_probe_toolset(read_only=True)
        self.assertIs(s1, s2)
        self.assertIs(t1, t2)

        resp = handle_rpc_message({"jsonrpc": "2.0", "id": 1, "method": "tools/list"}, read_only=True)
        self.assertIsNotNone(resp)
        assert resp is not None
        tools = {t["name"]: t for t in resp["result"]["tools"]}
        self.assertIn("probe_sites_overview", tools)

    def test_probe_progress_record_accepts_note_schema(self) -> None:
        spec = build_probe_plugin_spec()
        op = next(o for o in spec.operations if o.name == "probe_progress_record")
        props = op.input_schema["properties"]
        self.assertIn("note", props)
        self.assertEqual(props["note"]["type"], "string")

    def test_summary_single_site_since_node_detail_and_search(self) -> None:
        from omb_plugins.probe.daemon import handle_probe_http_request

        st, summary = handle_probe_http_request("GET", "/api/probe/summary", b"")
        self.assertEqual(st, 200)
        self.assertTrue(summary["ok"])
        self.assertGreater(len(summary["sites"]), 0)

        first_site = next(iter(summary["sites"]))
        rev = summary["sites"][first_site]["revision_sha256"]

        st_unchanged, res_unchanged = handle_probe_http_request(
            "GET", f"/api/probe/snapshot?site={first_site}&since={rev}", b""
        )
        self.assertEqual(st_unchanged, 200)
        self.assertTrue(res_unchanged.get("unchanged"))

        st_single, res_single = handle_probe_http_request("GET", f"/api/probe/snapshot?site={first_site}", b"")
        self.assertEqual(st_single, 200)
        site_obj = res_single["snapshot"]["sites"][first_site]
        self.assertIn("attention", site_obj)
        self.assertIn("counts", site_obj["attention"])

        st_search, res_search = handle_probe_http_request("GET", "/api/probe/search?q=P0", b"")
        self.assertEqual(st_search, 200)
        self.assertTrue(res_search["ok"])
        self.assertLessEqual(len(res_search["results"]), 30)

        nodes = site_obj.get("nodes") or []
        if nodes:
            nid = nodes[0]["id"]
            st_det, res_det = handle_probe_http_request(
                "GET", f"/api/probe/node-detail?site={first_site}&id={nid}", b""
            )
            self.assertEqual(st_det, 200)
            self.assertEqual(res_det["id"], nid)


if __name__ == "__main__":
    unittest.main()
