#!/usr/bin/env python3
"""
Apply, inspect, roll back, or clear OpenMausBot local hot-update bundles under
~/.openmausbot/local-updates/ WITHOUT modifying or re-signing /Applications/OpenMausBot.app.

Because /Applications/OpenMausBot.app and its CDHash remain completely untouched:
- macOS TCC permissions (Accessibility, Screen Recording, Automation, etc.) stay intact.
- Pure UI updates take effect immediately on Cmd+R (Reload) without even quitting OpenMausBot.
- Server + UI updates take effect on the next restart (Cmd+Q -> reopen).

Usage:
  python3 apply-local-update.py apply <update_dir> [--drain-reload] [--data-dir ~/.openmausbot]
  python3 apply-local-update.py drain-reload [--timeout 900] [--data-dir ~/.openmausbot]
  python3 apply-local-update.py rollback [--drain-reload] [--data-dir ~/.openmausbot]
  python3 apply-local-update.py clear [--drain-reload] [--data-dir ~/.openmausbot]
  python3 apply-local-update.py status [--data-dir ~/.openmausbot]
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shutil
import sys
import tempfile
import time
from datetime import datetime, timezone
from pathlib import Path

SAFE_RELEASE_RE = re.compile(r"^[A-Za-z0-9._-]+$")
VERIFIED_SERVER_EXTS = {".js", ".mjs", ".ts"}
KEEP_RECENT_BUNDLES = 3


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def compute_server_files_sha256(server_dir: Path) -> dict[str, str]:
    result: dict[str, str] = {}
    for file_path in sorted(server_dir.rglob("*")):
        if file_path.is_file() and file_path.suffix.lower() in VERIFIED_SERVER_EXTS:
            rel = file_path.relative_to(server_dir).as_posix()
            result[rel] = sha256_file(file_path)
    return result


def compute_skills_files_sha256(skills_dir: Path) -> dict[str, str]:
    result: dict[str, str] = {}
    for file_path in sorted(skills_dir.rglob("*")):
        if file_path.name == ".DS_Store" or file_path.name.startswith("._"):
            continue
        if file_path.is_symlink():
            raise ValueError(f"Refusing symlink in skills overlay: {file_path}")
        if file_path.is_file():
            rel = file_path.relative_to(skills_dir).as_posix()
            result[rel] = sha256_file(file_path)
    return result


def read_rollback_blocklist(updates_root: Path) -> dict:
    path = updates_root / "rollback-blocklist.json"
    if not path.is_file():
        return {"schemaVersion": 1, "blockedReleaseIds": [], "blockedServerSha256": []}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        if isinstance(data, dict):
            return {
                "schemaVersion": 1,
                "blockedReleaseIds": list(data.get("blockedReleaseIds") or []),
                "blockedServerSha256": list(data.get("blockedServerSha256") or []),
            }
    except Exception:
        pass
    return {"schemaVersion": 1, "blockedReleaseIds": [], "blockedServerSha256": []}


def record_rollback_block(updates_root: Path, release_id: str | None, server_sha: str | None) -> None:
    bl = read_rollback_blocklist(updates_root)
    if release_id and release_id not in bl["blockedReleaseIds"]:
        bl["blockedReleaseIds"].append(str(release_id))
    if server_sha:
        low = str(server_sha).lower()
        if low not in bl["blockedServerSha256"]:
            bl["blockedServerSha256"].append(low)
    bl["updatedAt"] = datetime.now(timezone.utc).isoformat()
    atomic_write_json(updates_root / "rollback-blocklist.json", bl)


def clear_rollback_block(updates_root: Path, release_id: str, server_sha: str) -> None:
    path = updates_root / "rollback-blocklist.json"
    if not path.is_file():
        return
    bl = read_rollback_blocklist(updates_root)
    low = server_sha.lower()
    bl["blockedReleaseIds"] = [r for r in bl["blockedReleaseIds"] if r != release_id]
    bl["blockedServerSha256"] = [s for s in bl["blockedServerSha256"] if s != low]
    bl["updatedAt"] = datetime.now(timezone.utc).isoformat()
    atomic_write_json(path, bl)


def prune_old_bundles(bundles_root: Path, protected: set[str], keep_recent: int = KEEP_RECENT_BUNDLES) -> list[str]:
    if not bundles_root.is_dir():
        return []
    candidates = [
        p for p in bundles_root.iterdir()
        if p.is_dir() and not p.name.startswith(".") and p.name not in protected
    ]
    candidates.sort(key=lambda p: p.stat().st_mtime, reverse=True)
    to_remove = candidates[max(0, keep_recent - len(protected)):]
    removed: list[str] = []
    for old_dir in to_remove:
        shutil.rmtree(old_dir, ignore_errors=True)
        removed.append(old_dir.name)
    return removed


def atomic_write_json(target: Path, payload: dict) -> None:
    target.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(prefix=".tmp-", suffix=".json", dir=str(target.parent))
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(payload, f, indent=2, ensure_ascii=False)
            f.write("\n")
            f.flush()
            os.fsync(f.fileno())
        os.chmod(tmp_name, 0o600)
        os.replace(tmp_name, target)
    except Exception:
        try:
            os.unlink(tmp_name)
        except OSError:
            pass
        raise


def atomic_symlink(target: Path, link_path: Path) -> None:
    link_path.parent.mkdir(parents=True, exist_ok=True)
    tmp_link = link_path.parent / f".tmp-link-{os.getpid()}"
    try:
        tmp_link.unlink()
    except FileNotFoundError:
        pass
    os.symlink(str(target), str(tmp_link))
    os.replace(str(tmp_link), str(link_path))


def read_active(updates_root: Path) -> dict | None:
    active_path = updates_root / "active.json"
    if not active_path.is_file():
        return None
    try:
        return json.loads(active_path.read_text(encoding="utf-8"))
    except Exception:
        return None


def cmd_apply(update_dir: Path, data_dir: Path) -> int:
    manifest_path = update_dir / "update-manifest.json"
    if not manifest_path.is_file():
        print(f"Error: update-manifest.json not found in {update_dir}", file=sys.stderr)
        return 1

    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    release_id = str(manifest.get("releaseId", "")).strip()
    base_version = str(manifest.get("baseVersion", "")).strip().lstrip("vV")
    if not release_id or not SAFE_RELEASE_RE.match(release_id):
        print(f"Error: Invalid releaseId in manifest: {release_id!r}", file=sys.stderr)
        return 1
    if not base_version:
        print("Error: Missing baseVersion in manifest.", file=sys.stderr)
        return 1

    src_ui = update_dir / "ui"
    src_server = update_dir / "server"
    src_skills = update_dir / "skills"
    if not (src_ui / "index.html").is_file() or not (src_server / "index.js").is_file():
        print("Error: Update package is missing ui/index.html or server/index.js.", file=sys.stderr)
        return 1

    actual_ui_sha = sha256_file(src_ui / "index.html")
    actual_srv_sha = sha256_file(src_server / "index.js")
    actual_srv_files = compute_server_files_sha256(src_server)
    expected_ui_sha = manifest.get("uiIndexSha256")
    expected_srv_sha = manifest.get("serverEntrySha256")
    if expected_ui_sha and actual_ui_sha.lower() != str(expected_ui_sha).lower():
        print("Error: ui/index.html SHA-256 mismatch!", file=sys.stderr)
        return 1
    if expected_srv_sha and actual_srv_sha.lower() != str(expected_srv_sha).lower():
        print("Error: server/index.js SHA-256 mismatch!", file=sys.stderr)
        return 1
    expected_srv_files = manifest.get("serverFilesSha256")
    if isinstance(expected_srv_files, dict):
        if len(expected_srv_files) != len(actual_srv_files):
            print("Error: serverFilesSha256 count mismatch!", file=sys.stderr)
            return 1
        for rel, exp_sha in expected_srv_files.items():
            if actual_srv_files.get(rel, "").lower() != str(exp_sha).lower():
                print(f"Error: server/{rel} SHA-256 mismatch!", file=sys.stderr)
                return 1

    expected_skills_files = manifest.get("skillsFilesSha256")
    has_skills_overlay = src_skills.is_dir() or isinstance(expected_skills_files, dict)
    if has_skills_overlay:
        if not src_skills.is_dir() or not isinstance(expected_skills_files, dict) or not expected_skills_files:
            print("Error: skills overlay requires both skills/ directory and non-empty skillsFilesSha256.", file=sys.stderr)
            return 1
        try:
            actual_skills_files = compute_skills_files_sha256(src_skills)
        except ValueError as exc:
            print(f"Error: {exc}", file=sys.stderr)
            return 1
        if len(expected_skills_files) != len(actual_skills_files):
            print("Error: skillsFilesSha256 count mismatch!", file=sys.stderr)
            return 1
        for rel, exp_sha in expected_skills_files.items():
            if actual_skills_files.get(rel, "").lower() != str(exp_sha).lower():
                print(f"Error: skills/{rel} SHA-256 mismatch!", file=sys.stderr)
                return 1

    updates_root = data_dir / "local-updates"
    bundles_root = updates_root / "bundles"
    bundles_root.mkdir(parents=True, exist_ok=True)
    os.chmod(updates_root, 0o700)
    os.chmod(bundles_root, 0o700)

    dest_bundle = bundles_root / release_id
    tmp_bundle = bundles_root / f".staging-{release_id}-{os.getpid()}"
    if tmp_bundle.exists():
        shutil.rmtree(tmp_bundle)
    tmp_bundle.mkdir(parents=True, exist_ok=True)
    shutil.copytree(src_ui, tmp_bundle / "ui")
    shutil.copytree(src_server, tmp_bundle / "server")
    if has_skills_overlay:
        shutil.copytree(src_skills, tmp_bundle / "skills", symlinks=False)
    shutil.copy2(manifest_path, tmp_bundle / "update-manifest.json")

    if dest_bundle.exists():
        old_backup = bundles_root / f".old-{release_id}-{os.getpid()}"
        os.replace(dest_bundle, old_backup)
        try:
            os.replace(tmp_bundle, dest_bundle)
        except Exception:
            os.replace(old_backup, dest_bundle)
            raise
        shutil.rmtree(old_backup, ignore_errors=True)
    else:
        os.replace(tmp_bundle, dest_bundle)

    prev = read_active(updates_root)
    prev_release = None
    if prev and prev.get("releaseId") and prev.get("releaseId") != release_id:
        prev_release = prev.get("releaseId")
    elif prev and prev.get("previousReleaseId"):
        prev_release = prev.get("previousReleaseId")

    dest_ui = (dest_bundle / "ui").resolve()
    dest_server = (dest_bundle / "server").resolve()
    dest_srv_files = compute_server_files_sha256(dest_server)
    skills_fields: dict = {}
    if has_skills_overlay:
        dest_skills = (dest_bundle / "skills").resolve()
        skills_fields = {
            "skillsDir": str(dest_skills),
            "skillsFilesSha256": compute_skills_files_sha256(dest_skills),
        }
    active_payload = {
        "schemaVersion": 1,
        "releaseId": release_id,
        "baseVersion": base_version,
        "patches": manifest.get("patches", []),
        **({"patchLevel": int(manifest["patchLevel"])} if isinstance(manifest.get("patchLevel"), int) else {}),
        "uiDir": str(dest_ui),
        "serverDir": str(dest_server),
        "uiIndexSha256": actual_ui_sha,
        "serverEntrySha256": actual_srv_sha,
        "serverFilesSha256": dest_srv_files,
        **skills_fields,
        "previousReleaseId": prev_release,
        "appliedAt": datetime.now(timezone.utc).isoformat(),
    }

    atomic_symlink(dest_ui, updates_root / "current-ui")
    atomic_write_json(updates_root / "active.json", active_payload)
    clear_rollback_block(updates_root, release_id, actual_srv_sha)
    protected = {release_id}
    if prev_release:
        protected.add(str(prev_release))
    pruned = prune_old_bundles(bundles_root, protected)
    if pruned:
        print(f"  已清理历史旧热更包({len(pruned)}): {', '.join(pruned)}")

    print("============================================================")
    print("OpenMausBot 本地热更新已激活（未修改/未重签 .app 本体）")
    print(f"  更新版本   : {release_id}")
    print(f"  适用基线   : v{base_version}")
    print(f"  包含补丁   : {', '.join(manifest.get('patches', []))}")
    if prev_release:
        print(f"  可回退版本 : {prev_release}")
    print("  生效方式   :")
    print("    · 若仅改动前端 UI：在 OpenMausBot 窗口按 Cmd+R 刷新即可立即生效")
    print("    · 若含服务端改动 ：按 Cmd+Q 退出后重新打开 OpenMausBot 生效")
    print("    · 系统辅助功能 / 录屏等权限完全保持，无需重授")
    print("============================================================")
    return 0


def cmd_rollback(data_dir: Path) -> int:
    updates_root = data_dir / "local-updates"
    active = read_active(updates_root)
    if not active:
        print("当前未启用任何本地热更新（已在使用 .app 内置版本）。")
        return 0

    rolled_back_id = active.get("releaseId")
    rolled_back_sha = active.get("serverEntrySha256")
    record_rollback_block(updates_root, rolled_back_id, rolled_back_sha)

    prev_id = active.get("previousReleaseId")
    if not prev_id:
        print("没有更早的本地热更新记录，改为清除热更新并回退至 .app 内置版本...")
        return cmd_clear(data_dir)

    prev_bundle = updates_root / "bundles" / str(prev_id)
    prev_manifest_path = prev_bundle / "update-manifest.json"
    if not (prev_bundle / "ui" / "index.html").is_file() or not (prev_bundle / "server" / "index.js").is_file():
        print(f"上一热更新目录不完整（{prev_bundle}），改为回退至 .app 内置版本...")
        return cmd_clear(data_dir)

    prev_manifest = json.loads(prev_manifest_path.read_text(encoding="utf-8")) if prev_manifest_path.is_file() else {}
    dest_ui = (prev_bundle / "ui").resolve()
    dest_server = (prev_bundle / "server").resolve()
    prev_skills = prev_bundle / "skills"
    expected_prev_skills = prev_manifest.get("skillsFilesSha256")
    has_prev_skills_overlay = prev_skills.is_dir() or isinstance(expected_prev_skills, dict)
    prev_skills_fields: dict = {}
    if has_prev_skills_overlay:
        if not prev_skills.is_dir():
            print(f"上一热更新缺少 skills/ 目录（{prev_bundle}），改为回退至 .app 内置版本...")
            return cmd_clear(data_dir)
        try:
            prev_skills_map = compute_skills_files_sha256(prev_skills)
        except ValueError as exc:
            print(f"上一热更新 skills/ 含非法条目（{exc}），改为回退至 .app 内置版本...")
            return cmd_clear(data_dir)
        if not prev_skills_map:
            print(f"上一热更新 skills/ 为空（{prev_bundle}），改为回退至 .app 内置版本...")
            return cmd_clear(data_dir)
        if isinstance(expected_prev_skills, dict):
            if len(expected_prev_skills) != len(prev_skills_map) or any(
                prev_skills_map.get(rel, "").lower() != str(exp_sha).lower()
                for rel, exp_sha in expected_prev_skills.items()
            ):
                print(f"上一热更新 skills/ SHA-256 校验失败（{prev_bundle}），改为回退至 .app 内置版本...")
                return cmd_clear(data_dir)
        prev_skills_fields = {
            "skillsDir": str(prev_skills.resolve()),
            "skillsFilesSha256": prev_skills_map,
        }
    restored = {
        "schemaVersion": 1,
        "releaseId": str(prev_id),
        "baseVersion": str(prev_manifest.get("baseVersion", active.get("baseVersion", ""))).lstrip("vV"),
        "patches": prev_manifest.get("patches", []),
        **({"patchLevel": int(prev_manifest["patchLevel"])} if isinstance(prev_manifest.get("patchLevel"), int) else {}),
        "uiDir": str(dest_ui),
        "serverDir": str(dest_server),
        "uiIndexSha256": sha256_file(dest_ui / "index.html"),
        "serverEntrySha256": sha256_file(dest_server / "index.js"),
        "serverFilesSha256": compute_server_files_sha256(dest_server),
        **prev_skills_fields,
        "previousReleaseId": None,
        "appliedAt": datetime.now(timezone.utc).isoformat(),
    }
    atomic_symlink(dest_ui, updates_root / "current-ui")
    atomic_write_json(updates_root / "active.json", restored)
    print(f"已回退本地热更新至: {prev_id}（已写入回滚阻断标记防止自动更新回装 {rolled_back_id}；前端按 Cmd+R 或重启 OpenMausBot 生效）。")
    return 0


def cmd_clear(data_dir: Path) -> int:
    updates_root = data_dir / "local-updates"
    active = read_active(updates_root)
    if active:
        record_rollback_block(updates_root, active.get("releaseId"), active.get("serverEntrySha256"))
    for name in ("active.json", "current-ui"):
        target = updates_root / name
        try:
            target.unlink()
        except FileNotFoundError:
            pass
    print("已清除本地热更新指针；重启 OpenMausBot 后将直接运行 .app 内置版本。")
    return 0


def read_reload_status(updates_root: Path) -> dict | None:
    status_path = updates_root / "reload-status.json"
    if not status_path.is_file():
        return None
    try:
        return json.loads(status_path.read_text(encoding="utf-8"))
    except Exception:
        return None


def cmd_drain_reload(data_dir: Path, timeout_sec: int = 900) -> int:
    updates_root = data_dir / "local-updates"
    active = read_active(updates_root)
    before = read_reload_status(updates_root)
    before_booted_at = int(before.get("bootedAt", 0)) if isinstance(before, dict) else 0
    requested_at = int(time.time() * 1000)

    if active is None:
        signal_payload = {
            "action": "clear",
            "releaseId": None,
            "serverEntrySha256": None,
            "requestedAt": requested_at,
        }
        target_label = "内置版"
        target_sha = None
    else:
        signal_payload = {
            "action": "reload",
            "releaseId": active.get("releaseId"),
            "serverEntrySha256": active.get("serverEntrySha256"),
            "requestedAt": requested_at,
        }
        target_label = str(active.get("releaseId") or "unknown")
        target_sha = str(active.get("serverEntrySha256") or "").lower()

    if before and target_sha and str(before.get("runningServerEntrySha256") or "").lower() == target_sha:
        print(f"当前运行中的服务端已是最新热更新 ({target_label})，无需重启；前端仅需按 Cmd+R 刷新即可。")
        return 0

    atomic_write_json(updates_root / "reload-request.json", signal_payload)
    print(f"已发送「原子回合排空重载」信号 -> 目标版本: {target_label}")
    print("正在保护所有运行中的线程完成当前原子回合（不会中断任何正在进行的轮次）...")

    deadline = time.time() + max(5, timeout_sec)
    last_line = ""
    while time.time() < deadline:
        st = read_reload_status(updates_root)
        if isinstance(st, dict):
            booted_at = int(st.get("bootedAt", 0))
            running_sha = str(st.get("runningServerEntrySha256") or "").lower()
            running_rel = st.get("runningReleaseId")
            if booted_at > before_booted_at and (
                (target_sha is None and running_rel is None)
                or (target_sha is not None and running_sha == target_sha)
            ):
                print(f"无损重载完成！当前运行服务端已切换至: {running_rel or '内置版'}")
                return 0
            state = st.get("state", "idle")
            turns = st.get("activeTurns") or []
            labels = [str(item.get("label", "")) for item in turns if isinstance(item, dict) and item.get("label")]
            line = (
                f"  状态={state} | 运行中原子回合={len(turns)}"
                + (f" ({'、'.join(labels[:5])})" if labels else "")
            )
            if line != last_line:
                print(line, flush=True)
                last_line = line
        time.sleep(1.0)

    print(
        "等待超时：若当前运行的服务端尚未包含 PATCH-026（原子回合排空引擎），请在所有线程空闲后按一次 Cmd+Q 退出重开以激活。",
        file=sys.stderr,
    )
    return 1


def cmd_status(data_dir: Path) -> int:
    updates_root = data_dir / "local-updates"
    active = read_active(updates_root)
    if not active:
        print("Status: 未激活本地热更新（运行 .app 内置版本）")
        return 0
    print(json.dumps(active, indent=2, ensure_ascii=False))
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Manage OpenMausBot local hot-update bundles.")
    sub = parser.add_subparsers(dest="command", required=True)

    p_apply = sub.add_parser("apply", help="Apply a verified local hot-update bundle.")
    p_apply.add_argument("update_dir", type=Path)
    p_apply.add_argument("--drain-reload", action="store_true", help="Wait for running atomic turns to settle, then reload server seamlessly.")
    p_apply.add_argument("--timeout", type=int, default=900)
    p_apply.add_argument("--data-dir", type=Path, default=Path.home() / ".openmausbot")

    p_drain = sub.add_parser("drain-reload", help="Request atomic-turn drain and seamless server reload.")
    p_drain.add_argument("--timeout", type=int, default=900)
    p_drain.add_argument("--data-dir", type=Path, default=Path.home() / ".openmausbot")

    for name in ("rollback", "clear", "status"):
        p = sub.add_parser(name)
        if name in ("rollback", "clear"):
            p.add_argument("--drain-reload", action="store_true")
            p.add_argument("--timeout", type=int, default=900)
        p.add_argument("--data-dir", type=Path, default=Path.home() / ".openmausbot")

    args = parser.parse_args()
    data_dir = args.data_dir.expanduser().resolve()

    if args.command == "apply":
        rc = cmd_apply(args.update_dir.expanduser().resolve(), data_dir)
        if rc == 0 and args.drain_reload:
            return cmd_drain_reload(data_dir, timeout_sec=args.timeout)
        return rc
    if args.command == "drain-reload":
        return cmd_drain_reload(data_dir, timeout_sec=args.timeout)
    if args.command == "rollback":
        rc = cmd_rollback(data_dir)
        if rc == 0 and args.drain_reload:
            return cmd_drain_reload(data_dir, timeout_sec=args.timeout)
        return rc
    if args.command == "clear":
        rc = cmd_clear(data_dir)
        if rc == 0 and args.drain_reload:
            return cmd_drain_reload(data_dir, timeout_sec=args.timeout)
        return rc
    return cmd_status(data_dir)


if __name__ == "__main__":
    sys.exit(main())
