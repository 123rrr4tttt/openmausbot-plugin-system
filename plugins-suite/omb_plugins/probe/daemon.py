"""Lightweight local HTTP & SSE hot-reload daemon for `omb.probe` (`PATCH-004` / `PATCH-005`).

Serves live topological studio HTML, shared pure kernel IIFE (`probe-manifold-kernel.js`),
read-only UI snapshots (including `theory-geometry/1` 25-node / 35 G1-G6 / 8 pushout-square
complexes), Server-Sent Events (`text/event-stream`) with dual-stage `stat(st_mtime_ns, st_size)`
shutter and `(site, revision_sha256)` incremental single-site snapshot cache (`docs/14` §4.2–§4.3):
  - GET     /  |  GET /studio                  (live `ui-suite/index.html`, `Cache-Control: no-store`)
  - GET     /probe-manifold-kernel.js          (live `ui-suite/probe-manifold-kernel.js`, `application/javascript`)
  - GET     /api/probe/events                  (SSE: `hello`, `site_updated`, `ui_updated`, `: keepalive`)
  - GET     /api/probe/health
  - GET     /api/probe/snapshot[?site=<name>]
  - POST    /api/probe/geometry                {"site": ..., "op": "check|show|decompose|path", ...}
  - POST    /api/probe/progress                {"site": ..., "node": ..., "status": ..., "expected_sha256": ...}
  - OPTIONS *                                  (CORS preflight `Access-Control-Allow-Origin: *`)

When started with `read_only=True`, all OBSERVE and SSE routes succeed while
`/api/probe/progress` declines cleanly with HTTP 403 `read_only_server` so OpenMausUI
preserves user drafts without data loss (A19.3 & Functorial Law L3).
"""
from __future__ import annotations

import copy
from datetime import datetime, timezone
import gzip
import hashlib
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import mimetypes
import os
from pathlib import Path
import queue
import re
import tempfile
import threading
import time
from typing import Any, Dict, Mapping, Optional, Set, Tuple
from urllib.parse import parse_qs, urlparse

from omb_plugins.core.plugin_functor import FailureCategory, PluginFailure, derive_agent_tools
from omb_plugins.probe.plugin import (
    PROBE_PLUGIN_ID,
    _compute_site_revision_sha256,
    _file_stat_pair,
    _resolve_site_path,
    _resolve_site_watched_files,
    build_probe_plugin_spec,
    dispatch_command,
    export_ui_bundle_data,
    load_registry,
    load_site_manifest,
)

DEFAULT_PROBE_DAEMON_PORT = 17790
DEFAULT_POLL_INTERVAL = 0.35
IDLE_POLL_INTERVAL_MAX = 8.0
ACTIVE_HTTP_WINDOW_SEC = 10.0
BUNDLE_DEBOUNCE_SEC = 0.8
DEFAULT_KEEPALIVE_INTERVAL = 15.0
DEFAULT_UI_SUITE_DIR = Path(__file__).resolve().parents[2] / "ui-suite"
KERNEL_BUNDLE_FILENAME = "probe-manifold-kernel.js"

_INLINE_SCRIPT_OPEN_RE = re.compile(
    r"(<script(?![^>]*\bsrc=)(?![^>]*\bdata-probe-inline-kernel=)[^>]*>)",
    flags=re.IGNORECASE,
)
_EXISTING_INLINE_DATA_RE = re.compile(
    r"\n?window\.__PROBE_STUDIO_INLINE_DATA__\s*=\s*.*?;(?=\r?\n)",
)
_EXISTING_INLINE_KERNEL_RE = re.compile(
    r"<script\b[^>]*\bdata-probe-inline-kernel=[\"']true[\"'][^>]*>.*?</script>\r?\n?",
    flags=re.IGNORECASE | re.DOTALL,
)
_EXTERNAL_KERNEL_SCRIPT_RE = re.compile(
    r"<script\b[^>]*\bsrc=[\"'](?:\.?/)?probe-manifold-kernel\.js(?:\?[^\"']*)?[\"'][^>]*>\s*</script>",
    flags=re.IGNORECASE,
)
_CLOSE_SCRIPT_RE = re.compile(r"</script", flags=re.IGNORECASE)


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


def _sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _format_sse_event(event: str, data: Mapping[str, Any]) -> bytes:
    serialized = json.dumps(data, ensure_ascii=False, separators=(",", ":"))
    return f"event: {event}\ndata: {serialized}\n\n".encode("utf-8")


def _write_text_atomic(path: Path, content: str) -> None:
    """Atomically write UTF-8 text via same-directory temp file + `os.replace`."""
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(
        dir=str(path.parent),
        prefix=f".{path.name}.",
        suffix=".tmp",
    )
    tmp_path = Path(tmp_name)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            fh.write(content)
        os.chmod(tmp_path, 0o644)
        os.replace(tmp_path, path)
    except Exception:
        try:
            tmp_path.unlink(missing_ok=True)
        except OSError:
            pass
        raise


