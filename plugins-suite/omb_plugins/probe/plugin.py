"""Authoritative functorial declaration and bridge for `omb.probe`.

Connects Concept Architecture Workbench's `tooling/probe-site` (and `tooling/anima-env`)
directly into OpenMausBot as:
  1. F_Tool    — 8 provider-safe Agent tools (4 OBSERVE + 4 MUTATE, including `theory-geometry/1`)
  2. F_Context — `omb.plugin-context.probe.v1` dynamic turn context injector (with doctrine/G1-G6/SQ-* summary)
  3. F_UI      — Read-only OpenMausUI `Probe Work Suite` snapshot projector (exporting `theory_geometry_detail`)

`probe-site` remains the sole fact owner of site manifests, progress logs,
observations, context sheaves, solidity records, and `theory-geometry/1` complexes.
"""
from __future__ import annotations

import copy
import hashlib
from pathlib import Path
import os
import sys
import threading
from typing import Any, Dict, List, Mapping, Optional, Tuple

from omb_plugins.core.plugin_functor import (
    EffectKind,
    FailureCategory,
    OperationSpec,
    PluginContributionSpec,
    PluginFailure,
    PluginResult,
)

def _resolve_workbench_root() -> Path:
    for env_key in ("OMB_WORKBENCH_ROOT", "PROBE_SITE_ROOT"):
        env_val = os.environ.get(env_key, "").strip()
        if env_val:
            cand = Path(env_val).expanduser().resolve()
            if cand.exists():
                return cand
    repo_root = Path(__file__).resolve().parents[2]
    for cand in (
        repo_root.parent / "concept-architecture-workbench",
        repo_root / "concept-architecture-workbench",
    ):
        if cand.exists():
            return cand.resolve()
    return (repo_root.parent / "concept-architecture-workbench").resolve()


WORKBENCH_ROOT = _resolve_workbench_root()
for _pkg_dir in (WORKBENCH_ROOT / "tooling" / "probe-site", WORKBENCH_ROOT / "tooling" / "anima-env"):
    _pkg_str = str(_pkg_dir)
    if _pkg_dir.exists() and _pkg_str not in sys.path:
        sys.path.insert(0, _pkg_str)

from anima_env.errors import AnimaError  # type: ignore  # noqa: E402
from probe_site.context_sheaf import resolve_store_path as resolve_context_store_path  # type: ignore  # noqa: E402
from probe_site.diagnostic_solidity import resolve_diagnostic_store_path  # type: ignore  # noqa: E402
from probe_site.env_mount import is_fibration_site, mount_site_env  # type: ignore  # noqa: E402
from probe_site.fibration.mutate import init_fibration_site  # type: ignore  # noqa: E402
from probe_site.fibration.schema import load_site_manifest  # type: ignore  # noqa: E402
from probe_site.localization import init_localization_site  # type: ignore  # noqa: E402
from probe_site.registry import load_registry, register_site, resolve_site  # type: ignore  # noqa: E402
from probe_site.server import dispatch_command  # type: ignore  # noqa: E402
from probe_site.theory_geometry import (  # type: ignore  # noqa: E402
    GEOMETRIC_OPERATORS,
    load_geometry_store,
    resolve_geometry_store_path,
)

PROBE_PLUGIN_ID = "omb.probe"
PROBE_CONTEXT_FORMAT = "omb.plugin-context.probe.v1"
THEORY_GEOMETRY_SCHEMA = "theory-geometry/1"


_FILE_SHA256_LOCK = threading.Lock()
_FILE_SHA256_SHUTTER: Dict[Path, Tuple[Tuple[int, int], int, str]] = {}


def _file_stat_pair(path: Path) -> Optional[Tuple[int, int]]:
    """Return `(st_mtime_ns, st_size)` for an existing regular file, or `None` if absent."""
    try:
        st = path.stat()
    except OSError:
        return None
    return (st.st_mtime_ns, st.st_size)


def _sha256_file(path: Path) -> str:
    """Compute file SHA-256 guarded by a thread-safe `stat(st_mtime_ns, st_size)` zero-I/O shutter."""
    resolved = path.resolve()
    st = resolved.stat()
    stat_pair = (st.st_mtime_ns, st.st_size)
    with _FILE_SHA256_LOCK:
        cached = _FILE_SHA256_SHUTTER.get(resolved)
        if cached is not None and cached[0] == stat_pair and cached[1] == st.st_ino:
            return cached[2]
    digest = hashlib.sha256(resolved.read_bytes()).hexdigest()
    with _FILE_SHA256_LOCK:
        _FILE_SHA256_SHUTTER[resolved] = (stat_pair, st.st_ino, digest)
    return digest


def _resolve_site_watched_files(
    mpath: Path,
    *,
    raw_data: Optional[Mapping[str, Any]] = None,
    store_override: Optional[Any] = None,
) -> List[Tuple[str, Path]]:
    """Return `[("manifest", mpath), ...]` including configured `theory_geometry`, `context_sheaf`,
    and `diagnostic_solidity` sidecar store paths (`docs/14` §4.3)."""
    watched: List[Tuple[str, Path]] = [("manifest", mpath)]
    try:
        data_dict = dict(raw_data) if raw_data is not None else load_site_manifest(mpath)
        override_str = str(store_override).strip() if store_override else None
        has_geom_cfg = bool(override_str or data_dict.get("theory_geometry"))
        has_ctx_cfg = bool(data_dict.get("context_sheaf"))
        has_diag_cfg = bool(data_dict.get("diagnostic_solidity"))
        if not has_geom_cfg and not has_ctx_cfg and not has_diag_cfg:
            return watched

        _, roots = mount_site_env(data_dict, mpath)
        fibration = is_fibration_site(data_dict)

        if has_geom_cfg and fibration:
            try:
                gpath = resolve_geometry_store_path(
                    data_dict,
                    roots,
                    store_override=override_str,
                    must_exist=False,
                )
                watched.append(("theory_geometry", gpath))
            except Exception:
                pass

        if has_ctx_cfg:
            try:
                cpath = resolve_context_store_path(
                    data_dict,
                    roots,
                    must_exist=False,
                )
                watched.append(("context_sheaf", cpath))
            except Exception:
                pass

        if has_diag_cfg and fibration:
            try:
                dpath = resolve_diagnostic_store_path(
                    data_dict,
                    roots,
                    must_exist=False,
                )
                watched.append(("diagnostic_solidity", dpath))
            except Exception:
                pass
    except Exception:
        return watched
    return watched


def _compute_site_attention(entry: Mapping[str, Any], chk: Mapping[str, Any]) -> Dict[str, Any]:
    """Precompute sorted attention queue and counts for zero-cost frontend consumption."""
    items: List[Dict[str, Any]] = []
    seen_ids: set[str] = set()
    stale_locals = {
        str(s.get("local") or "")
        for s in (chk.get("stale_observations") or [])
        if isinstance(s, Mapping) and s.get("local")
    }
    blocked_cnt = 0
    stale_cnt = len(stale_locals)
    in_progress_cnt = 0
    frontier_cnt = 0

    for node in entry.get("nodes") or []:
        if not isinstance(node, Mapping):
            continue
        nid = str(node.get("id") or "")
        if not nid:
            continue
        title = str(node.get("title") or node.get("label") or nid)
        status = str(node.get("status") or "")
        kind = str(node.get("kind") or "node")
        if status == "blocked":
            blocked_cnt += 1
            items.append({"id": nid, "title": title, "kind": kind, "reason": "blocked", "status": status, "_prio": 0})
            seen_ids.add(nid)
        elif nid in stale_locals:
            items.append({"id": nid, "title": title, "kind": kind, "reason": "stale", "status": status, "_prio": 1})
            seen_ids.add(nid)
        elif status == "in_progress":
            in_progress_cnt += 1
            items.append({"id": nid, "title": title, "kind": kind, "reason": "in_progress", "status": status, "_prio": 2})
            seen_ids.add(nid)

    for fid in (entry.get("plan") or {}).get("frontier") or []:
        fid_str = str(fid)
        frontier_cnt += 1
        if fid_str and fid_str not in seen_ids:
            items.append({"id": fid_str, "title": fid_str, "kind": "frontier", "reason": "frontier", "status": "frontier", "_prio": 3})
            seen_ids.add(fid_str)

    items.sort(key=lambda x: (x["_prio"], x["id"]))
    clean_items = [{k: v for k, v in it.items() if k != "_prio"} for it in items[:50]]
    return {
        "counts": {
            "blocked": blocked_cnt,
            "stale": stale_cnt,
            "in_progress": in_progress_cnt,
            "frontier": frontier_cnt,
            "total": len(clean_items),
        },
        "items": clean_items,
    }


