"""Generic `PluginHostRegistry` for `PluginContributionSpec` and `plugin.manifest.json`."""
from __future__ import annotations

import copy
from dataclasses import dataclass, field
import json
from pathlib import Path
from typing import Any, Dict, List, Mapping, Optional, Tuple, Union

from omb_plugins.core.plugin_functor import (
    PLUGIN_MANIFEST_FORMAT,
    PluginContributionSpec,
    export_plugin_manifest,
)


def validate_plugin_manifest(manifest: Mapping[str, Any]) -> Dict[str, Any]:
    """Validate and normalize a loaded `omb.plugin-manifest.v1` JSON object."""
    if not isinstance(manifest, Mapping):
        raise ValueError("Plugin manifest must be a JSON object")

    fmt = manifest.get("format")
    if fmt != PLUGIN_MANIFEST_FORMAT:
        raise ValueError(
            f"Unsupported plugin manifest format {fmt!r}; expected {PLUGIN_MANIFEST_FORMAT!r}"
        )

    for key in ("plugin_id", "version", "title", "route_prefix"):
        val = manifest.get(key)
        if not isinstance(val, str) or not val.strip():
            raise ValueError(f"Plugin manifest missing non-empty string field: {key!r}")

    mcp = manifest.get("mcp")
    if not isinstance(mcp, Mapping) or not isinstance(mcp.get("tools"), list):
        raise ValueError("Plugin manifest requires 'mcp.tools' list")

    context = manifest.get("context")
    if not isinstance(context, Mapping) or not isinstance(context.get("format"), str) or not context["format"].strip():
        raise ValueError("Plugin manifest requires non-empty 'context.format'")

    ui = manifest.get("ui")
    if not isinstance(ui, Mapping) or not isinstance(ui.get("rail_id"), str) or not ui["rail_id"].strip():
        raise ValueError("Plugin manifest requires non-empty 'ui.rail_id'")

    traits = manifest.get("traits")
    if traits is not None and not isinstance(traits, Mapping):
        raise ValueError("Plugin manifest 'traits' must be an object when present")

    return copy.deepcopy(dict(manifest))


@dataclass(frozen=True)
class RegisteredPlugin:
    """One plugin registered in `PluginHostRegistry`."""

    plugin_id: str
    manifest: Dict[str, Any]
    spec: Optional[PluginContributionSpec] = None
    manifest_path: Optional[Path] = None
    traits: Dict[str, Any] = field(default_factory=dict)


class PluginHostRegistry:
    """Domain-agnostic registry holding arbitrary plugins and/or declarative manifests."""

    def __init__(self) -> None:
        self._entries: Dict[str, RegisteredPlugin] = {}

    def register(
        self,
        spec: PluginContributionSpec,
        *,
        traits: Optional[Mapping[str, Any]] = None,
        mcp_server: Optional[Mapping[str, Any]] = None,
        route_prefix: Optional[str] = None,
        manifest_path: Optional[Union[str, Path]] = None,
        replace: bool = False,
    ) -> RegisteredPlugin:
        """Register an executable `PluginContributionSpec` and derive its manifest."""
        if not replace and spec.plugin_id in self._entries:
            raise ValueError(f"Plugin already registered: {spec.plugin_id!r}")

        manifest = export_plugin_manifest(
            spec,
            traits=traits,
            mcp_server=mcp_server,
            route_prefix=route_prefix,
        )
        resolved_path = Path(manifest_path).expanduser().resolve() if manifest_path is not None else None
        entry = RegisteredPlugin(
            plugin_id=spec.plugin_id,
            manifest=manifest,
            spec=spec,
            manifest_path=resolved_path,
            traits=dict(manifest.get("traits") or {}),
        )
        self._entries[spec.plugin_id] = entry
        return entry

    def load_manifest(
        self,
        manifest_path: Union[str, Path],
        *,
        spec: Optional[PluginContributionSpec] = None,
        replace: bool = False,
    ) -> RegisteredPlugin:
        """Load and validate a `plugin.manifest.json` file, optionally binding a live `spec`."""
        resolved_path = Path(manifest_path).expanduser().resolve()
        raw = json.loads(resolved_path.read_text(encoding="utf-8"))
        manifest = validate_plugin_manifest(raw)
        plugin_id = manifest["plugin_id"]

        if spec is not None and spec.plugin_id != plugin_id:
            raise ValueError(
                f"Manifest plugin_id {plugin_id!r} does not match spec plugin_id {spec.plugin_id!r}"
            )
        if not replace and plugin_id in self._entries:
            raise ValueError(f"Plugin already registered: {plugin_id!r}")

        entry = RegisteredPlugin(
            plugin_id=plugin_id,
            manifest=manifest,
            spec=spec,
            manifest_path=resolved_path,
            traits=dict(manifest.get("traits") or {}),
        )
        self._entries[plugin_id] = entry
        return entry

    def load_manifests_dir(
        self,
        plugins_dir: Union[str, Path],
        *,
        replace: bool = False,
    ) -> Tuple[RegisteredPlugin, ...]:
        """Discover and load all `<plugins_dir>/*/plugin.manifest.json` files."""
        root = Path(plugins_dir).expanduser().resolve()
        if not root.is_dir():
            return ()
        loaded: List[RegisteredPlugin] = []
        for manifest_file in sorted(root.glob("*/plugin.manifest.json")):
            if manifest_file.is_file():
                loaded.append(self.load_manifest(manifest_file, replace=replace))
        return tuple(loaded)

    def unregister(self, plugin_id: str) -> Optional[RegisteredPlugin]:
        return self._entries.pop(plugin_id, None)

    def get(self, plugin_id: str) -> Optional[RegisteredPlugin]:
        return self._entries.get(plugin_id)

    def get_spec(self, plugin_id: str) -> Optional[PluginContributionSpec]:
        entry = self._entries.get(plugin_id)
        return entry.spec if entry is not None else None

    def get_manifest(self, plugin_id: str) -> Optional[Dict[str, Any]]:
        entry = self._entries.get(plugin_id)
        return copy.deepcopy(entry.manifest) if entry is not None else None

    def list_plugin_ids(self) -> Tuple[str, ...]:
        return tuple(self._entries.keys())

    def list_entries(self) -> Tuple[RegisteredPlugin, ...]:
        return tuple(self._entries.values())

    def list_manifests(self) -> List[Dict[str, Any]]:
        return [copy.deepcopy(entry.manifest) for entry in self._entries.values()]

    def list_executable_specs(self) -> Tuple[PluginContributionSpec, ...]:
        return tuple(entry.spec for entry in self._entries.values() if entry.spec is not None)

    def __contains__(self, plugin_id: object) -> bool:
        return isinstance(plugin_id, str) and plugin_id in self._entries

    def __len__(self) -> int:
        return len(self._entries)