def build_standalone_studio_html(
    index_html: str,
    bundle: Mapping[str, Any],
    *,
    kernel_js: Optional[str] = None,
) -> str:
    """Inject optional `probe-manifold-kernel.js` and `window.__PROBE_STUDIO_INLINE_DATA__`
    into `ui-suite/index.html` safely and idempotently for offline `file://` standalone use."""
    serialized = json.dumps(bundle, ensure_ascii=False).replace("</", "<\\/")
    cleaned = _EXISTING_INLINE_KERNEL_RE.sub("", index_html)
    cleaned = _EXISTING_INLINE_DATA_RE.sub("", cleaned, count=1)

    kernel_block = ""
    if kernel_js and kernel_js.strip():
        safe_kernel = _CLOSE_SCRIPT_RE.sub("<\\\\/script", kernel_js.rstrip())
        kernel_block = f'<script data-probe-inline-kernel="true">\n{safe_kernel}\n</script>'
        if _EXTERNAL_KERNEL_SCRIPT_RE.search(cleaned):
            cleaned = _EXTERNAL_KERNEL_SCRIPT_RE.sub(lambda _m: kernel_block, cleaned, count=1)
            kernel_block = ""

    match = _INLINE_SCRIPT_OPEN_RE.search(cleaned)
    if match:
        prefix_kernel = f"{kernel_block}\n" if kernel_block else ""
        return (
            cleaned[: match.start()]
            + prefix_kernel
            + cleaned[match.start() : match.end()]
            + f"\nwindow.__PROBE_STUDIO_INLINE_DATA__ = {serialized};"
            + cleaned[match.end() :]
        )

    prefix_kernel = f"{kernel_block}\n" if kernel_block else ""
    return (
        prefix_kernel
        + f"<script>\nwindow.__PROBE_STUDIO_INLINE_DATA__ = {serialized};\n</script>\n"
        + cleaned
    )


