"""Generic HTTP & SSE host daemon for arbitrary OpenMausBot plugins.

Routes (strictly domain-agnostic):
  - GET  /api/plugins
  - GET  /api/plugins/<plugin_id>/health
  - GET  /api/plugins/<plugin_id>/manifest
  - GET  /api/plugins/<plugin_id>/tools
  - POST /api/plugins/<plugin_id>/tools/<tool_name>
  - GET  /api/plugins/<plugin_id>/snapshot
  - POST /api/plugins/<plugin_id>/context
  - GET  /api/plugins/<plugin_id>/events         (Server-Sent Events)

Supports `--port 0` dynamic loopback port allocation, optional internal Bearer
token authentication, ETag/304 negotiation, and clean lifecycle shutdown.
"""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import hashlib
import hmac
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import inspect
import json
import os
from pathlib import Path
import queue
import secrets
import threading
from typing import Any, Dict, Mapping, Optional, Set, Tuple
from urllib.parse import parse_qs, unquote, urlparse

from omb_plugins.core.plugin_functor import (
    DerivedAgentToolset,
    FailureCategory,
    PluginFailure,
    derive_agent_tools,
    derive_turn_context,
    derive_ui_surface_manifest,
)
from omb_plugins.host.registry import PluginHostRegistry, RegisteredPlugin


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


def _compact_json_bytes(payload: Mapping[str, Any]) -> bytes:
    return json.dumps(payload, ensure_ascii=False, separators=(",", ":")).encode("utf-8")


def _format_sse_event(event: str, data: Mapping[str, Any]) -> bytes:
    body = json.dumps(data, ensure_ascii=False, separators=(",", ":"))
    return f"event: {event}\ndata: {body}\n\n".encode("utf-8")


def _failure_http_status(category: Optional[str]) -> int:
    if category == FailureCategory.AUTHORITY_DECLINED.value:
        return 403
    if category == FailureCategory.STALENESS_CONFLICT.value:
        return 409
    if category == FailureCategory.TRANSPORT_UNAVAILABLE.value:
        return 503
    return 400


def _invoke_snapshot_builder(entry: RegisteredPlugin, query: Mapping[str, list[str]]) -> Any:
    """Call `spec.ui_snapshot_builder` supporting both legacy `Optional[str]` and dict queries."""
    assert entry.spec is not None
    builder = entry.spec.ui_snapshot_builder
    flat_query: Dict[str, str] = {k: vals[0] for k, vals in query.items() if vals}

    try:
        params = list(inspect.signature(builder).parameters.values())
    except (TypeError, ValueError):
        params = []

    if not params:
        return builder()  # type: ignore[call-arg]

    first = params[0]
    ann = str(first.annotation)
    if "Mapping" in ann or "dict" in ann or "Dict" in ann:
        return builder(flat_query)  # type: ignore[arg-type]

    # Legacy single-filter convention: pass explicit `scope`/`site`/`filter` or None
    selector = flat_query.get("scope") or flat_query.get("site") or flat_query.get("filter")
    return builder(selector)