def _compute_site_revision_sha256(
    mpath: Path,
    *,
    raw_data: Optional[Mapping[str, Any]] = None,
    store_override: Optional[Any] = None,
) -> str:
    """Compute composite revision SHA-256 across manifest, `theory-geometry/1`, `context-sheaf`,
    and `diagnostic_solidity` sidecar stores.

    When a site has no attached sidecar stores, returns the exact manifest SHA-256
    for 100% compatibility with single-manifest sites. When `theory-geometry/1`,
    `context-sheaf`, and/or `diagnostic_solidity` sidecar stores are mounted, folds
    their SHA-256 hashes so sidecar mutations advance the observable revision witness (Law L1 & L2).
    """
    manifest_sha = _sha256_file(mpath)
    watched = _resolve_site_watched_files(
        mpath,
        raw_data=raw_data,
        store_override=store_override,
    )
    if len(watched) <= 1:
        return manifest_sha

    parts: List[str] = [manifest_sha]
    for label, spath in watched[1:]:
        try:
            if spath.is_file():
                parts.append(f"{label}:{_sha256_file(spath)}")
        except Exception:
            pass

    if len(parts) > 1:
        return hashlib.sha256(":".join(parts).encode("utf-8")).hexdigest()
    return manifest_sha


def _classify_anima_error(err: AnimaError) -> PluginFailure:
    code = getattr(err, "code", "probe_error")
    msg = getattr(err, "message", str(err))
    if code in ("read_only_server", "permission_denied"):
        cat = FailureCategory.AUTHORITY_DECLINED
    elif code in ("revision_mismatch", "stale_revision"):
        cat = FailureCategory.STALENESS_CONFLICT
    else:
        cat = FailureCategory.DOMAIN_REJECTION
    return PluginFailure(
        plugin_id=PROBE_PLUGIN_ID,
        category=cat,
        code=code,
        message=msg,
    )


def _resolve_site_path(
    args: Mapping[str, Any],
    *,
    registry_override: Optional[Mapping[str, Any]] = None,
) -> Path:
    manifest_arg = args.get("manifest")
    site_arg = args.get("site")
    if manifest_arg:
        p = Path(str(manifest_arg)).expanduser().resolve()
        if not p.exists():
            raise AnimaError("manifest_not_found", f"Manifest file does not exist: {p}")
        return p
    if site_arg:
        if registry_override is not None and str(site_arg) in registry_override:
            entry = registry_override[str(site_arg)]
            raw_path = entry["manifest"] if isinstance(entry, Mapping) else str(entry)
            p = Path(raw_path).expanduser().resolve()
            if not p.exists():
                raise AnimaError("manifest_not_found", f"Manifest file does not exist: {p}")
            return p
        return Path(resolve_site(str(site_arg), None)["manifest"]).resolve()
    raise AnimaError("missing_site", "Provide either a registered 'site' name or an explicit 'manifest' path.")


def _summarize_morphism_cue(m: Mapping[str, Any]) -> str:
    """Extract compact operator-specific invariant/obstruction cue for F_Context."""
    op = str(m.get("operator") or "")
    op_data = m.get("operator_data") if isinstance(m.get("operator_data"), Mapping) else {}
    if op == "G1":
        ces = op_data.get("lossy_truncation_counterexamples") or []
        ce_part = f" CE={','.join(str(x) for x in ces)}" if ces else ""
        locus = str(op_data.get("truncation_locus") or "")
        return f"{f' locus={locus}' if locus else ''}{ce_part}"
    if op == "G2":
        pat = str(op_data.get("adjunction_pattern") or "")
        return f" adj={pat}" if pat else ""
    if op == "G3":
        ces = op_data.get("collapse_counterexamples") or []
        stage = str(op_data.get("linearization_stage") or "")
        ce_part = f" CE={','.join(str(x) for x in ces)}" if ces else ""
        return f"{f' stage={stage}' if stage else ''}{ce_part}"
    if op == "G4":
        syn = str(op_data.get("syntax_node") or "")
        sem = str(op_data.get("semantics_node") or "")
        return f" {sem}<->{syn}" if (syn and sem) else ""
    if op == "G5":
        role = str(op_data.get("wing_role") or "")
        sq = str(op_data.get("square_id") or "")
        parts = [p for p in (role, sq) if p]
        return f" {'@'.join(parts)}" if parts else ""
    if op == "G6":
        scope = str(m.get("bridge_scope") or op_data.get("bridge_scope") or "")
        return f" {scope}" if scope else ""
    return ""


def _normalize_geometry_mutation_payload(action: str, raw_payload: Mapping[str, Any]) -> Dict[str, Any]:
    """Support both wrapped (`{morphism: {...}}` / `{square: {...}}`) and flat payloads."""
    payload = dict(raw_payload)
    if action == "geometry_put_morphism" and "morphism" not in payload:
        reserved = {"command", "update", "store"}
        morphism_obj = {k: v for k, v in payload.items() if k not in reserved}
        wrapped: Dict[str, Any] = {"morphism": morphism_obj}
        if "update" in payload:
            wrapped["update"] = bool(payload["update"])
        if "store" in payload:
            wrapped["store"] = payload["store"]
        return wrapped
    if action == "geometry_put_square" and "square" not in payload:
        reserved = {"command", "update", "store"}
        square_obj = {k: v for k, v in payload.items() if k not in reserved}
        wrapped = {"square": square_obj}
        if "update" in payload:
            wrapped["update"] = bool(payload["update"])
        if "store" in payload:
            wrapped["store"] = payload["store"]
        return wrapped
    return payload