def handle_probe_http_request(
    method: str,
    raw_url: str,
    body_bytes: bytes = b"",
    *,
    read_only: bool = False,
    registry_override: Optional[Dict[str, Dict[str, Any]]] = None,
    snapshot_cache: Optional[Dict[str, Tuple[str, Dict[str, Any]]]] = None,
    cache_stats: Optional[Dict[str, int]] = None,
) -> Tuple[int, Dict[str, Any]]:
    """Pure deterministic JSON HTTP router for unit testing and `ThreadingHTTPServer`."""
    parsed = urlparse(raw_url)
    path = parsed.path.rstrip("/") or "/"
    query = parse_qs(parsed.query)

    if method == "OPTIONS":
        return 204, {"ok": True}

    if method == "GET" and path == "/api/probe/health":
        return 200, {
            "ok": True,
            "plugin_id": PROBE_PLUGIN_ID,
            "read_only": read_only,
        }

    if method == "GET" and path == "/api/probe/summary":
        sites_map = (
            dict(registry_override)
            if registry_override is not None
            else dict(load_registry(include_legacy=True).get("sites", {}))
        )
        summary_sites: Dict[str, Any] = {}
        for sname, sinfo in sites_map.items():
            raw_path = sinfo["manifest"] if isinstance(sinfo, Mapping) else str(sinfo)
            mpath = Path(raw_path).expanduser().resolve()
            if not mpath.exists():
                continue
            rev_sha = _compute_site_revision_sha256(mpath)
            site_snap = snapshot_cache[sname][1] if (snapshot_cache and sname in snapshot_cache and snapshot_cache[sname][0] == rev_sha) else None
            if site_snap is None:
                raw_data = load_site_manifest(mpath)
                nodes = raw_data.get("nodes") or []
                summary_sites[sname] = {
                    "key": sname,
                    "title": raw_data.get("title") or sname,
                    "completion": raw_data.get("completion"),
                    "revision_sha256": rev_sha,
                    "attention": {"counts": {"blocked": 0, "stale": 0, "in_progress": 0, "frontier": 0, "total": 0}},
                    "node_count": len(nodes) if isinstance(nodes, list) else len(raw_data.get("locals") or {}),
                    "default_view": raw_data.get("default_view"),
                }
            else:
                nodes = site_snap.get("nodes") or []
                summary_sites[sname] = {
                    "key": sname,
                    "title": site_snap.get("description") or sname,
                    "completion": (site_snap.get("summary") or {}).get("completion"),
                    "revision_sha256": rev_sha,
                    "attention": {"counts": (site_snap.get("attention") or {}).get("counts", {})},
                    "node_count": len(nodes) if isinstance(nodes, list) else len(site_snap.get("locals") or {}),
                    "default_view": site_snap.get("current_section") or site_snap.get("current_local"),
                }
        return 200, {"ok": True, "plugin_id": PROBE_PLUGIN_ID, "sites": summary_sites}

    if method == "GET" and path == "/api/probe/node-detail":
        sname = query.get("site", [None])[0]
        nid = query.get("id", [None])[0]
        if not sname or not nid:
            return 400, {"ok": False, "code": "missing_params", "message": "Required query params: site, id"}
        sites_map = (
            dict(registry_override)
            if registry_override is not None
            else dict(load_registry(include_legacy=True).get("sites", {}))
        )
        sinfo = sites_map.get(sname)
        if sinfo is None:
            return 404, {"ok": False, "code": "site_not_found", "message": f"Unknown site: {sname}"}
        raw_path = sinfo["manifest"] if isinstance(sinfo, Mapping) else str(sinfo)
        mpath = Path(raw_path).expanduser().resolve()
        raw_data = load_site_manifest(mpath)
        node_obj = next((n for n in (raw_data.get("nodes") or []) if isinstance(n, Mapping) and str(n.get("id")) == nid), None)
        if node_obj is None:
            return 404, {"ok": False, "code": "node_not_found", "message": f"Node {nid} not found in {sname}"}
        refs = []
        for r in node_obj.get("references") or node_obj.get("deliverable") or []:
            r_str = str(r)
            r_path = (mpath.parent / r_str).resolve() if not Path(r_str).is_absolute() else Path(r_str)
            refs.append({"path": r_str, "exists": r_path.exists()})
        return 200, {
            "ok": True,
            "site": sname,
            "id": nid,
            "node": dict(node_obj),
            "references_meta": refs,
        }

    if method == "GET" and path == "/api/probe/search":
        kw = (query.get("q", [""])[0] or "").strip().lower()
        site_filter = query.get("site", [None])[0]
        if not kw:
            return 200, {"ok": True, "results": []}
        sites_map = (
            dict(registry_override)
            if registry_override is not None
            else dict(load_registry(include_legacy=True).get("sites", {}))
        )
        results: list[Dict[str, Any]] = []
        for sname, sinfo in sites_map.items():
            if site_filter and sname != site_filter:
                continue
            raw_path = sinfo["manifest"] if isinstance(sinfo, Mapping) else str(sinfo)
            mpath = Path(raw_path).expanduser().resolve()
            if not mpath.exists():
                continue
            raw_data = load_site_manifest(mpath)
            for node in raw_data.get("nodes") or []:
                if not isinstance(node, Mapping):
                    continue
                nid = str(node.get("id") or "")
                title = str(node.get("title") or "")
                status = str(node.get("status") or "")
                match_field = None
                snippet = ""
                if kw in nid.lower():
                    match_field, snippet = "id", nid
                elif kw in title.lower():
                    match_field, snippet = "title", title
                else:
                    for ref in node.get("references") or []:
                        if kw in str(ref).lower():
                            match_field, snippet = "reference", str(ref)
                            break
                if match_field:
                    results.append({
                        "site": sname,
                        "id": nid,
                        "title": title,
                        "status": status,
                        "match_field": match_field,
                        "snippet": snippet,
                    })
                    if len(results) >= 30:
                        return 200, {"ok": True, "results": results}
        return 200, {"ok": True, "results": results}

    if method == "GET" and path == "/api/probe/snapshot":
        site_filter = query.get("site", [None])[0]
        since_sha = query.get("since", [None])[0]
        if site_filter and since_sha:
            sites_map = (
                dict(registry_override)
                if registry_override is not None
                else dict(load_registry(include_legacy=True).get("sites", {}))
            )
            sinfo = sites_map.get(site_filter)
            if sinfo is not None:
                raw_path = sinfo["manifest"] if isinstance(sinfo, Mapping) else str(sinfo)
                mpath = Path(raw_path).expanduser().resolve()
                if mpath.exists() and _compute_site_revision_sha256(mpath) == since_sha:
                    return 200, {"ok": True, "unchanged": True, "site": site_filter, "revision_sha256": since_sha}
        spec = build_probe_plugin_spec(registry_override=registry_override)
        from omb_plugins.core.plugin_functor import derive_ui_surface_manifest

        manifest = derive_ui_surface_manifest(spec)
        if snapshot_cache is None:
            snap = spec.ui_snapshot_builder(site_filter)
            if isinstance(snap, PluginFailure):
                return 400, {"ok": False, **snap.to_dict()}
        else:
            sites_map = (
                dict(registry_override)
                if registry_override is not None
                else dict(load_registry(include_legacy=True).get("sites", {}))
            )
            assembled: Dict[str, Any] = {}
            site_errors: Dict[str, Dict[str, Any]] = {}
            for sname, sinfo in sites_map.items():
                if site_filter and sname != site_filter:
                    continue
                raw_path = sinfo["manifest"] if isinstance(sinfo, Mapping) else str(sinfo)
                mpath = Path(raw_path).expanduser().resolve()
                if not mpath.exists():
                    continue
                rev_sha = _compute_site_revision_sha256(mpath)
                cached = snapshot_cache.get(sname)
                if cached is not None and cached[0] == rev_sha:
                    if cache_stats is not None:
                        cache_stats["hits"] = cache_stats.get("hits", 0) + 1
                    assembled[sname] = cached[1]
                    continue
                if cache_stats is not None:
                    cache_stats["misses"] = cache_stats.get("misses", 0) + 1
                single = spec.ui_snapshot_builder(sname)
                if isinstance(single, PluginFailure):
                    if site_filter is not None:
                        return 400, {"ok": False, **single.to_dict()}
                    site_errors[sname] = single.to_dict()
                    continue
                site_snap = single.get("sites", {}).get(sname)
                if site_snap is not None:
                    actual_sha = str(site_snap.get("revision_sha256") or rev_sha)
                    snapshot_cache[sname] = (actual_sha, site_snap)
                    assembled[sname] = site_snap
            snap = {
                "format": "omb.plugin.probe.ui-snapshot.v1",
                "plugin_id": PROBE_PLUGIN_ID,
                "sites": assembled,
            }
            if site_errors:
                snap["site_errors"] = site_errors

        return 200, {
            "ok": True,
            "read_only": read_only,
            "surface": {
                "format": manifest.format,
                "plugin_id": manifest.plugin_id,
                "version": manifest.version,
                "rail_id": manifest.rail_id,
                "title": manifest.title,
                "icon": manifest.icon,
                "context_format": manifest.context_format,
                "observe_operations": list(manifest.observe_operations),
                "mutate_operations": [] if read_only else list(manifest.mutate_operations),
                "tabs": list(manifest.tabs),
            },
            "snapshot": snap,
        }

    if method != "POST":
        return 404, {"ok": False, "code": "not_found", "message": f"Unsupported route: {method} {path}"}

    try:
        payload: Mapping[str, Any] = json.loads(body_bytes.decode("utf-8")) if body_bytes else {}
    except Exception as exc:
        return 400, {"ok": False, "code": "invalid_json", "message": str(exc)}

    if path == "/api/probe/geometry":
        op = str(payload.get("op") or "check")
        if op not in ("check", "show", "decompose", "path"):
            return 400, {"ok": False, "code": "unsupported_geometry_op", "message": f"Unsupported op: {op}"}
        try:
            reg = registry_override if registry_override is not None else None
            mpath = _resolve_site_path(payload, registry_override=reg)
            cmd_payload: Dict[str, Any] = {"command": f"probe.geometry.{op}"}
            for k in ("target", "node", "morphism", "square", "operator", "from_node", "to_node", "depth"):
                if k in payload and payload[k] is not None:
                    cmd_payload[k] = payload[k]
            out = dispatch_command(mpath, cmd_payload, read_only=True)
            return 200, {
                "ok": True,
                "revision_sha256": _compute_site_revision_sha256(mpath),
                "data": out,
            }
        except Exception as exc:
            code = getattr(exc, "code", "geometry_error")
            return 400, {"ok": False, "code": code, "message": str(exc)}

    if path == "/api/probe/progress":
        spec = build_probe_plugin_spec(registry_override=registry_override)
        table = derive_agent_tools(spec, read_only=read_only)
        res = table.invoke("probe_progress_record", dict(payload))
        if res.get("ok"):
            return 200, res
        cat = res.get("category")
        if cat == FailureCategory.AUTHORITY_DECLINED.value:
            status_code = 403
        elif cat == FailureCategory.STALENESS_CONFLICT.value:
            status_code = 409
        else:
            status_code = 400
        return status_code, res

    return 404, {"ok": False, "code": "not_found", "message": f"Unknown route: {path}"}


