"""Generic stdio JSON-RPC 2.0 MCP dispatcher for arbitrary registered plugins.

Features:
- Zero domain hardcoding: exposes tools purely from `PluginHostRegistry`.
- Process-level singleton toolset caching (no per-request spec/toolset rebuilds).
- Compact UTF-8 JSON serialization (`separators=(",", ":")`) for low stdio/context overhead.
"""
from __future__ import annotations

import json
import sys
from typing import Any, Dict, Iterable, List, Mapping, Optional, TextIO, Tuple

from omb_plugins.core.plugin_functor import (
    DerivedAgentToolset,
    FailureCategory,
    PluginFailure,
    derive_agent_tools,
)
from omb_plugins.host.registry import PluginHostRegistry


def _compact_json(payload: Mapping[str, Any]) -> str:
    return json.dumps(payload, ensure_ascii=False, separators=(",", ":"))


class GenericPluginMcpServer:
    """Reusable JSON-RPC 2.0 MCP server backed by a `PluginHostRegistry`."""

    PROTOCOL_VERSION = "2024-11-05"

    def __init__(
        self,
        registry: PluginHostRegistry,
        *,
        read_only: bool = False,
        plugin_id: Optional[str] = None,
        server_name: Optional[str] = None,
        server_version: str = "0.1.0",
        namespace_tools: bool = False,
    ) -> None:
        self._registry = registry
        self._read_only = bool(read_only)
        self._plugin_id = plugin_id
        self._server_name = server_name
        self._server_version = server_version
        self._namespace_tools = bool(namespace_tools)

        self._toolsets: Dict[str, DerivedAgentToolset] = {}
        self._cached_tools: List[Dict[str, Any]] = []
        self._tool_dispatch: Dict[str, Tuple[str, str]] = {}
        self.refresh()

    @property
    def read_only(self) -> bool:
        return self._read_only

    def _target_plugin_ids(self) -> Tuple[str, ...]:
        if self._plugin_id is not None:
            return (self._plugin_id,) if self._plugin_id in self._registry else ()
        return self._registry.list_plugin_ids()

    def refresh(self) -> None:
        """Rebuild cached `DerivedAgentToolset` instances and tool dispatch map."""
        self._toolsets.clear()
        self._cached_tools.clear()
        self._tool_dispatch.clear()

        for pid in self._target_plugin_ids():
            entry = self._registry.get(pid)
            if entry is None or entry.spec is None:
                continue
            toolset = derive_agent_tools(entry.spec, read_only=self._read_only)
            self._toolsets[pid] = toolset
            prefix = pid.replace(".", "_")
            for tool in toolset.list_tools():
                raw_name = str(tool["name"])
                exposed_name = (
                    f"{prefix}__{raw_name}"
                    if self._namespace_tools or raw_name in self._tool_dispatch
                    else raw_name
                )
                exposed_tool = dict(tool)
                exposed_tool["name"] = exposed_name
                self._cached_tools.append(exposed_tool)
                self._tool_dispatch[exposed_name] = (pid, raw_name)

    def _resolve_server_info(self) -> Dict[str, str]:
        if self._server_name:
            return {"name": self._server_name, "version": self._server_version}
        if self._plugin_id is not None:
            entry = self._registry.get(self._plugin_id)
            if entry is not None:
                return {
                    "name": entry.plugin_id,
                    "version": str(entry.manifest.get("version") or self._server_version),
                }
        return {"name": "omb.plugin-host", "version": self._server_version}

    def list_tools(self) -> List[Dict[str, Any]]:
        return [dict(t) for t in self._cached_tools]

    def call_tool(
        self,
        name: str,
        arguments: Optional[Mapping[str, Any]] = None,
    ) -> Dict[str, Any]:
        route = self._tool_dispatch.get(name)
        if route is None:
            return PluginFailure(
                plugin_id=self._plugin_id or "omb.plugin-host",
                category=FailureCategory.DOMAIN_REJECTION,
                code="unknown_operation",
                message=f"Unknown MCP tool {name!r}.",
            ).to_dict()
        pid, op_name = route
        return self._toolsets[pid].invoke(op_name, arguments or {})

    def handle_rpc_message(self, msg: Mapping[str, Any]) -> Optional[Dict[str, Any]]:
        method = msg.get("method")
        msg_id = msg.get("id")
        if method == "notifications/initialized":
            return None

        if method == "ping":
            return {"jsonrpc": "2.0", "id": msg_id, "result": {}}

        if method == "initialize":
            return {
                "jsonrpc": "2.0",
                "id": msg_id,
                "result": {
                    "protocolVersion": self.PROTOCOL_VERSION,
                    "capabilities": {"tools": {}},
                    "serverInfo": self._resolve_server_info(),
                },
            }

        if method == "tools/list":
            return {
                "jsonrpc": "2.0",
                "id": msg_id,
                "result": {"tools": self.list_tools()},
            }

        if method == "tools/call":
            params = msg.get("params") or {}
            if not isinstance(params, Mapping):
                return {
                    "jsonrpc": "2.0",
                    "id": msg_id,
                    "error": {"code": -32602, "message": "Invalid params: expected object"},
                }
            name = str(params.get("name") or "")
            arguments = params.get("arguments") or {}
            outcome = self.call_tool(name, arguments if isinstance(arguments, Mapping) else {})
            return {
                "jsonrpc": "2.0",
                "id": msg_id,
                "result": {
                    "content": [
                        {
                            "type": "text",
                            "text": _compact_json(outcome),
                        }
                    ],
                    "structuredContent": outcome,
                    "isError": not bool(outcome.get("ok")),
                },
            }

        return {
            "jsonrpc": "2.0",
            "id": msg_id,
            "error": {"code": -32601, "message": f"Method not found: {method}"},
        }

    def serve_lines(self, lines: Iterable[str], stdout: Optional[TextIO] = None) -> int:
        out = sys.stdout if stdout is None else stdout
        for raw_line in lines:
            line = raw_line.strip()
            if not line:
                continue
            try:
                req = json.loads(line)
            except json.JSONDecodeError as exc:
                err_resp = {
                    "jsonrpc": "2.0",
                    "id": None,
                    "error": {"code": -32700, "message": f"Parse error: {exc}"},
                }
                out.write(_compact_json(err_resp) + "\n")
                out.flush()
                continue
            resp = self.handle_rpc_message(req)
            if resp is not None:
                out.write(_compact_json(resp) + "\n")
                out.flush()
        return 0