class GenericPluginHttpRouter:
    """Pure deterministic JSON HTTP router over a `PluginHostRegistry`."""

    def __init__(
        self,
        registry: PluginHostRegistry,
        *,
        read_only: bool = False,
        bearer_token: Optional[str] = None,
    ) -> None:
        self._registry = registry
        self._read_only = bool(read_only)
        self._bearer_token = bearer_token
        self._toolset_cache: Dict[str, DerivedAgentToolset] = {}

    @property
    def read_only(self) -> bool:
        return self._read_only

    @property
    def bearer_token(self) -> Optional[str]:
        return self._bearer_token

    def check_auth(self, headers: Optional[Mapping[str, str]]) -> bool:
        if not self._bearer_token:
            return True
        if not headers:
            return False
        auth_value = ""
        for k, v in headers.items():
            if k.lower() == "authorization":
                auth_value = v
                break
        if not auth_value.startswith("Bearer "):
            return False
        supplied = auth_value[7:].strip()
        return hmac.compare_digest(supplied, self._bearer_token)

    def _get_toolset(self, entry: RegisteredPlugin) -> DerivedAgentToolset:
        assert entry.spec is not None
        cached = self._toolset_cache.get(entry.plugin_id)
        if cached is not None:
            return cached
        built = derive_agent_tools(entry.spec, read_only=self._read_only)
        self._toolset_cache[entry.plugin_id] = built
        return built

    def handle_request(
        self,
        method: str,
        raw_url: str,
        body_bytes: bytes = b"",
        *,
        headers: Optional[Mapping[str, str]] = None,
    ) -> Tuple[int, Dict[str, Any]]:
        upper_method = method.upper()
        if upper_method == "OPTIONS":
            return 204, {"ok": True}

        if not self.check_auth(headers):
            return 401, {
                "ok": False,
                "code": "unauthorized",
                "message": "Missing or invalid Bearer token.",
            }

        parsed = urlparse(raw_url)
        clean_path = parsed.path.rstrip("/") or "/"
        query = parse_qs(parsed.query)

        if upper_method == "GET" and clean_path == "/api/plugins":
            items = []
            for entry in self._registry.list_entries():
                items.append(
                    {
                        "plugin_id": entry.plugin_id,
                        "version": entry.manifest.get("version"),
                        "title": entry.manifest.get("title"),
                        "route_prefix": entry.manifest.get("route_prefix"),
                        "executable": entry.spec is not None,
                        "traits": dict(entry.traits),
                    }
                )
            return 200, {"ok": True, "read_only": self._read_only, "plugins": items}

        prefix = "/api/plugins/"
        if not clean_path.startswith(prefix):
            return 404, {"ok": False, "code": "not_found", "message": f"Unknown route: {clean_path}"}

        rest = clean_path[len(prefix) :]
        parts = [unquote(seg) for seg in rest.split("/") if seg]
        if len(parts) < 2:
            return 404, {"ok": False, "code": "not_found", "message": f"Incomplete plugin route: {clean_path}"}

        plugin_id = parts[0]
        action = parts[1]
        entry = self._registry.get(plugin_id)
        if entry is None:
            return 404, {
                "ok": False,
                "code": "plugin_not_found",
                "message": f"Unknown plugin: {plugin_id!r}",
            }

        if upper_method == "GET" and action == "health" and len(parts) == 2:
            return 200, {
                "ok": True,
                "plugin_id": entry.plugin_id,
                "version": entry.manifest.get("version"),
                "read_only": self._read_only,
                "executable": entry.spec is not None,
            }

        if upper_method == "GET" and action == "manifest" and len(parts) == 2:
            return 200, {"ok": True, "manifest": entry.manifest}

        if upper_method == "GET" and action == "tools" and len(parts) == 2:
            if entry.spec is not None:
                tools = self._get_toolset(entry).list_tools()
            else:
                tools = list((entry.manifest.get("mcp") or {}).get("tools") or [])
            return 200, {"ok": True, "plugin_id": entry.plugin_id, "read_only": self._read_only, "tools": tools}

        if upper_method == "GET" and action == "snapshot" and len(parts) == 2:
            if entry.spec is None:
                return 501, {
                    "ok": False,
                    "code": "plugin_not_executable",
                    "message": f"Plugin {plugin_id!r} was loaded as manifest-only without a runtime spec.",
                }
            surface = derive_ui_surface_manifest(entry.spec)
            snap = _invoke_snapshot_builder(entry, query)
            if isinstance(snap, PluginFailure):
                return _failure_http_status(snap.category.value), snap.to_dict()
            return 200, {
                "ok": True,
                "plugin_id": entry.plugin_id,
                "read_only": self._read_only,
                "surface": {
                    "format": surface.format,
                    "plugin_id": surface.plugin_id,
                    "version": surface.version,
                    "rail_id": surface.rail_id,
                    "title": surface.title,
                    "icon": surface.icon,
                    "context_format": surface.context_format,
                    "observe_operations": list(surface.observe_operations),
                    "mutate_operations": [] if self._read_only else list(surface.mutate_operations),
                    "tabs": [dict(t) for t in surface.tabs],
                },
                "snapshot": snap,
            }

        if upper_method != "POST":
            return 404, {"ok": False, "code": "not_found", "message": f"Unsupported route: {upper_method} {clean_path}"}

        try:
            payload: Any = json.loads(body_bytes.decode("utf-8")) if body_bytes else {}
        except Exception as exc:
            return 400, {"ok": False, "code": "invalid_json", "message": str(exc)}

        if not isinstance(payload, Mapping):
            return 400, {"ok": False, "code": "invalid_payload", "message": "Request body must be a JSON object."}

        if entry.spec is None:
            return 501, {
                "ok": False,
                "code": "plugin_not_executable",
                "message": f"Plugin {plugin_id!r} has no bound executable spec.",
            }

        if action == "tools" and len(parts) == 3:
            tool_name = parts[2]
            outcome = self._get_toolset(entry).invoke(tool_name, payload)
            if outcome.get("ok"):
                return 200, outcome
            return _failure_http_status(outcome.get("category")), outcome

        if action == "context" and len(parts) == 2:
            ctx_req = dict(payload)
            ctx_req.setdefault("format", entry.spec.context_format)
            env = derive_turn_context(entry.spec, ctx_req)
            if isinstance(env, PluginFailure):
                return _failure_http_status(env.category.value), env.to_dict()
            return 200, {
                "ok": True,
                "format": env.format,
                "plugin_id": env.plugin_id,
                "unchanged": env.unchanged,
                "revision_sha256": env.revision_sha256,
                "target_key": env.target_key,
                "prompt_block": env.prompt_block,
                "metadata": env.metadata,
                "traits": dict(entry.traits),
            }

        return 404, {"ok": False, "code": "not_found", "message": f"Unknown plugin route: {clean_path}"}