def build_probe_plugin_spec(
    *,
    registry_override: Optional[Dict[str, Dict[str, Any]]] = None,
) -> PluginContributionSpec:
    """Construct the canonical `PluginContributionSpec` for `omb.probe`."""

    def _list_registry() -> Dict[str, Any]:
        if registry_override is not None:
            return {"sites": dict(registry_override)}
        return load_registry(include_legacy=True)

    # 1. OBSERVE: Overview of sites + optional site health, progress & theory-geometry check
    def _op_sites_overview(args: Mapping[str, Any]) -> PluginResult | PluginFailure:
        try:
            reg = _list_registry()
            site = args.get("site")
            manifest = args.get("manifest")
            if not site and not manifest:
                return PluginResult(
                    plugin_id=PROBE_PLUGIN_ID,
                    operation="probe_sites_overview",
                    effect=EffectKind.OBSERVE,
                    data={"registered_sites": reg.get("sites", {})},
                )
            mpath = _resolve_site_path(args, registry_override=reg.get("sites"))
            chk = dispatch_command(mpath, {"command": "probe.check"}, read_only=True)
            raw_data = load_site_manifest(mpath)
            fibration = is_fibration_site(raw_data)
            summary = (
                dispatch_command(mpath, {"command": "fibration.summary"}, read_only=True)
                if fibration
                else dispatch_command(mpath, {"command": "probe.describe", "limit": 20}, read_only=True)
            )
            out_data: Dict[str, Any] = {
                "manifest": str(mpath),
                "check": chk,
                "summary": summary,
            }
            geom_store = args.get("geometry_store")
            if fibration and (
                raw_data.get("theory_geometry")
                or geom_store
                or bool(args.get("include_geometry_check", False))
            ):
                gchk_payload: Dict[str, Any] = {"command": "probe.geometry.check"}
                if geom_store:
                    gchk_payload["store"] = str(geom_store)
                out_data["theory_geometry_check"] = dispatch_command(
                    mpath, gchk_payload, read_only=True
                )
            return PluginResult(
                plugin_id=PROBE_PLUGIN_ID,
                operation="probe_sites_overview",
                effect=EffectKind.OBSERVE,
                data=out_data,
                revision_sha256=_compute_site_revision_sha256(
                    mpath, raw_data=raw_data, store_override=geom_store
                ),
            )
        except AnimaError as exc:
            return _classify_anima_error(exc)

    # 2. OBSERVE: Dependency-aware work plan, frontier, gaps, Mermaid & 2-cell geometry decompose/path
    def _op_work_plan(args: Mapping[str, Any]) -> PluginResult | PluginFailure:
        try:
            reg = _list_registry()
            mpath = _resolve_site_path(args, registry_override=reg.get("sites"))
            raw_data = load_site_manifest(mpath)
            target = args.get("target")
            targets = args.get("targets")
            depth = args.get("depth")
            geom_store = args.get("geometry_store")
            geom_action = args.get("geometry_action")

            plan_res = dispatch_command(
                mpath,
                {"command": "fibration.plan", "target": target, "depth": depth},
                read_only=True,
            )
            gaps_res = dispatch_command(
                mpath,
                {"command": "fibration.gaps", "target": target},
                read_only=True,
            )
            mermaid_res = (
                dispatch_command(mpath, {"command": "fibration.render", "target": target}, read_only=True)
                if args.get("include_mermaid", True)
                else None
            )
            out_data: Dict[str, Any] = {
                "plan": plan_res,
                "gaps": gaps_res,
                **({"mermaid": mermaid_res["mermaid"]} if mermaid_res else {}),
            }

            has_geom = is_fibration_site(raw_data) and bool(
                raw_data.get("theory_geometry") or geom_store
            )
            effective_geom_action = (
                str(geom_action)
                if geom_action is not None
                else ("both" if has_geom and (target or targets) else None)
            )
            if effective_geom_action and effective_geom_action != "none":
                store_kw: Dict[str, Any] = {"store": str(geom_store)} if geom_store else {}
                target_kw: Dict[str, Any] = {}
                if targets is not None:
                    target_kw["targets"] = list(targets)
                elif target is not None:
                    target_kw["target"] = target

                if effective_geom_action == "check":
                    out_data["theory_geometry_check"] = dispatch_command(
                        mpath,
                        {"command": "probe.geometry.check", **store_kw},
                        read_only=True,
                    )
                elif effective_geom_action == "show":
                    out_data["theory_geometry"] = dispatch_command(
                        mpath,
                        {"command": "probe.geometry.show", "node": target, **store_kw},
                        read_only=True,
                    )
                if effective_geom_action in ("decompose", "both"):
                    out_data["geometry_decompose"] = dispatch_command(
                        mpath,
                        {
                            "command": "probe.geometry.decompose",
                            **target_kw,
                            "depth": depth,
                            "stop_at_solid": bool(args.get("stop_at_solid", False)),
                            **store_kw,
                        },
                        read_only=True,
                    )
                if effective_geom_action in ("path", "both"):
                    out_data["geometry_path"] = dispatch_command(
                        mpath,
                        {
                            "command": "probe.geometry.path",
                            **target_kw,
                            "depth": depth,
                            "enable_bridge_shortcuts": bool(args.get("enable_bridge_shortcuts", True)),
                            "include_soft": bool(args.get("include_soft", False)),
                            **store_kw,
                        },
                        read_only=True,
                    )

            return PluginResult(
                plugin_id=PROBE_PLUGIN_ID,
                operation="probe_work_plan",
                effect=EffectKind.OBSERVE,
                data=out_data,
                revision_sha256=_compute_site_revision_sha256(
                    mpath, raw_data=raw_data, store_override=geom_store
                ),
            )
        except AnimaError as exc:
            return _classify_anima_error(exc)

    # 3. OBSERVE: Live zero-copy inspection of node / local / cover / source slices & theory-geometry items
    def _op_work_inspect(args: Mapping[str, Any]) -> PluginResult | PluginFailure:
        try:
            reg = _list_registry()
            mpath = _resolve_site_path(args, registry_override=reg.get("sites"))
            raw_data = load_site_manifest(mpath)
            fibration = is_fibration_site(raw_data)
            target = str(args.get("target") or "")
            view = str(args.get("view") or "local")
            focus = str(args.get("focus") or "")
            limit = int(args.get("limit") or 2400)
            geom_id = args.get("geometry_id")
            geom_op = args.get("geometry_operator")
            geom_store = args.get("geometry_store")
            store_kw: Dict[str, Any] = {"store": str(geom_store)} if geom_store else {}

            if view == "geometry":
                geom_detail = dispatch_command(
                    mpath,
                    {
                        "command": "probe.geometry.show",
                        "id": geom_id,
                        "node": target or None,
                        "operator": geom_op,
                        **store_kw,
                    },
                    read_only=True,
                )
                node_detail = None
                if fibration and target and not geom_id and not geom_op:
                    try:
                        node_detail = dispatch_command(
                            mpath,
                            {"command": "fibration.show", "node": target},
                            read_only=True,
                        )
                    except AnimaError:
                        node_detail = None
                return PluginResult(
                    plugin_id=PROBE_PLUGIN_ID,
                    operation="probe_work_inspect",
                    effect=EffectKind.OBSERVE,
                    data={"node": node_detail, "slice": None, "theory_geometry": geom_detail},
                    revision_sha256=_compute_site_revision_sha256(
                        mpath, raw_data=raw_data, store_override=geom_store
                    ),
                )

            read_out = dispatch_command(
                mpath,
                {
                    "command": "probe.read",
                    "target": target,
                    "view": view,
                    "focus": focus,
                    "limit": limit,
                    "structured": True,
                },
                read_only=True,
            )
            node_detail = None
            if fibration and target and view == "local":
                try:
                    node_detail = dispatch_command(
                        mpath,
                        {"command": "fibration.show", "node": target},
                        read_only=True,
                    )
                except AnimaError:
                    node_detail = None

            out_data: Dict[str, Any] = {"node": node_detail, "slice": read_out}
            if fibration and (raw_data.get("theory_geometry") or geom_store):
                if geom_id or geom_op or (target and node_detail is not None):
                    out_data["theory_geometry"] = dispatch_command(
                        mpath,
                        {
                            "command": "probe.geometry.show",
                            "id": geom_id,
                            "node": target if (target and not geom_id and not geom_op) else None,
                            "operator": geom_op,
                            **store_kw,
                        },
                        read_only=True,
                    )

            return PluginResult(
                plugin_id=PROBE_PLUGIN_ID,
                operation="probe_work_inspect",
                effect=EffectKind.OBSERVE,
                data=out_data,
                revision_sha256=_compute_site_revision_sha256(
                    mpath, raw_data=raw_data, store_override=geom_store
                ),
            )
        except AnimaError as exc:
            return _classify_anima_error(exc)

    # 4. OBSERVE: Orthogonal Context Sheaf, Diagnostic Solidity & Theory Geometry resolution
    def _op_context_resolve(args: Mapping[str, Any]) -> PluginResult | PluginFailure:
        try:
            reg = _list_registry()
            mpath = _resolve_site_path(args, registry_override=reg.get("sites"))
            raw_data = load_site_manifest(mpath)
            fibration = is_fibration_site(raw_data)
            target = args.get("target")
            hops = int(args.get("hops") or 1)
            geom_store = args.get("geometry_store")
            geom_action = str(args.get("geometry_action") or "").strip()
            geom_id = args.get("geometry_id")
            geom_op = args.get("geometry_operator")
            depth = args.get("depth")
            out: Dict[str, Any] = {"open_world": True, "adopted": False}

            if raw_data.get("context_sheaf"):
                payload: Dict[str, Any] = {
                    "command": "probe.context.resolve",
                    "hops": hops,
                    "include_content": bool(args.get("include_content", False)),
                }
                if fibration:
                    payload["node"] = target
                else:
                    payload["local"] = target
                out["context_sheaf"] = dispatch_command(mpath, payload, read_only=True)
            else:
                out["context_sheaf"] = {"attached": False, "patches": []}

            if fibration and raw_data.get("diagnostic_solidity"):
                out["diagnostic_solidity"] = dispatch_command(
                    mpath,
                    {"command": "probe.diagnose.show", "node": target},
                    read_only=True,
                )

            if fibration and (raw_data.get("theory_geometry") or geom_store or geom_action):
                store_kw: Dict[str, Any] = {"store": str(geom_store)} if geom_store else {}
                if not geom_action or geom_action in ("show", "all"):
                    out["theory_geometry"] = dispatch_command(
                        mpath,
                        {
                            "command": "probe.geometry.show",
                            "id": geom_id,
                            "node": target if (target and not geom_id and not geom_op) else None,
                            "operator": geom_op,
                            **store_kw,
                        },
                        read_only=True,
                    )
                if geom_action in ("check", "all"):
                    out["theory_geometry_check"] = dispatch_command(
                        mpath,
                        {"command": "probe.geometry.check", **store_kw},
                        read_only=True,
                    )
                if geom_action in ("decompose", "all"):
                    out["geometry_decompose"] = dispatch_command(
                        mpath,
                        {
                            "command": "probe.geometry.decompose",
                            **({"target": target} if target else {}),
                            "depth": depth,
                            "stop_at_solid": bool(args.get("stop_at_solid", False)),
                            **store_kw,
                        },
                        read_only=True,
                    )
                if geom_action in ("path", "all"):
                    out["geometry_path"] = dispatch_command(
                        mpath,
                        {
                            "command": "probe.geometry.path",
                            **({"target": target} if target else {}),
                            "depth": depth,
                            "enable_bridge_shortcuts": bool(args.get("enable_bridge_shortcuts", True)),
                            **store_kw,
                        },
                        read_only=True,
                    )

            return PluginResult(
                plugin_id=PROBE_PLUGIN_ID,
                operation="probe_context_resolve",
                effect=EffectKind.OBSERVE,
                data=out,
                revision_sha256=_compute_site_revision_sha256(
                    mpath, raw_data=raw_data, store_override=geom_store
                ),
                open_world=True,
                adopted=False,
            )
        except AnimaError as exc:
            return _classify_anima_error(exc)

    # 5. MUTATE: Bootstrap a new localization/cover or fibration work site
    def _op_site_bootstrap(args: Mapping[str, Any]) -> PluginResult | PluginFailure:
        try:
            mpath = Path(str(args["manifest"])).expanduser().resolve()
            probe_kind = str(args.get("probe_kind") or "fibration")
            scope = str(args.get("scope") or "")
            overwrite = bool(args.get("overwrite", False))

            if mpath.exists() and not overwrite:
                raise AnimaError("file_exists", f"Manifest already exists: {mpath}")

            mpath.parent.mkdir(parents=True, exist_ok=True)
            if probe_kind in ("localization", "cover"):
                init_localization_site(
                    mpath,
                    probe_kind=probe_kind,
                    scope=scope,
                    env_ref=args.get("env"),
                    overwrite=overwrite,
                )
            else:
                root_dir = str(Path(str(args.get("root") or mpath.parent)).expanduser().resolve())
                fibration_kind = str(args.get("fibration_kind") or "development")
                init_fibration_site(
                    mpath,
                    kind=fibration_kind,
                    scope=scope or "Structured fibration work organization site.",
                    env_ref=str(args["env"]) if args.get("env") else None,
                    roots={"default": root_dir},
                    overwrite=overwrite,
                )

            site_name = args.get("site")
            if site_name:
                if registry_override is not None:
                    registry_override[str(site_name)] = {
                        "manifest": str(mpath),
                        "description": scope,
                    }
                else:
                    register_site(str(site_name), mpath, description=scope)

            return PluginResult(
                plugin_id=PROBE_PLUGIN_ID,
                operation="probe_site_bootstrap",
                effect=EffectKind.MUTATE,
                data={"manifest": str(mpath), "site": site_name, "probe_kind": probe_kind},
                revision_sha256=_compute_site_revision_sha256(mpath),
            )
        except AnimaError as exc:
            return _classify_anima_error(exc)

    # 6. MUTATE: Organize fibration nodes, edges, document links & theory-geometry 1-morphisms/2-squares
    def _op_fibration_organize(args: Mapping[str, Any]) -> PluginResult | PluginFailure:
        try:
            reg = _list_registry()
            mpath = _resolve_site_path(args, registry_override=reg.get("sites"))
            action = str(args["action"])
            cmd_map = {
                "node_add": "fibration.node.add",
                "node_update": "fibration.node.update",
                "edge_add": "fibration.edge.add",
                "edge_remove": "fibration.edge.remove",
                "link_doc": "fibration.link",
                "geometry_init": "probe.geometry.init",
                "geometry_put_morphism": "probe.geometry.put_morphism",
                "geometry_put_square": "probe.geometry.put_square",
            }
            raw_payload = dict(args.get("payload") or {})
            payload = _normalize_geometry_mutation_payload(action, raw_payload)
            payload["command"] = cmd_map[action]
            res = dispatch_command(mpath, payload, read_only=False)
            store_override = payload.get("store") or (
                res.get("store") if isinstance(res, Mapping) else None
            )
            return PluginResult(
                plugin_id=PROBE_PLUGIN_ID,
                operation="probe_fibration_organize",
                effect=EffectKind.MUTATE,
                data=res,
                revision_sha256=_compute_site_revision_sha256(
                    mpath, store_override=store_override
                ),
            )
        except KeyError as exc:
            return PluginFailure(
                plugin_id=PROBE_PLUGIN_ID,
                category=FailureCategory.DOMAIN_REJECTION,
                code="missing_action_parameter",
                message=f"Missing required field inside payload: {exc}",
            )
        except AnimaError as exc:
            return _classify_anima_error(exc)

    # 7. MUTATE: Record work progress & evidence on a fibration node
    def _op_progress_record(args: Mapping[str, Any]) -> PluginResult | PluginFailure:
        try:
            reg = _list_registry()
            mpath = _resolve_site_path(args, registry_override=reg.get("sites"))
            expected_sha = args.get("expected_sha256")
            if expected_sha:
                raw_sha = _sha256_file(mpath)
                comp_sha = _compute_site_revision_sha256(mpath)
                if str(expected_sha) not in (raw_sha, comp_sha):
                    return PluginFailure(
                        plugin_id=PROBE_PLUGIN_ID,
                        category=FailureCategory.STALENESS_CONFLICT,
                        code="manifest_sha256_mismatch",
                        message="Site manifest changed since it was last read; reload before recording progress.",
                        details={"expected": expected_sha, "actual": comp_sha, "manifest_sha256": raw_sha},
                    )
            res = dispatch_command(
                mpath,
                {
                    "command": "fibration.progress",
                    "node": args["node"],
                    "status": args.get("status"),
                    "summary": args.get("summary") or "",
                    "check_result": args.get("check_result"),
                    "note": args.get("note") or "",
                    "next_focus": args.get("next_focus") or "",
                    "evidence": list(args.get("evidence") or []),
                    "set_current": bool(args.get("set_current", False)),
                    "sync": bool(args.get("sync", False)),
                },
                read_only=False,
            )
            return PluginResult(
                plugin_id=PROBE_PLUGIN_ID,
                operation="probe_progress_record",
                effect=EffectKind.MUTATE,
                data=res,
                revision_sha256=_compute_site_revision_sha256(mpath),
            )
        except AnimaError as exc:
            return _classify_anima_error(exc)

    # 8. MUTATE: Organize localized neighborhoods, covers, observations & context patches
    def _op_local_organize(args: Mapping[str, Any]) -> PluginResult | PluginFailure:
        try:
            reg = _list_registry()
            mpath = _resolve_site_path(args, registry_override=reg.get("sites"))
            action = str(args["action"])
            cmd_map = {
                "local_add": "probe.local.add",
                "cover_add": "probe.cover.add",
                "observe_record": "probe.observe.record",
                "context_put": "probe.context.put",
                "context_glue": "probe.context.glue",
            }
            payload = dict(args.get("payload") or {})
            payload["command"] = cmd_map[action]
            res = dispatch_command(mpath, payload, read_only=False)
            return PluginResult(
                plugin_id=PROBE_PLUGIN_ID,
                operation="probe_local_organize",
                effect=EffectKind.MUTATE,
                data=res,
                revision_sha256=_compute_site_revision_sha256(mpath),
            )
        except KeyError as exc:
            return PluginFailure(
                plugin_id=PROBE_PLUGIN_ID,
                category=FailureCategory.DOMAIN_REJECTION,
                code="missing_action_parameter",
                message=f"Missing required field inside payload: {exc}",
            )
        except AnimaError as exc:
            return _classify_anima_error(exc)

    # F_Context builder: builds bounded `[Active Probe Work Context]` block (including `theory-geometry/1`)
    def _build_turn_context(
        req: Mapping[str, Any],
        budget_chars: int,
    ) -> Tuple[str, str, Dict[str, Any]] | PluginFailure:
        try:
            reg = _list_registry()
            mpath = _resolve_site_path(req, registry_override=reg.get("sites"))
            raw_data = load_site_manifest(mpath)
            geom_store = req.get("geometry_store")
            sha = _compute_site_revision_sha256(
                mpath, raw_data=raw_data, store_override=geom_store
            )
            fibration = is_fibration_site(raw_data)
            site_label = str(req.get("site") or mpath.stem)
            active_target = str(req.get("active_target") or "")
            focus = str(req.get("focus") or "")
            view = str(req.get("view") or "local")
            draft_note = str(req.get("draft_note") or "").strip()
            target_key = f"{site_label}:{active_target or 'ALL'}:{view}:{focus}"
            if draft_note:
                draft_sig = hashlib.sha256(draft_note.encode("utf-8")).hexdigest()[:8]
                target_key = f"{target_key}:draft={draft_sig}"

            lines: List[str] = [
                f"[Active Probe Work Context · site={site_label} · "
                f"kind={'fibration' if fibration else raw_data.get('probe_kind', 'localization')} · "
                f"sha256={sha[:12]} · open_world=true · adopted=false]"
            ]

            geom_meta: Optional[Dict[str, Any]] = None

            if fibration:
                summary = dispatch_command(mpath, {"command": "fibration.summary"}, read_only=True)
                counts = summary.get("counts", {})
                frontier = summary.get("ready_frontier") or summary.get("frontier") or []
                lines.append(
                    f"- Site Progress: total={summary.get('total_nodes', len(raw_data.get('nodes', [])))} "
                    f"counts={counts} ready_frontier={frontier}"
                )
                if active_target:
                    node = dispatch_command(
                        mpath,
                        {"command": "fibration.show", "node": active_target},
                        read_only=True,
                    )
                    lines.append(
                        f"- Focused Work Node [{node['id']}]: {node.get('title')} "
                        f"(status={node.get('status')})"
                    )
                    lines.append(f"  - Scope: {node.get('scope')}")
                    lines.append(f"  - Done When: {node.get('done_when')}")
                    reqs = [
                        f"{e['from']} ({e.get('deliverable', '')})"
                        for e in raw_data.get("edges", [])
                        if e.get("to") == active_target
                    ]
                    if reqs:
                        lines.append(f"  - Direct Prerequisites: {'; '.join(reqs)}")
                    uses = node.get("references") or node.get("uses") or []
                    if uses:
                        anchors = [
                            f"{u.get('document')}#{u.get('heading') or ''}".rstrip("#")
                            for u in uses[:4]
                        ]
                        lines.append(f"  - Attached SourceRefs: {', '.join(anchors)}")

                if raw_data.get("context_sheaf") and active_target:
                    ctx = dispatch_command(
                        mpath,
                        {"command": "probe.context.resolve", "node": active_target, "hops": 1},
                        read_only=True,
                    )
                    patches = ctx.get("patches") or []
                    if patches:
                        pids = [str(p.get("id")) for p in patches[:4]]
                        lines.append(f"  - Context Sheaf (1-hop): {', '.join(pids)}")

                if raw_data.get("theory_geometry") or geom_store:
                    store_kw: Dict[str, Any] = (
                        {"store": str(geom_store)} if geom_store else {}
                    )
                    if active_target:
                        gshow = dispatch_command(
                            mpath,
                            {
                                "command": "probe.geometry.show",
                                "node": active_target,
                                **store_kw,
                            },
                            read_only=True,
                        )
                        dnode = gshow.get("doctrine_node") or {}
                        dfam = str(dnode.get("doctrine_family") or "unspecified")
                        treg = str(dnode.get("truncation_regime") or "unspecified")
                        cproto = str(dnode.get("classical_prototype") or "").strip()
                        proto_part = f" · prototype={cproto}" if cproto else ""
                        lines.append(
                            f"  - Doctrine Geometry [{THEORY_GEOMETRY_SCHEMA}]: "
                            f"doctrine_family={dfam} · truncation_regime={treg}{proto_part}"
                        )

                        inc_m = list(gshow.get("incoming_morphisms") or [])
                        intra_m = list(gshow.get("intra_node_morphisms") or [])
                        out_m = list(gshow.get("outgoing_morphisms") or [])
                        all_m = inc_m + intra_m + out_m
                        if all_m:
                            m_items = [
                                f"{m['id']}[{m.get('operator')}/{m.get('geometric_kind')} "
                                f"{m.get('source')}->{m.get('target')}{_summarize_morphism_cue(m)}]"
                                for m in all_m[:6]
                            ]
                            more = f" (+{len(all_m) - 6} more)" if len(all_m) > 6 else ""
                            lines.append(
                                f"  - Associated G1-G6 Morphisms ({len(all_m)}): "
                                f"{'; '.join(m_items)}{more}"
                            )

                        sq_entries: List[Tuple[str, Dict[str, Any]]] = []
                        seen_sq: set[str] = set()
                        for role, key in (
                            ("apex", "pushout_squares_as_apex"),
                            ("wing", "pushout_squares_as_wing"),
                            ("base", "pushout_squares_as_base"),
                        ):
                            for sq in gshow.get(key) or []:
                                sid = str(sq.get("id") or "")
                                if sid and sid not in seen_sq:
                                    seen_sq.add(sid)
                                    sq_entries.append((role, sq))
                        if sq_entries:
                            lines.append(
                                f"  - 2-Cell Squares & Obstructions ({len(sq_entries)}):"
                            )
                            for role, sq in sq_entries[:4]:
                                ilaw = sq.get("interaction_law") or {}
                                st = str(ilaw.get("status") or "unspecified")
                                obs = str(ilaw.get("obstruction_invariant") or "").strip()
                                amalg = str(sq.get("amalgamation_kind") or "pushout")
                                wings_s = ",".join(str(w) for w in (sq.get("wings") or []))
                                lines.append(
                                    f"    * {sq['id']} (role={role}, kind={amalg}, status={st}, "
                                    f"base={sq.get('base')} -> wings=[{wings_s}] -> apex={sq.get('apex')}): "
                                    f"obstruction={obs[:140]}"
                                )

                        ops_present = sorted(
                            {str(m.get("operator")) for m in all_m if m.get("operator")},
                            key=lambda o: GEOMETRIC_OPERATORS.index(o) if o in GEOMETRIC_OPERATORS else 99,
                        )
                        geom_meta = {
                            "schema": THEORY_GEOMETRY_SCHEMA,
                            "doctrine_family": dnode.get("doctrine_family"),
                            "truncation_regime": dnode.get("truncation_regime"),
                            "classical_prototype": dnode.get("classical_prototype"),
                            "operators": ops_present,
                            "morphism_ids": [str(m.get("id")) for m in all_m if m.get("id")],
                            "squares": [
                                {
                                    "id": str(sq.get("id")),
                                    "role": role,
                                    "amalgamation_kind": sq.get("amalgamation_kind"),
                                    "status": (sq.get("interaction_law") or {}).get("status"),
                                    "obstruction_invariant": (
                                        (sq.get("interaction_law") or {}).get("obstruction_invariant")
                                    ),
                                }
                                for role, sq in sq_entries
                            ],
                            "open_world": True,
                            "truncation_level": 0,
                            "adopted": False,
                        }
                    else:
                        gchk = dispatch_command(
                            mpath,
                            {"command": "probe.geometry.check", **store_kw},
                            read_only=True,
                        )
                        lines.append(
                            f"- Theory Geometry [{THEORY_GEOMETRY_SCHEMA}]: "
                            f"doctrines={gchk.get('doctrine_nodes_count')} "
                            f"morphisms={gchk.get('morphisms_count')} "
                            f"squares={gchk.get('pushout_squares_count')} "
                            f"operators={gchk.get('operator_counts')} "
                            f"laws={gchk.get('interaction_law_status_counts')}"
                        )
                        geom_meta = {
                            "schema": THEORY_GEOMETRY_SCHEMA,
                            "doctrine_nodes_count": gchk.get("doctrine_nodes_count"),
                            "morphisms_count": gchk.get("morphisms_count"),
                            "pushout_squares_count": gchk.get("pushout_squares_count"),
                            "operator_counts": gchk.get("operator_counts"),
                            "interaction_law_status_counts": gchk.get("interaction_law_status_counts"),
                            "open_world": True,
                            "truncation_level": 0,
                            "adopted": False,
                        }
            else:
                chk = dispatch_command(mpath, {"command": "probe.check"}, read_only=True)
                lines.append(
                    f"- Localization Summary: locals={chk.get('locals')} "
                    f"covers={chk.get('covers')} stale={len(chk.get('stale_observations', []))}"
                )
                if active_target:
                    slice_text = dispatch_command(
                        mpath,
                        {
                            "command": "probe.read",
                            "target": active_target,
                            "view": view,
                            "focus": focus,
                            "limit": max(600, budget_chars // 2),
                        },
                        read_only=True,
                    )
                    lines.append(f"- Active Neighborhood [{active_target}]:\n{str(slice_text)[:1200]}")

            if draft_note:
                lines.append(f"- User Unsaved UI Draft Note (not yet recorded): {draft_note}")

            lines.append("[End of Active Probe Work Context]")
            meta: Dict[str, Any] = {
                "site": site_label,
                "probe_kind": "fibration" if fibration else raw_data.get("probe_kind", "localization"),
                "active_target": active_target,
                "target_key": target_key,
                "open_world": True,
                "adopted": False,
            }
            if geom_meta is not None:
                meta["theory_geometry"] = geom_meta
            return sha, "\n".join(lines), meta
        except AnimaError as exc:
            return _classify_anima_error(exc)

    # F_UI snapshot builder: exports complete read-only projection (including `theory_geometry_detail`)
    def _build_ui_snapshot(site_filter: Optional[str] = None) -> Dict[str, Any] | PluginFailure:
        try:
            reg = _list_registry()
            sites_map = reg.get("sites", {})
            snapshots: Dict[str, Any] = {}
            site_errors: Dict[str, Dict[str, Any]] = {}
            for sname, sinfo in sites_map.items():
                if site_filter and sname != site_filter:
                    continue
                raw_path = sinfo["manifest"] if isinstance(sinfo, Mapping) else str(sinfo)
                mpath = Path(raw_path).expanduser().resolve()
                if not mpath.exists():
                    continue
                try:
                    raw_data = load_site_manifest(mpath)
                    fibration = is_fibration_site(raw_data)
                    chk = dispatch_command(mpath, {"command": "probe.check"}, read_only=True)
                    manifest_sha = _sha256_file(mpath)
                    entry: Dict[str, Any] = {
                        "site": sname,
                        "description": sinfo.get("description", "") if isinstance(sinfo, Mapping) else "",
                        "manifest_path": str(mpath),
                        "manifest_sha256": manifest_sha,
                        "revision_sha256": _compute_site_revision_sha256(mpath, raw_data=raw_data),
                        "probe_kind": "fibration" if fibration else raw_data.get("probe_kind", "localization"),
                        "scope": raw_data.get("scope", ""),
                        "check": chk,
                        "open_world": True,
                        "adopted": False,
                    }
                    if fibration:
                        entry["summary"] = dispatch_command(
                            mpath, {"command": "fibration.summary"}, read_only=True
                        )
                        entry["plan"] = dispatch_command(
                            mpath, {"command": "fibration.plan"}, read_only=True
                        )
                        entry["kind"] = raw_data.get("kind")
                        raw_nodes = raw_data.get("nodes", [])
                        entry["nodes"] = [
                            {k: v for k, v in n.items() if k not in ("specification", "evidence", "current")}
                            if isinstance(n, Mapping)
                            else n
                            for n in raw_nodes
                        ]
                        entry["edges"] = raw_data.get("edges", [])
                        entry["views"] = raw_data.get("views", {})
                        entry["targets"] = raw_data.get("targets", {})
                        entry["current_section"] = raw_data.get("current_section")
                        entry["documents"] = raw_data.get("documents", [])
                        entry["progress_log"] = (raw_data.get("progress_log") or [])[-12:]
                    else:
                        entry["locals"] = raw_data.get("locals", {})
                        entry["covers"] = raw_data.get("covers", {})
                        entry["current_local"] = raw_data.get("current_local")
                        entry["observations"] = (raw_data.get("observations") or [])[-12:]

                    if raw_data.get("context_sheaf"):
                        ctx_list = dispatch_command(
                            mpath, {"command": "probe.context.list"}, read_only=True
                        )
                        entry["context_sheaf_items"] = ctx_list
                    if fibration and raw_data.get("diagnostic_solidity"):
                        entry["diagnostic_solidity_detail"] = dispatch_command(
                            mpath, {"command": "probe.diagnose.show"}, read_only=True
                        )
                    if fibration and raw_data.get("theory_geometry"):
                        _, roots = mount_site_env(raw_data, mpath)
                        gpath = resolve_geometry_store_path(raw_data, roots, must_exist=True)
                        gstore, _ = load_geometry_store(gpath)
                        gshow = dispatch_command(
                            mpath, {"command": "probe.geometry.show"}, read_only=True
                        )
                        gchk = dispatch_command(
                            mpath, {"command": "probe.geometry.check"}, read_only=True
                        )
                        geom_detail: Dict[str, Any] = {
                            **gstore,
                            "store": str(gpath),
                            "store_sha256": _sha256_file(gpath),
                            "morphisms_count": gshow.get("morphisms_count", len(gstore.get("morphisms", []))),
                            "pushout_squares_count": gshow.get(
                                "pushout_squares_count", len(gstore.get("pushout_squares", []))
                            ),
                            "pedagogical_templates": gshow.get("pedagogical_templates", []),
                            "check": gchk,
                            "open_world": True,
                            "truncation_level": 0,
                            "adopted": False,
                        }
                        entry["theory_geometry_detail"] = geom_detail
                    entry["attention"] = _compute_site_attention(entry, chk)
                    snapshots[sname] = entry
                except AnimaError as exc:
                    if site_filter is not None:
                        return _classify_anima_error(exc)
                    site_errors[sname] = _classify_anima_error(exc).to_dict()
                except Exception as exc:
                    if site_filter is not None:
                        raise
                    site_errors[sname] = {"ok": False, "code": "site_snapshot_error", "message": str(exc)}
            result: Dict[str, Any] = {
                "format": "omb.plugin.probe.ui-snapshot.v1",
                "plugin_id": PROBE_PLUGIN_ID,
                "sites": snapshots,
            }
            if site_errors:
                result["site_errors"] = site_errors
            return result
        except AnimaError as exc:
            return _classify_anima_error(exc)

    site_selector_props: Dict[str, Any] = {
        "site": {
            "type": "string",
            "maxLength": 128,
            "description": "Registered probe-site name (e.g. 'omb-evolution', 'ipc-dev', 'math-tutor').",
        },
        "manifest": {
            "type": "string",
            "maxLength": 1024,
            "description": "Explicit absolute path to a probe-site manifest JSON when not using a registered site.",
        },
    }

    operations = (
        OperationSpec(
            name="probe_sites_overview",
            title="Inspect Probe Sites Overview",
            description=(
                "List all registered Probe work/knowledge sites, or inspect health, SHA-256 revision, "
                "progress summary, and attached theory-geometry/1 check status of one site."
            ),
            effect=EffectKind.OBSERVE,
            input_schema={
                "type": "object",
                "additionalProperties": False,
                "properties": {
                    **site_selector_props,
                    "include_geometry_check": {
                        "type": "boolean",
                        "description": "Run full probe.geometry.check validation on theory-geometry/1 sites.",
                    },
                    "geometry_store": {
                        "type": "string",
                        "maxLength": 1024,
                        "description": "Optional explicit path to a theory-geometry-store.json sidecar.",
                    },
                },
            },
            handler=_op_sites_overview,
        ),
        OperationSpec(
            name="probe_work_plan",
            title="Compute Probe Dependency Plan, 2-Cell Decomposition & Path",
            description=(
                "Compute dependency-aware execution order, ready frontier, specification gaps, Mermaid topology, "
                "and optional theory-geometry/1 2-cell orthogonal decomposition (`probe.geometry.decompose`) "
                "or Morita-aware path (`probe.geometry.path`)."
            ),
            effect=EffectKind.OBSERVE,
            input_schema={
                "type": "object",
                "additionalProperties": False,
                "properties": {
                    **site_selector_props,
                    "target": {
                        "type": "string",
                        "maxLength": 128,
                        "description": "Optional target node ID or view name to scope the plan.",
                    },
                    "targets": {
                        "type": "array",
                        "maxItems": 32,
                        "items": {"type": "string"},
                        "description": "Optional target node list for multi-target geometry decompose/path.",
                    },
                    "depth": {
                        "type": "string",
                        "maxLength": 32,
                        "description": "Optional diagnostic solidity depth (e.g. L1, L2, L3, L4).",
                    },
                    "include_mermaid": {
                        "type": "boolean",
                        "description": "Include Mermaid flowchart source for topology visualization.",
                    },
                    "geometry_action": {
                        "type": "string",
                        "enum": ["none", "check", "show", "decompose", "path", "both"],
                        "description": "Optional theory-geometry/1 query mode on fibration sites.",
                    },
                    "stop_at_solid": {
                        "type": "boolean",
                        "description": "Stop 2-cell decomposition at nodes already solid at requested depth.",
                    },
                    "enable_bridge_shortcuts": {
                        "type": "boolean",
                        "description": "Allow verified solid G6 Morita bridges to bypass hard prerequisites in geometry path.",
                    },
                    "include_soft": {
                        "type": "boolean",
                        "description": "Include soft advisory edges during geometry path synthesis.",
                    },
                    "geometry_store": {
                        "type": "string",
                        "maxLength": 1024,
                        "description": "Optional explicit path to a theory-geometry-store.json sidecar.",
                    },
                },
            },
            handler=_op_work_plan,
        ),
        OperationSpec(
            name="probe_work_inspect",
            title="Inspect Probe Work Node, Local Slice or Theory Geometry",
            description=(
                "Zero-copy live read of a fibration work node, localized neighborhood/cover, or "
                "theory-geometry/1 node/morphism/pushout-square across local/source/catalog/manuscript/citations/geometry views."
            ),
            effect=EffectKind.OBSERVE,
            input_schema={
                "type": "object",
                "additionalProperties": False,
                "properties": {
                    **site_selector_props,
                    "target": {
                        "type": "string",
                        "maxLength": 256,
                        "description": "Node ID, local ID, cover ID, or manuscript resource target.",
                    },
                    "view": {
                        "type": "string",
                        "enum": ["local", "source", "catalog", "manuscript", "citations", "geometry"],
                        "description": "Live zero-copy projection view ('geometry' runs probe.geometry.show directly).",
                    },
                    "focus": {
                        "type": "string",
                        "maxLength": 256,
                        "description": "Optional focus keyword or anchor filter.",
                    },
                    "limit": {
                        "type": "integer",
                        "description": "Character limit for the returned slice (default 2400).",
                    },
                    "geometry_id": {
                        "type": "string",
                        "maxLength": 128,
                        "description": "Optional theory-geometry/1 morphism ID (GM-*) or pushout square ID (SQ-*).",
                    },
                    "geometry_operator": {
                        "type": "string",
                        "enum": ["G1", "G2", "G3", "G4", "G5", "G6"],
                        "description": "Optional primitive geometric operator filter (G1..G6).",
                    },
                    "geometry_store": {
                        "type": "string",
                        "maxLength": 1024,
                        "description": "Optional explicit path to a theory-geometry-store.json sidecar.",
                    },
                },
            },
            handler=_op_work_inspect,
        ),
        OperationSpec(
            name="probe_context_resolve",
            title="Resolve Probe Context Sheaf, Solidity & Theory Geometry",
            description=(
                "Resolve k-hop orthogonal Context Sheaf patches, Diagnostic Solidity state, and "
                "theory-geometry/1 doctrine profile, G1-G6 morphisms, SQ-* 2-cell squares, decomposition, or path."
            ),
            effect=EffectKind.OBSERVE,
            input_schema={
                "type": "object",
                "additionalProperties": False,
                "properties": {
                    **site_selector_props,
                    "target": {
                        "type": "string",
                        "maxLength": 128,
                        "description": "Target fibration node ID or localization ID.",
                    },
                    "hops": {
                        "type": "integer",
                        "description": "Neighborhood hop radius (default 1).",
                    },
                    "include_content": {
                        "type": "boolean",
                        "description": "Whether to inline resolved source excerpts.",
                    },
                    "geometry_action": {
                        "type": "string",
                        "enum": ["show", "check", "decompose", "path", "all"],
                        "description": "Optional theory-geometry/1 command selector.",
                    },
                    "geometry_id": {
                        "type": "string",
                        "maxLength": 128,
                        "description": "Optional morphism ID (GM-*) or pushout square ID (SQ-*) for geometry show.",
                    },
                    "geometry_operator": {
                        "type": "string",
                        "enum": ["G1", "G2", "G3", "G4", "G5", "G6"],
                        "description": "Optional primitive geometric operator filter (G1..G6).",
                    },
                    "depth": {
                        "type": "string",
                        "maxLength": 32,
                        "description": "Optional solidity depth (e.g. L1, L2, L3, L4) for geometry decompose/path.",
                    },
                    "stop_at_solid": {
                        "type": "boolean",
                        "description": "Stop 2-cell decomposition at solid frontier nodes.",
                    },
                    "enable_bridge_shortcuts": {
                        "type": "boolean",
                        "description": "Enable verified solid G6 Morita shortcut routing in geometry path.",
                    },
                    "geometry_store": {
                        "type": "string",
                        "maxLength": 1024,
                        "description": "Optional explicit path to a theory-geometry-store.json sidecar.",
                    },
                },
            },
            handler=_op_context_resolve,
        ),
        OperationSpec(
            name="probe_site_bootstrap",
            title="Bootstrap Probe Work Site",
            description="Initialize and optionally register a new fibration work tree or localization/cover site manifest.",
            effect=EffectKind.MUTATE,
            input_schema={
                "type": "object",
                "additionalProperties": False,
                "required": ["manifest"],
                "properties": {
                    "manifest": {
                        "type": "string",
                        "maxLength": 1024,
                        "description": "Absolute path for the new manifest JSON.",
                    },
                    "site": {
                        "type": "string",
                        "maxLength": 64,
                        "description": "Optional global site registry name.",
                    },
                    "probe_kind": {
                        "type": "string",
                        "enum": ["fibration", "localization", "cover"],
                        "description": "Site organization kind.",
                    },
                    "fibration_kind": {
                        "type": "string",
                        "enum": ["development", "knowledge"],
                        "description": "Profile when probe_kind is 'fibration' (default 'development').",
                    },
                    "scope": {
                        "type": "string",
                        "maxLength": 512,
                        "description": "Human-readable scope statement of this work site.",
                    },
                    "root": {
                        "type": "string",
                        "maxLength": 1024,
                        "description": "Default project root directory.",
                    },
                    "env": {
                        "type": "string",
                        "maxLength": 128,
                        "description": "Optional mounted anima-env name.",
                    },
                    "overwrite": {
                        "type": "boolean",
                        "description": "Whether to overwrite an existing manifest file.",
                    },
                },
            },
            handler=_op_site_bootstrap,
        ),
        OperationSpec(
            name="probe_fibration_organize",
            title="Organize Fibration Nodes, Dependencies & Theory Geometry",
            description=(
                "Add/update work nodes, add/remove typed dependency edges, link source documents, or "
                "initialize/upsert theory-geometry/1 G1-G6 morphisms (`probe.geometry.put_morphism`) "
                "and 2-cell pushout/tensor squares (`probe.geometry.put_square`)."
            ),
            effect=EffectKind.MUTATE,
            input_schema={
                "type": "object",
                "additionalProperties": False,
                "required": ["action", "payload"],
                "properties": {
                    **site_selector_props,
                    "action": {
                        "type": "string",
                        "enum": [
                            "node_add",
                            "node_update",
                            "edge_add",
                            "edge_remove",
                            "link_doc",
                            "geometry_init",
                            "geometry_put_morphism",
                            "geometry_put_square",
                        ],
                        "description": "Structural fibration or theory-geometry/1 mutation operation.",
                    },
                    "payload": {
                        "type": "object",
                        "description": "Operation-specific fields forwarded to probe-site fibration or theory-geometry.",
                    },
                },
            },
            handler=_op_fibration_organize,
        ),
        OperationSpec(
            name="probe_progress_record",
            title="Record Work Node Progress",
            description="Record status transition, check result, evidence anchors, and optional Markdown sync for a fibration work node.",
            effect=EffectKind.MUTATE,
            input_schema={
                "type": "object",
                "additionalProperties": False,
                "required": ["node"],
                "properties": {
                    **site_selector_props,
                    "node": {
                        "type": "string",
                        "maxLength": 128,
                        "description": "Work node ID to update.",
                    },
                    "status": {
                        "type": "string",
                        "maxLength": 64,
                        "description": "Updated node status (e.g. in_progress, complete, blocked, mastered).",
                    },
                    "note": {
                        "type": "string",
                        "maxLength": 1000,
                        "description": "Optional progress note.",
                    },
                    "summary": {
                        "type": "string",
                        "maxLength": 1000,
                        "description": "Concise summary of verified work or findings.",
                    },
                    "check_result": {
                        "type": "string",
                        "maxLength": 64,
                        "description": "Verification outcome (e.g. pass, fail, partial).",
                    },
                    "next_focus": {
                        "type": "string",
                        "maxLength": 256,
                        "description": "Recommended next step.",
                    },
                    "evidence": {
                        "type": "array",
                        "maxItems": 20,
                        "items": {"type": "string"},
                        "description": "Verified file/test/commit evidence paths.",
                    },
                    "expected_sha256": {
                        "type": "string",
                        "maxLength": 64,
                        "description": "Optional optimistic concurrency guard on manifest or composite site SHA-256.",
                    },
                    "set_current": {
                        "type": "boolean",
                        "description": "Mark this node as current focus.",
                    },
                    "sync": {
                        "type": "boolean",
                        "description": "Atomically sync linked Markdown progress dashboard.",
                    },
                },
            },
            handler=_op_progress_record,
        ),
        OperationSpec(
            name="probe_local_organize",
            title="Organize Local Neighborhoods, Covers & Context Patches",
            description="Manage localized neighborhoods, covering families, SHA-256 observations, or Context Sheaf patches/gluings.",
            effect=EffectKind.MUTATE,
            input_schema={
                "type": "object",
                "additionalProperties": False,
                "required": ["action", "payload"],
                "properties": {
                    **site_selector_props,
                    "action": {
                        "type": "string",
                        "enum": ["local_add", "cover_add", "observe_record", "context_put", "context_glue"],
                        "description": "Localization or context-sheaf mutation.",
                    },
                    "payload": {
                        "type": "object",
                        "description": "Fields for the selected localization or context-sheaf operation.",
                    },
                },
            },
            handler=_op_local_organize,
        ),
    )

    ui_tabs = (
        {"id": "topology", "label": "事务拓扑与二阶流形"},
        {"id": "slices", "label": "原稿截面与局部覆盖"},
        {"id": "sheaf", "label": "伴随语境层与稳固度"},
    )

    return PluginContributionSpec(
        plugin_id=PROBE_PLUGIN_ID,
        version="0.2.0",
        title="Probe 事务工作套件",
        rail_icon="network",
        context_format=PROBE_CONTEXT_FORMAT,
        domain_objects=(
            "ProbeSiteRef",
            "FibrationWorkNode",
            "DependencyEdge",
            "DoctrineTheoryNode",
            "GeometricMorphism",
            "PushoutSquare2Cell",
            "LocalizedNeighborhood",
            "CoveringFamily",
            "ContextSheafPatch",
            "ProbeTurnContextEnvelope",
        ),
        operations=operations,
        ui_tabs=ui_tabs,
        context_builder=_build_turn_context,
        ui_snapshot_builder=_build_ui_snapshot,
        max_context_chars=3200,
    )


def export_ui_bundle_data(
    site_filter: Optional[str] = None,
    *,
    registry_override: Optional[Dict[str, Dict[str, Any]]] = None,
    snapshot_cache: Optional[Dict[str, Tuple[str, Dict[str, Any]]]] = None,
    site_revisions: Optional[Mapping[str, str]] = None,
) -> Dict[str, Any]:
    """Export combined UI surface manifest + live read-only site snapshots.

    When `snapshot_cache` (`dict[site, (revision_sha256, site_snapshot)]`) is provided,
    reuses unchanged site snapshots in O(1) memory while recomputing only mutated sites (`docs/14` §4.3).
    """
    from omb_plugins.core.plugin_functor import derive_ui_surface_manifest

    spec = build_probe_plugin_spec(registry_override=registry_override)
    manifest = derive_ui_surface_manifest(spec)

    if snapshot_cache is None:
        snap = spec.ui_snapshot_builder(site_filter)
        if isinstance(snap, PluginFailure):
            raise RuntimeError(f"Failed to export UI snapshot: {snap.to_dict()}")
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
            rev_sha = (
                site_revisions[sname]
                if site_revisions is not None and sname in site_revisions
                else _compute_site_revision_sha256(mpath)
            )
            cached_entry = snapshot_cache.get(sname)
            if cached_entry is not None and cached_entry[0] == rev_sha:
                assembled[sname] = cached_entry[1]
                continue
            single = spec.ui_snapshot_builder(sname)
            if isinstance(single, PluginFailure):
                if site_filter is not None:
                    raise RuntimeError(f"Failed to export UI snapshot for {sname}: {single.to_dict()}")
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

    return {
        "surface": {
            "format": manifest.format,
            "plugin_id": manifest.plugin_id,
            "version": manifest.version,
            "rail_id": manifest.rail_id,
            "title": manifest.title,
            "icon": manifest.icon,
            "context_format": manifest.context_format,
            "observe_operations": list(manifest.observe_operations),
            "mutate_operations": list(manifest.mutate_operations),
            "tabs": list(manifest.tabs),
        },
        "snapshot": snap,
    }
