#!/usr/bin/env python3
"""
Version-checked, idempotent auto-update monitor for OpenMausBot local patchsets.

Handles BOTH delivery channels safely without ever repeatedly updating the same version
and without ever interrupting an active bot/room turn:
  1. Local hot-updates (`openmausbot-patches/updates/*/update-manifest.json`)
     - Pure UI updates (same serverEntrySha256): staged immediately with zero restart.
     - Server updates (new serverEntrySha256): waits for idle confirmation, then runs
       atomic-turn drain reload via `apply-local-update.py`.
  2. Signed Desktop `.app` candidates (`openmausbot-patches/releases/*/verified-candidate.json`)
     - Verifies live baseVersion, live CDHash, allowedCurrentCdhashes, monotonic patch rank,
       and persistent state ledger (`~/.openmausbot/local-updates/auto-update-state.json`).
     - Waits for consecutive idle confirmations across all bots/rooms/queues, sends a single
       graceful SIGTERM to the main Electron process (triggering `app.quit()`), atomically
       swaps via `promote-desktop.py install`, verifies post-swap CDHash, records completion,
       and relaunches OpenMausBot if it was running before the swap.
"""
from __future__ import annotations

import argparse
import fcntl
import hashlib
import json
import os
import plistlib
import re
import signal
import subprocess
import sys
import tempfile
import time
import urllib.request
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

SCRIPT_DIR = Path(__file__).resolve().parent
PATCHES_ROOT = SCRIPT_DIR.parent
DEFAULT_APP = Path("/Applications/OpenMausBot.app")
DEFAULT_DATA_DIR = Path.home() / ".openmausbot"
DEFAULT_PORT = 8799
OFFICIAL_TEAM_ID = "993D98NH4J"
LAUNCH_AGENT_LABEL = "com.openmausbot.local-auto-updater"
LAUNCH_AGENT_PLIST = Path.home() / "Library" / "LaunchAgents" / f"{LAUNCH_AGENT_LABEL}.plist"
PATCH_NUM_RE = re.compile(r"PATCH-(\d+)", re.IGNORECASE)
RELEASE_NUM_RE = re.compile(r"(?:hotupdate|patchset)-(?:\d+-)?(\d+)", re.IGNORECASE)
MAX_LOG_BYTES = 512 * 1024
OFFLINE_MAINTENANCE_CAPABILITY = "offline-maintenance-v1"
STATE_UPDATE_STRATEGIES = (
    "drain-maintenance-reload",
    "graceful-quit-apply-relaunch",
    "full-app-restart",
    "online",
)


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def local_ts() -> str:
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def patch_rank(
    patches: list[str] | None,
    built_at: str = "",
    release_id: str = "",
    patch_level: int | None = None,
) -> tuple[int, int, str, str]:
    """Monotonic ordering key: (effectivePatchLevel, patchCount, builtAt, releaseId)."""
    nums: list[int] = []
    if isinstance(patch_level, int) and patch_level > 0:
        nums.append(patch_level)
    for item in patches or []:
        m = PATCH_NUM_RE.search(str(item))
        if m:
            nums.append(int(m.group(1)))
    if release_id:
        rm = RELEASE_NUM_RE.search(str(release_id))
        if rm:
            nums.append(int(rm.group(1)))
    max_num = max(nums) if nums else 0
    return (max_num, len(patches or []), str(built_at or ""), str(release_id or ""))


def patch_order_tuple(
    patches: list[str] | None,
    *,
    release_id: str = "",
    patch_level: int | None = None,
) -> tuple[int, int]:
    """Patch-level ordering independent of build timestamp: (effectivePatchLevel, patchCount)."""
    r = patch_rank(patches, release_id=release_id, patch_level=patch_level)
    return (r[0], r[1])


def normalize_version(raw: str | None) -> str:
    return str(raw or "").strip().lstrip("vV")


def hotupdate_fingerprint(release_id: str, ui_sha: str, srv_sha: str) -> str:
    return f"{release_id}:{ui_sha.lower()}:{srv_sha.lower()}"


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def state_update_fingerprint(update_id: str, manifest_sha: str, payload_sha: str) -> str:
    return f"{update_id}:{manifest_sha.lower()}:{payload_sha.lower()}"