class _HostThreadingHTTPServer(ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = True


class GenericPluginHttpDaemon:
    """Loopback HTTP + SSE daemon hosting all plugins in a `PluginHostRegistry`."""

    def __init__(
        self,
        registry: PluginHostRegistry,
        *,
        host: str = "127.0.0.1",
        port: int = 0,
        read_only: bool = False,
        bearer_token: Optional[str] = None,
        require_auth: bool = False,
        keepalive_interval: float = 15.0,
        cors_allow_origin: Optional[str] = None,
    ) -> None:
        resolved_token = bearer_token
        if require_auth and not resolved_token:
            resolved_token = secrets.token_urlsafe(24)

        self.registry = registry
        self.router = GenericPluginHttpRouter(
            registry,
            read_only=read_only,
            bearer_token=resolved_token,
        )
        self.keepalive_interval = max(0.05, float(keepalive_interval))
        self.cors_allow_origin = cors_allow_origin

        self._lock = threading.Lock()
        self._stop_event = threading.Event()
        self._serving_event = threading.Event()
        self._serving_thread_id: Optional[int] = None
        self._closed = False
        self._sse_clients: Dict[str, Set[queue.Queue[Optional[bytes]]]] = {}

        outer = self

        class _Handler(BaseHTTPRequestHandler):
            def _send_common_headers(self) -> None:
                if outer.cors_allow_origin:
                    self.send_header("Access-Control-Allow-Origin", outer.cors_allow_origin)
                    self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
                    self.send_header(
                        "Access-Control-Allow-Headers",
                        "Authorization, Content-Type, Accept, If-None-Match, Last-Event-ID",
                    )

            def _send_json(self, status: int, payload: Mapping[str, Any], *, enable_etag: bool = False) -> None:
                body = _compact_json_bytes(payload)
                etag = f'"{hashlib.sha256(body).hexdigest()[:24]}"' if enable_etag else None
                if enable_etag and status == 200 and self.headers.get("If-None-Match") == etag:
                    self.send_response(304)
                    self.send_header("ETag", etag)
                    self.send_header("Cache-Control", "no-cache")
                    self._send_common_headers()
                    self.end_headers()
                    return
                self.send_response(status)
                self.send_header("Content-Type", "application/json; charset=utf-8")
                self.send_header("Content-Length", str(len(body)))
                if etag is not None:
                    self.send_header("ETag", etag)
                    self.send_header("Cache-Control", "no-cache")
                else:
                    self.send_header("Cache-Control", "no-store")
                self._send_common_headers()
                self.end_headers()
                if body:
                    self.wfile.write(body)

            def _serve_sse(self, plugin_id: str) -> None:
                if not outer.router.check_auth(self.headers):
                    self._send_json(
                        401,
                        {"ok": False, "code": "unauthorized", "message": "Missing or invalid Bearer token."},
                    )
                    return
                entry = outer.registry.get(plugin_id)
                if entry is None:
                    self._send_json(
                        404,
                        {"ok": False, "code": "plugin_not_found", "message": f"Unknown plugin: {plugin_id!r}"},
                    )
                    return

                self.close_connection = True
                self.send_response(200)
                self.send_header("Content-Type", "text/event-stream; charset=utf-8")
                self.send_header("Cache-Control", "no-cache, no-store, must-revalidate")
                self.send_header("Connection", "close")
                self.send_header("X-Accel-Buffering", "no")
                self._send_common_headers()
                self.end_headers()

                client_q: queue.Queue[Optional[bytes]] = queue.Queue()
                with outer._lock:
                    if outer._stop_event.is_set():
                        return
                    outer._sse_clients.setdefault(plugin_id, set()).add(client_q)

                hello = _format_sse_event(
                    "hello",
                    {
                        "ok": True,
                        "plugin_id": plugin_id,
                        "version": entry.manifest.get("version"),
                        "read_only": outer.router.read_only,
                        "connected_at": _utc_now_iso(),
                    },
                )
                try:
                    self.wfile.write(hello)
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
                    with outer._lock:
                        bucket = outer._sse_clients.get(plugin_id)
                        if bucket is not None:
                            bucket.discard(client_q)

            def do_OPTIONS(self) -> None:  # noqa: N802
                self.send_response(204)
                self.send_header("Content-Length", "0")
                self._send_common_headers()
                self.end_headers()

            def do_GET(self) -> None:  # noqa: N802
                parsed = urlparse(self.path)
                clean_path = parsed.path.rstrip("/") or "/"
                parts = [unquote(seg) for seg in clean_path.split("/") if seg]
                if len(parts) == 4 and parts[0] == "api" and parts[1] == "plugins" and parts[3] == "events":
                    self._serve_sse(parts[2])
                    return
                status, resp = outer.router.handle_request("GET", self.path, b"", headers=self.headers)
                self._send_json(status, resp, enable_etag=(status == 200))

            def do_POST(self) -> None:  # noqa: N802
                length = int(self.headers.get("Content-Length") or "0")
                raw_body = self.rfile.read(length) if length > 0 else b""
                status, resp = outer.router.handle_request("POST", self.path, raw_body, headers=self.headers)
                self._send_json(status, resp, enable_etag=False)

            def log_message(self, format: str, *args: Any) -> None:  # noqa: A002
                return

        self._httpd = _HostThreadingHTTPServer((host, int(port)), _Handler)

    @property
    def host(self) -> str:
        return str(self._httpd.server_address[0])

    @property
    def port(self) -> int:
        return int(self._httpd.server_address[1])

    @property
    def base_url(self) -> str:
        return f"http://{self.host}:{self.port}"

    @property
    def bearer_token(self) -> Optional[str]:
        return self.router.bearer_token

    def publish_event(self, plugin_id: str, event: str, data: Mapping[str, Any]) -> int:
        """Broadcast an SSE event to all connected clients watching `plugin_id`."""
        frame = _format_sse_event(event, data)
        with self._lock:
            clients = list(self._sse_clients.get(plugin_id) or ())
        delivered = 0
        for client_q in clients:
            try:
                client_q.put_nowait(frame)
                delivered += 1
            except Exception:
                pass
        return delivered

    def handshake_descriptor(self) -> Dict[str, Any]:
        """Return runtime handshake info for dynamic `--port 0` host discovery."""
        return {
            "host": self.host,
            "port": self.port,
            "base_url": self.base_url,
            "pid": os.getpid(),
            "auth_required": bool(self.bearer_token),
            "plugins": list(self.registry.list_plugin_ids()),
        }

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
        with self._lock:
            all_queues = [q for bucket in self._sse_clients.values() for q in bucket]
            self._sse_clients.clear()
        for q in all_queues:
            try:
                q.put_nowait(None)
            except Exception:
                pass
        if self._serving_event.is_set():
            if threading.get_ident() == self._serving_thread_id:
                threading.Thread(target=self._httpd.shutdown, daemon=True).start()
                return
            self._httpd.shutdown()
        self._httpd.server_close()


def main(argv: Optional[list[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="Generic OpenMausBot Plugin HTTP/SSE Host Daemon")
    parser.add_argument("--host", default="127.0.0.1", help="Loopback bind host")
    parser.add_argument("--port", type=int, default=0, help="Listen port (0 selects an ephemeral port)")
    parser.add_argument("--plugins-dir", default="plugins", help="Directory containing */plugin.manifest.json")
    parser.add_argument("--read-only", action="store_true", help="Enforce read-only authority gate")
    parser.add_argument("--require-auth", action="store_true", help="Require internal Bearer token auth")
    parser.add_argument("--token", default=None, help="Explicit Bearer token (implies auth required)")
    parser.add_argument("--handshake-file", default=None, help="Optional JSON file to write port/token handshake")
    args = parser.parse_args(argv)

    registry = PluginHostRegistry()
    registry.load_manifests_dir(Path(args.plugins_dir))
    daemon = GenericPluginHttpDaemon(
        registry,
        host=args.host,
        port=args.port,
        read_only=args.read_only,
        bearer_token=args.token,
        require_auth=args.require_auth,
    )
    info = daemon.handshake_descriptor()
    if args.handshake_file:
        hpath = Path(args.handshake_file).expanduser().resolve()
        hpath.parent.mkdir(parents=True, exist_ok=True)
        payload = dict(info)
        if daemon.bearer_token:
            payload["token"] = daemon.bearer_token
        hpath.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    print(json.dumps(info, ensure_ascii=False), flush=True)
    try:
        daemon.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        daemon.shutdown()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
