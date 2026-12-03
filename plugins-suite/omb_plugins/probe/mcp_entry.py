"""Stdio JSON-RPC MCP server entrypoint for `omb-plugin-probe`.

Allows immediate mounting into OpenMausBot (`Apps -> MCP servers` or built-in plugin host)
using the exact provider-safe tool definitions derived by `F_Tool`.
"""
from __future__ import annotations

import argparse
import json
import sys
from typing import Any, Dict, Optional, Tuple

from omb_plugins.core.plugin_functor import (
    DerivedAgentToolset,
    PluginContributionSpec,
    derive_agent_tools,
)
from omb_plugins.probe.plugin import build_probe_plugin_spec

_CACHED_SPEC_AND_TOOLSET: Dict[bool, Tuple[PluginContributionSpec, DerivedAgentToolset]] = {}


def get_cached_probe_toolset(*, read_only: bool = False) -> Tuple[PluginContributionSpec, DerivedAgentToolset]:
    """Return process-level cached `(PluginContributionSpec, DerivedAgentToolset)` keyed by `read_only`."""
    cached = _CACHED_SPEC_AND_TOOLSET.get(read_only)
    if cached is None:
        spec = build_probe_plugin_spec()
        toolset = derive_agent_tools(spec, read_only=read_only)
        cached = (spec, toolset)
        _CACHED_SPEC_AND_TOOLSET[read_only] = cached
    return cached


def handle_rpc_message(
    msg: Dict[str, Any],
    *,
    read_only: bool = False,
) -> Optional[Dict[str, Any]]:
    method = msg.get("method")
    msg_id = msg.get("id")
    if method == "notifications/initialized":
        return None

    spec, toolset = get_cached_probe_toolset(read_only=read_only)

    if method == "initialize":
        return {
            "jsonrpc": "2.0",
            "id": msg_id,
            "result": {
                "protocolVersion": "2024-11-05",
                "capabilities": {"tools": {}},
                "serverInfo": {"name": spec.plugin_id, "version": spec.version},
            },
        }
    if method == "tools/list":
        return {
            "jsonrpc": "2.0",
            "id": msg_id,
            "result": {"tools": toolset.list_tools()},
        }
    if method == "tools/call":
        params = msg.get("params") or {}
        name = str(params.get("name") or "")
        arguments = params.get("arguments") or {}
        outcome = toolset.invoke(name, arguments)
        return {
            "jsonrpc": "2.0",
            "id": msg_id,
            "result": {
                "content": [
                    {
                        "type": "text",
                        "text": json.dumps(outcome, ensure_ascii=False, separators=(",", ":")),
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


def main() -> int:
    parser = argparse.ArgumentParser(description="OpenMausBot Functorial Probe Plugin MCP Server")
    parser.add_argument("--read-only", action="store_true", help="Enforce read-only authority gate")
    args = parser.parse_args()

    for raw_line in sys.stdin:
        line = raw_line.strip()
        if not line:
            continue
        req = json.loads(line)
        resp = handle_rpc_message(req, read_only=args.read_only)
        if resp is not None:
            sys.stdout.write(json.dumps(resp, ensure_ascii=False) + "\n")
            sys.stdout.flush()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
