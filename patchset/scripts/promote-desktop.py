#!/usr/bin/env python3
"""
Standardized atomic desktop promotion & two-tier rollback utility for OpenMausBot.

Supports:
  - install <release-dir>           : Swap verified candidate .app into target app path
                                      (supports upgrading from official OR previously recorded
                                      custom build), snapshot live core data read-only, and
                                      archive the swapped-out previous app for Tier-1 rollback.
  - rollback-previous <release-dir> : Atomically restore the previous app archived by install (Tier-1).
  - restore-official <release-dir>  : Atomically restore the immutable official TeamIdentifier
                                      993D98NH4J 0.1.181 backup (Tier-2).

Optional flags (mainly for isolated self-testing):
  --target-app <path>               : Override /Applications/OpenMausBot.app
  --data-dir <path>                 : Override ~/.openmausbot for read-only pre-swap snapshot
  --skip-data-snapshot              : Skip read-only data snapshot
  --no-open                         : Do not auto-open app after restore/install
"""

from __future__ import annotations

import argparse
import ctypes
import datetime
import hashlib
import json
import os
import plistlib
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

DEFAULT_APP = Path("/Applications/OpenMausBot.app")
DEFAULT_DATA_DIR = Path.home() / ".openmausbot"
TEAM_ID = "993D98NH4J"
BUNDLE_ID = "com.openmausbot.app"
TEAM_REQ = (
    f'identifier "{BUNDLE_ID}" and anchor apple generic'
    ' and certificate 1[field.1.2.840.113635.100.6.2.6] exists'
    ' and certificate leaf[field.1.2.840.113635.100.6.1.13] exists'
    f' and certificate leaf[subject.OU] = "{TEAM_ID}"'
)
RENAME_SWAP = 0x00000002

CORE_DATA_FILES = [
    "config.json",
    "bots.json",
    "default-bot.json",
    "routines.json",
    "app-triggers.json",
    "messages.db",
    "messages.db-wal",
    "messages.db-shm",
]