class _DaemonThreadingHTTPServer(ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = True


class ProbeDaemonServer:
    """Manageable loopback HTTP + SSE hot-reload server for OpenMausBot & Topological Studio."""

    def __init__(
        self,
        host: str = "127.0.0.1",
        port: int = DEFAULT_PROBE_DAEMON_PORT,
        *,
        read_only: bool = False,
        registry_override: Optional[Dict[str, Dict[str, Any]]] = None,
        ui_suite_dir: Optional[Path] = None,
        poll_interval: float = DEFAULT_POLL_INTERVAL,
        auto_bundle: bool = False,
        keepalive_interval: float = DEFAULT_KEEPALIVE_INTERVAL,
    ) -> None:
        self.read_only = read_only
        self.registry_override = registry_override
        self.ui_suite_dir = (
            Path(ui_suite_dir).expanduser().resolve()
            if ui_suite_dir is not None
            else DEFAULT_UI_SUITE_DIR.resolve()
        )
        self.poll_interval = max(0.01, float(poll_interval))
        self.auto_bundle = bool(auto_bundle)
        self.keepalive_interval = max(0.02, float(keepalive_interval))

        self._state_lock = threading.Lock()
        self._poll_lock = threading.Lock()
        self._cache_lock = threading.Lock()
        self._stop_event = threading.Event()
        self._wake_event = threading.Event()
        self._serving_event = threading.Event()
        self._serving_thread_id: Optional[int] = None
        self._closed = False

        # Dual-stage `stat(st_mtime_ns, st_size)` zero-I/O shutter (`docs/14` §4.3)
        self._stat_shutter: Dict[Path, Optional[Tuple[int, int]]] = {}
        self._site_watch_paths: Dict[str, Tuple[Path, ...]] = {}
        self.stat_shutter_hits: int = 0
        self.stat_shutter_misses: int = 0

        # Incremental `(site, revision_sha256)` single-site snapshot cache (`docs/14` §4.3)
        self._site_snapshot_cache: Dict[str, Tuple[str, Dict[str, Any]]] = {}
        self._snapshot_cache_stats: Dict[str, int] = {"hits": 0, "misses": 0}
        self._last_http_activity: float = time.monotonic()
        self._idle_backoff_sec: float = self.poll_interval
        self._bundle_dirty: bool = False
        self._bundle_dirty_since: float = 0.0

        self._sse_clients: Set[queue.Queue[Optional[bytes]]] = set()
        self._ui_sha256: Optional[str] = None
        self._site_revisions: Dict[str, str] = self._scan_site_revisions(previous={})
        self._ui_sha256 = self._scan_ui_sha256()

        outer = self

        class _Handler(BaseHTTPRequestHandler):
            def _send_cors_headers(self) -> None:
                self.send_header("Access-Control-Allow-Origin", "*")
                self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
                self.send_header(
                    "Access-Control-Allow-Headers",
                    "Content-Type, Accept, Cache-Control, Last-Event-ID",
                )

            def _send_bytes(
                self,
                status: int,
                body: bytes,
                content_type: str,
                *,
                no_store: bool = True,
                etag: Optional[str] = None,
            ) -> None:
                if etag and status == 200:
                    inm = self.headers.get("If-None-Match", "").strip()
                    if inm == etag or inm == "*":
                        self.send_response(304)
                        self.send_header("ETag", etag)
                        self.send_header("Cache-Control", "no-cache" if no_store else "public, max-age=0")
                        self._send_cors_headers()
                        self.end_headers()
                        return

                accept_enc = self.headers.get("Accept-Encoding", "")
                use_gzip = "gzip" in accept_enc.lower() and len(body) >= 512
                out_body = gzip.compress(body, compresslevel=5) if use_gzip else body

                self.send_response(status)
                self.send_header("Content-Type", content_type)
                self.send_header("Content-Length", str(len(out_body)))
                if use_gzip:
                    self.send_header("Content-Encoding", "gzip")
                    self.send_header("Vary", "Accept-Encoding")
                if etag:
                    self.send_header("ETag", etag)
                if no_store:
                    self.send_header("Cache-Control", "no-cache" if etag else "no-store")
                self._send_cors_headers()
                self.end_headers()
                if out_body:
                    self.wfile.write(out_body)

            def _send_json(
                self,
                status: int,
                payload: Mapping[str, Any],
                *,
                etag: Optional[str] = None,
            ) -> None:
                encoded = json.dumps(payload, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
                self._send_bytes(status, encoded, "application/json; charset=utf-8", no_store=True, etag=etag)

            def _serve_studio_html(self) -> None:
                index_path = outer.ui_suite_dir / "index.html"
                if not index_path.is_file():
                    self._send_json(
                        404,
                        {
                            "ok": False,
                            "code": "studio_html_not_found",
                            "message": f"Missing studio HTML at {index_path}",
                        },
                    )
                    return
                body = index_path.read_bytes()
                self._send_bytes(200, body, "text/html; charset=utf-8", no_store=True)

            def _serve_kernel_js(self) -> None:
                kernel_path = outer.ui_suite_dir / KERNEL_BUNDLE_FILENAME
                if not kernel_path.is_file():
                    self._send_json(
                        404,
                        {
                            "ok": False,
                            "code": "kernel_bundle_not_found",
                            "message": f"Missing shared manifold kernel IIFE at {kernel_path}",
                        },
                    )
                    return
                body = kernel_path.read_bytes()
                self._send_bytes(200, body, "application/javascript; charset=utf-8", no_store=True)

            def _serve_live_data_json(self) -> None:
                try:
                    etag = outer._compute_snapshot_etag()
                    inm = self.headers.get("If-None-Match", "").strip()
                    if etag and (inm == etag or inm == "*"):
                        self._send_bytes(200, b"", "application/json; charset=utf-8", no_store=True, etag=etag)
                        return
                    bundle = outer._export_cached_ui_bundle()
                    self._send_json(200, bundle, etag=etag)
                except Exception as exc:
                    self._send_json(500, {"ok": False, "code": "bundle_export_error", "message": str(exc)})

            def _try_serve_ui_static(self, clean_path: str) -> bool:
                rel = clean_path.lstrip("/")
                if not rel or clean_path.startswith("/api/"):
                    return False
                try:
                    candidate = (outer.ui_suite_dir / rel).resolve()
                    candidate.relative_to(outer.ui_suite_dir)
                except ValueError:
                    return False
                if not candidate.is_file():
                    return False
                guessed, _ = mimetypes.guess_type(str(candidate))
                ctype = guessed or "application/octet-stream"
                if ctype.startswith("text/") or ctype in ("application/json", "application/javascript"):
                    ctype = f"{ctype}; charset=utf-8"
                self._send_bytes(200, candidate.read_bytes(), ctype, no_store=True)
                return True

            def _serve_sse(self) -> None:
                self.close_connection = True
                self.send_response(200)
                self.send_header("Content-Type", "text/event-stream; charset=utf-8")
                self.send_header("Cache-Control", "no-cache, no-store, must-revalidate")
                self.send_header("Connection", "close")
                self.send_header("X-Accel-Buffering", "no")
                self._send_cors_headers()
                self.end_headers()

                client_q: queue.Queue[Optional[bytes]] = queue.Queue()
                with outer._state_lock:
                    if outer._stop_event.is_set():
                        return
                    outer._sse_clients.add(client_q)
                    sites_rev = dict(outer._site_revisions)
                    ui_sha = outer._ui_sha256

                hello_frame = _format_sse_event(
                    "hello",
                    {
                        "ok": True,
                        "plugin_id": PROBE_PLUGIN_ID,
                        "read_only": outer.read_only,
                        "sites": sites_rev,
                        "revisions": sites_rev,
                        "ui_sha256": ui_sha,
                        "connected_at": _utc_now_iso(),
                    },
                )
                try:
                    self.wfile.write(hello_frame)
                    self.wfile.flush()
                    while not outer._stop_event.is_set():
                        try:
                            chunk = client_q.get(timeout=outer.keepalive_interval)
                        except queue.Empty:
                            if outer._stop_event.is_set():
                                break
                            chunk = b": keepalive\n\n"
                        if chunk is None or outer._stop_event.is_set():
                            break
                        self.wfile.write(chunk)
                        self.wfile.flush()
                except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError, OSError):
                    return
                finally:
                    with outer._state_lock:
                        outer._sse_clients.discard(client_q)

            def do_OPTIONS(self) -> None:  # noqa: N802
                self.send_response(204)
                self.send_header("Content-Length", "0")
                self._send_cors_headers()
                self.end_headers()

            def do_GET(self) -> None:  # noqa: N802
                outer.mark_http_activity()
                parsed = urlparse(self.path)
                clean_path = parsed.path.rstrip("/") or "/"
                if clean_path in ("/", "/studio", "/index.html"):
                    self._serve_studio_html()
                    return
                if clean_path == f"/{KERNEL_BUNDLE_FILENAME}":
                    self._serve_kernel_js()
                    return
                if clean_path == "/live-data.json":
                    self._serve_live_data_json()
                    return
                if clean_path == "/api/probe/events":
                    self._serve_sse()
                    return
                if not clean_path.startswith("/api/") and self._try_serve_ui_static(clean_path):
                    return
                etag = outer._compute_snapshot_etag() if clean_path == "/api/probe/snapshot" else None
                if etag:
                    inm = self.headers.get("If-None-Match", "").strip()
                    if inm == etag or inm == "*":
                        self._send_bytes(200, b"", "application/json; charset=utf-8", no_store=True, etag=etag)
                        return
                with outer._cache_lock:
                    status, resp = handle_probe_http_request(
                        "GET",
                        self.path,
                        b"",
                        read_only=outer.read_only,
                        registry_override=outer.registry_override,
                        snapshot_cache=outer._site_snapshot_cache,
                        cache_stats=outer._snapshot_cache_stats,
                    )
                self._send_json(status, resp, etag=etag if status == 200 else None)

            def do_POST(self) -> None:  # noqa: N802
                outer.mark_http_activity()
                length = int(self.headers.get("Content-Length") or "0")
                raw_body = self.rfile.read(length) if length > 0 else b""
                status, resp = handle_probe_http_request(
                    "POST",
                    self.path,
                    raw_body,
                    read_only=outer.read_only,
                    registry_override=outer.registry_override,
                )
                self._send_json(status, resp)
                parsed_path = urlparse(self.path).path.rstrip("/") or "/"
                if status == 200 and parsed_path == "/api/probe/progress":
                    outer._wake_event.set()

            def log_message(self, format: str, *args: Any) -> None:  # noqa: A002
                return

        self._httpd = _DaemonThreadingHTTPServer((host, port), _Handler)
        self._watcher_thread = threading.Thread(
            target=self._watch_loop,
            name="probe-daemon-hot-watcher",
            daemon=True,
        )
        self._watcher_thread.start()

    @property
    def snapshot_cache_hits(self) -> int:
        with self._cache_lock:
            return int(self._snapshot_cache_stats.get("hits", 0))

    def mark_http_activity(self) -> None:
        was_idle = (time.monotonic() - self._last_http_activity) > ACTIVE_HTTP_WINDOW_SEC
        self._last_http_activity = time.monotonic()
        self._idle_backoff_sec = self.poll_interval
        if was_idle:
            self._wake_event.set()

    def current_poll_interval(self) -> float:
        with self._state_lock:
            has_sse = bool(self._sse_clients)
        if has_sse or (time.monotonic() - self._last_http_activity) <= ACTIVE_HTTP_WINDOW_SEC:
            self._idle_backoff_sec = self.poll_interval
            return self.poll_interval
        self._idle_backoff_sec = min(IDLE_POLL_INTERVAL_MAX, max(self.poll_interval, self._idle_backoff_sec * 2.0))
        return self._idle_backoff_sec

    def _compute_snapshot_etag(self) -> Optional[str]:
        with self._state_lock:
            revs = sorted(self._site_revisions.items())
        if not revs:
            return None
        joined = "|".join(f"{k}:{v}" for k, v in revs)
        digest = hashlib.sha256(joined.encode("utf-8")).hexdigest()[:16]
        return f'"probe-{digest}"'

    @property
    def snapshot_cache_misses(self) -> int:
        with self._cache_lock:
            return int(self._snapshot_cache_stats.get("misses", 0))

    def _list_registered_sites(self) -> Dict[str, Any]:
        if self.registry_override is not None:
            return dict(self.registry_override)
        return dict(load_registry(include_legacy=True).get("sites", {}))

    def _get_or_build_site_snapshot(self, sname: str, rev_sha: str) -> Optional[Dict[str, Any]]:
        """Lookup `(sname, rev_sha)` in single-site incremental cache, building on miss."""
        with self._cache_lock:
            cached = self._site_snapshot_cache.get(sname)
            if cached is not None and cached[0] == rev_sha:
                self._snapshot_cache_stats["hits"] = self._snapshot_cache_stats.get("hits", 0) + 1
                return copy.deepcopy(cached[1])
            self._snapshot_cache_stats["misses"] = self._snapshot_cache_stats.get("misses", 0) + 1

        spec = build_probe_plugin_spec(registry_override=self.registry_override)
        snap = spec.ui_snapshot_builder(sname)
        if isinstance(snap, PluginFailure):
            return None
        site_snap = snap.get("sites", {}).get(sname)
        if site_snap is None:
            return None
        actual_sha = str(site_snap.get("revision_sha256") or rev_sha)
        with self._cache_lock:
            self._site_snapshot_cache[sname] = (actual_sha, copy.deepcopy(site_snap))
        return site_snap

    def _export_cached_ui_bundle(
        self,
        *,
        site_revisions: Optional[Mapping[str, str]] = None,
    ) -> Dict[str, Any]:
        with self._cache_lock:
            return export_ui_bundle_data(
                registry_override=self.registry_override,
                snapshot_cache=self._site_snapshot_cache,
                site_revisions=site_revisions,
            )

    def _scan_site_revisions(self, *, previous: Mapping[str, str]) -> Dict[str, str]:
        revisions: Dict[str, str] = {}
        try:
            sites_map = self._list_registered_sites()
        except Exception:
            return dict(previous)

        for sname, sinfo in sites_map.items():
            raw_path = sinfo["manifest"] if isinstance(sinfo, Mapping) else str(sinfo)
            mpath = Path(raw_path).expanduser().resolve()
            m_stat = _file_stat_pair(mpath)
            if m_stat is None:
                continue
            if m_stat[1] == 0:
                if sname in previous:
                    revisions[sname] = previous[sname]
                continue

            watched_paths = self._site_watch_paths.get(sname)
            if watched_paths and sname in previous:
                shutter_unchanged = True
                for wpath in watched_paths:
                    cur_pair = m_stat if wpath == mpath else _file_stat_pair(wpath)
                    if cur_pair != self._stat_shutter.get(wpath, (-1, -1)):
                        shutter_unchanged = False
                        break
                if shutter_unchanged:
                    self.stat_shutter_hits += 1
                    revisions[sname] = previous[sname]
                    continue

            self.stat_shutter_misses += 1
            try:
                raw_data = load_site_manifest(mpath)
                watched = [p for _, p in _resolve_site_watched_files(mpath, raw_data=raw_data)]
                self._site_watch_paths[sname] = tuple(watched)
                for wpath in watched:
                    self._stat_shutter[wpath] = _file_stat_pair(wpath)
                revisions[sname] = _compute_site_revision_sha256(mpath, raw_data=raw_data)
            except Exception:
                if sname in previous:
                    revisions[sname] = previous[sname]
        return revisions

    def _scan_ui_sha256(self) -> Optional[str]:
        index_path = self.ui_suite_dir / "index.html"
        kernel_path = self.ui_suite_dir / KERNEL_BUNDLE_FILENAME
        idx_stat = _file_stat_pair(index_path)
        if idx_stat is None:
            return None
        if idx_stat[1] == 0:
            return self._ui_sha256

        ker_stat = _file_stat_pair(kernel_path)
        if (
            self._ui_sha256 is not None
            and idx_stat == self._stat_shutter.get(index_path, (-1, -1))
            and ker_stat == self._stat_shutter.get(kernel_path, (-1, -1))
        ):
            return self._ui_sha256

        try:
            raw = index_path.read_bytes()
            if not raw:
                return self._ui_sha256
            idx_sha = _sha256_bytes(raw)
            ker_bytes = kernel_path.read_bytes() if ker_stat is not None and ker_stat[1] > 0 else b""
            self._stat_shutter[index_path] = idx_stat
            self._stat_shutter[kernel_path] = ker_stat
            if ker_bytes:
                ker_sha = _sha256_bytes(ker_bytes)
                return hashlib.sha256(f"{idx_sha}:{ker_sha}".encode("utf-8")).hexdigest()
            return idx_sha
        except OSError:
            return self._ui_sha256

    def _read_optional_kernel_js(self) -> Optional[str]:
        kernel_path = self.ui_suite_dir / KERNEL_BUNDLE_FILENAME
        if not kernel_path.is_file():
            return None
        try:
            text = kernel_path.read_text(encoding="utf-8")
            return text if text.strip() else None
        except OSError:
            return None

    def _broadcast_sse(self, frame: bytes) -> None:
        with self._state_lock:
            clients = list(self._sse_clients)
        for client_q in clients:
            try:
                client_q.put_nowait(frame)
            except Exception:
                pass

    def _rebuild_ui_bundle_files(
        self,
        *,
        bundle: Optional[Mapping[str, Any]] = None,
        site_revisions: Optional[Mapping[str, str]] = None,
    ) -> Dict[str, Any]:
        resolved_bundle = (
            dict(bundle)
            if bundle is not None
            else self._export_cached_ui_bundle(site_revisions=site_revisions)
        )
        live_json_path = self.ui_suite_dir / "live-data.json"
        _write_text_atomic(live_json_path, json.dumps(resolved_bundle, ensure_ascii=False, separators=(",", ":")))
        index_path = self.ui_suite_dir / "index.html"
        studio_path = self.ui_suite_dir / "Probe-Topological-Studio.html"
        if index_path.is_file():
            index_text = index_path.read_text(encoding="utf-8")
            if index_text.strip():
                studio_html = build_standalone_studio_html(
                    index_text,
                    resolved_bundle,
                    kernel_js=self._read_optional_kernel_js(),
                )
                _write_text_atomic(studio_path, studio_html)
        return resolved_bundle

    def poll_once(self) -> Dict[str, Any]:
        """Check registered sites & `ui-suite/` once; broadcast any changes via SSE."""
        with self._poll_lock:
            if self._stop_event.is_set():
                return {"changed_sites": [], "ui_changed": False}

            with self._state_lock:
                prev_sites = dict(self._site_revisions)
                prev_ui_sha = self._ui_sha256

            curr_sites = self._scan_site_revisions(previous=prev_sites)
            changed_pairs = [
                (sname, sha)
                for sname, sha in curr_sites.items()
                if prev_sites.get(sname) != sha
            ]
            removed_sites = set(prev_sites.keys()) - set(curr_sites.keys())
            if removed_sites:
                with self._state_lock:
                    for gone in removed_sites:
                        self._site_revisions.pop(gone, None)
                        self._site_watch_paths.pop(gone, None)
                with self._cache_lock:
                    for gone in removed_sites:
                        self._site_snapshot_cache.pop(gone, None)

            emitted_sites: list[str] = []
            if changed_pairs:
                updated_at = _utc_now_iso()
                if self.auto_bundle:
                    try:
                        bundle = self._rebuild_ui_bundle_files(site_revisions=curr_sites)
                        sites_payload = bundle.get("snapshot", {}).get("sites", {})
                        for sname, new_sha in changed_pairs:
                            site_snap = sites_payload.get(sname)
                            if site_snap is None:
                                continue
                            with self._state_lock:
                                self._site_revisions[sname] = new_sha
                            emitted_sites.append(sname)
                            self._broadcast_sse(
                                _format_sse_event(
                                    "site_updated",
                                    {
                                        "site": sname,
                                        "revision_sha256": new_sha,
                                        "summary": site_snap.get("summary"),
                                        "attention": site_snap.get("attention"),
                                        "updated_at": updated_at,
                                    },
                                )
                            )
                    except Exception:
                        pass
                else:
                    for sname, new_sha in changed_pairs:
                        try:
                            site_snap = self._get_or_build_site_snapshot(sname, new_sha)
                            if site_snap is None:
                                continue
                            with self._state_lock:
                                self._site_revisions[sname] = new_sha
                            emitted_sites.append(sname)
                            self._broadcast_sse(
                                _format_sse_event(
                                    "site_updated",
                                    {
                                        "site": sname,
                                        "revision_sha256": new_sha,
                                        "summary": site_snap.get("summary"),
                                        "attention": site_snap.get("attention"),
                                        "updated_at": updated_at,
                                    },
                                )
                            )
                        except Exception:
                            continue

            new_ui_sha = self._scan_ui_sha256()
            ui_changed = bool(new_ui_sha is not None and new_ui_sha != prev_ui_sha)
            if ui_changed and new_ui_sha is not None:
                with self._state_lock:
                    self._ui_sha256 = new_ui_sha
                if self.auto_bundle:
                    try:
                        live_json_path = self.ui_suite_dir / "live-data.json"
                        existing_bundle: Optional[Dict[str, Any]] = None
                        if live_json_path.is_file():
                            try:
                                existing_bundle = json.loads(live_json_path.read_text(encoding="utf-8"))
                            except Exception:
                                existing_bundle = None
                        self._rebuild_ui_bundle_files(bundle=existing_bundle, site_revisions=curr_sites)
                    except Exception:
                        pass
                self._broadcast_sse(
                    _format_sse_event(
                        "ui_updated",
                        {
                            "ui_sha256": new_ui_sha,
                            "updated_at": _utc_now_iso(),
                        },
                    )
                )

            return {"changed_sites": emitted_sites, "ui_changed": ui_changed}

    def _watch_loop(self) -> None:
        while not self._stop_event.is_set():
            wait_sec = self.current_poll_interval()
            self._wake_event.wait(timeout=wait_sec)
            self._wake_event.clear()
            if self._stop_event.is_set():
                break
            self.poll_once()

    @property
    def port(self) -> int:
        return int(self._httpd.server_address[1])

    @property
    def base_url(self) -> str:
        return f"http://127.0.0.1:{self.port}"

    def serve_forever(self) -> None:
        self._serving_thread_id = threading.get_ident()
        self._serving_event.set()
        try:
            self._httpd.serve_forever(poll_interval=0.1)
        finally:
            self._serving_event.clear()
            self._serving_thread_id = None

    def shutdown(self) -> None:
        if self._closed:
            return
        self._closed = True
        self._stop_event.set()
        self._wake_event.set()

        with self._state_lock:
            clients = list(self._sse_clients)
            self._sse_clients.clear()
        for client_q in clients:
            try:
                client_q.put_nowait(None)
            except Exception:
                pass

        if self._watcher_thread.is_alive() and threading.get_ident() != self._watcher_thread.ident:
            self._watcher_thread.join(timeout=2.0)

        if self._serving_event.is_set():
            if threading.get_ident() == self._serving_thread_id:
                threading.Thread(target=self._httpd.shutdown, daemon=True).start()
                return
            self._httpd.shutdown()
        self._httpd.server_close()


def refresh_static_ui_bundle(
    output_path: Path,
    *,
    studio_html_path: Optional[Path] = None,
    index_html_path: Optional[Path] = None,
    kernel_js_path: Optional[Path] = None,
    registry_override: Optional[Dict[str, Dict[str, Any]]] = None,
    snapshot_cache: Optional[Dict[str, Tuple[str, Dict[str, Any]]]] = None,
) -> Dict[str, Any]:
    """Write fresh 4-site snapshot bundle (and optional standalone Studio HTML with inlined kernel) atomically."""
    bundle = export_ui_bundle_data(
        registry_override=registry_override,
        snapshot_cache=snapshot_cache,
    )
    _write_text_atomic(output_path, json.dumps(bundle, ensure_ascii=False))
    if studio_html_path is not None:
        resolved_index = index_html_path or (output_path.parent / "index.html")
        resolved_kernel = kernel_js_path or (resolved_index.parent / KERNEL_BUNDLE_FILENAME)
        if resolved_index.is_file():
            index_text = resolved_index.read_text(encoding="utf-8")
            kernel_text = (
                resolved_kernel.read_text(encoding="utf-8")
                if resolved_kernel.is_file()
                else None
            )
            if index_text.strip():
                _write_text_atomic(
                    studio_html_path,
                    build_standalone_studio_html(
                        index_text,
                        bundle,
                        kernel_js=kernel_text,
                    ),
                )
    return bundle
