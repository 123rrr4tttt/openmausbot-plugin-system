"""Domain-agnostic Python plugin host for OpenMausBot (`omb.plugin-manifest.v1`).

Provides a reusable registry, stdio JSON-RPC MCP dispatcher, and dynamic-port
HTTP/SSE router with optional internal Bearer token authentication. Contains
zero hardcoding for any specific domain plugin.
"""
from __future__ import annotations

from .http_daemon import GenericPluginHttpDaemon, GenericPluginHttpRouter
from .mcp_server import GenericPluginMcpServer
from .registry import PluginHostRegistry, RegisteredPlugin, validate_plugin_manifest

__all__ = [
    "GenericPluginHttpDaemon",
    "GenericPluginHttpRouter",
    "GenericPluginMcpServer",
    "PluginHostRegistry",
    "RegisteredPlugin",
    "validate_plugin_manifest",
]