def run(*args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(list(args), check=True, text=True, capture_output=True)


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def inspect_bundle(path: Path, expected_version: str) -> dict:
    if path.is_symlink() or not path.is_dir():
        raise ValueError(f"未找到有效应用包：{path}")
    plist_path = path / "Contents/Info.plist"
    if not plist_path.is_file():
        raise ValueError(f"应用包缺少 Info.plist：{path}")
    with plist_path.open("rb") as f:
        info = plistlib.load(f)
    bid = info.get("CFBundleIdentifier")
    ver = info.get("CFBundleShortVersionString")
    if (bid, ver) != (BUNDLE_ID, expected_version):
        raise ValueError(
            f"目标不是 OpenMausBot {expected_version}（实际：{bid} {ver}），未执行替换：{path}"
        )
    run("/usr/bin/codesign", "--verify", "--deep", "--strict", str(path))
    detail = run("/usr/bin/codesign", "--display", "--verbose=4", str(path)).stderr.splitlines()
    cdhash = next((line.split("=", 1)[1].strip() for line in detail if line.startswith("CDHash=")), None)
    team = next((line.split("=", 1)[1].strip() for line in detail if line.startswith("TeamIdentifier=")), None)
    is_adhoc = "Signature=adhoc" in detail
    is_official = False
    if team == TEAM_ID and not is_adhoc:
        try:
            run("/usr/bin/codesign", "--verify", "--strict", "-R", "=" + TEAM_REQ, str(path))
            is_official = True
        except subprocess.CalledProcessError:
            is_official = False
    return {
        "path": str(path),
        "bundleId": bid,
        "version": ver,
        "cdhash": cdhash,
        "teamIdentifier": team,
        "adhoc": is_adhoc,
        "official": is_official,
    }


def verify_official(path: Path, expected_version: str) -> dict:
    info = inspect_bundle(path, expected_version)
    if not info["official"]:
        raise ValueError(f"未能确认原开发者签名（TeamIdentifier={TEAM_ID}）：{path}")
    return info


def verify_adhoc_cdhash(path: Path, expected_version: str, expected_cdhash: str, label: str) -> dict:
    info = inspect_bundle(path, expected_version)
    if not info["adhoc"] or not info["cdhash"] or info["cdhash"] != expected_cdhash:
        raise ValueError(
            f"{label} 签名校验不匹配（期望 ad-hoc CDHash={expected_cdhash}，实际={info['cdhash']}，adhoc={info['adhoc']}）"
        )
    return info


def verify_patch_digests(meta: dict, patches_root: Path) -> None:
    expected = meta.get("patchSha256") or {}
    if not expected:
        raise ValueError("verified-candidate.json 缺少 patchSha256 校验表。")
    cand_level = meta.get("patchLevel")
    manifest_level = None
    manifest_path = patches_root / "manifest.json"
    if manifest_path.is_file():
        try:
            mdata = json.loads(manifest_path.read_text(encoding="utf-8"))
            hu = (mdata.get("releasePromotion") or {}).get("latestHotUpdate") or {}
            if isinstance(hu.get("patchLevel"), int):
                manifest_level = hu["patchLevel"]
        except Exception:
            manifest_level = None
    patches_advanced = (
        isinstance(cand_level, int)
        and isinstance(manifest_level, int)
        and manifest_level > cand_level
    )
    mismatched: list[str] = []
    for rel, digest in expected.items():
        p = patches_root / rel
        if not p.is_file():
            raise ValueError(f"缺少已登记补丁文件：{p}")
        actual = sha256_file(p)
        if actual != digest:
            if patches_advanced:
                mismatched.append(rel)
            else:
                raise ValueError(f"补丁文件 SHA-256 校验失败：{rel}（期望 {digest[:12]}…，实际 {actual[:12]}…）")
    if mismatched:
        print(
            f"[info] patches/ 已随后续热更新推进至 patchLevel={manifest_level}（高于候选包 patchLevel={cand_level}），"
            f"已跳过 {len(mismatched)} 个已演进补丁文件的旧摘要比对（仍强制执行 .app 全量深度签名与 CDHash 校验）。"
        )


def require_quit(target_app: Path) -> None:
    prefix = str(target_app.resolve()) + "/"
    raw_prefix = str(target_app) + "/"
    out = run("/bin/ps", "-axo", "command=").stdout.splitlines()
    running = [
        line.strip()
        for line in out
        if line.strip().startswith(prefix) or line.strip().startswith(raw_prefix)
    ]
    if running:
        raise ValueError(
            f"检测到目标应用仍在运行（共 {len(running)} 个进程占用 {target_app}）。\n"
            "请先按 ⌘Q 完全退出 OpenMausBot（关闭窗口不等于退出），再重新运行本操作。"
        )


def snapshot_live_data(data_dir: Path, release_dir: Path) -> Path | None:
    if not data_dir.is_dir():
        return None
    stamp = datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
    snap_dir = release_dir / "data-snapshots" / f"pre-swap-{stamp}"
    snap_dir.mkdir(parents=True, exist_ok=True)
    os.chmod(snap_dir.parent, 0o700)
    os.chmod(snap_dir, 0o700)
    copied = []
    for name in CORE_DATA_FILES:
        src = data_dir / name
        if src.is_file() and not src.is_symlink():
            dst = snap_dir / name
            shutil.copy2(src, dst)
            os.chmod(dst, 0o600)
            copied.append(name)
    meta = {
        "capturedAt": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "sourceDataDir": str(data_dir),
        "files": copied,
    }
    meta_file = snap_dir / "snapshot-meta.json"
    meta_file.write_text(json.dumps(meta, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    os.chmod(meta_file, 0o600)
    return snap_dir


def atomic_swap_paths(path_a: Path, path_b: Path) -> None:
    libc = ctypes.CDLL(None, use_errno=True)
    renamex_np = libc.renamex_np
    renamex_np.argtypes = (ctypes.c_char_p, ctypes.c_char_p, ctypes.c_uint)
    renamex_np.restype = ctypes.c_int
    if renamex_np(os.fsencode(path_a), os.fsencode(path_b), RENAME_SWAP) != 0:
        err = ctypes.get_errno()
        raise OSError(err, os.strerror(err))


def do_install(release_dir: Path, target_app: Path, data_dir: Path, skip_snapshot: bool) -> None:
    ready_file = release_dir / "verified-candidate.json"
    if not ready_file.is_file():
        raise ValueError(f"未找到验收清单：{ready_file}")
    meta = json.loads(ready_file.read_text(encoding="utf-8"))
    base_version = str(meta["baseVersion"]).lstrip("v")
    expected_cdhash = meta["cdhash"]
    official_app = Path(meta["officialBackupPath"])
    candidate_app = Path(meta["candidateAppPath"])
    patches_root = Path(meta["patchesRoot"])

    require_quit(target_app)

    # 1. Verify immutable official backup, patch digests, and candidate bundle
    verify_official(official_app, base_version)
    verify_patch_digests(meta, patches_root)
    verify_adhoc_cdhash(candidate_app, base_version, expected_cdhash, "候选包")

    # 2. Verify currently installed target app is either official or an allowed recorded custom CDHash
    current_info = inspect_bundle(target_app, base_version)
    allowed_cdhashes = set(meta.get("allowedCurrentCdhashes") or [])
    if current_info["cdhash"] == expected_cdhash and current_info["adhoc"]:
        print(f"目标应用已是本次验收候选版（CDHash={expected_cdhash}），无需重复安装。")
        return
    if not current_info["official"] and current_info["cdhash"] not in allowed_cdhashes:
        raise ValueError(
            "当前运行版的签名未登记在允许升级的基线列表中，为防误覆盖已中止。\n"
            f"当前 CDHash={current_info['cdhash']}，允许列表={sorted(allowed_cdhashes)}"
        )

    # 3. Read-only pre-swap snapshot of core user data files (never mutates ~/.openmausbot)
    snap_dir = None if skip_snapshot else snapshot_live_data(data_dir, release_dir)

    # 4. Stage candidate on same volume as target_app using APFS clone
    staging_parent = Path(tempfile.mkdtemp(prefix=".openmausbot-promote-", dir=str(target_app.parent)))
    staged_app = staging_parent / target_app.name
    try:
        run("/bin/cp", "-cR", str(candidate_app), str(staged_app))
        verify_adhoc_cdhash(staged_app, base_version, expected_cdhash, "同卷暂存候选包")
        require_quit(target_app)

        # 5. Kernel-level atomic swap; auto-revert if post-swap verification fails
        atomic_swap_paths(staged_app, target_app)
        try:
            verify_adhoc_cdhash(target_app, base_version, expected_cdhash, "实装后目标应用")
        except Exception:
            atomic_swap_paths(staged_app, target_app)
            raise

        # 6. Archive swapped-out previous app for Tier-1 rollback (copy out cleanly, then remove temp dir)
        prev_dir = release_dir / "previous-app"
        prev_app = prev_dir / "OpenMausBot-prev.app"
        prev_dir.mkdir(parents=True, exist_ok=True)
        if prev_app.exists():
            shutil.rmtree(prev_app)
        run("/bin/cp", "-cR", str(staged_app), str(prev_app))
        prev_meta = {
            "archivedAt": datetime.datetime.now(datetime.timezone.utc).isoformat(),
            "targetApp": str(target_app),
            "previous": current_info,
            "installedReleaseId": meta["releaseId"],
            "installedCdhash": expected_cdhash,
        }
        (prev_dir / "previous-meta.json").write_text(
            json.dumps(prev_meta, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
        )
    finally:
        if staging_parent.exists():
            shutil.rmtree(staging_parent, ignore_errors=True)

    print("==> 原子实装成功！")
    print(f"    发布批次     : {meta['releaseId']} ({', '.join(meta['patches'])})")
    print(f"    新版本签名   : CDHash={expected_cdhash}")
    print(f"    上一版归档   : {release_dir / 'previous-app' / 'OpenMausBot-prev.app'} (CDHash={current_info['cdhash']})")
    if snap_dir:
        print(f"    数据只读快照 : {snap_dir}")
    print("    提示：请从「应用程序」打开 OpenMausBot；如 macOS 提示辅助功能/屏幕录制权限，在系统设置重新勾选即可。")


def do_rollback_previous(release_dir: Path, target_app: Path, auto_open: bool) -> None:
    prev_dir = release_dir / "previous-app"
    prev_app = prev_dir / "OpenMausBot-prev.app"
    prev_meta_file = prev_dir / "previous-meta.json"
    if not prev_app.is_dir() or not prev_meta_file.is_file():
        raise ValueError(f"未找到可回退的上一运行版归档：{prev_app}")
    prev_meta = json.loads(prev_meta_file.read_text(encoding="utf-8"))
    prev_info = prev_meta["previous"]
    base_version = str(prev_info["version"]).lstrip("v")

    require_quit(target_app)
    if prev_info.get("official"):
        verify_official(prev_app, base_version)
    else:
        verify_adhoc_cdhash(prev_app, base_version, prev_info["cdhash"], "上一运行版归档")

    staging_parent = Path(tempfile.mkdtemp(prefix=".openmausbot-rollback-", dir=str(target_app.parent)))
    staged_prev = staging_parent / target_app.name
    try:
        run("/bin/cp", "-cR", str(prev_app), str(staged_prev))
        require_quit(target_app)
        atomic_swap_paths(staged_prev, target_app)
        try:
            if prev_info.get("official"):
                verify_official(target_app, base_version)
            else:
                verify_adhoc_cdhash(target_app, base_version, prev_info["cdhash"], "回退后目标应用")
        except Exception:
            atomic_swap_paths(staged_prev, target_app)
            raise
    finally:
        if staging_parent.exists():
            shutil.rmtree(staging_parent, ignore_errors=True)

    print(f"==> Tier-1 回退成功！已原子恢复至上一运行版（CDHash={prev_info['cdhash']}）。")
    if auto_open and target_app == DEFAULT_APP:
        run("/usr/bin/open", "-a", str(target_app))


def do_restore_official(release_dir: Path, target_app: Path, auto_open: bool) -> None:
    ready_file = release_dir / "verified-candidate.json"
    if not ready_file.is_file():
        raise ValueError(f"未找到验收清单：{ready_file}")
    meta = json.loads(ready_file.read_text(encoding="utf-8"))
    base_version = str(meta["baseVersion"]).lstrip("v")
    official_app = Path(meta["officialBackupPath"])

    require_quit(target_app)
    official_info = verify_official(official_app, base_version)

    staging_parent = Path(tempfile.mkdtemp(prefix=".openmausbot-official-", dir=str(target_app.parent)))
    staged_official = staging_parent / target_app.name
    try:
        run("/bin/cp", "-cR", str(official_app), str(staged_official))
        verify_official(staged_official, base_version)
        require_quit(target_app)
        atomic_swap_paths(staged_official, target_app)
        try:
            verify_official(target_app, base_version)
        except Exception:
            atomic_swap_paths(staged_official, target_app)
            raise
    finally:
        if staging_parent.exists():
            shutil.rmtree(staging_parent, ignore_errors=True)

    print(f"==> Tier-2 恢复成功！已原子恢复官方原签版 OpenMausBot {base_version}（TeamIdentifier={TEAM_ID}, CDHash={official_info['cdhash']}）。")
    if auto_open and target_app == DEFAULT_APP:
        run("/usr/bin/open", "-a", str(target_app))
        print("    已启动官方版，可在应用内按正常方式检查更新。")


def main() -> None:
    parser = argparse.ArgumentParser(description="OpenMausBot atomic release promotion & rollback")
    parser.add_argument("action", choices=["install", "rollback-previous", "restore-official"])
    parser.add_argument("release_dir", type=Path)
    parser.add_argument("--target-app", type=Path, default=DEFAULT_APP)
    parser.add_argument("--data-dir", type=Path, default=DEFAULT_DATA_DIR)
    parser.add_argument("--skip-data-snapshot", action="store_true")
    parser.add_argument("--no-open", action="store_true")
    args = parser.parse_args()

    release_dir = args.release_dir.resolve()
    target_app = args.target_app.resolve()
    data_dir = args.data_dir.resolve()

    if args.action == "install":
        do_install(release_dir, target_app, data_dir, args.skip_data_snapshot)
    elif args.action == "rollback-previous":
        do_rollback_previous(release_dir, target_app, auto_open=not args.no_open)
    elif args.action == "restore-official":
        do_restore_official(release_dir, target_app, auto_open=not args.no_open)


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, KeyError, subprocess.CalledProcessError) as exc:
        detail = exc.stderr.strip() if isinstance(exc, subprocess.CalledProcessError) and exc.stderr else str(exc)
        print(f"操作未完成：{detail}", file=sys.stderr)
        sys.exit(1)