def read_json(path: Path) -> dict[str, Any] | None:
    try:
        if not path.is_file():
            return None
        data = json.loads(path.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else None
    except Exception:
        return None


def atomic_write_json(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(prefix=f".{path.name}.", suffix=".tmp", dir=str(path.parent))
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            json.dump(payload, fh, indent=2, ensure_ascii=False)
            fh.write("\n")
            fh.flush()
            os.fsync(fh.fileno())
        os.replace(tmp_name, path)
    except Exception:
        try:
            os.unlink(tmp_name)
        except OSError:
            pass
        raise


def default_state() -> dict[str, Any]:
    return {
        "schemaVersion": 1,
        "paused": False,
        "completedAppCdhashes": {},
        "failedAppCdhashes": {},
        "completedHotUpdates": {},
        "failedHotUpdates": {},
        "completedServerReloads": {},
        "failedServerReloads": {},
        "completedStateUpdates": {},
        "failedStateUpdates": {},
        "publishedRemoteReleases": {},
        "lastRemotePublishError": None,
        "lastSummary": None,
        "updatedAt": None,
    }


def load_state(state_path: Path) -> dict[str, Any]:
    raw = read_json(state_path)
    st = default_state()
    if raw:
        for k in st:
            if k in raw:
                st[k] = raw[k]
    for dict_key in ("publishedRemoteReleases", "completedStateUpdates", "failedStateUpdates"):
        if not isinstance(st.get(dict_key), dict):
            st[dict_key] = {}
    return st


def save_state(state_path: Path, state: dict[str, Any]) -> None:
    state["updatedAt"] = utc_now()
    atomic_write_json(state_path, state)


def maybe_publish_remote(
    patches_root: Path,
    cand: HotUpdateCandidate,
    fp: str,
    state: dict[str, Any],
    state_path: Path,
    log_path: Path,
    verbose: bool = False,
    timeout_sec: int = 120,
) -> bool:
    """Idempotently publish a locally activated hot-update to remote; never fails local update."""
    if os.environ.get("OMB_REMOTE_PUBLISH_ENABLED", "1").strip() == "0":
        return False
    publish_script = patches_root / "scripts" / "publish-remote.sh"
    if not publish_script.is_file():
        return False
    published = state.get("publishedRemoteReleases")
    if not isinstance(published, dict):
        published = {}
        state["publishedRemoteReleases"] = published
    if fp in published:
        return False
    try:
        proc = subprocess.run(
            ["/bin/bash", str(publish_script), "--release-id", cand.release_id],
            capture_output=True,
            text=True,
            check=False,
            timeout=timeout_sec,
        )
    except subprocess.TimeoutExpired:
        err = f"timeout after {timeout_sec}s"
        state["lastRemotePublishError"] = {
            "releaseId": cand.release_id,
            "fingerprint": fp,
            "failedAt": utc_now(),
            "error": err,
        }
        save_state(state_path, state)
        append_log(log_path, f"WARNING: remote publish timed out for {cand.release_id} (local hot-update unaffected).", True)
        return False
    except Exception as exc:
        err = str(exc)
        state["lastRemotePublishError"] = {
            "releaseId": cand.release_id,
            "fingerprint": fp,
            "failedAt": utc_now(),
            "error": err[:500],
        }
        save_state(state_path, state)
        append_log(log_path, f"WARNING: remote publish error for {cand.release_id} (local hot-update unaffected): {err[:300]}", True)
        return False

    if proc.returncode != 0:
        err = (proc.stderr or proc.stdout or f"exit {proc.returncode}").strip()
        state["lastRemotePublishError"] = {
            "releaseId": cand.release_id,
            "fingerprint": fp,
            "failedAt": utc_now(),
            "error": err[:500],
        }
        save_state(state_path, state)
        append_log(log_path, f"WARNING: remote publish failed for {cand.release_id} (local hot-update unaffected): {err[:300]}", True)
        return False

    published[fp] = {"releaseId": cand.release_id, "publishedAt": utc_now()}
    state["lastRemotePublishError"] = None
    save_state(state_path, state)
    append_log(log_path, f"SUCCESS: published remote release {cand.release_id}.", verbose)
    return True


def append_log(log_path: Path, msg: str, also_stdout: bool = False) -> None:
    line = f"[{local_ts()}] {msg}"
    if also_stdout:
        print(line, flush=True)
    try:
        log_path.parent.mkdir(parents=True, exist_ok=True)
        if log_path.is_file() and log_path.stat().st_size > MAX_LOG_BYTES:
            lines = log_path.read_text(encoding="utf-8", errors="replace").splitlines()[-1000:]
            log_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
        with log_path.open("a", encoding="utf-8") as fh:
            fh.write(line + "\n")
    except OSError:
        pass


@dataclass
class LiveAppInfo:
    exists: bool
    version: str
    cdhash: str
    team_id: str
    signature: str
    official: bool


@dataclass
class AppCandidate:
    release_dir: Path
    release_id: str
    base_version: str
    cdhash: str
    patches: list[str]
    built_at: str
    allowed_current_cdhashes: set[str]
    candidate_app_path: Path
    patch_level: int | None = None


@dataclass
class HotUpdateCandidate:
    update_dir: Path
    release_id: str
    base_version: str
    patches: list[str]
    ui_index_sha256: str
    server_entry_sha256: str
    built_at: str
    patch_level: int | None = None


@dataclass
class StateUpdateCandidate:
    update_dir: Path
    update_id: str
    description: str
    created_at: str
    strategy: str  # "drain-maintenance-reload" | "graceful-quit-apply-relaunch" | "full-app-restart" | "online"
    apply_command: list[str]
    manifest_sha256: str
    payload_path: Path | None = None
    payload_sha256: str = ""
    expected_payload_sha256: str = ""


@dataclass
class Decision:
    action: str  # "none" | "apply-app" | "apply-hotupdate-ui" | "apply-hotupdate-server" | "reload-server" | "apply-state-update"
    reason: str
    target_id: str | None = None
    fingerprint: str | None = None
    app_candidate: AppCandidate | None = None
    hot_candidate: HotUpdateCandidate | None = None
    state_candidate: StateUpdateCandidate | None = None


def inspect_live_app(app_path: Path) -> LiveAppInfo:
    if not app_path.is_dir():
        return LiveAppInfo(False, "", "", "", "", False)
    version = ""
    info_plist = app_path / "Contents" / "Info.plist"
    if info_plist.is_file():
        try:
            with info_plist.open("rb") as fh:
                plist = plistlib.load(fh)
            version = normalize_version(plist.get("CFBundleShortVersionString"))
        except Exception:
            version = ""

    cdhash = ""
    team_id = ""
    signature = ""
    try:
        proc = subprocess.run(
            ["/usr/bin/codesign", "--display", "--verbose=4", str(app_path)],
            capture_output=True,
            text=True,
            check=False,
        )
        combined = (proc.stdout or "") + "\n" + (proc.stderr or "")
        for line in combined.splitlines():
            if line.startswith("CDHash="):
                cdhash = line.split("=", 1)[1].strip().lower()
            elif line.startswith("TeamIdentifier="):
                team_id = line.split("=", 1)[1].strip()
            elif line.startswith("Signature="):
                signature = line.split("=", 1)[1].strip()
    except Exception:
        pass

    official = team_id == OFFICIAL_TEAM_ID and signature != "adhoc"
    return LiveAppInfo(True, version, cdhash, team_id, signature, official)


def discover_latest_app_candidate(releases_dir: Path, base_version: str) -> AppCandidate | None:
    if not releases_dir.is_dir():
        return None
    want_ver = normalize_version(base_version)
    candidates: list[AppCandidate] = []
    for child in sorted(releases_dir.iterdir()):
        if not child.is_dir():
            continue
        meta = read_json(child / "verified-candidate.json")
        if not meta:
            continue
        c_ver = normalize_version(meta.get("baseVersion"))
        if want_ver and c_ver != want_ver:
            continue
        cdhash = str(meta.get("cdhash") or "").strip().lower()
        cand_app = Path(str(meta.get("candidateAppPath") or ""))
        if not cdhash or not cand_app.is_dir():
            continue
        allowed = {str(x).strip().lower() for x in (meta.get("allowedCurrentCdhashes") or []) if str(x).strip()}
        raw_level = meta.get("patchLevel")
        patch_level = int(raw_level) if isinstance(raw_level, int) and raw_level > 0 else None
        candidates.append(
            AppCandidate(
                release_dir=child.resolve(),
                release_id=str(meta.get("releaseId") or child.name),
                base_version=c_ver,
                cdhash=cdhash,
                patches=[str(p) for p in (meta.get("patches") or [])],
                built_at=str(meta.get("builtAt") or ""),
                allowed_current_cdhashes=allowed,
                candidate_app_path=cand_app,
                patch_level=patch_level,
            )
        )
    if not candidates:
        return None
    candidates.sort(key=lambda c: patch_rank(c.patches, c.built_at, c.release_id, c.patch_level))
    return candidates[-1]


def discover_latest_hotupdate(updates_dir: Path, base_version: str) -> HotUpdateCandidate | None:
    if not updates_dir.is_dir():
        return None
    want_ver = normalize_version(base_version)
    candidates: list[HotUpdateCandidate] = []
    for child in sorted(updates_dir.iterdir()):
        if not child.is_dir():
            continue
        meta = read_json(child / "update-manifest.json")
        if not meta:
            continue
        c_ver = normalize_version(meta.get("baseVersion"))
        if want_ver and c_ver != want_ver:
            continue
        ui_sha = str(meta.get("uiIndexSha256") or "").strip().lower()
        srv_sha = str(meta.get("serverEntrySha256") or "").strip().lower()
        if not ui_sha or not srv_sha:
            continue
        if not (child / "ui" / "index.html").is_file() or not (child / "server" / "index.js").is_file():
            continue
        raw_level = meta.get("patchLevel")
        patch_level = int(raw_level) if isinstance(raw_level, int) and raw_level > 0 else None
        candidates.append(
            HotUpdateCandidate(
                update_dir=child.resolve(),
                release_id=str(meta.get("releaseId") or child.name),
                base_version=c_ver,
                patches=[str(p) for p in (meta.get("patches") or [])],
                ui_index_sha256=ui_sha,
                server_entry_sha256=srv_sha,
                built_at=str(meta.get("builtAt") or ""),
                patch_level=patch_level,
            )
        )
    if not candidates:
        return None
    candidates.sort(key=lambda c: patch_rank(c.patches, c.built_at, c.release_id, c.patch_level))
    return candidates[-1]


def _is_trusted_state_command(cmd: list[str], update_dir: Path, patches_root: Path) -> bool:
    if not cmd or len(cmd) > 32 or not all(isinstance(x, str) and x.strip() and not any(c in x for c in "\0\r\n") for x in cmd):
        return False
    first = cmd[0]
    if not os.path.isabs(first) or first.startswith("-"):
        return False
    trusted_roots = [
        Path("/Users/Shared/mesh/bin").resolve(),
        (patches_root / "scripts").resolve(),
        update_dir.resolve(),
    ]
    exe_name = Path(first).name.lower()
    if exe_name in ("python", "python3", "bash", "sh"):
        if len(cmd) < 2 or not os.path.isabs(cmd[1]) or cmd[1].startswith("-"):
            return False
        target_idx = 1
    else:
        target_idx = 0
    try:
        target = Path(cmd[target_idx]).expanduser().resolve()
        st = target.stat()
        dir_st = target.parent.stat()
    except Exception:
        return False
    if not target.is_file():
        return False
    if (st.st_mode & 0o002) != 0 or (dir_st.st_mode & 0o002) != 0:
        return False
    for root in trusted_roots:
        try:
            target.relative_to(root)
            return True
        except ValueError:
            continue
    return False


def discover_pending_state_update(
    state_updates_dir: Path,
    state: dict[str, Any],
    patches_root: Path,
    *,
    force: bool = False,
) -> StateUpdateCandidate | None:
    """Discover the next pending (or latest, when force=True) state/context hot-update package."""
    if not state_updates_dir.is_dir():
        return None
    completed = state.get("completedStateUpdates") or {}
    failed = state.get("failedStateUpdates") or {}
    all_valid: list[StateUpdateCandidate] = []
    pending: list[StateUpdateCandidate] = []

    for child in sorted(state_updates_dir.iterdir()):
        if not child.is_dir() or child.name.startswith("."):
            continue
        manifest_path = child / "state-update-manifest.json"
        meta = read_json(manifest_path)
        if not meta:
            continue
        update_id = str(meta.get("updateId") or child.name).strip()
        cmd = meta.get("applyCommand")
        if not update_id or not isinstance(cmd, list):
            continue
        cmd_list = [str(x) for x in cmd]
        if not _is_trusted_state_command(cmd_list, child, patches_root):
            continue
        manifest_sha = sha256_file(manifest_path)
        raw_payload = str(meta.get("payloadPath") or "").strip()
        payload_path = Path(raw_payload).expanduser() if raw_payload else None
        expected_payload_sha = str(meta.get("payloadSha256") or "").strip().lower()
        actual_payload_sha = ""
        if payload_path is not None:
            if not payload_path.is_file():
                continue
            actual_payload_sha = sha256_file(payload_path)
            if expected_payload_sha and actual_payload_sha.lower() != expected_payload_sha:
                continue
        strategy = str(meta.get("strategy") or "drain-maintenance-reload").strip()
        if strategy not in STATE_UPDATE_STRATEGIES:
            strategy = "drain-maintenance-reload"

        cand = StateUpdateCandidate(
            update_dir=child.resolve(),
            update_id=update_id,
            description=str(meta.get("description") or "").strip(),
            created_at=str(meta.get("createdAt") or "").strip(),
            strategy=strategy,
            apply_command=cmd_list,
            manifest_sha256=manifest_sha,
            payload_path=payload_path,
            payload_sha256=actual_payload_sha,
            expected_payload_sha256=expected_payload_sha,
        )
        all_valid.append(cand)
        fp = state_update_fingerprint(cand.update_id, cand.manifest_sha256, cand.payload_sha256)
        if fp not in completed and fp not in failed:
            pending.append(cand)

    if pending:
        pending.sort(key=lambda c: (c.created_at, c.update_id))
        return pending[0]
    if all_valid:
        all_valid.sort(key=lambda c: (c.created_at, c.update_id))
        return all_valid[-1]
    return None


def evaluate_state_update_decision(
    cand: StateUpdateCandidate | None,
    state: dict[str, Any],
    *,
    force: bool = False,
) -> Decision:
    if state.get("paused") and not force:
        return Decision("none", "paused")
    if cand is None:
        return Decision("none", "no-state-update")
    fp = state_update_fingerprint(cand.update_id, cand.manifest_sha256, cand.payload_sha256)
    completed = state.get("completedStateUpdates") or {}
    failed = state.get("failedStateUpdates") or {}
    if not force and fp in completed:
        return Decision("none", "up-to-date-state-update", cand.update_id, fp, state_candidate=cand)
    if not force and fp in failed:
        return Decision("none", "skipped-previous-failure", cand.update_id, fp, state_candidate=cand)
    return Decision("apply-state-update", "pending-state-update", cand.update_id, fp, state_candidate=cand)


def evaluate_app_decision(
    live: LiveAppInfo,
    cand: AppCandidate | None,
    state: dict[str, Any],
    *,
    force: bool = False,
) -> Decision:
    if state.get("paused") and not force:
        return Decision("none", "paused")
    if not live.exists:
        return Decision("none", "live-app-missing")
    if cand is None:
        return Decision("none", "no-matching-app-candidate")
    if live.version and cand.base_version != live.version:
        return Decision("none", "skipped-base-version-mismatch", cand.release_id, cand.cdhash, app_candidate=cand)
    if live.cdhash and live.cdhash == cand.cdhash:
        return Decision("none", "up-to-date-cdhash", cand.release_id, cand.cdhash, app_candidate=cand)

    completed_apps = state.get("completedAppCdhashes") or {}
    failed_apps = state.get("failedAppCdhashes") or {}

    if not force and cand.cdhash in completed_apps:
        return Decision("none", "skipped-already-completed", cand.release_id, cand.cdhash, app_candidate=cand)
    if not force and cand.cdhash in failed_apps:
        return Decision("none", "skipped-previous-failure", cand.release_id, cand.cdhash, app_candidate=cand)

    if not force and completed_apps:
        cand_order = patch_order_tuple(cand.patches, release_id=cand.release_id, patch_level=cand.patch_level)
        highest_completed = max(
            (
                (int(v.get("maxPatch", 0)), int(v.get("patchCount", 0)))
                for v in completed_apps.values()
                if isinstance(v, dict)
                and (not v.get("baseVersion") or normalize_version(v.get("baseVersion")) == live.version)
            ),
            default=(0, 0),
        )
        if highest_completed > (0, 0) and (
            cand_order[0] < highest_completed[0]
            or (cand_order[0] == highest_completed[0] and cand_order[1] <= highest_completed[1])
        ):
            return Decision("none", "skipped-no-downgrade", cand.release_id, cand.cdhash, app_candidate=cand)

    if not live.official and live.cdhash not in cand.allowed_current_cdhashes:
        return Decision("none", "skipped-baseline-not-allowed", cand.release_id, cand.cdhash, app_candidate=cand)

    return Decision("apply-app", "newer-app-candidate", cand.release_id, cand.cdhash, app_candidate=cand)


def evaluate_hotupdate_decision(
    live: LiveAppInfo,
    cand: HotUpdateCandidate | None,
    active: dict[str, Any] | None,
    reload_status: dict[str, Any] | None,
    state: dict[str, Any],
    *,
    force: bool = False,
    rollback_blocklist: dict[str, Any] | None = None,
) -> Decision:
    if state.get("paused") and not force:
        return Decision("none", "paused")
    if cand is None:
        return Decision("none", "no-matching-hotupdate")
    if live.exists and live.version and cand.base_version != live.version:
        return Decision("none", "skipped-base-version-mismatch", cand.release_id, hot_candidate=cand)

    fp = hotupdate_fingerprint(cand.release_id, cand.ui_index_sha256, cand.server_entry_sha256)
    if not force and isinstance(rollback_blocklist, dict):
        blocked_ids = {str(x) for x in (rollback_blocklist.get("blockedReleaseIds") or [])}
        blocked_shas = {str(x).lower() for x in (rollback_blocklist.get("blockedServerSha256") or [])}
        if cand.release_id in blocked_ids or cand.server_entry_sha256.lower() in blocked_shas:
            return Decision("none", "skipped-rolled-back-release", cand.release_id, fp, hot_candidate=cand)
    active_ui = str((active or {}).get("uiIndexSha256") or "").strip().lower()
    active_srv = str((active or {}).get("serverEntrySha256") or "").strip().lower()
    active_rel = str((active or {}).get("releaseId") or "").strip()
    active_ver = normalize_version((active or {}).get("baseVersion"))
    running_srv = str((reload_status or {}).get("runningServerEntrySha256") or "").strip().lower()

    active_matches_digest = (
        bool(active)
        and active_ui == cand.ui_index_sha256
        and active_srv == cand.server_entry_sha256
    )

    if active_matches_digest and (active_rel == cand.release_id or not force):
        if running_srv and running_srv != cand.server_entry_sha256:
            failed_reloads = state.get("failedServerReloads") or {}
            if not force and cand.server_entry_sha256 in failed_reloads:
                return Decision(
                    "none",
                    "skipped-previous-server-reload-failure",
                    cand.release_id,
                    cand.server_entry_sha256,
                    hot_candidate=cand,
                )
            return Decision(
                "reload-server",
                "staged-server-pending-reload",
                cand.release_id,
                cand.server_entry_sha256,
                hot_candidate=cand,
            )
        return Decision("none", "up-to-date-hotupdate", cand.release_id, fp, hot_candidate=cand)

    if not force and active and (not live.version or active_ver == live.version):
        active_level = active.get("patchLevel") if isinstance(active.get("patchLevel"), int) else None
        active_order = patch_order_tuple(active.get("patches") or [], release_id=active_rel, patch_level=active_level)
        cand_order = patch_order_tuple(cand.patches, release_id=cand.release_id, patch_level=cand.patch_level)
        if cand_order[0] < active_order[0]:
            return Decision("none", "skipped-no-downgrade", cand.release_id, fp, hot_candidate=cand)

    completed_hot = state.get("completedHotUpdates") or {}
    failed_hot = state.get("failedHotUpdates") or {}
    if not force and fp in completed_hot:
        return Decision("none", "skipped-already-completed", cand.release_id, fp, hot_candidate=cand)
    if not force and fp in failed_hot:
        return Decision("none", "skipped-previous-failure", cand.release_id, fp, hot_candidate=cand)

    effective_srv = running_srv or active_srv
    if effective_srv and effective_srv == cand.server_entry_sha256:
        return Decision("apply-hotupdate-ui", "newer-ui-only-hotupdate", cand.release_id, fp, hot_candidate=cand)
    return Decision("apply-hotupdate-server", "newer-server-hotupdate", cand.release_id, fp, hot_candidate=cand)


def evaluate_combined_decision(
    mode: str,
    live: LiveAppInfo,
    app_cand: AppCandidate | None,
    hot_cand: HotUpdateCandidate | None,
    active: dict[str, Any] | None,
    reload_status: dict[str, Any] | None,
    state: dict[str, Any],
    *,
    force: bool = False,
    rollback_blocklist: dict[str, Any] | None = None,
    state_cand: StateUpdateCandidate | None = None,
) -> tuple[Decision, Decision, Decision]:
    app_dec = evaluate_app_decision(live, app_cand, state, force=force)
    hot_dec = evaluate_hotupdate_decision(
        live,
        hot_cand,
        active,
        reload_status,
        state,
        force=force,
        rollback_blocklist=rollback_blocklist,
    )
    state_dec = evaluate_state_update_decision(state_cand, state, force=force)
    if mode == "app":
        return app_dec, app_dec, hot_dec
    if mode == "hotupdate":
        return hot_dec, app_dec, hot_dec
    if mode == "state":
        return state_dec, app_dec, hot_dec
    # Auto mode: Track 1 (`.app` -> `hotupdate`) runs first; when Track 1 is clean, Track 2 (`state-update`) runs.
    if app_dec.action == "apply-app":
        return app_dec, app_dec, hot_dec
    if hot_dec.action != "none":
        return hot_dec, app_dec, hot_dec
    if state_dec.action == "apply-state-update":
        return state_dec, app_dec, hot_dec
    return hot_dec, app_dec, hot_dec


def http_json(url: str, timeout: float = 3.0) -> dict[str, Any] | None:
    try:
        with urllib.request.urlopen(url, timeout=timeout) as resp:
            if resp.status != 200:
                return None
            data = json.loads(resp.read().decode("utf-8"))
            return data if isinstance(data, dict) else None
    except Exception:
        return None


def find_app_processes(app_path: Path) -> list[tuple[int, str]]:
    prefix = str(app_path.resolve()) + "/"
    try:
        out = subprocess.check_output(["/bin/ps", "-axo", "pid=,command="], text=True)
    except Exception:
        return []
    matches: list[tuple[int, str]] = []
    for raw in out.splitlines():
        line = raw.strip()
        if not line:
            continue
        parts = line.split(None, 1)
        if len(parts) != 2:
            continue
        try:
            pid = int(parts[0])
        except ValueError:
            continue
        cmd = parts[1]
        if prefix in cmd:
            matches.append((pid, cmd))
    return matches


def find_main_electron_pid(app_path: Path) -> int | None:
    exe_name = "OpenMausBot"
    info_plist = app_path / "Contents" / "Info.plist"
    if info_plist.is_file():
        try:
            with info_plist.open("rb") as fh:
                raw_exe = plistlib.load(fh).get("CFBundleExecutable")
            if isinstance(raw_exe, str) and raw_exe.strip():
                exe_name = raw_exe.strip()
        except Exception:
            pass
    exact_bin = str(app_path.resolve() / "Contents" / "MacOS" / exe_name)
    for pid, cmd in find_app_processes(app_path):
        exe = cmd.split(None, 1)[0]
        if exe == exact_bin and "Helper" not in cmd:
            return pid
    return None


def _pid_is_alive(pid: int) -> bool:
    if pid <= 0:
        return False
    try:
        os.kill(pid, 0)
        return True
    except ProcessLookupError:
        return False
    except PermissionError:
        return True


def inspect_desktop_supervisor(data_dir: Path, app_path: Path) -> tuple[bool, int | None, int | None]:
    """Check whether the running Electron main process advertises `offline-maintenance-v1`."""
    beacon = read_json(data_dir / "local-updates" / "desktop-supervisor.json")
    if not beacon or beacon.get("schemaVersion") != 1:
        return False, None, None
    caps = beacon.get("capabilities")
    if not isinstance(caps, list) or OFFLINE_MAINTENANCE_CAPABILITY not in caps:
        return False, None, None
    raw_pid = beacon.get("pid")
    if not isinstance(raw_pid, int) or not _pid_is_alive(raw_pid):
        return False, None, None
    main_pid = find_main_electron_pid(app_path)
    if main_pid is not None and main_pid != raw_pid:
        return False, None, None
    raw_port = beacon.get("port")
    sup_port = int(raw_port) if isinstance(raw_port, int) and 1 <= raw_port <= 65535 else None
    return True, raw_pid, sup_port


def run_drain_maintenance_reload(
    cand: StateUpdateCandidate,
    *,
    data_dir: Path,
    target_app: Path,
    port: int,
    supervisor_pid: int | None,
    timeout_sec: float = 120.0,
) -> tuple[bool, dict[str, Any]]:
    """Trigger window-preserving offline maintenance hook via server drain + Electron supervisor."""
    updates_root = data_dir / "local-updates"
    before_status = read_json(updates_root / "reload-status.json")
    before_booted_at = int((before_status or {}).get("bootedAt") or 0)
    requested_at_ms = int(time.time() * 1000)
    safe_uid = re.sub(r"[^A-Za-z0-9._-]+", "-", cand.update_id).strip("-") or "state-update"
    request_id = f"{safe_uid[:80]}-{requested_at_ms}"

    maint_req: dict[str, Any] = {
        "schemaVersion": 1,
        "requestId": request_id,
        "updateId": cand.update_id,
        "description": cand.description,
        "requestedAt": requested_at_ms,
        "timeoutMs": 90000,
        "applyCommand": cand.apply_command,
    }
    if cand.payload_path is not None:
        maint_req["payloadPath"] = str(cand.payload_path)
        if cand.payload_sha256:
            maint_req["payloadSha256"] = cand.payload_sha256

    maint_req_path = updates_root / "maintenance-request.json"
    reload_req_path = updates_root / "reload-request.json"
    receipt_path = updates_root / "maintenance-results" / f"{request_id}.json"
    fallback_receipt_path = updates_root / "maintenance-result.json"

    atomic_write_json(maint_req_path, maint_req)
    atomic_write_json(
        reload_req_path,
        {
            "action": "maintenance",
            "maintenanceId": request_id,
            "updateId": cand.update_id,
            "requestedAt": requested_at_ms,
        },
    )

    deadline = time.time() + max(10.0, timeout_sec)
    receipt: dict[str, Any] | None = None
    server_rebooted = False

    while time.time() < deadline:
        if receipt is None:
            r = read_json(receipt_path)
            if not r:
                r_fb = read_json(fallback_receipt_path)
                if r_fb and r_fb.get("requestId") == request_id:
                    r = r_fb
            if r and r.get("status") in ("succeeded", "failed", "rejected"):
                receipt = r

        st = read_json(updates_root / "reload-status.json")
        booted_at = int((st or {}).get("bootedAt") or 0)
        if booted_at > before_booted_at and http_json(f"http://127.0.0.1:{port}/api/health", timeout=2.0) is not None:
            server_rebooted = True

        if receipt is not None and server_rebooted:
            break
        time.sleep(0.4)

    if receipt is None:
        for stale in (reload_req_path, maint_req_path):
            try:
                stale.unlink()
            except FileNotFoundError:
                pass
        return False, {
            "requestId": request_id,
            "error": f"timed out after {timeout_sec:.0f}s waiting for Electron offline maintenance receipt",
            "serverRebooted": server_rebooted,
        }

    after_pid = find_main_electron_pid(target_app) or (supervisor_pid if (supervisor_pid and _pid_is_alive(supervisor_pid)) else None)
    window_preserved = bool(supervisor_pid and after_pid == supervisor_pid)
    info = {
        "requestId": request_id,
        "status": receipt.get("status"),
        "rolledBack": bool(receipt.get("rolledBack")),
        "durationMs": receipt.get("durationMs"),
        "error": receipt.get("error"),
        "serverRebooted": server_rebooted,
        "electronPidBefore": supervisor_pid,
        "electronPidAfter": after_pid,
        "windowPreserved": window_preserved,
    }
    return receipt.get("status") == "succeeded" and server_rebooted, info


def collect_busy_state(port: int, reload_status: dict[str, Any] | None = None) -> tuple[bool, list[str]]:
    freeze = http_json(f"http://127.0.0.1:{port}/api/move/freeze")
    bots_resp = http_json(f"http://127.0.0.1:{port}/api/bots?summary=1&messages=0")
    if freeze is None or bots_resp is None:
        return False, ["server_unreachable"]

    busy: list[str] = []
    if freeze.get("busy") is not None:
        what = freeze.get("what", "work")
        name = freeze.get("busy") or what
        busy.append(f"move-wait:{what}:{name}")

    for bot in bots_resp.get("bots") or []:
        if not isinstance(bot, dict):
            continue
        bname = str(bot.get("name") or bot.get("id") or "bot")
        task_busy = any(isinstance(t, dict) and t.get("busy") for t in (bot.get("tasks") or []))
        if bot.get("busy") or task_busy:
            busy.append(f"bot:{bname}")

    for group in bots_resp.get("groups") or []:
        if not isinstance(group, dict):
            continue
        if group.get("busyBotId"):
            gname = str(group.get("name") or group.get("id") or "room")
            busy.append(f"room:{gname}")

    queued_map = bots_resp.get("botQueuedMessages") or {}
    if isinstance(queued_map, dict):
        for tid, items in queued_map.items():
            if isinstance(items, list) and len(items) > 0:
                busy.append(f"queued:{tid}({len(items)})")

    if isinstance(reload_status, dict):
        active_count = int(reload_status.get("activeCount") or 0)
        if active_count > 0:
            busy.append(f"drain-active:{active_count}")

    return True, busy


def wait_for_idle_confirmations(
    port: int,
    data_dir: Path,
    *,
    required_checks: int,
    interval_sec: float,
    log_path: Path,
    verbose: bool,
) -> tuple[bool, list[str]]:
    """Require `required_checks` consecutive completely-idle polls. Fails fast on busy."""
    updates_root = data_dir / "local-updates"
    for idx in range(max(1, required_checks)):
        st = read_json(updates_root / "reload-status.json")
        ok, busy = collect_busy_state(port, st)
        if not ok or busy:
            return False, busy
        if idx + 1 < required_checks:
            if verbose:
                append_log(log_path, f"Idle confirmation {idx + 1}/{required_checks} passed; re-checking in {interval_sec:.0f}s...", True)
            time.sleep(max(0.5, interval_sec))
    return True, []


def send_macos_notification(title: str, message: str) -> None:
    try:
        safe_title = title.replace("\\", "\\\\").replace('"', '\\"')
        safe_msg = message.replace("\\", "\\\\").replace('"', '\\"')
        subprocess.run(
            ["/usr/bin/osascript", "-e", f'display notification "{safe_msg}" with title "{safe_title}"'],
            capture_output=True,
            text=True,
            timeout=5,
            check=False,
        )
    except Exception:
        pass


def gracefully_quit_app(app_path: Path, timeout_sec: float = 35.0) -> bool:
    """Send ONE graceful SIGTERM to main Electron process (calls app.quit()). Never kill -9."""
    main_pid = find_main_electron_pid(app_path)
    if main_pid is None:
        return len(find_app_processes(app_path)) == 0
    try:
        os.kill(main_pid, signal.SIGTERM)
    except ProcessLookupError:
        pass
    except PermissionError:
        return False

    deadline = time.time() + max(5.0, timeout_sec)
    while time.time() < deadline:
        if not find_app_processes(app_path):
            return True
        time.sleep(0.5)
    return len(find_app_processes(app_path)) == 0


def execute_decision(
    decision: Decision,
    *,
    live: LiveAppInfo,
    target_app: Path,
    data_dir: Path,
    patches_root: Path = PATCHES_ROOT,
    port: int,
    idle_checks: int,
    idle_interval: float,
    state: dict[str, Any],
    state_path: Path,
    log_path: Path,
    dry_run: bool,
    verbose: bool,
) -> int:
    if decision.action == "none":
        summary = f"noop:{decision.reason}:{decision.target_id or '-'}"
        if state.get("lastSummary") != summary:
            append_log(log_path, f"No update needed ({decision.reason}, target={decision.target_id or '-'})", verbose)
            state["lastSummary"] = summary
            save_state(state_path, state)
        elif verbose:
            print(f"[{local_ts()}] No update needed ({decision.reason}, target={decision.target_id or '-'})")
        return 0

    if dry_run:
        append_log(
            log_path,
            f"[DRY-RUN] Would run action={decision.action} target={decision.target_id} reason={decision.reason}",
            True,
        )
        return 0

    apply_script = SCRIPT_DIR / "apply-local-update.py"
    promote_script = SCRIPT_DIR / "promote-desktop.py"

    if decision.action == "apply-hotupdate-ui":
        cand = decision.hot_candidate
        assert cand is not None
        fp = hotupdate_fingerprint(cand.release_id, cand.ui_index_sha256, cand.server_entry_sha256)
        append_log(log_path, f"Applying UI-only hot-update {cand.release_id} (zero restart)...", verbose)
        proc = subprocess.run(
            [sys.executable, str(apply_script), "apply", str(cand.update_dir), "--data-dir", str(data_dir)],
            capture_output=True,
            text=True,
            check=False,
        )
        if proc.returncode != 0:
            err = (proc.stderr or proc.stdout or f"exit {proc.returncode}").strip()
            state["failedHotUpdates"][fp] = {"releaseId": cand.release_id, "failedAt": utc_now(), "error": err[:500]}
            state["lastSummary"] = f"failed-hotupdate:{cand.release_id}"
            save_state(state_path, state)
            append_log(log_path, f"ERROR applying UI hot-update {cand.release_id}: {err}", True)
            return 1
        max_p, cnt_p = patch_order_tuple(cand.patches, release_id=cand.release_id, patch_level=cand.patch_level)
        state["completedHotUpdates"][fp] = {
            "releaseId": cand.release_id,
            "baseVersion": cand.base_version,
            "uiIndexSha256": cand.ui_index_sha256,
            "serverEntrySha256": cand.server_entry_sha256,
            "maxPatch": max_p,
            "patchCount": cnt_p,
            "appliedAt": utc_now(),
        }
        state["failedHotUpdates"].pop(fp, None)
        state["lastSummary"] = f"applied-hotupdate-ui:{cand.release_id}"
        save_state(state_path, state)
        append_log(log_path, f"SUCCESS: UI-only hot-update {cand.release_id} staged (press Cmd+R to refresh).", True)
        send_macos_notification("OpenMausBot 自动更新", f"纯界面热更新 {cand.release_id} 已就绪，按 ⌘R 即可刷新生效。")
        maybe_publish_remote(patches_root, cand, fp, state, state_path, log_path, verbose=verbose)
        return 0

    if decision.action in ("apply-hotupdate-server", "reload-server"):
        cand = decision.hot_candidate
        assert cand is not None
        app_running = bool(find_app_processes(target_app))
        if app_running:
            idle_ok, busy = wait_for_idle_confirmations(
                port,
                data_dir,
                required_checks=idle_checks,
                interval_sec=idle_interval,
                log_path=log_path,
                verbose=verbose,
            )
            if not idle_ok:
                summary = f"deferred-busy:{decision.action}:{cand.release_id}:{','.join(busy[:4])}"
                if state.get("lastSummary") != summary:
                    append_log(
                        log_path,
                        f"Deferring {decision.action} ({cand.release_id}) — active work detected: {', '.join(busy[:6])}",
                        verbose,
                    )
                    state["lastSummary"] = summary
                    save_state(state_path, state)
                return 0

        fp = hotupdate_fingerprint(cand.release_id, cand.ui_index_sha256, cand.server_entry_sha256)
        if decision.action == "apply-hotupdate-server":
            append_log(log_path, f"Applying server hot-update {cand.release_id}...", verbose)
            cmd = [sys.executable, str(apply_script), "apply", str(cand.update_dir), "--data-dir", str(data_dir)]
            if app_running:
                cmd.extend(["--drain-reload", "--timeout", "180"])
            proc = subprocess.run(cmd, capture_output=True, text=True, check=False)
            if proc.returncode != 0:
                err = (proc.stderr or proc.stdout or f"exit {proc.returncode}").strip()
                state["failedHotUpdates"][fp] = {"releaseId": cand.release_id, "failedAt": utc_now(), "error": err[:500]}
                state["lastSummary"] = f"failed-hotupdate:{cand.release_id}"
                save_state(state_path, state)
                append_log(log_path, f"ERROR applying server hot-update {cand.release_id}: {err}", True)
                return 1
            max_p, cnt_p = patch_order_tuple(cand.patches)
            state["completedHotUpdates"][fp] = {
                "releaseId": cand.release_id,
                "baseVersion": cand.base_version,
                "uiIndexSha256": cand.ui_index_sha256,
                "serverEntrySha256": cand.server_entry_sha256,
                "maxPatch": max_p,
                "patchCount": cnt_p,
                "appliedAt": utc_now(),
            }
            state["completedServerReloads"][cand.server_entry_sha256] = {
                "releaseId": cand.release_id,
                "reloadedAt": utc_now(),
            }
            state["failedHotUpdates"].pop(fp, None)
            state["failedServerReloads"].pop(cand.server_entry_sha256, None)
            state["lastSummary"] = f"applied-hotupdate-server:{cand.release_id}"
            save_state(state_path, state)
            append_log(log_path, f"SUCCESS: server hot-update {cand.release_id} applied & reloaded.", True)
            send_macos_notification("OpenMausBot 自动更新", f"热更新 {cand.release_id} 已无损生效。")
            maybe_publish_remote(patches_root, cand, fp, state, state_path, log_path, verbose=verbose)
            return 0
        else:
            append_log(log_path, f"Triggering atomic drain-reload for {cand.release_id}...", verbose)
            proc = subprocess.run(
                [sys.executable, str(apply_script), "drain-reload", "--timeout", "180", "--data-dir", str(data_dir)],
                capture_output=True,
                text=True,
                check=False,
            )
            if proc.returncode != 0:
                err = (proc.stderr or proc.stdout or f"exit {proc.returncode}").strip()
                state["failedServerReloads"][cand.server_entry_sha256] = {
                    "releaseId": cand.release_id,
                    "failedAt": utc_now(),
                    "error": err[:500],
                }
                state["lastSummary"] = f"failed-reload:{cand.release_id}"
                save_state(state_path, state)
                append_log(log_path, f"ERROR drain-reloading {cand.release_id}: {err}", True)
                return 1
            state["completedServerReloads"][cand.server_entry_sha256] = {
                "releaseId": cand.release_id,
                "reloadedAt": utc_now(),
            }
            state["failedServerReloads"].pop(cand.server_entry_sha256, None)
            state["lastSummary"] = f"reloaded-server:{cand.release_id}"
            save_state(state_path, state)
            append_log(log_path, f"SUCCESS: server drain-reloaded to {cand.release_id}.", True)
            send_macos_notification("OpenMausBot 自动更新", f"服务端已无损热重载至 {cand.release_id}。")
            return 0

    if decision.action == "apply-app":
        cand = decision.app_candidate
        assert cand is not None
        was_running = bool(find_app_processes(target_app))
        if was_running:
            idle_ok, busy = wait_for_idle_confirmations(
                port,
                data_dir,
                required_checks=idle_checks,
                interval_sec=idle_interval,
                log_path=log_path,
                verbose=verbose,
            )
            if not idle_ok:
                summary = f"deferred-busy:apply-app:{cand.release_id}:{','.join(busy[:4])}"
                if state.get("lastSummary") != summary:
                    append_log(
                        log_path,
                        f"Deferring desktop .app upgrade ({cand.release_id}) — active work: {', '.join(busy[:6])}",
                        verbose,
                    )
                    state["lastSummary"] = summary
                    save_state(state_path, state)
                return 0

            # Final double-check immediately before graceful quit
            st_final = read_json(data_dir / "local-updates" / "reload-status.json")
            ok_final, busy_final = collect_busy_state(port, st_final)
            if not ok_final or busy_final:
                append_log(log_path, f"Aborted quit right before swap — new activity: {', '.join(busy_final[:6])}", verbose)
                return 0

            append_log(log_path, f"All turns idle; gracefully quitting OpenMausBot for {cand.release_id}...", True)
            if not gracefully_quit_app(target_app, timeout_sec=35.0):
                append_log(
                    log_path,
                    f"OpenMausBot did not finish exiting within 35s; deferring {cand.release_id} safely (never kill -9).",
                    True,
                )
                return 0

        append_log(log_path, f"Promoting signed candidate {cand.release_id} (CDHash={cand.cdhash})...", True)
        proc = subprocess.run(
            [
                sys.executable,
                str(promote_script),
                "install",
                str(cand.release_dir),
                "--target-app",
                str(target_app),
                "--data-dir",
                str(data_dir),
            ],
            capture_output=True,
            text=True,
            check=False,
        )
        if proc.returncode != 0:
            err = (proc.stderr or proc.stdout or f"exit {proc.returncode}").strip()
            state["failedAppCdhashes"][cand.cdhash] = {
                "releaseId": cand.release_id,
                "baseVersion": cand.base_version,
                "failedAt": utc_now(),
                "error": err[:600],
            }
            state["lastSummary"] = f"failed-app:{cand.release_id}"
            save_state(state_path, state)
            append_log(log_path, f"ERROR promoting {cand.release_id}: {err}", True)
            if was_running and target_app.is_dir():
                subprocess.run(["/usr/bin/open", "-a", str(target_app)], check=False)
            return 1

        post_live = inspect_live_app(target_app)
        if post_live.cdhash != cand.cdhash:
            err = f"Post-swap CDHash mismatch: expected {cand.cdhash}, got {post_live.cdhash}"
            state["failedAppCdhashes"][cand.cdhash] = {
                "releaseId": cand.release_id,
                "baseVersion": cand.base_version,
                "failedAt": utc_now(),
                "error": err,
            }
            state["lastSummary"] = f"failed-app-verify:{cand.release_id}"
            save_state(state_path, state)
            append_log(log_path, f"ERROR: {err}", True)
            return 1

        max_p, cnt_p = patch_order_tuple(cand.patches, release_id=cand.release_id, patch_level=cand.patch_level)
        state["completedAppCdhashes"][cand.cdhash] = {
            "releaseId": cand.release_id,
            "baseVersion": cand.base_version,
            "previousCdhash": live.cdhash,
            "maxPatch": max_p,
            "patchCount": cnt_p,
            "appliedAt": utc_now(),
        }
        state["failedAppCdhashes"].pop(cand.cdhash, None)
        state["lastSummary"] = f"applied-app:{cand.release_id}:{cand.cdhash[:12]}"
        save_state(state_path, state)

        if was_running:
            subprocess.run(["/usr/bin/open", "-a", str(target_app)], check=False)
            boot_deadline = time.time() + 90.0
            booted = False
            while time.time() < boot_deadline:
                if http_json(f"http://127.0.0.1:{port}/api/health", timeout=2.0) is not None:
                    booted = True
                    break
                time.sleep(1.0)
            append_log(
                log_path,
                f"SUCCESS: promoted {cand.release_id} (CDHash={cand.cdhash}), relaunched (server_ready={booted}).",
                True,
            )
        else:
            append_log(
                log_path,
                f"SUCCESS: promoted {cand.release_id} (CDHash={cand.cdhash}); app remained closed as before swap.",
                True,
            )

        send_macos_notification(
            "OpenMausBot 自动升级完成",
            f"已原子升级至 {cand.release_id}（旧版已自动备份；如系统提示权限请重新勾选）。",
        )
        return 0

    if decision.action == "apply-state-update":
        cand = decision.state_candidate
        assert cand is not None
        fp = state_update_fingerprint(cand.update_id, cand.manifest_sha256, cand.payload_sha256)
        was_running = bool(find_app_processes(target_app))
        maint_supported, sup_pid, sup_port = inspect_desktop_supervisor(data_dir, target_app)
        effective_port = sup_port or port

        if not was_running or cand.strategy == "online":
            exec_mode = "direct"
        elif cand.strategy != "full-app-restart" and maint_supported:
            exec_mode = "drain-maintenance-reload"
        else:
            exec_mode = "full-app-restart"

        if exec_mode == "drain-maintenance-reload":
            idle_ok, busy = wait_for_idle_confirmations(
                effective_port,
                data_dir,
                required_checks=idle_checks,
                interval_sec=idle_interval,
                log_path=log_path,
                verbose=verbose,
            )
            if not idle_ok:
                summary = f"deferred-busy:apply-state-update:{cand.update_id}:{','.join(busy[:4])}"
                if state.get("lastSummary") != summary:
                    append_log(
                        log_path,
                        f"Deferring in-place state hot-update ({cand.update_id}) — active work: {', '.join(busy[:6])}",
                        verbose,
                    )
                    state["lastSummary"] = summary
                    save_state(state_path, state)
                return 0

            st_final = read_json(data_dir / "local-updates" / "reload-status.json")
            ok_final, busy_final = collect_busy_state(effective_port, st_final)
            if not ok_final or busy_final:
                append_log(
                    log_path,
                    f"Aborted state-update drain right before trigger — new activity: {', '.join(busy_final[:6])}",
                    verbose,
                )
                return 0

            append_log(
                log_path,
                f"All turns idle; triggering window-preserving drain-maintenance-reload for {cand.update_id} (electron_pid={sup_pid})...",
                True,
            )
            ok_maint, maint_info = run_drain_maintenance_reload(
                cand,
                data_dir=data_dir,
                target_app=target_app,
                port=effective_port,
                supervisor_pid=sup_pid,
            )
            if not ok_maint:
                err = str(maint_info.get("error") or f"status={maint_info.get('status')} serverRebooted={maint_info.get('serverRebooted')}")
                state["failedStateUpdates"][fp] = {
                    "updateId": cand.update_id,
                    "description": cand.description,
                    "executionMode": exec_mode,
                    "rolledBack": bool(maint_info.get("rolledBack")),
                    "serverRebooted": bool(maint_info.get("serverRebooted")),
                    "failedAt": utc_now(),
                    "error": err[:600],
                }
                state["lastSummary"] = f"failed-state-update:{cand.update_id}"
                save_state(state_path, state)
                append_log(
                    log_path,
                    f"ERROR in-place state hot-update {cand.update_id} (rolledBack={maint_info.get('rolledBack')}, server_ready={maint_info.get('serverRebooted')}): {err}",
                    True,
                )
                return 1

            state["completedStateUpdates"][fp] = {
                "updateId": cand.update_id,
                "description": cand.description,
                "strategy": cand.strategy,
                "executionMode": exec_mode,
                "windowPreserved": bool(maint_info.get("windowPreserved")),
                "electronPid": maint_info.get("electronPidAfter"),
                "manifestSha256": cand.manifest_sha256,
                "payloadSha256": cand.payload_sha256,
                "appliedAt": utc_now(),
            }
            state["failedStateUpdates"].pop(fp, None)
            state["lastSummary"] = f"applied-state-update-inplace:{cand.update_id}"
            save_state(state_path, state)
            append_log(
                log_path,
                f"SUCCESS: state hot-update {cand.update_id} applied in-place without closing window (electron_pid={maint_info.get('electronPidAfter')}, server_ready=True).",
                True,
            )
            send_macos_notification(
                "OpenMausBot 状态无损同步完成",
                f"已原位合入 {cand.update_id}（窗体未关闭，界面已自动刷新）。",
            )
            return 0

        need_quit = was_running and exec_mode == "full-app-restart"

        if need_quit:
            idle_ok, busy = wait_for_idle_confirmations(
                effective_port,
                data_dir,
                required_checks=idle_checks,
                interval_sec=idle_interval,
                log_path=log_path,
                verbose=verbose,
            )
            if not idle_ok:
                summary = f"deferred-busy:apply-state-update:{cand.update_id}:{','.join(busy[:4])}"
                if state.get("lastSummary") != summary:
                    append_log(
                        log_path,
                        f"Deferring state hot-update ({cand.update_id}) — active work: {', '.join(busy[:6])}",
                        verbose,
                    )
                    state["lastSummary"] = summary
                    save_state(state_path, state)
                return 0

            st_final = read_json(data_dir / "local-updates" / "reload-status.json")
            ok_final, busy_final = collect_busy_state(effective_port, st_final)
            if not ok_final or busy_final:
                append_log(
                    log_path,
                    f"Aborted state-update quit right before apply — new activity: {', '.join(busy_final[:6])}",
                    verbose,
                )
                return 0

            append_log(log_path, f"All turns idle; gracefully quitting OpenMausBot for state-update {cand.update_id} (fallback: shell lacks offline-maintenance-v1 or full-app-restart requested)...", True)
            if not gracefully_quit_app(target_app, timeout_sec=35.0):
                append_log(
                    log_path,
                    f"OpenMausBot did not finish exiting within 35s; deferring state-update {cand.update_id} safely (never kill -9).",
                    True,
                )
                return 0

        append_log(log_path, f"Applying state hot-update {cand.update_id} ({cand.description or exec_mode})...", True)
        env = dict(os.environ)
        env["OMB_DATA_DIR"] = str(data_dir)
        proc = subprocess.run(
            cand.apply_command,
            capture_output=True,
            text=True,
            check=False,
            env=env,
        )
        if proc.returncode != 0:
            err = (proc.stderr or proc.stdout or f"exit {proc.returncode}").strip()
            state["failedStateUpdates"][fp] = {
                "updateId": cand.update_id,
                "description": cand.description,
                "executionMode": exec_mode,
                "failedAt": utc_now(),
                "error": err[:600],
            }
            state["lastSummary"] = f"failed-state-update:{cand.update_id}"
            save_state(state_path, state)
            append_log(log_path, f"ERROR applying state hot-update {cand.update_id}: {err}", True)
            if need_quit and target_app.is_dir():
                subprocess.run(["/usr/bin/open", "-a", str(target_app)], check=False)
            return 1

        state["completedStateUpdates"][fp] = {
            "updateId": cand.update_id,
            "description": cand.description,
            "strategy": cand.strategy,
            "executionMode": exec_mode,
            "manifestSha256": cand.manifest_sha256,
            "payloadSha256": cand.payload_sha256,
            "appliedAt": utc_now(),
        }
        state["failedStateUpdates"].pop(fp, None)
        state["lastSummary"] = f"applied-state-update:{cand.update_id}"
        save_state(state_path, state)

        if need_quit:
            subprocess.run(["/usr/bin/open", "-a", str(target_app)], check=False)
            boot_deadline = time.time() + 90.0
            booted = False
            while time.time() < boot_deadline:
                if http_json(f"http://127.0.0.1:{effective_port}/api/health", timeout=2.0) is not None:
                    booted = True
                    break
                time.sleep(1.0)
            append_log(
                log_path,
                f"SUCCESS: state hot-update {cand.update_id} applied & relaunched (server_ready={booted}).",
                True,
            )
        else:
            append_log(
                log_path,
                f"SUCCESS: state hot-update {cand.update_id} applied.",
                True,
            )

        send_macos_notification(
            "OpenMausBot 状态热更新完成",
            f"已无损合入 {cand.update_id} 并自动就绪。",
        )
        return 0

    return 0


def launch_agent_loaded() -> bool:
    uid = os.getuid()
    proc = subprocess.run(
        ["/bin/launchctl", "print", f"gui/{uid}/{LAUNCH_AGENT_LABEL}"],
        capture_output=True,
        text=True,
        check=False,
    )
    return proc.returncode == 0


def cmd_install_agent(args: argparse.Namespace) -> int:
    interval = max(15, int(args.interval))
    data_dir = Path(args.data_dir).expanduser().resolve()
    updates_root = data_dir / "local-updates"
    updates_root.mkdir(parents=True, exist_ok=True)
    stdout_log = updates_root / "auto-update-launchd.log"

    plist_data = {
        "Label": LAUNCH_AGENT_LABEL,
        "ProgramArguments": [
            sys.executable,
            str(Path(__file__).resolve()),
            "check-and-apply",
            "--mode",
            args.mode,
            "--data-dir",
            str(data_dir),
            "--target-app",
            str(Path(args.target_app).expanduser().resolve()),
            "--patches-root",
            str(Path(args.patches_root).expanduser().resolve()),
            "--port",
            str(args.port),
            "--idle-checks",
            str(args.idle_checks),
            "--idle-interval",
            str(args.idle_interval),
        ],
        "StartInterval": interval,
        "RunAtLoad": True,
        "LimitLoadToSessionType": "Aqua",
        "StandardOutPath": str(stdout_log),
        "StandardErrorPath": str(stdout_log),
        "ProcessType": "Background",
    }
    LAUNCH_AGENT_PLIST.parent.mkdir(parents=True, exist_ok=True)
    with LAUNCH_AGENT_PLIST.open("wb") as fh:
        plistlib.dump(plist_data, fh)

    uid = os.getuid()
    subprocess.run(
        ["/bin/launchctl", "bootout", f"gui/{uid}/{LAUNCH_AGENT_LABEL}"],
        capture_output=True,
        text=True,
        check=False,
    )
    proc = subprocess.run(
        ["/bin/launchctl", "bootstrap", f"gui/{uid}", str(LAUNCH_AGENT_PLIST)],
        capture_output=True,
        text=True,
        check=False,
    )
    if proc.returncode != 0:
        print(f"ERROR loading LaunchAgent: {(proc.stderr or proc.stdout).strip()}", file=sys.stderr)
        return 1

    print(f"Installed & loaded LaunchAgent: {LAUNCH_AGENT_LABEL}")
    print(f"  Plist      : {LAUNCH_AGENT_PLIST}")
    print(f"  Interval   : every {interval}s")
    print(f"  Log        : {updates_root / 'auto-update-watcher.log'}")
    return 0


def cmd_uninstall_agent() -> int:
    uid = os.getuid()
    subprocess.run(
        ["/bin/launchctl", "bootout", f"gui/{uid}/{LAUNCH_AGENT_LABEL}"],
        capture_output=True,
        text=True,
        check=False,
    )
    if LAUNCH_AGENT_PLIST.exists():
        LAUNCH_AGENT_PLIST.unlink()
    print(f"Uninstalled LaunchAgent: {LAUNCH_AGENT_LABEL}")
    return 0


def cmd_status(args: argparse.Namespace) -> int:
    data_dir = Path(args.data_dir).expanduser().resolve()
    target_app = Path(args.target_app).expanduser().resolve()
    patches_root = Path(args.patches_root).expanduser().resolve()
    updates_root = data_dir / "local-updates"
    state = load_state(updates_root / "auto-update-state.json")

    live = inspect_live_app(target_app)
    app_cand = discover_latest_app_candidate(patches_root / "releases", live.version)
    hot_cand = discover_latest_hotupdate(patches_root / "updates", live.version)
    state_cand = discover_pending_state_update(updates_root / "state-updates", state, patches_root)
    active = read_json(updates_root / "active.json")
    reload_status = read_json(updates_root / "reload-status.json")
    rollback_blocklist = read_json(updates_root / "rollback-blocklist.json")
    state_dec = evaluate_state_update_decision(state_cand, state)
    combined, app_dec, hot_dec = evaluate_combined_decision(
        args.mode,
        live,
        app_cand,
        hot_cand,
        active,
        reload_status,
        state,
        rollback_blocklist=rollback_blocklist,
        state_cand=state_cand,
    )
    app_running = bool(find_app_processes(target_app))
    maint_supported, sup_pid, sup_port = inspect_desktop_supervisor(data_dir, target_app)
    api_ok, busy = collect_busy_state(sup_port or args.port, reload_status) if app_running else (False, [])

    payload = {
        "paused": bool(state.get("paused")),
        "launchAgentLoaded": launch_agent_loaded(),
        "launchAgentPlist": str(LAUNCH_AGENT_PLIST),
        "liveApp": {
            "path": str(target_app),
            "exists": live.exists,
            "running": app_running,
            "version": live.version,
            "cdhash": live.cdhash,
            "official": live.official,
            "offlineMaintenanceSupported": maint_supported,
            "supervisorPid": sup_pid,
        },
        "activeHotUpdate": {
            "releaseId": (active or {}).get("releaseId"),
            "uiIndexSha256": (active or {}).get("uiIndexSha256"),
            "serverEntrySha256": (active or {}).get("serverEntrySha256"),
            "runningServerReleaseId": (reload_status or {}).get("runningReleaseId"),
            "runningServerEntrySha256": (reload_status or {}).get("runningServerEntrySha256"),
        },
        "latestAppCandidate": (
            {
                "releaseId": app_cand.release_id,
                "cdhash": app_cand.cdhash,
                "patchOrder": list(patch_order_tuple(app_cand.patches, release_id=app_cand.release_id, patch_level=app_cand.patch_level)),
            }
            if app_cand
            else None
        ),
        "latestHotUpdate": (
            {
                "releaseId": hot_cand.release_id,
                "uiIndexSha256": hot_cand.ui_index_sha256,
                "serverEntrySha256": hot_cand.server_entry_sha256,
                "patchOrder": list(patch_order_tuple(hot_cand.patches, release_id=hot_cand.release_id, patch_level=hot_cand.patch_level)),
            }
            if hot_cand
            else None
        ),
        "stateUpdateTrack": (
            {
                "updateId": state_cand.update_id,
                "description": state_cand.description,
                "strategy": state_cand.strategy,
                "createdAt": state_cand.created_at,
                "payloadSha256": state_cand.payload_sha256,
            }
            if state_cand
            else None
        ),
        "decisions": {
            "selected": {"action": combined.action, "reason": combined.reason, "targetId": combined.target_id},
            "app": {"action": app_dec.action, "reason": app_dec.reason, "targetId": app_dec.target_id},
            "hotupdate": {"action": hot_dec.action, "reason": hot_dec.reason, "targetId": hot_dec.target_id},
            "state": {"action": state_dec.action, "reason": state_dec.reason, "targetId": state_dec.target_id},
        },
        "runtimeActivity": {"apiReachable": api_ok, "busy": busy},
        "completedAppCount": len(state.get("completedAppCdhashes") or {}),
        "failedAppCount": len(state.get("failedAppCdhashes") or {}),
        "completedHotUpdateCount": len(state.get("completedHotUpdates") or {}),
        "failedHotUpdateCount": len(state.get("failedHotUpdates") or {}),
        "completedStateUpdateCount": len(state.get("completedStateUpdates") or {}),
        "failedStateUpdateCount": len(state.get("failedStateUpdates") or {}),
    }

    if args.json:
        print(json.dumps(payload, indent=2, ensure_ascii=False))
        return 0

    print("=== OpenMausBot 自动更新监控状态（双轨道）===")
    print(f"  LaunchAgent : {'运行中' if payload['launchAgentLoaded'] else '未加载'} ({LAUNCH_AGENT_LABEL})")
    print(f"  自动更新    : {'已暂停' if payload['paused'] else '开启'}")
    print(f"  [轨道1-代码] 当前 .app   : v{live.version} | CDHash={live.cdhash[:16]}... | running={app_running} | 不停窗维护钩子={'已就绪' if maint_supported else '待一次性升级激活'}")
    print(f"  [轨道1-代码] 最新 .app   : {app_cand.release_id if app_cand else '无'} ({app_dec.action} / {app_dec.reason})")
    print(f"  [轨道1-代码] 当前热更新  : {(active or {}).get('releaseId') or '无'} (服务端运行={(reload_status or {}).get('runningReleaseId') or '内置'})")
    print(f"  [轨道1-代码] 最新热更新包: {hot_cand.release_id if hot_cand else '无'} ({hot_dec.action} / {hot_dec.reason})")
    print(f"  [轨道2-状态] 上下文合入  : {state_cand.update_id if state_cand else '无'} ({state_dec.action} / {state_dec.reason})")
    print(f"  本轮决策    : {combined.action} ({combined.reason}, target={combined.target_id or '-'})")
    if app_running:
        print(f"  活跃线程    : {'空闲' if (api_ok and not busy) else (', '.join(busy[:6]) if busy else '服务未就绪')}")
    return 0


def cmd_check_and_apply(args: argparse.Namespace) -> int:
    data_dir = Path(args.data_dir).expanduser().resolve()
    target_app = Path(args.target_app).expanduser().resolve()
    patches_root = Path(args.patches_root).expanduser().resolve()
    updates_root = data_dir / "local-updates"
    updates_root.mkdir(parents=True, exist_ok=True)
    lock_path = updates_root / "auto-update-watcher.lock"
    state_path = updates_root / "auto-update-state.json"
    log_path = updates_root / "auto-update-watcher.log"

    with lock_path.open("w", encoding="utf-8") as lock_fh:
        try:
            fcntl.flock(lock_fh.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            if args.verbose:
                print(f"[{local_ts()}] Another auto-update-watcher instance holds the lock; skipping.")
            return 0
        lock_fh.write(f"{os.getpid()}\n")
        lock_fh.flush()

        state = load_state(state_path)
        live = inspect_live_app(target_app)
        app_cand = discover_latest_app_candidate(patches_root / "releases", live.version)
        hot_cand = discover_latest_hotupdate(patches_root / "updates", live.version)
        state_cand = discover_pending_state_update(
            updates_root / "state-updates", state, patches_root, force=args.force
        )
        active = read_json(updates_root / "active.json")
        reload_status = read_json(updates_root / "reload-status.json")
        rollback_blocklist = read_json(updates_root / "rollback-blocklist.json")

        decision, _, _ = evaluate_combined_decision(
            args.mode,
            live,
            app_cand,
            hot_cand,
            active,
            reload_status,
            state,
            force=args.force,
            rollback_blocklist=rollback_blocklist,
            state_cand=state_cand,
        )
        return execute_decision(
            decision,
            live=live,
            target_app=target_app,
            data_dir=data_dir,
            patches_root=patches_root,
            port=args.port,
            idle_checks=args.idle_checks,
            idle_interval=args.idle_interval,
            state=state,
            state_path=state_path,
            log_path=log_path,
            dry_run=args.dry_run,
            verbose=args.verbose or args.dry_run,
        )


def cmd_stage_state_update(args: argparse.Namespace) -> int:
    data_dir = Path(args.data_dir).expanduser().resolve()
    patches_root = Path(args.patches_root).expanduser().resolve()
    update_id = str(args.update_id).strip()
    if not re.match(r"^[A-Za-z0-9._-]+$", update_id):
        print(f"ERROR: invalid update_id: {update_id!r}", file=sys.stderr)
        return 1
    apply_cmd = list(args.apply_command or [])
    if not apply_cmd:
        print("ERROR: --apply-command is required.", file=sys.stderr)
        return 1

    stage_dir = data_dir / "local-updates" / "state-updates" / update_id
    stage_dir.mkdir(parents=True, exist_ok=True)
    if not _is_trusted_state_command(apply_cmd, stage_dir, patches_root):
        print(f"ERROR: apply command script must reside under trusted roots: {apply_cmd}", file=sys.stderr)
        return 1

    payload_path_str = ""
    payload_sha = ""
    if args.payload_path:
        p = Path(args.payload_path).expanduser().resolve()
        if not p.is_file():
            print(f"ERROR: payload file not found: {p}", file=sys.stderr)
            return 1
        payload_path_str = str(p)
        payload_sha = sha256_file(p)

    manifest = {
        "schemaVersion": 1,
        "updateId": update_id,
        "createdAt": utc_now(),
        "description": str(args.description or "").strip(),
        "strategy": args.strategy,
        "applyCommand": apply_cmd,
        **({"payloadPath": payload_path_str, "payloadSha256": payload_sha} if payload_path_str else {}),
    }
    manifest_path = stage_dir / "state-update-manifest.json"
    atomic_write_json(manifest_path, manifest)
    print(f"Staged state hot-update: {update_id}")
    print(f"  Manifest : {manifest_path}")
    print(f"  Strategy : {args.strategy}")
    if payload_sha:
        print(f"  Payload  : {payload_path_str} (sha256={payload_sha[:16]}...)")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Version-checked OpenMausBot auto-update monitor.")
    sub = parser.add_subparsers(dest="command", required=True)

    def add_common(p: argparse.ArgumentParser) -> None:
        p.add_argument("--data-dir", default=str(DEFAULT_DATA_DIR))
        p.add_argument("--target-app", default=str(DEFAULT_APP))
        p.add_argument("--patches-root", default=str(PATCHES_ROOT))
        p.add_argument("--port", type=int, default=DEFAULT_PORT)
        p.add_argument("--mode", choices=["auto", "hotupdate", "app", "state"], default="auto")

    p_status = sub.add_parser("status", help="Show version checks and auto-update monitor status.")
    add_common(p_status)
    p_status.add_argument("--json", action="store_true")

    p_check = sub.add_parser("check-and-apply", help="Run one version-checked, idle-gated update cycle.")
    add_common(p_check)
    p_check.add_argument("--idle-checks", type=int, default=3)
    p_check.add_argument("--idle-interval", type=float, default=5.0)
    p_check.add_argument("--dry-run", action="store_true")
    p_check.add_argument("--force", action="store_true")
    p_check.add_argument("--verbose", action="store_true")

    p_install = sub.add_parser("install-agent", help="Install & load macOS LaunchAgent.")
    add_common(p_install)
    p_install.add_argument("--interval", type=int, default=60)
    p_install.add_argument("--idle-checks", type=int, default=3)
    p_install.add_argument("--idle-interval", type=float, default=5.0)

    sub.add_parser("uninstall-agent", help="Unload & remove macOS LaunchAgent.")

    p_stage = sub.add_parser("stage-state-update", help="Stage a Track-2 state/context merge hot-update package.")
    p_stage.add_argument("--update-id", required=True)
    p_stage.add_argument("--description", default="")
    p_stage.add_argument(
        "--strategy",
        choices=list(STATE_UPDATE_STRATEGIES),
        default="drain-maintenance-reload",
    )
    p_stage.add_argument("--payload-path", default="")
    p_stage.add_argument("--data-dir", default=str(DEFAULT_DATA_DIR))
    p_stage.add_argument("--patches-root", default=str(PATCHES_ROOT))
    p_stage.add_argument("--apply-command", nargs="+", required=True)

    for name in ("pause", "resume", "reset-failed"):
        p = sub.add_parser(name)
        p.add_argument("--data-dir", default=str(DEFAULT_DATA_DIR))

    return parser


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()

    if args.command == "status":
        return cmd_status(args)
    if args.command == "check-and-apply":
        return cmd_check_and_apply(args)
    if args.command == "install-agent":
        return cmd_install_agent(args)
    if args.command == "uninstall-agent":
        return cmd_uninstall_agent()
    if args.command == "stage-state-update":
        return cmd_stage_state_update(args)

    state_path = Path(args.data_dir).expanduser().resolve() / "local-updates" / "auto-update-state.json"
    state = load_state(state_path)
    if args.command == "pause":
        state["paused"] = True
        save_state(state_path, state)
        print("Auto-update monitor paused.")
    elif args.command == "resume":
        state["paused"] = False
        save_state(state_path, state)
        print("Auto-update monitor resumed.")
    elif args.command == "reset-failed":
        state["failedAppCdhashes"] = {}
        state["failedHotUpdates"] = {}
        state["failedServerReloads"] = {}
        state["failedStateUpdates"] = {}
        save_state(state_path, state)
        print("Cleared previous failure records.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
