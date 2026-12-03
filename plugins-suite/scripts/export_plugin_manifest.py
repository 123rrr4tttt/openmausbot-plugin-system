#!/usr/bin/env python3
"""Mechanically export or verify declarative `plugin.manifest.json` (`omb.plugin-manifest.v1`).

Usage:
  python3.11 scripts/export_plugin_manifest.py          # export plugins/omb-probe/plugin.manifest.json
  python3.11 scripts/export_plugin_manifest.py --check  # verify disk manifest matches live spec
  python3.11 scripts/export_plugin_manifest.py --factory pkg.mod:build_spec --output path/plugin.manifest.json
"""
from __future__ import annotations

import argparse
import importlib
import json
import os
from pathlib import Path
import sys
import tempfile
from typing import Any, Dict, Mapping, Optional, Sequence

_REPO_ROOT = Path(__file__).resolve().parent.parent
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

from omb_plugins.core.paths import resolve_plugins_root  # noqa: E402
from omb_plugins.core.plugin_functor import PluginContributionSpec, export_plugin_manifest  # noqa: E402

DEFAULT_FACTORY = "omb_plugins.probe.plugin:build_probe_plugin_spec"
DEFAULT_OUTPUT_REL = Path("plugins") / "omb-probe" / "plugin.manifest.json"

# Per-plugin export profiles kept outside core/host so core/host stay 100% domain-agnostic.
BUILTIN_EXPORT_PROFILES: Dict[str, Dict[str, Any]] = {
    "omb.probe": {
        "traits": {
            "open_world": True,
            "adopted": False,
        },
        "mcp_server": {
            "server_name": "omb-probe",
            "command": "python3.11",
            "args": ["-m", "omb_plugins.probe.mcp_entry"],
            "read_only_arg": "--read-only",
        },
    }
}


def load_spec_from_factory(factory_ref: str) -> PluginContributionSpec:
    if ":" not in factory_ref:
        raise ValueError(f"Expected 'module.path:callable_name', got {factory_ref!r}")
    module_name, symbol_name = factory_ref.split(":", 1)
    module = importlib.import_module(module_name)
    factory = getattr(module, symbol_name)
    spec = factory()
    if not isinstance(spec, PluginContributionSpec):
        raise TypeError(f"{factory_ref} did not return a PluginContributionSpec")
    return spec


def build_manifest_document(
    spec: PluginContributionSpec,
    *,
    traits: Optional[Mapping[str, Any]] = None,
    mcp_server: Optional[Mapping[str, Any]] = None,
) -> Dict[str, Any]:
    profile = BUILTIN_EXPORT_PROFILES.get(spec.plugin_id, {})
    merged_traits: Dict[str, Any] = dict(profile.get("traits") or {})
    if traits:
        merged_traits.update(dict(traits))
    merged_mcp: Optional[Dict[str, Any]] = (
        dict(profile["mcp_server"]) if "mcp_server" in profile else None
    )
    if mcp_server:
        merged_mcp = {**(merged_mcp or {}), **dict(mcp_server)}
    return export_plugin_manifest(
        spec,
        traits=merged_traits,
        mcp_server=merged_mcp,
    )


def format_manifest_json(manifest: Mapping[str, Any]) -> str:
    return json.dumps(manifest, ensure_ascii=False, indent=2, sort_keys=False) + "\n"


def _write_atomic(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(dir=str(path.parent), prefix=f".{path.name}.", suffix=".tmp")
    tmp_path = Path(tmp_name)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            fh.write(text)
        os.chmod(tmp_path, 0o644)
        os.replace(tmp_path, path)
    except Exception:
        tmp_path.unlink(missing_ok=True)
        raise


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="Export or check declarative omb.plugin-manifest.v1 JSON")
    parser.add_argument(
        "--factory",
        default=DEFAULT_FACTORY,
        help=f"PluginContributionSpec factory as module:symbol (default: {DEFAULT_FACTORY})",
    )
    parser.add_argument(
        "--output",
        default=None,
        help="Target plugin.manifest.json path (default: plugins/<plugin-dir>/plugin.manifest.json)",
    )
    parser.add_argument(
        "--check",
        action="store_true",
        help="Verify disk manifest matches derived manifest without modifying files",
    )
    args = parser.parse_args(argv)

    spec = load_spec_from_factory(args.factory)
    manifest = build_manifest_document(spec)
    expected_text = format_manifest_json(manifest)

    if args.output:
        output_path = Path(args.output).expanduser().resolve()
    else:
        root = resolve_plugins_root()
        if args.factory == DEFAULT_FACTORY:
            output_path = (root / DEFAULT_OUTPUT_REL).resolve()
        else:
            slug = spec.plugin_id.replace(".", "-")
            output_path = (root / "plugins" / slug / "plugin.manifest.json").resolve()

    if args.check:
        if not output_path.is_file():
            sys.stderr.write(f"FAIL: missing plugin manifest at {output_path}\n")
            return 1
        actual_raw = output_path.read_text(encoding="utf-8")
        try:
            actual_obj = json.loads(actual_raw)
        except json.JSONDecodeError as exc:
            sys.stderr.write(f"FAIL: invalid JSON in {output_path}: {exc}\n")
            return 1
        if actual_obj != manifest:
            sys.stderr.write(
                f"FAIL: plugin manifest drift detected at {output_path} "
                f"(disk_sha={actual_obj.get('manifest_sha256')!r}, "
                f"expected_sha={manifest.get('manifest_sha256')!r})\n"
            )
            return 1
        print(
            json.dumps(
                {
                    "ok": True,
                    "mode": "check",
                    "plugin_id": spec.plugin_id,
                    "output": str(output_path),
                    "manifest_sha256": manifest["manifest_sha256"],
                    "tools_count": len(manifest["mcp"]["tools"]),
                },
                ensure_ascii=False,
            )
        )
        return 0

    _write_atomic(output_path, expected_text)
    print(
        json.dumps(
            {
                "ok": True,
                "mode": "write",
                "plugin_id": spec.plugin_id,
                "output": str(output_path),
                "manifest_sha256": manifest["manifest_sha256"],
                "tools_count": len(manifest["mcp"]["tools"]),
            },
            ensure_ascii=False,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
