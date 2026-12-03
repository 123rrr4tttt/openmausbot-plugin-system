"""Zero-hardcoding path resolution helpers for `omb_plugins.core`.

Resolves project, workbench, functorial-kit, and probe-site tooling directories via:
1. Explicit environment variables (`OMB_PLUGINS_ROOT`, `OMB_WORKBENCH_ROOT`,
   `CONCEPT_WORKBENCH_ROOT`, `OMB_FUNCTORIAL_KIT_PATH`, `FUNCTORIAL_KIT_PATH`,
   `PROBE_SITE_ROOT`, `OMB_PROBE_SITE_ROOT`, `ANIMA_ENV_ROOT`, `OMB_ANIMA_ENV_ROOT`).
2. Pure relative fallback from `__file__` and bounded ancestor lookup — never hardcoding
   any machine-specific or user-specific absolute paths.

Uses Python standard library only so `omb_plugins.core` stays 100% dependency-free.
"""
from __future__ import annotations

import os
from pathlib import Path
import sys
from typing import Iterable, List, Mapping, Optional, Sequence, Tuple


def _read_env_path(env: Mapping[str, str], *names: str) -> Optional[Path]:
    for name in names:
        raw = env.get(name, "").strip()
        if raw:
            return Path(raw).expanduser().resolve()
    return None


def _find_in_ancestors(
    start: Path,
    relative_subpath: str,
    *,
    max_up: int = 5,
) -> Optional[Path]:
    """Search `start` and up to `max_up` parent directories for `relative_subpath`."""
    current = start.resolve()
    for depth in range(max_up + 1):
        candidate = current / relative_subpath
        if candidate.exists():
            return candidate.resolve()
        parent = current.parent
        if parent == current or depth == max_up:
            break
        current = parent
    return None


def _dedupe_paths(paths: Iterable[Path]) -> Tuple[Path, ...]:
    seen: set[Path] = set()
    ordered: List[Path] = []
    for item in paths:
        resolved = item.expanduser().resolve()
        if resolved not in seen:
            seen.add(resolved)
            ordered.append(resolved)
    return tuple(ordered)


def resolve_plugins_root(env: Optional[Mapping[str, str]] = None) -> Path:
    """Resolve the `openmausbot-plugins` repository root."""
    source = os.environ if env is None else env
    override = _read_env_path(source, "OMB_PLUGINS_ROOT")
    if override is not None:
        return override
    return Path(__file__).resolve().parents[2]


def resolve_workbench_root(env: Optional[Mapping[str, str]] = None) -> Optional[Path]:
    """Resolve `concept-architecture-workbench` root via env or relative sibling lookup."""
    source = os.environ if env is None else env
    override = _read_env_path(source, "OMB_WORKBENCH_ROOT", "CONCEPT_WORKBENCH_ROOT")
    if override is not None:
        return override
    plugins_root = resolve_plugins_root(source)
    return _find_in_ancestors(plugins_root, "concept-architecture-workbench", max_up=5)


def resolve_functorial_kit_paths(env: Optional[Mapping[str, str]] = None) -> Tuple[Path, ...]:
    """Resolve candidate `functorial-kit/python` directories in priority order."""
    source = os.environ if env is None else env
    candidates: List[Path] = []

    override = _read_env_path(source, "OMB_FUNCTORIAL_KIT_PATH", "FUNCTORIAL_KIT_PATH")
    if override is not None:
        candidates.append(override)
        if (override / "python").is_dir():
            candidates.append(override / "python")

    wb_root = resolve_workbench_root(source)
    if wb_root is not None:
        nested = wb_root / ".tools" / "functorial-kit" / "python"
        if nested.is_dir():
            candidates.append(nested)

    ancestor_hit = _find_in_ancestors(
        resolve_plugins_root(source),
        "functorial-kit/python",
        max_up=5,
    )
    if ancestor_hit is not None:
        candidates.append(ancestor_hit)

    return _dedupe_paths(p for p in candidates if p.exists())


def resolve_probe_site_paths(env: Optional[Mapping[str, str]] = None) -> Tuple[Path, ...]:
    """Resolve `probe-site` and `anima-env` package root directories in priority order."""
    source = os.environ if env is None else env
    candidates: List[Path] = []

    probe_override = _read_env_path(source, "PROBE_SITE_ROOT", "OMB_PROBE_SITE_ROOT")
    if probe_override is not None:
        if (probe_override / "tooling" / "probe-site").is_dir():
            candidates.append(probe_override / "tooling" / "probe-site")
        else:
            candidates.append(probe_override)

    anima_override = _read_env_path(source, "ANIMA_ENV_ROOT", "OMB_ANIMA_ENV_ROOT")
    if anima_override is not None:
        if (anima_override / "tooling" / "anima-env").is_dir():
            candidates.append(anima_override / "tooling" / "anima-env")
        else:
            candidates.append(anima_override)

    wb_root = resolve_workbench_root(source)
    if wb_root is not None:
        for rel in ("tooling/probe-site", "tooling/anima-env"):
            pkg_dir = wb_root / rel
            if pkg_dir.is_dir():
                candidates.append(pkg_dir)

    return _dedupe_paths(p for p in candidates if p.exists())


def ensure_sys_path(
    paths: Sequence[Path],
    *,
    sys_path: Optional[List[str]] = None,
) -> Tuple[Path, ...]:
    """Idempotently prepend existing directories to `sys.path`, preserving priority order."""
    target_list = sys.path if sys_path is None else sys_path
    resolved_existing = _dedupe_paths(p for p in paths if p.exists())
    for item in reversed(resolved_existing):
        item_str = str(item)
        if item_str not in target_list:
            target_list.insert(0, item_str)
    return resolved_existing


def ensure_workbench_paths(
    env: Optional[Mapping[str, str]] = None,
    *,
    sys_path: Optional[List[str]] = None,
) -> Tuple[Path, ...]:
    """Ensure plugins root, workbench root, and functorial-kit paths are importable."""
    source = os.environ if env is None else env
    paths: List[Path] = [resolve_plugins_root(source)]
    wb_root = resolve_workbench_root(source)
    if wb_root is not None:
        paths.append(wb_root)
    paths.extend(resolve_functorial_kit_paths(source))
    return ensure_sys_path(paths, sys_path=sys_path)


def ensure_probe_tooling_paths(
    env: Optional[Mapping[str, str]] = None,
    *,
    sys_path: Optional[List[str]] = None,
) -> Tuple[Path, ...]:
    """Ensure plugins root, `probe-site`, and `anima-env` tooling paths are importable."""
    source = os.environ if env is None else env
    paths: List[Path] = [resolve_plugins_root(source)]
    paths.extend(resolve_probe_site_paths(source))
    return ensure_sys_path(paths, sys_path=sys_path)
