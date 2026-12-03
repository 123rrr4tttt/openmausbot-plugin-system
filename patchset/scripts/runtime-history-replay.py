#!/usr/bin/env python3
"""
Dual-cadence adaptive runtime history replay & post-patch stabilization auditor for OpenMausBot.

Modes:
  1. Manual replay (default / `replay`):
     Full read-only audit over the past N days (default 4) or N minutes (`--window-minutes`),
     printing Markdown/JSON and optionally writing a report to docs/runtime-reviews/.
  2. Post-patch 30-minute stabilization watcher (`tick` / LaunchAgent `com.openmausbot.runtime-replay-watcher`):
     - Automatically detects any newly activated hot-update (`active.json` releaseId / serverEntrySha256 change)
       or dense patch burst (>= 2 distinct releases activated within 24 hours).
     - Enters `stabilizing` mode and evaluates every 30-minute window strictly on post-activation deltas:
         * Single new patch: graduates to `stable` after 6 consecutive clean 30-min windows (3 hours).
         * Dense patch burst: graduates to `stable` after 8 consecutive clean 30-min windows (4 hours).
     - On any P0/P1 regression in a window: resets clean streak, writes an anomaly report immediately,
       and emits a deduplicated macOS notification.
     - Once `stable`: exits in <20 ms on 30-min ticks until either a new patch arrives or the twice-weekly
       steady-state review slot (Mon/Thu 21:00 Asia/Shanghai) triggers a full 4-day replay report.

Strictly read-only on OpenMausBot user data/DBs (only maintains its own state/log under
~/.openmausbot/local-updates/ and writes Markdown reports under docs/runtime-reviews/).
Never prints API keys, tokens, or credentials.

Usage:
  python3 runtime-history-replay.py [--days 4] [--window-minutes M] [--write-report auto|PATH] [--json]
  python3 runtime-history-replay.py tick [--verbose] [--dry-run]
  python3 runtime-history-replay.py status [--json]
  python3 runtime-history-replay.py install-agent [--interval 1800]
  python3 runtime-history-replay.py uninstall-agent
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import plistlib
import re
import sqlite3
import subprocess
import sys
import tempfile
import time
from collections import Counter, defaultdict
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

TZ_SHANGHAI = timezone(timedelta(hours=8))
DATA_DIR = Path.home() / ".openmausbot"
BOT_ROOT = DATA_DIR / "workspaces/536d3607-1320-48ee-8b94-92bd0b69a61b"
PATCHES_ROOT = BOT_ROOT / "openmausbot-patches"
DEFAULT_REPORT_DIR = Path("/Users/wangyiliang/Desktop/科学/项目/05-案例、原型与验证/openmausbot-plugins/docs/runtime-reviews")

STATE_PATH = DATA_DIR / "local-updates/patch-stability-state.json"
TOPIC_QUEUE_STATE_PATH = DATA_DIR / "local-updates/topic-audit-queue.json"
WAKEUP_CONFIG_PATH = DATA_DIR / "local-updates/replay-agent-wakeup.json"
INTENTS_PATH = PATCHES_ROOT / "patch-intents.json"
SAMPLES_DIR = DEFAULT_REPORT_DIR / "samples"
LOG_PATH = DATA_DIR / "local-updates/runtime-replay-watcher.log"

SECRET_REDACT_RE = re.compile(
    r"(?:sk-[A-Za-z0-9_\-]{12,}|ghp_[A-Za-z0-9]{20,}|Bearer\s+[A-Za-z0-9._\-]{12,}|AIza[0-9A-Za-z_\-]{20,}|ombh_[a-f0-9]{16,}|token[\"']?\s*[:=]\s*[\"']?[A-Za-z0-9._\-]{12,})",
    re.I,
)
CORRECTION_RE = re.compile(
    r"(不对|不是这|搞错|没生效|还是不行|没解决|为什么又|怎么又|别再|不应该|缺了|漏了|丢了|太慢|卡顿|卡死|重影|串味|跨房间|报错|漏洞|退化)",
    re.I,
)
LAUNCH_AGENT_LABEL = "com.openmausbot.runtime-replay-watcher"
LAUNCH_AGENT_PLIST = Path.home() / "Library/LaunchAgents" / f"{LAUNCH_AGENT_LABEL}.plist"

SINGLE_PATCH_CLEAN_WINDOWS = 5   # 5 x 30 min = 2.5 hours clean -> stable
DENSE_PATCH_CLEAN_WINDOWS = 6    # 6 x 30 min = 3 hours clean -> stable (when >=2 releases in 24h)
DENSE_BURST_HOURS = 24
WINDOW_MINUTES_DEFAULT = 30
STEADY_STATE_WEEKDAYS = {0, 3}   # Monday=0, Thursday=3
STEADY_STATE_HOUR = 21           # 21:00 Asia/Shanghai
MAX_LOG_BYTES = 512 * 1024

ERROR_PATTERNS = [
    ("restart_interrupted", re.compile(r"restartInterrupted|restart interrupted|服务器重启", re.I)),
    ("tool_missing_or_dropped", re.compile(r"unknown tool|tool.*not found|丢工具|没有.*工具|55\s*KB|tool.*budget", re.I)),
    ("timeout_or_stall", re.compile(r"timed?\s*out|no (?:acp )?reply for|stall|超时|无响应|卡死|卡顿", re.I)),
    ("http_5xx_or_eof", re.compile(r"\b50[234]\b|unexpected eof|econnreset|socket hang up|连接提前关闭", re.I)),
    ("auth_or_permission", re.compile(r"\b40[13]\b|permission denied|forbidden|无权限|验签失败", re.I)),
    ("context_or_memory_bleed", re.compile(r"串味|跨房间|跨域|误召回|重影", re.I)),
    ("ui_scroll_or_render", re.compile(r"滚动跳动|回跳|公式.*渲染|标签页.*卡|白屏|气泡.*清", re.I)),
    ("katex_markdown_issue", re.compile(r"公式.*(?:坏|失败|乱码|没渲染|不显示)|katex.*(?:错|fail)|锚点.*(?:失效|打不开)", re.I)),
    ("ide_explorer_issue", re.compile(r"(?:右侧栏|文件树|IDE).*(?:卡顿|打不开|报错|500|白屏|失灵)", re.I)),
    ("tabs_split_issue", re.compile(r"(?:标签页|分屏|侧边页).*(?:卡顿|错乱|误弹|报错|崩溃|串页)", re.I)),
]

FRICTION_RE = re.compile(
    r"(报错|出错|卡顿|卡死|太慢|丢工具|串味|跨房间|跳动|回跳|失效|没生效|崩溃|漏洞|冗余|内存|磁盘|bug|修复|补丁|回滚|重影)",
    re.I,
)


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def read_json(path: Path) -> Any:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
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
        os.chmod(tmp_name, 0o600)
        os.replace(tmp_name, path)
    except Exception:
        try:
            os.unlink(tmp_name)
        except OSError:
            pass
        raise


def append_log(msg: str, also_stdout: bool = False) -> None:
    ts = datetime.now(TZ_SHANGHAI).strftime("%Y-%m-%d %H:%M:%S")
    line = f"[{ts}] {msg}"
    if also_stdout:
        print(line, flush=True)
    try:
        LOG_PATH.parent.mkdir(parents=True, exist_ok=True)
        if LOG_PATH.is_file() and LOG_PATH.stat().st_size > MAX_LOG_BYTES:
            kept = LOG_PATH.read_text(encoding="utf-8", errors="replace").splitlines()[-800:]
            LOG_PATH.write_text("\n".join(kept) + "\n", encoding="utf-8")
        with LOG_PATH.open("a", encoding="utf-8") as fh:
            fh.write(line + "\n")
    except OSError:
        pass


def send_macos_notification(title: str, body: str) -> None:
    try:
        safe_title = title.replace('"', '\\"')
        safe_body = body.replace('"', '\\"').replace("\n", " ")[:180]
        subprocess.run(
            ["/usr/bin/osascript", "-e", f'display notification "{safe_body}" with title "{safe_title}"'],
            capture_output=True,
            timeout=5,
            check=False,
        )
    except Exception:
        pass


def ro_connect(db_path: Path) -> sqlite3.Connection | None:
    if not db_path.is_file():
        return None
    try:
        return sqlite3.connect(f"file:{db_path}?mode=ro", uri=True, timeout=5.0)
    except Exception:
        return None


def parse_iso_ts(raw: str | None) -> float | None:
    if not raw:
        return None
    try:
        s = raw.strip()
        if s.endswith("Z"):
            s = s[:-1] + "+00:00"
        return datetime.fromisoformat(s).timestamp()
    except Exception:
        return None


def check_release_and_manifest() -> dict[str, Any]:
    active = read_json(DATA_DIR / "local-updates/active.json") or {}
    reload_st = read_json(DATA_DIR / "local-updates/reload-status.json") or {}
    blocklist = read_json(DATA_DIR / "local-updates/rollback-blocklist.json") or {}
    watcher_st = read_json(DATA_DIR / "local-updates/auto-update-state.json") or {}
    manifest = read_json(PATCHES_ROOT / "manifest.json") or {}

    sha_mismatches: list[str] = []
    patches = manifest.get("patches") or []
    for entry in patches:
        for rel in entry.get("files") or []:
            p = PATCHES_ROOT / rel
            exp = (entry.get("sha256") or {}).get(rel)
            if not p.is_file():
                sha_mismatches.append(f"missing:{rel}")
            elif exp and sha256_file(p) != exp:
                sha_mismatches.append(f"mismatch:{rel}")

    official_path = Path(str((manifest.get("desktopBackup") or {}).get("officialAppBackupPath") or ""))
    official_ok = official_path.is_dir() and (official_path / "Contents/Info.plist").is_file()

    booted_ms = reload_st.get("bootedAt")
    applied_ts = parse_iso_ts(active.get("appliedAt"))
    applied_ms = int(applied_ts * 1000) if applied_ts is not None else None
    # Effective anchor: prefer exact running process boot time when runningReleaseId matches activeReleaseId,
    # otherwise fall back to max(bootedAt, appliedAt) so pre-activation events are strictly excluded.
    if isinstance(booted_ms, (int, float)) and booted_ms > 0:
        effective_ms = int(booted_ms)
        effective_source = "reload-status.bootedAt"
    elif applied_ms is not None:
        effective_ms = applied_ms
        effective_source = "active.appliedAt"
    else:
        effective_ms = None
        effective_source = "unavailable"
    effective_iso = (
        datetime.fromtimestamp(effective_ms / 1000, timezone.utc).isoformat().replace("+00:00", "Z")
        if effective_ms is not None
        else None
    )
    effective_local = (
        datetime.fromtimestamp(effective_ms / 1000, TZ_SHANGHAI).strftime("%Y-%m-%d %H:%M:%S %Z")
        if effective_ms is not None
        else None
    )

    return {
        "activeReleaseId": active.get("releaseId"),
        "previousReleaseId": active.get("previousReleaseId"),
        "activeServerSha256": active.get("serverEntrySha256"),
        "runningReleaseId": reload_st.get("runningReleaseId"),
        "runningServerSha256": reload_st.get("runningServerEntrySha256"),
        "drainState": reload_st.get("state"),
        "appliedAt": active.get("appliedAt"),
        "bootedAt": reload_st.get("bootedAt"),
        "effectiveAtMs": effective_ms,
        "effectiveAtIso": effective_iso,
        "effectiveAtLocal": effective_local,
        "effectiveSource": effective_source,
        "manifestPatchLevel": manifest.get("patchLevel"),
        "manifestPatchCount": len(patches),
        "manifestLatestHotUpdate": ((manifest.get("releasePromotion") or {}).get("latestHotUpdate") or {}).get("releaseId"),
        "patchShaMismatches": sha_mismatches,
        "officialBackupPresent": official_ok,
        "rollbackBlockedReleases": blocklist.get("blockedReleaseIds") or [],
        "watcherPaused": bool(watcher_st.get("paused")),
        "watcherLastSummary": watcher_st.get("lastSummary"),
        "watcherFailedHotUpdates": len(watcher_st.get("failedHotUpdates") or {}),
        "watcherFailedReloads": len(watcher_st.get("failedServerReloads") or {}),
    }


def replay_messages_db(since_ms: int) -> dict[str, Any]:
    conn = ro_connect(DATA_DIR / "messages.db")
    if conn is None:
        return {"available": False}
    try:
        cur = conn.cursor()
        tables = {r[0] for r in cur.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()}
        if "messages" not in tables:
            return {"available": False, "tables": sorted(tables)}
        cols = [r[1] for r in cur.execute("PRAGMA table_info(messages)").fetchall()]
        ts_col = "at" if "at" in cols else ("created_at" if "created_at" in cols else None)
        if not ts_col:
            return {"available": False, "cols": cols}

        total_recent = cur.execute(f"SELECT COUNT(*) FROM messages WHERE {ts_col} >= ?", (since_ms,)).fetchone()[0]
        distinct_threads = (
            cur.execute(f"SELECT COUNT(DISTINCT thread_id) FROM messages WHERE {ts_col} >= ?", (since_ms,)).fetchone()[0]
            if "thread_id" in cols
            else 0
        )

        text_col = "text" if "text" in cols else ("content" if "content" in cols else None)
        role_col = "role" if "role" in cols else None
        kind_col = "kind" if "kind" in cols else None
        extra_col = "json" if "json" in cols else ("tool" if "tool" in cols else ("data" if "data" in cols else None))

        select_parts = [ts_col]
        if "thread_id" in cols:
            select_parts.append("thread_id")
        if role_col:
            select_parts.append(role_col)
        if kind_col:
            select_parts.append(kind_col)
        if text_col:
            select_parts.append(text_col)
        if extra_col:
            select_parts.append(extra_col)

        rows = cur.execute(
            f"SELECT {', '.join(select_parts)} FROM messages WHERE {ts_col} >= ? ORDER BY {ts_col} DESC",
            (since_ms,),
        ).fetchall()

        cat_counts: Counter[str] = Counter()
        cat_threads: dict[str, set[str]] = defaultdict(set)
        user_cat_counts: Counter[str] = Counter()
        user_friction: list[dict[str, Any]] = []
        failed_notices: Counter[str] = Counter()

        for row in rows:
            idx = 0
            ts = row[idx]; idx += 1
            tid = row[idx] if "thread_id" in cols else ""
            if "thread_id" in cols:
                idx += 1
            role = row[idx] if role_col else ""
            if role_col:
                idx += 1
            kind = row[idx] if kind_col else ""
            if kind_col:
                idx += 1
            text = str(row[idx] or "") if text_col else ""
            if text_col:
                idx += 1
            extra = str(row[idx] or "") if extra_col else ""

            # Parse structured tool activity cleanly to avoid matching audit script code/output as runtime faults
            tool_name = ""
            tool_ok = None
            tool_out = ""
            if extra.startswith("{"):
                try:
                    parsed = json.loads(extra)
                    if isinstance(parsed, dict) and isinstance(parsed.get("tool"), dict):
                        tool_name = str(parsed["tool"].get("name") or "")
                        tool_ok = parsed["tool"].get("ok")
                        tool_out = str(parsed["tool"].get("output") or parsed["tool"].get("result") or parsed["tool"].get("error") or "")
                except Exception:
                    pass

            if kind == "activity":
                tname_low = tool_name.lower()
                if (
                    "turn interrupted — openmausbot restarted" in tname_low
                    or "cut off by restart" in tname_low
                    or "resuming after restart" in tname_low
                    or (tool_ok is False and "restart" in tname_low and "interrupted" in tname_low)
                ):
                    failed_notices["restartInterrupted"] += 1
                elif tool_ok is False and not tool_name.startswith("Same call repeated"):
                    failed_notices["activity_error"] += 1

            # Match user complaints strictly on real user messages; match runtime faults strictly on tool_name/tool_out
            if role == "user" and text and not text.lstrip().startswith("[Scheduled routine"):
                for cat, pat in ERROR_PATTERNS:
                    if pat.search(text):
                        user_cat_counts[cat] += 1
                        cat_counts[cat] += 1
                        if tid:
                            cat_threads[cat].add(str(tid))
            elif kind == "activity" and tool_name:
                # Only match runtime infrastructure signals on actual tool error/notice lines (never script source in tool.input)
                sig_surface = f"{tool_name}\n{tool_out[:300]}" if (tool_ok is False or tool_name.startswith(("notice:", "error:"))) else ""
                if sig_surface:
                    for cat, pat in ERROR_PATTERNS:
                        if cat in ("context_or_memory_bleed", "ui_scroll_or_render", "katex_markdown_issue", "ide_explorer_issue", "tabs_split_issue"):
                            continue
                        if pat.search(sig_surface):
                            cat_counts[cat] += 1
                            if tid:
                                cat_threads[cat].add(str(tid))

            if role == "user" and text and FRICTION_RE.search(text) and len(user_friction) < 20:
                snippet = " ".join(text.strip().split())[:140]
                user_friction.append({
                    "at": datetime.fromtimestamp(ts / 1000, TZ_SHANGHAI).strftime("%m-%d %H:%M"),
                    "threadId": str(tid)[:12],
                    "snippet": snippet,
                })

        freelist = cur.execute("PRAGMA freelist_count").fetchone()[0]
        return {
            "available": True,
            "totalRecentMessages": total_recent,
            "distinctActiveThreads": distinct_threads,
            "freelistCount": freelist,
            "errorSignalCounts": dict(cat_counts.most_common()),
            "userErrorSignalCounts": dict(user_cat_counts.most_common()),
            "errorSignalThreadSpread": {k: len(v) for k, v in cat_threads.items()},
            "failedNoticeCounts": dict(failed_notices.most_common()),
            "recentUserFrictionSamples": user_friction[:12],
        }
    finally:
        conn.close()


def replay_runtime_db(since_ms: int) -> dict[str, Any]:
    conn = ro_connect(DATA_DIR / "runtime.db")
    if conn is None:
        return {"available": False}
    try:
        cur = conn.cursor()
        tables = {r[0] for r in cur.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()}
        summary: dict[str, Any] = {"available": True, "tables": sorted(tables)}
        if "assignments" in tables:
            cols = [r[1] for r in cur.execute("PRAGMA table_info(assignments)").fetchall()]
            ts_col = next((c for c in ("created_at", "createdAt", "updated_at", "updatedAt") if c in cols), None)
            status_col = "status" if "status" in cols else None
            if ts_col and status_col:
                rows = cur.execute(
                    f"SELECT {status_col}, COUNT(*) FROM assignments WHERE {ts_col} >= ? GROUP BY {status_col}",
                    (since_ms,),
                ).fetchall()
                summary["recentAssignmentStatus"] = {str(r[0]): r[1] for r in rows}
            else:
                summary["assignmentsCols"] = cols
        return summary
    finally:
        conn.close()


def check_logs(since_iso: str | None) -> dict[str, Any]:
    out: dict[str, Any] = {}
    upd = Path.home() / "Library/Logs/OpenMausBot/updater.log"
    if upd.is_file():
        lines = upd.read_text(encoding="utf-8", errors="replace").splitlines()
        total_err = sum("[error]" in l.lower() or "error:" in l.lower() for l in lines)
        post_err = 0
        if since_iso:
            for l in lines:
                m = re.match(r"^\[([0-9T:.\-Z]+)\]", l)
                if m and m.group(1) >= since_iso and ("[error]" in l.lower() or "error:" in l.lower()):
                    post_err += 1
        out["updaterLogLines"] = len(lines)
        out["updaterTotalErrors"] = total_err
        out["updaterErrorsSinceActiveUpdate"] = post_err

    wlog = DATA_DIR / "local-updates/auto-update-watcher.log"
    if wlog.is_file():
        lines = wlog.read_text(encoding="utf-8", errors="replace").splitlines()
        out["watcherLogTail"] = lines[-8:]
        out["watcherRecentErrors"] = sum("ERROR" in l for l in lines[-200:])

    return out


def check_memory_and_context_hygiene() -> dict[str, Any]:
    cfg = read_json(DATA_DIR / "config.json") or {}
    about_lines = [l for l in str(((cfg.get("profile") or {}).get("aboutMe") or "")).splitlines() if l.strip()]

    ws_root = DATA_DIR / "workspaces"
    strikethrough_bots = 0
    unscoped_topics = 0
    total_topics = 0
    if ws_root.is_dir():
        for bot_dir in ws_root.iterdir():
            if not bot_dir.is_dir():
                continue
            mem = bot_dir / "MEMORY.md"
            if mem.is_file():
                txt = mem.read_text(encoding="utf-8", errors="replace")
                if "~~" in txt:
                    strikethrough_bots += 1
            mdir = bot_dir / "memory"
            if mdir.is_dir():
                for tf in mdir.glob("*.md"):
                    if tf.name == "archive.md":
                        continue
                    total_topics += 1
                    head = "\n".join(tf.read_text(encoding="utf-8", errors="replace").splitlines()[:15])
                    if "scope:" not in head:
                        unscoped_topics += 1

    tm = read_json(DATA_DIR / "team-memory.json") or {}
    sections = tm.get("sections", {}) if isinstance(tm, dict) else {}
    accepted_tm = sum(
        1 for entries in sections.values() if isinstance(entries, list) for e in entries if e.get("status") == "accepted"
    )
    return {
        "globalAboutMeLines": len(about_lines),
        "botsWithStrikethroughMemory": strikethrough_bots,
        "totalTopicNotes": total_topics,
        "unscopedTopicNotes": unscoped_topics,
        "acceptedTeamMemoryEntries": accepted_tm,
    }


def check_resources() -> dict[str, Any]:
    def du_mb(path: Path) -> int:
        if not path.exists():
            return 0
        try:
            out = subprocess.check_output(["du", "-sm", str(path)], text=True).split()[0]
            return int(out)
        except Exception:
            return 0

    pools_dir = DATA_DIR / "checkpoints/_pools"
    pools_info: list[dict[str, Any]] = []
    if pools_dir.is_dir():
        for p in sorted(pools_dir.iterdir()):
            if not p.is_dir():
                continue
            packs = list((p / "objects/pack").glob("pack-*.pack")) if (p / "objects/pack").is_dir() else []
            mb = du_mb(p)
            if len(packs) >= 2 or mb >= 500:
                pools_info.append({"pool": p.name, "packs": len(packs), "sizeMB": mb})

    ps_dir = DATA_DIR / "prompt-split"
    ps_total = ps_legacy = 0
    if ps_dir.is_dir():
        for f in ps_dir.glob("*.json"):
            ps_total += 1
            d = read_json(f)
            if not isinstance(d, dict) or d.get("leaves") is None:
                ps_legacy += 1

    bundles_dir = DATA_DIR / "local-updates/bundles"
    bundle_count = sum(1 for c in bundles_dir.iterdir() if c.is_dir() and not c.name.startswith(".")) if bundles_dir.is_dir() else 0

    rss_total_mb = 0.0
    acp_count = 0
    acp_rss_mb = 0.0
    try:
        ps_out = subprocess.check_output(["ps", "-axo", "pid,rss,args"], text=True)
        for line in ps_out.splitlines()[1:]:
            low = line.lower()
            if "runtime-history-replay.py" in low:
                continue
            if any(k in low for k in ("openmausbot.app", "antigravity-acp", "desktop-entry.mjs", "local-updates/bundles")):
                parts = line.split(None, 2)
                if len(parts) >= 2 and parts[1].isdigit():
                    mb = int(parts[1]) / 1024.0
                    rss_total_mb += mb
                    if "antigravity-acp" in low:
                        acp_count += 1
                        acp_rss_mb += mb
    except Exception:
        pass

    return {
        "dataDirTotalMB": du_mb(DATA_DIR),
        "checkpointsMB": du_mb(DATA_DIR / "checkpoints"),
        "localUpdatesMB": du_mb(DATA_DIR / "local-updates"),
        "installedBundlesCount": bundle_count,
        "largeOrMultiPackPools": pools_info,
        "promptSplitReceiptsTotal": ps_total,
        "promptSplitLegacyNoLeaves": ps_legacy,
        "liveProcessRssMB": round(rss_total_mb, 1),
        "liveAntigravityAcpCount": acp_count,
        "liveAntigravityAcpRssMB": round(acp_rss_mb, 1),
    }


def run_intent_check(check_name: str, report: dict[str, Any]) -> tuple[str, str]:
    """Evaluates a single declared patch design intent strictly on post-effective evidence.
    Returns (verdict, evidence) where verdict in {'PASS', 'FAIL', 'UNEXERCISED', 'WARN'}."""
    rel = report["release"]
    msg = report["messages"]
    logs = report["logs"]
    hyg = report["hygiene"]
    res = report["resources"]
    trace = report.get("executionTrace") or {}
    err_sigs = msg.get("errorSignalCounts") or {}
    cb = trace.get("coordinateBots") or {}
    rc = trace.get("roomConcurrency") or {}

    if check_name == "memory_hygiene_clean":
        bad = hyg["unscopedTopicNotes"] + hyg["botsWithStrikethroughMemory"]
        ev = f"含删除线 Bot={hyg['botsWithStrikethroughMemory']}，缺 scope: 专题笔记={hyg['unscopedTopicNotes']}/{hyg['totalTopicNotes']}"
        return ("PASS" if bad == 0 else "FAIL"), ev

    if check_name == "no_context_bleed_signals":
        bleed = int((msg.get("userErrorSignalCounts") or {}).get("context_or_memory_bleed", 0))
        if msg.get("totalRecentMessages", 0) == 0:
            return "UNEXERCISED", "生效后窗口尚无消息活动"
        return ("PASS" if bleed == 0 else "FAIL"), f"生效后用户真实串味/跨房间/重影反馈={bleed} 次"

    if check_name == "no_ui_viewport_regression":
        ui_sig = int((msg.get("userErrorSignalCounts") or {}).get("ui_scroll_or_render", 0))
        if msg.get("totalRecentMessages", 0) == 0:
            return "UNEXERCISED", "生效后窗口尚无消息活动"
        return ("PASS" if ui_sig == 0 else "FAIL"), f"生效后用户真实视口跳动/白屏/清气泡反馈={ui_sig} 次"

    if check_name == "no_restart_interrupted":
        restarts = int((msg.get("failedNoticeCounts") or {}).get("restartInterrupted", 0))
        return ("PASS" if restarts == 0 else "FAIL"), f"生效后真实异常重启中断通知={restarts} 次"

    if check_name == "updater_zero_post_errors":
        post_err = int(logs.get("updaterErrorsSinceActiveUpdate", 0))
        return ("PASS" if post_err == 0 else "FAIL"), f"自生效时刻起 updater.log 新增报错={post_err} 条"

    if check_name == "hotupdate_integrity_and_no_restart_drop":
        problems = []
        if rel["patchShaMismatches"]:
            problems.append(f"SHA失配:{len(rel['patchShaMismatches'])}")
        if not rel["officialBackupPresent"]:
            problems.append("缺官方回滚母本")
        if rel["activeReleaseId"] and rel["runningReleaseId"] and rel["activeReleaseId"] != rel["runningReleaseId"]:
            problems.append(f"未对齐({rel['runningReleaseId']}!={rel['activeReleaseId']})")
        restarts = int((msg.get("failedNoticeCounts") or {}).get("restartInterrupted", 0))
        if restarts > 0:
            problems.append(f"restartInterrupted={restarts}")
        return ("PASS" if not problems else "FAIL"), ("全部完好且零异常中断" if not problems else "；".join(problems))

    if check_name == "acp_pool_within_cap":
        cnt = int(res.get("liveAntigravityAcpCount", 0))
        rss = res.get("liveProcessRssMB", 0)
        ok = cnt <= 8 and rss <= 5500
        return ("PASS" if ok else "FAIL"), f"antigravity-acp={cnt} 槽 ({res.get('liveAntigravityAcpRssMB', 0)} MB)，总 RSS={rss} MB"

    if check_name == "global_aboutme_clean":
        n = int(hyg.get("globalAboutMeLines", 0))
        return ("PASS" if n <= 8 else "FAIL"), f"全局 About me 当前 {n} 行（上限 8 行）"

    if check_name == "prompt_split_hygiene":
        legacy = int(res.get("promptSplitLegacyNoLeaves", 0))
        total = int(res.get("promptSplitReceiptsTotal", 0))
        return ("PASS" if legacy == 0 else "WARN"), f"prompt-split 总计 {total} 份，旧无 leaves 格式 {legacy} 份"

    if check_name == "checkpoint_pools_compact":
        bad_pools = [p for p in (res.get("largeOrMultiPackPools") or []) if p["packs"] >= 2 and p["sizeMB"] >= 200]
        return ("PASS" if not bad_pools else "FAIL"), ("所有影子池紧凑" if not bad_pools else f"多包大池={bad_pools}")

    if check_name == "room_parallel_lanes":
        rooms = int(rc.get("multiBotRoomsObserved", 0))
        zero_ov = int(rc.get("roomsWithZeroOverlap", 0))
        serial_n = int(rc.get("serialQueueNoticeCount", 0))
        long_w = len(rc.get("longRoomWaits") or [])
        if rooms == 0 and serial_n == 0 and long_w == 0:
            return "UNEXERCISED", "生效后本窗口无多 Bot 房间协作样本"
        failed = (serial_n > 0) or (long_w > 0) or (rooms > 0 and zero_ov == rooms)
        ev = f"多Bot房间={rooms}（零重叠纯串行={zero_ov}），one-at-a-time={serial_n}次，房间长排队>30s={long_w}次"
        return ("FAIL" if failed else "PASS"), ev

    if check_name == "no_tool_drop_unknown":
        drops = sum(
            te["count"]
            for te in (trace.get("topGenuineToolErrors") or [])
            if "unknown tool" in te["signature"].lower()
        )
        return ("PASS" if drops == 0 else "FAIL"), f"生效后 unknown tool 丢失报错={drops} 次"

    if check_name == "no_katex_or_markdown_regression":
        cnt = int((msg.get("userErrorSignalCounts") or {}).get("katex_markdown_issue", 0))
        if msg.get("totalRecentMessages", 0) == 0:
            return "UNEXERCISED", "生效后尚无消息样本"
        return ("PASS" if cnt == 0 else "FAIL"), f"生效后用户公式/Markdown/锚点异常反馈={cnt} 次"

    if check_name == "no_ide_regression":
        cnt = int((msg.get("userErrorSignalCounts") or {}).get("ide_explorer_issue", 0))
        if msg.get("totalRecentMessages", 0) == 0:
            return "UNEXERCISED", "生效后尚无消息样本"
        return ("PASS" if cnt == 0 else "FAIL"), f"生效后用户右侧栏 IDE 异常反馈={cnt} 次"

    if check_name == "no_tabs_split_regression":
        cnt = int((msg.get("userErrorSignalCounts") or {}).get("tabs_split_issue", 0))
        if msg.get("totalRecentMessages", 0) == 0:
            return "UNEXERCISED", "生效后尚无消息样本"
        return ("PASS" if cnt == 0 else "FAIL"), f"生效后用户标签页/分屏异常反馈={cnt} 次"

    if check_name == "coord_no_shared_file_refusal":
        total = int(cb.get("total") or 0)
        outside = sum(
            fc["count"]
            for fc in (cb.get("failureClusters") or [])
            if "outside your working folder" in str(fc.get("reason") or "").lower()
        )
        if total == 0:
            return "UNEXERCISED", "生效后窗口尚无队友协作调用样本"
        return ("PASS" if outside == 0 else "FAIL"), f"生效后队友协作调用 {total} 次，共享文件 outside-folder 被拒={outside} 次"

    if check_name == "loop_guard_no_false_positives":
        fp = sum(
            sc["count"]
            for sc in (trace.get("sameCallClusters") or [])
            if ("run mcp_" in sc["signature"].lower() or "edit: file " in sc["signature"].lower() or "read: file " in sc["signature"].lower())
        )
        return ("PASS" if fp == 0 else "FAIL"), f"生效后 Run/截断File 假重复告警={fp} 次"

    return "UNEXERCISED", f"未定义检查器: {check_name}"


def evaluate_patch_intents(report: dict[str, Any]) -> dict[str, Any]:
    """Partitions post-effective audit results strictly by:
    1) Current release delta design intents (primary reference frame);
    2) Active patchset cumulative baseline intents (earlier patches);
    3) Uncovered runtime issues (things NOT designed by the current patch)."""
    reg = read_json(INTENTS_PATH) or {}
    rel_id = report["release"].get("runningReleaseId") or report["release"].get("activeReleaseId") or "unknown"
    rel_spec = (reg.get("releases") or {}).get(rel_id)

    current_results: list[dict[str, Any]] = []
    if isinstance(rel_spec, dict):
        for item in rel_spec.get("designIntents") or []:
            verdict, ev = run_intent_check(str(item.get("check") or ""), report)
            current_results.append({
                "id": item.get("id"),
                "patch": item.get("patch"),
                "title": item.get("title"),
                "intent": item.get("intent"),
                "verdict": verdict,
                "blocking": bool(item.get("blocking", True)),
                "evidence": ev,
            })

    cumulative_results: list[dict[str, Any]] = []
    for item in reg.get("cumulativeBaselineIntents") or []:
        verdict, ev = run_intent_check(str(item.get("check") or ""), report)
        cumulative_results.append({
            "id": item.get("id"),
            "patch": item.get("patch"),
            "title": item.get("title"),
            "intent": item.get("intent"),
            "verdict": verdict,
            "blocking": bool(item.get("blocking", False)),
            "evidence": ev,
        })

    # Bucket 3: Uncovered runtime issues (outside current release's designed scope)
    uncovered: list[dict[str, Any]] = []
    trace = report.get("executionTrace") or {}
    cb = trace.get("coordinateBots") or {}
    logs = report["logs"]
    res = report["resources"]
    current_checks = {str(x.get("check") or "") for x in ((rel_spec or {}).get("designIntents") or [])}

    if int(cb.get("failed") or 0) > 0:
        top_r = (cb.get("failureClusters") or [{}])[0].get("reason", "")
        uncovered.append({
            "category": "coordinate_bots_failures",
            "severity": "P1",
            "summary": f"队友协作调用失败 {cb['failed']}/{cb.get('total', 0)} 次（主因：{top_r[:90]}）",
            "note": "未在当前生效补丁的设计范围内，建议作为新补丁候选（如 PATCH-045）。",
        })
    if int(trace.get("sameCallWarningCount") or 0) >= 3:
        uncovered.append({
            "category": "loop_guard_false_positives",
            "severity": "P2",
            "summary": f"Same call repeated 重复告警 {trace['sameCallWarningCount']} 次（含截断标题误报）",
            "note": "未在当前生效补丁的设计范围内，建议独立立项修复 loop-guard 参数哈希。",
        })
    if int(trace.get("slowModelWaitCount") or 0) >= 4:
        uncovered.append({
            "category": "upstream_model_silence",
            "severity": "P2",
            "summary": f"模型静默等待 >60s 共 {trace['slowModelWaitCount']} 次",
            "note": "属上游模型响应时延/网络抖动，非当前补丁设计变更点。",
        })
    if "updater_zero_post_errors" not in current_checks and int(logs.get("updaterErrorsSinceActiveUpdate", 0)) > 0:
        uncovered.append({
            "category": "updater_adhoc_errors_unfixed_in_current",
            "severity": "P1",
            "summary": f"当前版本生效后 updater.log 新增 {logs['updaterErrorsSinceActiveUpdate']} 条报错",
            "note": "属当前版本未设计修复项（已由下一版 PATCH-044 覆盖）。",
        })
    if "acp_pool_within_cap" not in current_checks and (int(res.get("liveAntigravityAcpCount", 0)) > 8 or float(res.get("liveProcessRssMB", 0)) > 5500):
        uncovered.append({
            "category": "rss_or_acp_pool_unfixed_in_current",
            "severity": "P1",
            "summary": f"常驻进程总 RSS {res['liveProcessRssMB']} MB，antigravity-acp {res['liveAntigravityAcpCount']} 槽",
            "note": "属当前版本未设计收紧项（已由下一版 PATCH-044 收紧至 8 槽 / 4GB 水位）。",
        })

    return {
        "releaseId": rel_id,
        "hasIntentContract": isinstance(rel_spec, dict),
        "deltaPatches": (rel_spec or {}).get("deltaPatches") or [],
        "releaseSummary": (rel_spec or {}).get("summary") or "未在 patch-intents.json 中声明该版本的专属设计意图",
        "currentReleaseIntents": current_results,
        "cumulativeBaselineIntents": cumulative_results,
        "uncoveredRuntimeIssues": uncovered,
    }


def evaluate_alerts(report: dict[str, Any], *, short_window: bool = False) -> list[dict[str, str]]:
    rel = report["release"]
    msg = report["messages"]
    rt = report["runtime"]
    res = report["resources"]
    intents = report.get("intentEvaluation") or {}
    alerts: list[dict[str, str]] = []

    def add(sev: str, code: str, text: str, scope: str = "in_scope_intent") -> None:
        alerts.append({"severity": sev, "code": code, "scope": scope, "text": text})

    # 1. Blocking P0/P1 alerts strictly anchored to THIS release's declared design intents & post-effective integrity
    if rel["patchShaMismatches"]:
        add("P0", "patch_sha_mismatch", f"manifest.json 补丁校验失配: {', '.join(rel['patchShaMismatches'])}", "in_scope_intent")
    if not rel["officialBackupPresent"]:
        add("P0", "official_backup_missing", "官方 0.1.181 回滚母本缺失", "in_scope_intent")
    if rel["activeReleaseId"] and rel["runningReleaseId"] and rel["activeReleaseId"] != rel["runningReleaseId"]:
        add("P1", "active_running_drift", f"已激活 ({rel['activeReleaseId']}) 与运行中 ({rel['runningReleaseId']}) 尚未排空对齐", "in_scope_intent")
    if rel["watcherFailedHotUpdates"] > 0 or rel["watcherFailedReloads"] > 0:
        add("P1", "watcher_failures", f"自动更新存在失败记录 (hotUpdates={rel['watcherFailedHotUpdates']}, reloads={rel['watcherFailedReloads']})", "in_scope_intent")

    for it in intents.get("currentReleaseIntents") or []:
        if it["verdict"] == "FAIL":
            sev = "P1" if it.get("blocking") else "P2"
            add(sev, f"intent_fail_{str(it['id']).lower()}", f"[设计意图未达成 · {it['patch']}] {it['title']}：{it['evidence']}", "in_scope_intent")

    for it in intents.get("cumulativeBaselineIntents") or []:
        if it["verdict"] == "FAIL":
            sev = "P1" if it.get("blocking") else "P2"
            add(sev, f"baseline_fail_{str(it['id']).lower()}", f"[既有补丁意图未达成 · {it['patch']}] {it['title']}：{it['evidence']}", "cumulative_intent")

    if short_window:
        failed_assign = int((rt.get("recentAssignmentStatus") or {}).get("failed", 0))
        if failed_assign >= 2:
            add("P1", "window_assignment_failures", f"生效后窗口内跨 Bot 派工失败 {failed_assign} 次", "in_scope_intent")
        err_sigs = msg.get("errorSignalCounts") or {}
        if err_sigs.get("http_5xx_or_eof", 0) >= 3:
            add("P2", "window_http_5xx", f"生效后窗口内出现 {err_sigs['http_5xx_or_eof']} 次上游 5xx/EOF 异常", "uncovered_runtime")
    else:
        if rel["activeReleaseId"] != rel["manifestLatestHotUpdate"]:
            add("P2", "active_behind_latest", f"线上激活版本 ({rel['activeReleaseId']}) 滞后于最新构建包 ({rel['manifestLatestHotUpdate']})", "uncovered_runtime")
        if res["dataDirTotalMB"] > 35000:
            add("P2", "disk_high", f"~/.openmausbot 物理占用回升至 {res['dataDirTotalMB']} MB (>35 GB)", "uncovered_runtime")

    # 2. Uncovered runtime issues (surfaced transparently as non-blocking backlog candidates unless P0)
    for uc in intents.get("uncoveredRuntimeIssues") or []:
        add("P2", f"uncovered_{uc['category']}", f"[未设计覆盖项] {uc['summary']}", "uncovered_runtime")

    return alerts


def redact_secrets(text: str) -> str:
    return SECRET_REDACT_RE.sub("[REDACTED]", text)


def load_bot_names() -> dict[str, str]:
    bots = read_json(DATA_DIR / "bots.json")
    out: dict[str, str] = {}
    if isinstance(bots, list):
        for b in bots:
            if isinstance(b, dict) and b.get("id"):
                out[str(b["id"])] = str(b.get("name") or b["id"][:8])
    return out


def load_group_names() -> dict[str, str]:
    groups = read_json(DATA_DIR / "groups.json")
    out: dict[str, str] = {}
    if isinstance(groups, list):
        for g in groups:
            if not isinstance(g, dict):
                continue
            gname = str(g.get("name") or g.get("id", "")[:8])
            if g.get("threadId"):
                out[str(g["threadId"])] = gname
            for t in (g.get("tasks") or []):
                if isinstance(t, dict) and t.get("threadId"):
                    out[str(t["threadId"])] = f"{gname}/#{str(t.get('title') or '')[:24]}"
    return out


def normalize_trace_sig(text: str, limit: int = 85) -> str:
    s = redact_secrets(" ".join(text.split()))
    s = re.sub(r"/Users/[^\s\":]+|\.\./[^\s\":]+", "<PATH>", s)
    s = re.sub(r"\b[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}\b", "<UUID>", s, flags=re.I)
    return s[:limit]


def replay_execution_trace(since_ms: int) -> dict[str, Any]:
    """Direct execution-trace forensics over messages.db (json column) + runtime.db:
    1) Genuine tool-call failures vs. Same-call loop-guard noise;
    2) coordinate_bots health (success/fail/reason clusters/unknown-tool drops);
    3) Room concurrency vs. design expectation (serial one-at-a-time hits, distinct-bot overlaps, >30s room waits);
    4) Latency & efficiency outliers (model silence >60s, slow runs >300s, high wait-to-run ratios)."""
    bot_names = load_bot_names()
    group_names = load_group_names()
    now_ms = int(time.time() * 1000)

    out: dict[str, Any] = {
        "totalToolActivities": 0,
        "totalToolErrorRows": 0,
        "genuineToolErrorCount": 0,
        "sameCallWarningCount": 0,
        "slowModelWaitCount": 0,
        "topGenuineToolErrors": [],
        "recentGenuineToolErrors": [],
        "sameCallClusters": [],
        "coordinateBots": {
            "total": 0,
            "ok": 0,
            "failed": 0,
            "failureClusters": [],
            "recentFailures": [],
            "serialRoomQueued": 0,
            "parallelLaneOpened": 0,
        },
        "roomConcurrency": {
            "multiBotRoomsObserved": 0,
            "roomsWithZeroOverlap": 0,
            "serialQueueNoticeCount": 0,
            "roomSummaries": [],
            "longRoomWaits": [],
        },
        "efficiencyOutliers": {
            "slowModelWaits": [],
            "longRunningAssignments": [],
            "highWaitAssignments": [],
        },
    }

    # --- Part A: messages.db execution-trace parsing (using real `json` column) ---
    mconn = ro_connect(DATA_DIR / "messages.db")
    if mconn is not None:
        try:
            cur = mconn.cursor()
            cols = [r[1] for r in cur.execute("PRAGMA table_info(messages)").fetchall()]
            if {"at", "thread_id", "role", "kind", "json"}.issubset(set(cols)):
                rows = cur.execute(
                    "SELECT at, thread_id, role, kind, text, json FROM messages WHERE at >= ? ORDER BY at ASC",
                    (since_ms,),
                ).fetchall()

                genuine_clusters: Counter[str] = Counter()
                same_call_clusters: Counter[str] = Counter()
                coord_fail_clusters: Counter[str] = Counter()
                recent_genuine: list[dict[str, Any]] = []
                recent_coord_fails: list[dict[str, Any]] = []
                slow_waits: list[dict[str, Any]] = []
                room_bot_spans: dict[str, dict[str, list[list[Any]]]] = defaultdict(lambda: defaultdict(list))
                room_bots_seen: dict[str, set[str]] = defaultdict(set)
                serial_notice_count = 0

                for ts, tid, role, kind, txt, raw_json in rows:
                    if not raw_json:
                        continue
                    try:
                        obj = json.loads(raw_json)
                    except Exception:
                        continue
                    if not isinstance(obj, dict):
                        continue

                    ts_str = datetime.fromtimestamp(int(ts) / 1000, TZ_SHANGHAI).strftime("%m-%d %H:%M:%S")
                    tid_s = str(tid)

                    # Track multi-bot room activity spans for empirical concurrency measurement
                    frm = obj.get("from")
                    if isinstance(frm, dict) and frm.get("botId"):
                        bname = str(frm.get("name") or bot_names.get(str(frm["botId"]), str(frm["botId"])[:8]))
                        room_bots_seen[tid_s].add(bname)
                        spans = room_bot_spans[tid_s][bname]
                        if spans and int(ts) - spans[-1][1] <= 120_000:
                            spans[-1][1] = int(ts)
                            spans[-1][2] += 1
                        else:
                            spans.append([int(ts), int(ts), 1])

                    tool = obj.get("tool")
                    if not isinstance(tool, dict):
                        continue
                    out["totalToolActivities"] += 1
                    tname = str(tool.get("name") or "")
                    tok = tool.get("ok")
                    tout = str(tool.get("output") or tool.get("result") or tool.get("error") or "")

                    if "no reply for" in tname:
                        out["slowModelWaitCount"] += 1
                        if len(slow_waits) < 15:
                            slow_waits.append({"at": ts_str, "threadId": tid_s[:10], "detail": redact_secrets(tname)[:130]})

                    if tname.startswith("Same call repeated"):
                        out["sameCallWarningCount"] += 1
                        same_call_clusters[normalize_trace_sig(tname, 90)] += 1

                    if "coordinate_bots" in tname and not tname.startswith("Same call repeated") and "room jobs run one at a time" in tout.lower():
                        serial_notice_count += 1

                    # Track coordinate_bots calls specifically
                    if "coordinate_bots" in tname and not tname.startswith("Same call repeated"):
                        cb = out["coordinateBots"]
                        cb["total"] += 1
                        if tok is True:
                            cb["ok"] += 1
                            if "room jobs run one at a time" in tout.lower():
                                cb["serialRoomQueued"] += 1
                            elif "runs in its own thread" in tout.lower():
                                cb["parallelLaneOpened"] += 1
                        elif tok is False:
                            cb["failed"] += 1
                            reason_sig = normalize_trace_sig(tout or tname, 95)
                            coord_fail_clusters[reason_sig] += 1
                            recent_coord_fails.append({
                                "at": ts_str,
                                "threadId": tid_s[:10],
                                "tool": tname[:60],
                                "error": redact_secrets(" ".join((tout or tname).split()))[:170],
                            })

                    if tok is False:
                        out["totalToolErrorRows"] += 1
                        if not tname.startswith("Same call repeated"):
                            out["genuineToolErrorCount"] += 1
                            sig = f"[{normalize_trace_sig(tname, 55)}] {normalize_trace_sig(tout, 80)}".strip()
                            genuine_clusters[sig] += 1
                            recent_genuine.append({
                                "at": ts_str,
                                "threadId": tid_s[:10],
                                "tool": normalize_trace_sig(tname, 65),
                                "error": redact_secrets(" ".join(tout.split()))[:160],
                            })

                out["topGenuineToolErrors"] = [{"signature": k, "count": v} for k, v in genuine_clusters.most_common(12)]
                out["recentGenuineToolErrors"] = recent_genuine[-15:]
                out["sameCallClusters"] = [{"signature": k, "count": v} for k, v in same_call_clusters.most_common(8)]
                out["coordinateBots"]["failureClusters"] = [{"reason": k, "count": v} for k, v in coord_fail_clusters.most_common(8)]
                out["coordinateBots"]["recentFailures"] = recent_coord_fails[-12:]
                out["efficiencyOutliers"]["slowModelWaits"] = slow_waits
                out["roomConcurrency"]["serialQueueNoticeCount"] = serial_notice_count

                # Empirical overlap across all multi-bot rooms in window
                room_summaries: list[dict[str, Any]] = []
                zero_overlap = 0
                for tid_s, bset in room_bots_seen.items():
                    if len(bset) < 2:
                        continue
                    all_spans: list[tuple[int, int, str]] = []
                    for bn, sp_list in room_bot_spans[tid_s].items():
                        for s, e, _cnt in sp_list:
                            all_spans.append((s, e, bn))
                    all_spans.sort()
                    overlaps = 0
                    for i in range(len(all_spans)):
                        for j in range(i + 1, len(all_spans)):
                            if all_spans[j][0] < all_spans[i][1] and all_spans[j][2] != all_spans[i][2]:
                                overlaps += 1
                    if overlaps == 0:
                        zero_overlap += 1
                    room_summaries.append({
                        "room": group_names.get(tid_s, tid_s[:12]),
                        "threadId": tid_s[:10],
                        "bots": sorted(bset),
                        "spans": len(all_spans),
                        "distinctBotOverlaps": overlaps,
                    })
                room_summaries.sort(key=lambda x: x["spans"], reverse=True)
                out["roomConcurrency"]["multiBotRoomsObserved"] = len(room_summaries)
                out["roomConcurrency"]["roomsWithZeroOverlap"] = zero_overlap
                out["roomConcurrency"]["roomSummaries"] = room_summaries[:10]
        finally:
            mconn.close()

    # --- Part B: runtime.db wait / run / room_thread serialization metrics ---
    rconn = ro_connect(DATA_DIR / "runtime.db")
    if rconn is not None:
        try:
            cur = rconn.cursor()
            rows = cur.execute(
                "SELECT id, status, assignee_bot_id, created_at, finished_at, json FROM assignments WHERE created_at >= ? ORDER BY created_at DESC LIMIT 200",
                (since_ms,),
            ).fetchall()
            long_room_waits: list[dict[str, Any]] = []
            long_runs: list[dict[str, Any]] = []
            high_waits: list[dict[str, Any]] = []
            for aid, status, bot_id, c_at, f_at, raw_json in rows:
                try:
                    j = json.loads(raw_json) if raw_json else {}
                except Exception:
                    j = {}
                dest = ((j.get("assignee") or {}).get("destination") or {}) if isinstance(j.get("assignee"), dict) else {}
                dest_kind = dest.get("kind") or ""
                dest_tid = str(dest.get("threadId") or "")
                sa = j.get("startedAt")
                ca = j.get("createdAt") or c_at
                fa = j.get("finishedAt") or f_at
                wait_s = round((int(sa) - int(ca)) / 1000.0, 1) if (sa and ca) else 0.0
                run_s = round((int(fa) - int(sa)) / 1000.0, 1) if (fa and sa) else (round((now_ms - int(sa)) / 1000.0, 1) if (sa and status == "running") else 0.0)
                bname = bot_names.get(str(bot_id), str(bot_id)[:8])
                at_s = datetime.fromtimestamp(int(ca) / 1000, TZ_SHANGHAI).strftime("%m-%d %H:%M") if ca else "-"

                if dest_kind == "room_thread" and wait_s >= 30.0 and len(long_room_waits) < 10:
                    long_room_waits.append({
                        "at": at_s,
                        "room": group_names.get(dest_tid, dest_tid[:12]),
                        "bot": bname,
                        "waitSec": wait_s,
                        "runSec": run_s,
                        "status": status,
                    })
                if wait_s >= 60.0 and len(high_waits) < 10:
                    high_waits.append({"at": at_s, "bot": bname, "dest": dest_kind, "waitSec": wait_s, "runSec": run_s, "status": status})
                if run_s >= 600.0 and len(long_runs) < 10:
                    long_runs.append({"at": at_s, "bot": bname, "dest": dest_kind, "runSec": run_s, "status": status})

            out["roomConcurrency"]["longRoomWaits"] = long_room_waits
            out["efficiencyOutliers"]["highWaitAssignments"] = high_waits
            out["efficiencyOutliers"]["longRunningAssignments"] = long_runs
        finally:
            rconn.close()

    return out


def extract_semantic_samples(since_ms: int) -> dict[str, Any]:
    """Extracts rich, redacted semantic evidence packs for active Agent review (not just regex counts)."""
    bot_names = load_bot_names()
    trace = replay_execution_trace(since_ms)
    samples: dict[str, Any] = {
        "failedAssignments": [],
        "failedErrorClusters": {},
        "userCorrectionTrajectories": [],
        "toolErrors": trace["topGenuineToolErrors"],
        "executionTrace": trace,
        "recentMemoryChanges": [],
        "realUserMessageCount": 0,
    }

    # 1. Failed/cancelled assignments from runtime.db with exact error reasons
    rconn = ro_connect(DATA_DIR / "runtime.db")
    if rconn is not None:
        try:
            cur = rconn.cursor()
            rows = cur.execute(
                "SELECT id, status, assignee_bot_id, created_at, finished_at, json FROM assignments "
                "WHERE created_at >= ? AND status IN ('failed', 'cancelled') ORDER BY created_at DESC LIMIT 80",
                (since_ms,),
            ).fetchall()
            err_clusters: Counter[str] = Counter()
            for aid, status, bot_id, c_at, f_at, raw_json in rows:
                try:
                    payload = json.loads(raw_json) if raw_json else {}
                except Exception:
                    payload = {}
                res_obj = payload.get("result")
                err = str(
                    payload.get("error")
                    or payload.get("reason")
                    or (res_obj.get("error") if isinstance(res_obj, dict) else (res_obj if isinstance(res_obj, str) and status == "failed" else None))
                    or payload.get("failureReason")
                    or ""
                ).strip()
                err_clean = redact_secrets(" ".join(err.split()))[:180]
                origin_kind = (payload.get("origin") or {}).get("kind") if isinstance(payload.get("origin"), dict) else None
                dur_s = round((int(f_at) - int(c_at)) / 1000.0, 1) if (f_at and c_at) else None
                if status == "failed":
                    cluster_key = err_clean[:80] or f"failed:{origin_kind or 'unknown'}"
                    err_clusters[cluster_key] += 1
                    if len(samples["failedAssignments"]) < 15:
                        samples["failedAssignments"].append({
                            "at": datetime.fromtimestamp(int(c_at) / 1000, TZ_SHANGHAI).strftime("%m-%d %H:%M"),
                            "bot": bot_names.get(str(bot_id), str(bot_id)[:8]),
                            "origin": origin_kind,
                            "durationSec": dur_s,
                            "error": err_clean or "(no error text)",
                        })
            samples["failedErrorClusters"] = dict(err_clusters.most_common(10))
        finally:
            rconn.close()

    # 2. Behavioral user-correction trajectories & tool error snippets from messages.db
    mconn = ro_connect(DATA_DIR / "messages.db")
    if mconn is not None:
        try:
            cur = mconn.cursor()
            cols = [r[1] for r in cur.execute("PRAGMA table_info(messages)").fetchall()]
            if {"at", "thread_id", "role", "text"}.issubset(set(cols)):
                extra_expr = "json" if "json" in cols else ("tool" if "tool" in cols else ("data" if "data" in cols else "''"))
                kind_expr = "kind" if "kind" in cols else "''"
                rows = cur.execute(
                    f"SELECT at, thread_id, role, {kind_expr}, text, {extra_expr} FROM messages WHERE at >= ? ORDER BY at ASC",
                    (since_ms,),
                ).fetchall()
                by_thread: dict[str, list[tuple[int, str, str, str]]] = defaultdict(list)
                for ts, tid, role, kind, text, _extra in rows:
                    txt = str(text or "")
                    if role == "user" and txt.strip() and not txt.lstrip().startswith("[Scheduled routine"):
                        samples["realUserMessageCount"] += 1
                    if role in ("user", "bot", "assistant") and txt.strip():
                        by_thread[str(tid)].append((int(ts), str(role), str(kind or ""), txt))

                # Find user pushbacks/corrections or rapid back-to-back user followups with preceding bot turn
                trajectories: list[dict[str, Any]] = []
                for tid, msgs in by_thread.items():
                    for i, (ts, role, kind, txt) in enumerate(msgs):
                        if role != "user" or txt.lstrip().startswith("[Scheduled routine"):
                            continue
                        is_correction = bool(CORRECTION_RE.search(txt))
                        rapid_followup = (
                            i >= 1
                            and msgs[i - 1][1] == "user"
                            and 0 < (ts - msgs[i - 1][0]) <= 5 * 60_000
                            and not msgs[i - 1][3].lstrip().startswith("[Scheduled routine")
                        )
                        if not (is_correction or rapid_followup):
                            continue
                        prev_bot = ""
                        for j in range(i - 1, max(-1, i - 4), -1):
                            if msgs[j][1] in ("bot", "assistant"):
                                prev_bot = redact_secrets(" ".join(msgs[j][3].split()))[:160]
                                break
                        trajectories.append({
                            "at": datetime.fromtimestamp(ts / 1000, TZ_SHANGHAI).strftime("%m-%d %H:%M"),
                            "threadId": tid[:12],
                            "signal": "correction" if is_correction else "rapid_followup",
                            "prevBot": prev_bot,
                            "userSaid": redact_secrets(" ".join(txt.split()))[:200],
                        })
                trajectories.sort(key=lambda x: x["at"], reverse=True)
                samples["userCorrectionTrajectories"] = trajectories[:16]
        finally:
            mconn.close()

    # 3. Recently modified MEMORY.md / memory/*.md files (check for subtle bleed / wrong scope)
    since_sec = since_ms / 1000.0
    ws_root = DATA_DIR / "workspaces"
    if ws_root.is_dir():
        for bot_dir in ws_root.iterdir():
            if not bot_dir.is_dir():
                continue
            bname = bot_names.get(bot_dir.name, bot_dir.name[:8])
            candidates = [bot_dir / "MEMORY.md"]
            mdir = bot_dir / "memory"
            if mdir.is_dir():
                candidates.extend(sorted(mdir.glob("*.md")))
            for f in candidates:
                if not f.is_file() or f.name == "archive.md":
                    continue
                try:
                    st = f.stat()
                    if st.st_mtime >= since_sec:
                        tail_lines = [
                            redact_secrets(l.strip())[:160]
                            for l in f.read_text(encoding="utf-8", errors="replace").splitlines()
                            if l.strip()
                        ][-3:]
                        samples["recentMemoryChanges"].append({
                            "bot": bname,
                            "file": f.name,
                            "mtime": datetime.fromtimestamp(st.st_mtime, TZ_SHANGHAI).strftime("%m-%d %H:%M"),
                            "tail": tail_lines,
                        })
                except OSError:
                    pass
    samples["recentMemoryChanges"] = samples["recentMemoryChanges"][:15]
    return samples


def render_samples_markdown(report: dict[str, Any], samples: dict[str, Any]) -> str:
    lines = [
        f"# Agent 主动语义回查样本包（{report['generatedAt']} · 窗口 {report['windowLabel']}）",
        "",
        f"- **线上版本**：`{report['release']['activeReleaseId']}` / 真实用户消息：`{samples['realUserMessageCount']}` 条 / 机械告警：`{len(report['alerts'])}` 项",
        "",
        "## 一、跨 Bot 派工失败聚类与明细（runtime.db）",
        "",
    ]
    if samples["failedErrorClusters"]:
        for k, v in samples["failedErrorClusters"].items():
            lines.append(f"- `×{v}` {k}")
        lines.append("")
        for item in samples["failedAssignments"]:
            lines.append(f"- `[{item['at']}]` **{item['bot']}** (`{item['origin']}`, `{item['durationSec']}s`): {item['error']}")
    else:
        lines.append("- 本窗口无失败派工。")

    lines.extend(["", "## 二、用户纠错、负面反馈与连续追问轨迹（messages.db）", ""])
    if samples["userCorrectionTrajectories"]:
        for tr in samples["userCorrectionTrajectories"]:
            lines.append(f"- `[{tr['at']}]` (`{tr['threadId']}…` · `{tr['signal']}`)")
            if tr["prevBot"]:
                lines.append(f"  - 前序 Bot 回复摘要：{tr['prevBot']}")
            lines.append(f"  - 用户后续反馈：{tr['userSaid']}")
    else:
        lines.append("- 本窗口无明显用户纠错或连续追问轨迹。")

    trace = samples.get("executionTrace") or {}
    cb = trace.get("coordinateBots") or {}
    rc = trace.get("roomConcurrency") or {}
    eff = trace.get("efficiencyOutliers") or {}

    lines.extend([
        "",
        "## 三、直接运行过程剖析：工具调用报错、队友协作、房间并发与效率异常",
        "",
        f"- **工具调用概览**：共 `{trace.get('totalToolActivities', 0)}` 次活动记录；真实工具报错 `{trace.get('genuineToolErrorCount', 0)}` 次；`Same call repeated` 告警 `{trace.get('sameCallWarningCount', 0)}` 次；模型静默等待 >60s `{trace.get('slowModelWaitCount', 0)}` 次",
        f"- **队友协作（`coordinate_bots`）健康度**：总调用 `{cb.get('total', 0)}` 次（成功 `{cb.get('ok', 0)}` / 失败 `{cb.get('failed', 0)}`）；房间内被迫串行排队 `{cb.get('serialRoomQueued', 0)}` 次，打开并行车道 `{cb.get('parallelLaneOpened', 0)}` 次",
        f"- **房间实际并发实测**：窗口内多 Bot 活跃房间 `{rc.get('multiBotRoomsObserved', 0)}` 个，其中**零并发重叠（纯串行）**房间 `{rc.get('roomsWithZeroOverlap', 0)}` 个；`one-at-a-time` 串行队列提示 `{rc.get('serialQueueNoticeCount', 0)}` 次；房间排队等待 >30s 记录 `{len(rc.get('longRoomWaits') or [])}` 条",
        "",
        "### 3.1 真实工具调用报错聚类（已分离 Same-call 重复告警）",
        "",
    ])
    if samples["toolErrors"]:
        for te in samples["toolErrors"]:
            lines.append(f"- `×{te['count']}` `{te['signature']}`")
    else:
        lines.append("- 本窗口无真实工具报错记录。")

    if cb.get("failureClusters"):
        lines.extend(["", "### 3.2 队友协作（`coordinate_bots`）失败根因聚类与最近现场", ""])
        for fc in cb["failureClusters"]:
            lines.append(f"- `×{fc['count']}` {fc['reason']}")
        for rf in (cb.get("recentFailures") or [])[-8:]:
            lines.append(f"  - `[{rf['at']}]` (`{rf['threadId']}…`) `{rf['tool']}` -> {rf['error']}")

    if rc.get("roomSummaries") or rc.get("longRoomWaits"):
        lines.extend(["", "### 3.3 房间并发实测与长排队（对照「多成员并行」设计预期）", ""])
        for rs in (rc.get("roomSummaries") or [])[:8]:
            verdict = "串行(0重叠)" if rs["distinctBotOverlaps"] == 0 else f"并行({rs['distinctBotOverlaps']}次重叠)"
            lines.append(f"- **{rs['room']}** (`{rs['threadId']}…`): 发言成员 `{', '.join(rs['bots'])}` / `{rs['spans']}` 段发言 / **{verdict}**")
        for lw in (rc.get("longRoomWaits") or [])[:6]:
            lines.append(f"- 长排队：`[{lw['at']}]` **{lw['room']}** · `{lw['bot']}` 等待 `{lw['waitSec']}s` 后执行 `{lw['runSec']}s` (`{lw['status']}`)")

    if trace.get("sameCallClusters") or eff.get("slowModelWaits") or eff.get("longRunningAssignments"):
        lines.extend(["", "### 3.4 重复循环告警与效率离群点", ""])
        for sc in (trace.get("sameCallClusters") or [])[:5]:
            lines.append(f"- 重复告警 `×{sc['count']}`：`{sc['signature']}`")
        for sw in (eff.get("slowModelWaits") or [])[-5:]:
            lines.append(f"- 模型慢等待 `[{sw['at']}]` (`{sw['threadId']}…`): {sw['detail']}")
        for lr in (eff.get("longRunningAssignments") or [])[:5]:
            lines.append(f"- 超长运行任务 `[{lr['at']}]` **{lr['bot']}** (`{lr['dest']}`): 运行 `{lr['runSec']}s` (`{lr['status']}`)")

    lines.extend(["", "## 四、窗口内新增/改动的记忆与专题文件（防隐性串味/误升格）", ""])
    if samples["recentMemoryChanges"]:
        for mc in samples["recentMemoryChanges"]:
            lines.append(f"- `[{mc['mtime']}]` **{mc['bot']}** / `{mc['file']}`：{' | '.join(mc['tail'])}")
    else:
        lines.append("- 本窗口无记忆文件变更。")
    lines.append("")
    return "\n".join(lines)


def wake_agent_for_semantic_review(
    reason: str,
    report_path: Path,
    sample_path: Path,
    report: dict[str, Any],
    *,
    dry_run: bool = False,
) -> tuple[bool, str]:
    """Wakes up 拓维 via OpenMausBot's official Bot API / Webhook / signed-in CLI when configured."""
    cfg = read_json(WAKEUP_CONFIG_PATH)
    if not isinstance(cfg, dict) or not cfg.get("enabled", True):
        return False, "wakeup-not-configured"

    prompt = (
        f"[主动语义回查触发：{reason}]\n"
        f"请以严格只读方式，**严格从当前补丁生效节点 `{report['release'].get('effectiveAtLocal')}` 起**，以**本补丁声明的设计意图**为第一参照对象执行深度语义回查：\n"
        f"1. 机械底单与设计意图对照表：{report_path}\n"
        f"2. 生效后真实执行轨迹与语义样本包：{sample_path}\n"
        f"3. 审查必须严格区分三栏：\n"
        f"   (a) 本次补丁 `{report['release']['runningReleaseId'] or report['release']['activeReleaseId']}` 声明的设计意图是否全部达成、生效边界内是否引入副作用/退化；\n"
        f"   (b) 既有已合入补丁的设计意图是否仍存在未落地项；\n"
        f"   (c) 补丁未设计覆盖的运行问题（仅列为新补丁候选，不得误归咎于当前补丁）。\n"
        f"4. 将结论写入 {report_path} 第四节，并在回复中给出简明分级结论与下一步建议。"
    )
    if dry_run:
        return True, f"dry-run:{cfg.get('mode')}"

    mode = str(cfg.get("mode") or "").lower()
    if mode in ("bot_api", "webhook"):
        import urllib.request
        url = str(cfg.get("url") or "").strip()
        if not url:
            return False, "missing-url"
        headers = {"Content-Type": "application/json"}
        key_file = cfg.get("bearerKeyFile")
        if key_file:
            kp = Path(str(key_file)).expanduser()
            if not kp.is_file():
                return False, f"missing-key-file:{kp}"
            headers["Authorization"] = f"Bearer {kp.read_text(encoding='utf-8').strip()}"
        body = json.dumps({"message": prompt, "wait": 5} if mode == "bot_api" else {"text": prompt, "message": prompt}).encode("utf-8")
        try:
            req = urllib.request.Request(url, data=body, method="POST", headers=headers)
            with urllib.request.urlopen(req, timeout=15) as resp:
                return (200 <= resp.status < 300), f"http-{resp.status}"
        except Exception as exc:
            return False, f"http-error:{exc}"

    if mode == "cli":
        bot_name = str(cfg.get("bot") or "拓维")
        cli_bin = str(cfg.get("cliBin") or "openmausbot")
        try:
            proc = subprocess.Popen(
                [cli_bin, "run", bot_name, prompt],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                start_new_session=True,
            )
            return True, f"cli-spawned-pid-{proc.pid}"
        except Exception as exc:
            return False, f"cli-error:{exc}"

    return False, f"unsupported-mode:{mode}"


def resolve_effective_since_ms(
    now_dt: datetime,
    rel: dict[str, Any],
    *,
    window_minutes: int | None = None,
    days: int = 4,
    since_effective: bool = False,
    allow_pre_effective: bool = False,
) -> tuple[int, str, bool, bool]:
    """Computes effective start timestamp strictly clamped to the active patch's effective activation node
    unless `allow_pre_effective=True`. Returns (since_ms, window_label, short_window, clamped_to_effective)."""
    eff_ms = rel.get("effectiveAtMs")
    if since_effective and isinstance(eff_ms, int):
        elapsed_min = max(1, int((now_dt.timestamp() * 1000 - eff_ms) / 60000))
        return eff_ms, f"自补丁生效起（约 {elapsed_min} 分钟）", (elapsed_min <= 120), True

    if window_minutes is not None:
        req_dt = now_dt - timedelta(minutes=max(1, window_minutes))
        req_ms = int(req_dt.timestamp() * 1000)
        label = f"{window_minutes} 分钟"
        short_window = window_minutes <= 120
    else:
        req_dt = now_dt - timedelta(days=max(1, days))
        req_ms = int(req_dt.timestamp() * 1000)
        label = f"{days} 天"
        short_window = False

    if not allow_pre_effective and isinstance(eff_ms, int) and eff_ms > req_ms:
        elapsed_min = max(1, int((now_dt.timestamp() * 1000 - eff_ms) / 60000))
        return eff_ms, f"自补丁生效起截断（原请求 {label} -> 生效后 {elapsed_min} 分钟）", short_window, True

    return req_ms, label, short_window, False


def collect_report(
    window_minutes: int | None = None,
    days: int = 4,
    *,
    since_effective: bool = False,
    allow_pre_effective: bool = False,
) -> dict[str, Any]:
    now_dt = datetime.now(TZ_SHANGHAI)
    rel = check_release_and_manifest()
    since_ms, window_label, short_window, clamped = resolve_effective_since_ms(
        now_dt,
        rel,
        window_minutes=window_minutes,
        days=days,
        since_effective=since_effective,
        allow_pre_effective=allow_pre_effective,
    )
    start_dt = datetime.fromtimestamp(since_ms / 1000.0, TZ_SHANGHAI)
    effective_iso = rel.get("effectiveAtIso") or rel.get("appliedAt")

    report: dict[str, Any] = {
        "generatedAt": now_dt.strftime("%Y-%m-%d %H:%M %Z"),
        "windowStart": start_dt.strftime("%Y-%m-%d %H:%M:%S %Z"),
        "windowStartMs": since_ms,
        "windowLabel": window_label,
        "clampedToPatchEffective": clamped,
        "shortWindow": short_window,
        "release": rel,
        "messages": replay_messages_db(since_ms),
        "runtime": replay_runtime_db(since_ms),
        "executionTrace": replay_execution_trace(since_ms),
        "logs": check_logs(effective_iso),
        "hygiene": check_memory_and_context_hygiene(),
        "resources": check_resources(),
    }
    report["intentEvaluation"] = evaluate_patch_intents(report)
    report["alerts"] = evaluate_alerts(report, short_window=short_window)
    return report


def render_markdown(report: dict[str, Any], *, title_prefix: str = "定期运行历史回放与补丁审查底单", stability_note: str | None = None) -> str:
    rel = report["release"]
    msg = report["messages"]
    rt = report["runtime"]
    logs = report["logs"]
    hyg = report["hygiene"]
    res = report["resources"]
    alerts = report["alerts"]

    intents = report.get("intentEvaluation") or {}
    lines = [
        f"# OpenMausBot {title_prefix}（{report['generatedAt']}）",
        "",
        f"- **补丁生效起点**：`{rel.get('effectiveAtLocal') or '未知'}`（来源：`{rel.get('effectiveSource')}`；`{'已严格截断至生效节点之后，零混入旧版噪音' if report.get('clampedToPatchEffective') else '位于生效节点之后'}`）",
        f"- **回放窗口**：`{report['windowLabel']}`（自 `{report['windowStart']}` 至 `{report['generatedAt']}`）",
        f"- **线上激活 / 运行版本**：`{rel['activeReleaseId']}` / `{rel['runningReleaseId']}`（最新构建包：`{rel['manifestLatestHotUpdate']}`，`patchLevel={rel['manifestPatchLevel']}`，专题数：`{rel['manifestPatchCount']}`）",
        f"- **本版增量补丁与设计摘要**：`{', '.join(intents.get('deltaPatches') or ['(未声明)'])}` — {intents.get('releaseSummary', '')}",
        f"- **门禁与提示数**：`{len(alerts)}` 项（阻断级本版意图/P0：`{sum(1 for a in alerts if a['severity'] in ('P0', 'P1') and a.get('scope') == 'in_scope_intent')}` 项）",
    ]
    if stability_note:
        lines.append(f"- **稳定期状态机**：{stability_note}")

    lines.extend(["", "## 一、本次补丁设计意图对照验收（自生效节点起 · 第一参照）", ""])
    cur_intents = intents.get("currentReleaseIntents") or []
    if cur_intents:
        lines.append("| 补丁 | 设计意图 | 验收结论 | 生效后实测证据 |")
        lines.append("| :--- | :--- | :---: | :--- |")
        for it in cur_intents:
            lines.append(f"| `{it['patch']}` | {it['title']} | **{it['verdict']}** | {it['evidence']} |")
    else:
        lines.append("- 当前运行版本尚未在 `patch-intents.json` 登记专属设计意图契约。")

    base_intents = intents.get("cumulativeBaselineIntents") or []
    if base_intents:
        lines.extend(["", "### 1.1 既有已合入补丁设计意图对照（非本次补丁新增，独立归属）", ""])
        for it in base_intents:
            lines.append(f"- **[{it['verdict']}]** `{it['patch']}` · {it['title']}：{it['evidence']}")

    uncovered = intents.get("uncoveredRuntimeIssues") or []
    lines.extend(["", "### 1.2 补丁未设计覆盖的运行问题（不归咎于当前补丁，列为新补丁候选）", ""])
    if uncovered:
        for uc in uncovered:
            lines.append(f"- `[{uc['severity']}]` {uc['summary']} — *{uc['note']}*")
    else:
        lines.append("- 本窗口未发现额外未设计覆盖项。")

    lines.extend(["", "### 1.3 汇总告警清单", ""])
    if alerts:
        lines.extend(f"- `[{a['severity']} · {a.get('scope', 'in_scope_intent')}]` {a['text']}" for a in alerts)
    else:
        lines.append("- 本窗口零 P0/P1/P2 告警。")

    lines.extend([
        "",
        "## 二、运行历史回放统计（messages.db & runtime.db）",
        "",
        f"- 窗口消息总量：`{msg.get('totalRecentMessages', 'N/A')}` 条，覆盖活跃线程：`{msg.get('distinctActiveThreads', 'N/A')}` 条，SQLite 碎片页：`{msg.get('freelistCount', 'N/A')}`",
        f"- 失败通知/中断计数：`{json.dumps(msg.get('failedNoticeCounts', {}), ensure_ascii=False)}`",
        "- 跨线程错误与摩擦信号分布（命中条数 / 涉及线程数）：",
    ])
    sig_counts = msg.get("errorSignalCounts") or {}
    sig_spread = msg.get("errorSignalThreadSpread") or {}
    if sig_counts:
        for k, v in sig_counts.items():
            lines.append(f"  - `{k}`: `{v}` 次（跨 `{sig_spread.get(k, 0)}` 条线程）")
    else:
        lines.append("  - 无显著错误信号命中。")

    if rt.get("recentAssignmentStatus"):
        lines.append(f"- 窗口内跨 Bot 派工状态分布：`{json.dumps(rt['recentAssignmentStatus'], ensure_ascii=False)}`")

    trace = report.get("executionTrace") or {}
    cb = trace.get("coordinateBots") or {}
    rc = trace.get("roomConcurrency") or {}
    if trace:
        lines.extend([
            "",
            "### 执行轨迹实测（工具报错 · 队友协作 · 房间并发 · 效率瓶颈）",
            "",
            f"- 工具调用活动 `{trace.get('totalToolActivities', 0)}` 次：真实工具报错 `{trace.get('genuineToolErrorCount', 0)}` 次，`Same call repeated` 重复告警 `{trace.get('sameCallWarningCount', 0)}` 次，模型等待 >60s `{trace.get('slowModelWaitCount', 0)}` 次",
            f"- 队友协作（`coordinate_bots`）：总 `{cb.get('total', 0)}` 次（成功 `{cb.get('ok', 0)}` / 失败 `{cb.get('failed', 0)}`），房间串行排队 `{cb.get('serialRoomQueued', 0)}` 次，打开并行车道 `{cb.get('parallelLaneOpened', 0)}` 次",
            f"- 房间并发实测：多 Bot 房间 `{rc.get('multiBotRoomsObserved', 0)}` 个（零重叠纯串行 `{rc.get('roomsWithZeroOverlap', 0)}` 个），`one-at-a-time` 队列提示 `{rc.get('serialQueueNoticeCount', 0)}` 次，房间长排队 >30s `{len(rc.get('longRoomWaits') or [])}` 次",
        ])
        for te in (trace.get("topGenuineToolErrors") or [])[:5]:
            lines.append(f"  - 高频真实报错 `×{te['count']}`：`{te['signature']}`")
        for fc in (cb.get("failureClusters") or [])[:5]:
            lines.append(f"  - 队友调用失败 `×{fc['count']}`：{fc['reason']}")

    samples = msg.get("recentUserFrictionSamples") or []
    if samples:
        lines.extend(["", "### 近期用户显式反馈/摩擦采样（用于提炼新补丁需求或补丁副作用）", ""])
        for s in samples:
            lines.append(f"- `[{s['at']}]` (`{s['threadId']}…`): {s['snippet']}")

    lines.extend([
        "",
        "## 三、补丁副作用、记忆卫生与资源水位核查",
        "",
        f"- **日志面**：`updater.log` 总报错 `{logs.get('updaterTotalErrors', 0)}`（当前热更激活后新增 `{logs.get('updaterErrorsSinceActiveUpdate', 0)}`）；自动更新守护近 200 行报错 `{logs.get('watcherRecentErrors', 0)}`；回滚阻断列表：`{rel['rollbackBlockedReleases']}`",
        f"- **记忆与上下文卫生**：全局 `About me` `{hyg['globalAboutMeLines']}` 行；含删除线 `MEMORY.md` 的 Bot `{hyg['botsWithStrikethroughMemory']}` 个；专题笔记 `{hyg['totalTopicNotes']}` 篇（缺 `scope:` `{hyg['unscopedTopicNotes']}` 篇）；团队记忆 `accepted` `{hyg['acceptedTeamMemoryEntries']}` 条",
        f"- **磁盘与内存水位**：`~/.openmausbot` 总占 `{res['dataDirTotalMB']} MB`（`checkpoints/` `{res['checkpointsMB']} MB`，`local-updates/` `{res['localUpdatesMB']} MB` / `{res['installedBundlesCount']}` 份包）；`prompt-split/` 共 `{res['promptSplitReceiptsTotal']}` 份（无 `leaves` 旧格式 `{res['promptSplitLegacyNoLeaves']}` 份）；常驻进程总 RSS `{res['liveProcessRssMB']} MB`（`antigravity-acp` `{res['liveAntigravityAcpCount']}` 个 / `{res['liveAntigravityAcpRssMB']} MB`）",
        f"- **多包或大体积影子池**：`{json.dumps(res['largeOrMultiPackPools'], ensure_ascii=False)}`",
        "",
        "## 四、审查结论槽位（由拓维结合具体证据填写）",
        "",
        "1. **确认为已有补丁引入的副作用/退化（优先修）**：",
        "2. **跨线程重复出现的痛点（建议立项新补丁）**：",
        "3. **上游已覆盖或长期无收益的旧补丁（建议精简/退役）**：",
        "",
    ])
    return "\n".join(lines)


def default_stability_state() -> dict[str, Any]:
    return {
        "schemaVersion": 1,
        "phase": "stabilizing",  # "stabilizing" | "stable"
        "trackedReleaseId": None,
        "trackedServerSha256": None,
        "denseBurst": False,
        "requiredCleanWindows": SINGLE_PATCH_CLEAN_WINDOWS,
        "cleanStreak": 0,
        "totalWindowsChecked": 0,
        "recentActivations": [],  # list of {"releaseId", "sha", "detectedAt"}
        "stabilizedAt": None,
        "lastAlertSignature": None,
        "lastSteadyReviewDate": None,
        "lastCheckedAt": None,
    }


def load_stability_state() -> dict[str, Any]:
    raw = read_json(STATE_PATH)
    st = default_stability_state()
    if isinstance(raw, dict):
        for k in st:
            if k in raw:
                st[k] = raw[k]
    return st


def cmd_tick(*, verbose: bool = False, dry_run: bool = False) -> int:
    now_dt = datetime.now(TZ_SHANGHAI)
    now_ts = now_dt.timestamp()
    st = load_stability_state()

    active = read_json(DATA_DIR / "local-updates/active.json") or {}
    reload_st = read_json(DATA_DIR / "local-updates/reload-status.json") or {}
    cur_rel = active.get("releaseId") or reload_st.get("runningReleaseId") or "builtin"
    cur_sha = (active.get("serverEntrySha256") or reload_st.get("runningServerEntrySha256") or "")[:16]

    # Detect new patch activation or dense patch burst (multiple distinct releases within 24h)
    release_changed = (cur_rel != st.get("trackedReleaseId")) or (cur_sha != st.get("trackedServerSha256"))
    if release_changed:
        activations = [
            item for item in (st.get("recentActivations") or [])
            if isinstance(item, dict) and (now_ts - float(item.get("ts", 0))) <= DENSE_BURST_HOURS * 3600
        ]
        activations.append({"releaseId": cur_rel, "sha": cur_sha, "ts": now_ts, "at": now_dt.isoformat()})
        distinct_recent = {f"{a['releaseId']}:{a['sha']}" for a in activations}
        dense = len(distinct_recent) >= 2
        st["phase"] = "stabilizing"
        st["trackedReleaseId"] = cur_rel
        st["trackedServerSha256"] = cur_sha
        st["denseBurst"] = dense
        st["requiredCleanWindows"] = DENSE_PATCH_CLEAN_WINDOWS if dense else SINGLE_PATCH_CLEAN_WINDOWS
        st["cleanStreak"] = 0
        st["totalWindowsChecked"] = 0
        st["recentActivations"] = activations[-10:]
        st["stabilizedAt"] = None
        st["lastAlertSignature"] = None
        append_log(
            f"Detected {'DENSE BURST ' if dense else ''}new release {cur_rel} ({cur_sha}) -> entering 30-min stabilization watch (need {st['requiredCleanWindows']} clean windows).",
            verbose,
        )

    # Steady-state fast path: if already stable, exit quickly unless it's the Mon/Thu 21:00 steady review slot
    if st["phase"] == "stable":
        today_key = now_dt.strftime("%Y-%m-%d")
        in_steady_slot = (now_dt.weekday() in STEADY_STATE_WEEKDAYS) and (now_dt.hour == STEADY_STATE_HOUR)
        if in_steady_slot and st.get("lastSteadyReviewDate") != today_key:
            report = collect_report(days=4)
            since_ms = int((now_dt - timedelta(days=4)).timestamp() * 1000)
            samples = extract_semantic_samples(since_ms)
            note = f"稳定期例行 4 日深度回放（跟踪版本 `{cur_rel}`，稳定于 `{st.get('stabilizedAt')}`）"
            md = render_markdown(report, title_prefix="稳定期例行运行历史回放与补丁审查底单", stability_note=note)
            out_path = DEFAULT_REPORT_DIR / f"{today_key}-runtime-replay-audit.md"
            sample_path = SAMPLES_DIR / f"{today_key}-steady-4d-samples.md"
            if not dry_run:
                out_path.parent.mkdir(parents=True, exist_ok=True)
                sample_path.parent.mkdir(parents=True, exist_ok=True)
                out_path.write_text(md, encoding="utf-8")
                sample_path.write_text(render_samples_markdown(report, samples), encoding="utf-8")
                woke, wake_detail = wake_agent_for_semantic_review("稳定期每周例行4日深度语义回查", out_path, sample_path, report)
                st["lastSteadyReviewDate"] = today_key
                st["lastCheckedAt"] = now_dt.isoformat()
                atomic_write_json(STATE_PATH, st)
                append_log(f"Steady-state 4-day replay written: {out_path} (alerts={len(report['alerts'])}, agentWake={woke}:{wake_detail})", verbose)
                if report["alerts"]:
                    send_macos_notification(
                        "OpenMausBot 定期回放发现告警",
                        f"稳定期例行审查捕获 {len(report['alerts'])} 项告警，请查看 {out_path.name}",
                    )
            return 0
        if not dry_run:
            st["lastCheckedAt"] = now_dt.isoformat()
            atomic_write_json(STATE_PATH, st)
        if verbose:
            print(f"[stable] {cur_rel} steady (next steady review: Mon/Thu 21:00 Asia/Shanghai)")
        return 0

    # Stabilizing mode: evaluate 30-minute delta window (strictly clamped >= patchEffectiveAt) + extract real semantic samples
    report = collect_report(window_minutes=WINDOW_MINUTES_DEFAULT)
    since_ms = int(report["windowStartMs"])
    samples = extract_semantic_samples(since_ms)
    st["totalWindowsChecked"] = int(st.get("totalWindowsChecked") or 0) + 1
    st["lastCheckedAt"] = now_dt.isoformat()

    # Only P0/P1 failures WITHIN this release's design scope / integrity block stabilization graduation!
    blocking_alerts = [
        a for a in report["alerts"]
        if a["severity"] in ("P0", "P1") and a.get("scope", "in_scope_intent") == "in_scope_intent"
    ]
    if blocking_alerts:
        st["cleanStreak"] = 0
        sig = f"{cur_rel}|" + ",".join(sorted(a["code"] for a in blocking_alerts))
        note = (
            f"半小时稳定期观察中（`{cur_rel}`{' · 密集补丁模式' if st['denseBurst'] else ''}）："
            f"第 {st['totalWindowsChecked']} 个窗口检出 {len(blocking_alerts)} 项 P0/P1 告警，清零连续达标计数（0/{st['requiredCleanWindows']}），继续每 30 分钟轮询。"
        )
        if sig != st.get("lastAlertSignature"):
            stamp = now_dt.strftime("%Y-%m-%d-%H%M")
            out_path = DEFAULT_REPORT_DIR / f"{stamp}-anomaly-{cur_rel}.md"
            sample_path = SAMPLES_DIR / f"{stamp}-anomaly-samples.md"
            md = render_markdown(report, title_prefix="新补丁 30 分钟观察期异常告警单", stability_note=note)
            if not dry_run:
                out_path.parent.mkdir(parents=True, exist_ok=True)
                sample_path.parent.mkdir(parents=True, exist_ok=True)
                out_path.write_text(md, encoding="utf-8")
                sample_path.write_text(render_samples_markdown(report, samples), encoding="utf-8")
                woke, wake_detail = wake_agent_for_semantic_review(f"新补丁 {cur_rel} 30分钟观察期异常", out_path, sample_path, report)
                send_macos_notification(
                    f"OpenMausBot 新补丁异常 ({cur_rel})",
                    f"30 分钟观察窗口检出 {len(blocking_alerts)} 项告警：{blocking_alerts[0]['text']}",
                )
            else:
                woke, wake_detail = False, "dry-run"
            st["lastAlertSignature"] = sig
            append_log(f"ANOMALY in stabilizing window #{st['totalWindowsChecked']} for {cur_rel}: {sig} -> {out_path.name} (agentWake={woke}:{wake_detail})", True)
        else:
            append_log(f"Stabilizing window #{st['totalWindowsChecked']} for {cur_rel}: ongoing alert ({sig}), cleanStreak=0", verbose)
        if not dry_run:
            atomic_write_json(STATE_PATH, st)
        return 0

    # Clean 30-minute window! If real user conversation occurred, also export semantic samples and wake Agent for subtle-issue review.
    st["cleanStreak"] = int(st.get("cleanStreak") or 0) + 1
    st["lastAlertSignature"] = None
    req = int(st.get("requiredCleanWindows") or SINGLE_PATCH_CLEAN_WINDOWS)
    has_semantic_activity = (
        samples["realUserMessageCount"] > 0
        or len(samples["userCorrectionTrajectories"]) > 0
        or len(samples["failedAssignments"]) > 0
        or len(samples["toolErrors"]) > 0
    )

    if st["cleanStreak"] >= req:
        st["phase"] = "stable"
        st["stabilizedAt"] = now_dt.isoformat()
        note = (
            f"已连续通过 {st['cleanStreak']}/{req} 个 30 分钟零告警观察窗口"
            f"（共观察 {st['totalWindowsChecked']} 轮{' · 密集补丁加严模式' if st['denseBurst'] else ''}），"
            f"进入稳定期并触发 Agent 终审语义复核。"
        )
        out_path = DEFAULT_REPORT_DIR / f"{now_dt.strftime('%Y-%m-%d')}-stabilized-{cur_rel}.md"
        sample_path = SAMPLES_DIR / f"{now_dt.strftime('%Y-%m-%d-%H%M')}-graduation-samples.md"
        # Graduation review covers the entire 3-4h stabilization window
        grad_samples = extract_semantic_samples(int((now_dt - timedelta(minutes=req * WINDOW_MINUTES_DEFAULT)).timestamp() * 1000))
        md = render_markdown(report, title_prefix="新补丁通过稳定期验收报告", stability_note=note)
        if not dry_run:
            out_path.parent.mkdir(parents=True, exist_ok=True)
            sample_path.parent.mkdir(parents=True, exist_ok=True)
            out_path.write_text(md, encoding="utf-8")
            sample_path.write_text(render_samples_markdown(report, grad_samples), encoding="utf-8")
            woke, wake_detail = wake_agent_for_semantic_review(f"新补丁 {cur_rel} 稳定期毕业终审复核", out_path, sample_path, report)
            atomic_write_json(STATE_PATH, st)
            send_macos_notification(
                "OpenMausBot 补丁已进入稳定期",
                f"{cur_rel} 已连续通过 {req} 个 30 分钟无异常窗口，已切回常态巡检。",
            )
        else:
            woke, wake_detail = False, "dry-run"
        append_log(f"GRADUATED TO STABLE: {cur_rel} ({st['cleanStreak']}/{req} clean windows) -> {out_path.name} (agentWake={woke}:{wake_detail})", True)
        return 0

    if has_semantic_activity and not dry_run:
        stamp = now_dt.strftime("%Y-%m-%d-%H%M")
        out_path = DEFAULT_REPORT_DIR / f"{stamp}-active-window-{cur_rel}.md"
        sample_path = SAMPLES_DIR / f"{stamp}-active-samples.md"
        note = f"半小时观察期活跃窗口语义抽检（`{cur_rel}`，第 {st['cleanStreak']}/{req} 个清洁窗口，真实交互 {samples['realUserMessageCount']} 条）"
        out_path.parent.mkdir(parents=True, exist_ok=True)
        sample_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(render_markdown(report, title_prefix="新补丁 30 分钟活跃窗口语义回查单", stability_note=note), encoding="utf-8")
        sample_path.write_text(render_samples_markdown(report, samples), encoding="utf-8")
        woke, wake_detail = wake_agent_for_semantic_review(f"新补丁 {cur_rel} 30分钟活跃窗口主动语义回查", out_path, sample_path, report)
        append_log(
            f"Stabilizing window #{st['totalWindowsChecked']} clean+active for {cur_rel} ({st['cleanStreak']}/{req}, msgs={samples['realUserMessageCount']}, agentWake={woke}:{wake_detail}).",
            verbose,
        )
    else:
        append_log(
            f"Stabilizing window #{st['totalWindowsChecked']} clean+quiet for {cur_rel} ({st['cleanStreak']}/{req}, 0 real msgs -> skipped model wakeup).",
            verbose,
        )
    if not dry_run:
        atomic_write_json(STATE_PATH, st)
    return 0


def launch_agent_loaded() -> bool:
    proc = subprocess.run(
        ["/bin/launchctl", "print", f"gui/{os.getuid()}/{LAUNCH_AGENT_LABEL}"],
        capture_output=True,
        text=True,
        check=False,
    )
    return proc.returncode == 0


def cmd_install_agent(interval: int) -> int:
    script_abs = str(Path(__file__).resolve())
    plist_obj = {
        "Label": LAUNCH_AGENT_LABEL,
        "ProgramArguments": [sys.executable, script_abs, "tick"],
        "StartInterval": max(300, int(interval)),
        "RunAtLoad": True,
        "StandardOutPath": str(DATA_DIR / "local-updates/runtime-replay-watcher.stdout.log"),
        "StandardErrorPath": str(DATA_DIR / "local-updates/runtime-replay-watcher.stderr.log"),
        "EnvironmentVariables": {
            "PATH": "/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin:/usr/sbin:/sbin",
        },
    }
    LAUNCH_AGENT_PLIST.parent.mkdir(parents=True, exist_ok=True)
    with LAUNCH_AGENT_PLIST.open("wb") as fh:
        plistlib.dump(plist_obj, fh)
    uid = os.getuid()
    subprocess.run(["/bin/launchctl", "bootout", f"gui/{uid}/{LAUNCH_AGENT_LABEL}"], capture_output=True, check=False)
    proc = subprocess.run(
        ["/bin/launchctl", "bootstrap", f"gui/{uid}", str(LAUNCH_AGENT_PLIST)],
        capture_output=True,
        text=True,
        check=False,
    )
    if proc.returncode != 0:
        print(f"ERROR loading LaunchAgent: {(proc.stderr or proc.stdout).strip()}", file=sys.stderr)
        return 1
    print(f"Installed & loaded LaunchAgent: {LAUNCH_AGENT_LABEL} (every {interval}s / {interval // 60} min)")
    print(f"  Plist : {LAUNCH_AGENT_PLIST}")
    print(f"  State : {STATE_PATH}")
    print(f"  Log   : {LOG_PATH}")
    return 0


def cmd_uninstall_agent() -> int:
    uid = os.getuid()
    subprocess.run(["/bin/launchctl", "bootout", f"gui/{uid}/{LAUNCH_AGENT_LABEL}"], capture_output=True, check=False)
    if LAUNCH_AGENT_PLIST.exists():
        LAUNCH_AGENT_PLIST.unlink()
    print(f"Uninstalled LaunchAgent: {LAUNCH_AGENT_LABEL}")
    return 0


def cmd_status(as_json: bool) -> int:
    st = load_stability_state()
    rel = check_release_and_manifest()
    payload = {
        "launchAgentLoaded": launch_agent_loaded(),
        "launchAgentLabel": LAUNCH_AGENT_LABEL,
        "launchAgentPlist": str(LAUNCH_AGENT_PLIST),
        "phase": st["phase"],
        "trackedReleaseId": st["trackedReleaseId"],
        "denseBurst": st["denseBurst"],
        "cleanStreak": st["cleanStreak"],
        "requiredCleanWindows": st["requiredCleanWindows"],
        "totalWindowsChecked": st["totalWindowsChecked"],
        "stabilizedAt": st["stabilizedAt"],
        "lastCheckedAt": st["lastCheckedAt"],
        "lastSteadyReviewDate": st["lastSteadyReviewDate"],
        "liveActiveRelease": rel["activeReleaseId"],
        "liveRunningRelease": rel["runningReleaseId"],
    }
    if as_json:
        print(json.dumps(payload, indent=2, ensure_ascii=False))
        return 0
    print("=== OpenMausBot 运行回放与半小时稳定期守护状态 ===")
    print(f"  LaunchAgent : {'运行中' if payload['launchAgentLoaded'] else '未加载'} ({LAUNCH_AGENT_LABEL})")
    print(f"  当前阶段    : {payload['phase']} ({'密集补丁 4h 观察' if payload['denseBurst'] else '单补丁 3h 观察'} / 连续清洁 {payload['cleanStreak']}/{payload['requiredCleanWindows']})")
    print(f"  追踪版本    : {payload['trackedReleaseId']} (线上激活={payload['liveActiveRelease']}, 运行中={payload['liveRunningRelease']})")
    print(f"  上次巡检    : {payload['lastCheckedAt']} | 稳定毕业时间: {payload['stabilizedAt'] or '尚未毕业'}")
    return 0


def release_activation_times_ms() -> dict[str, int]:
    """Resolves exact activation timestamps (ms) for historical & active hot-updates from auto-update-state/reload-status."""
    out: dict[str, int] = {}
    wst = read_json(DATA_DIR / "local-updates/auto-update-state.json") or {}
    for entry in (wst.get("completedHotUpdates") or {}).values():
        if not isinstance(entry, dict):
            continue
        rid = entry.get("releaseId")
        ts = parse_iso_ts(entry.get("appliedAt"))
        if rid and ts is not None:
            out[str(rid)] = int(ts * 1000)
    for entry in (wst.get("completedServerReloads") or {}).values():
        if not isinstance(entry, dict):
            continue
        rid = entry.get("releaseId")
        ts = parse_iso_ts(entry.get("reloadedAt"))
        if rid and ts is not None:
            out[str(rid)] = max(out.get(str(rid), 0), int(ts * 1000))
    rel = read_json(DATA_DIR / "local-updates/reload-status.json") or {}
    if rel.get("runningReleaseId") and isinstance(rel.get("bootedAt"), (int, float)):
        out[str(rel["runningReleaseId"])] = int(rel["bootedAt"])
    return out


def audit_all_topics(*, update_queue_state: bool = True) -> dict[str, Any]:
    """Audits ALL topical patches (TOPIC-01..TOPIC-11), each anchored strictly to its OWN effective activation timestamp,
    and evaluates every topic against the 4 quantitative exit-from-review-queue thresholds."""
    now_dt = datetime.now(TZ_SHANGHAI)
    now_ms = int(now_dt.timestamp() * 1000)
    reg = read_json(INTENTS_PATH) or {}
    manifest = read_json(PATCHES_ROOT / "manifest.json") or {}
    rel_info = check_release_and_manifest()
    hyg = check_memory_and_context_hygiene()
    res = check_resources()
    act_times = release_activation_times_ms()

    th = reg.get("exitThresholds") or {}
    std_soak_h = float(th.get("standardSoakHours", 24))
    crit_soak_h = float(th.get("criticalInfraSoakHours", 72))
    crit_cats = set(th.get("criticalCategories") or [])
    min_user_msgs = int(th.get("minRealUserInteractions", 3))

    # Map topic -> patch SHA-256 from manifest
    manifest_topics: dict[str, dict[str, Any]] = {}
    for p in manifest.get("patches") or []:
        if isinstance(p, dict) and p.get("id"):
            manifest_topics[str(p["id"])] = p

    prev_queue = read_json(TOPIC_QUEUE_STATE_PATH) or {"schemaVersion": 1, "baseVersion": manifest.get("baseVersion"), "topics": {}}
    prev_topics = prev_queue.get("topics") if isinstance(prev_queue.get("topics"), dict) else {}
    base_changed = bool(prev_queue.get("baseVersion") and prev_queue.get("baseVersion") != manifest.get("baseVersion"))

    # Cache per-effective-timestamp DB scans so topics sharing an effective release share one SQLite pass
    slice_cache: dict[int, dict[str, Any]] = {}

    def get_slice(since_ms: int, since_iso: str | None) -> dict[str, Any]:
        if since_ms not in slice_cache:
            slice_cache[since_ms] = {
                "release": rel_info,
                "messages": replay_messages_db(since_ms),
                "runtime": replay_runtime_db(since_ms),
                "executionTrace": replay_execution_trace(since_ms),
                "logs": check_logs(since_iso),
                "hygiene": hyg,
                "resources": res,
            }
        return slice_cache[since_ms]

    running_rel = rel_info.get("runningReleaseId") or rel_info.get("activeReleaseId") or ""
    results: list[dict[str, Any]] = []
    new_queue_topics: dict[str, Any] = {}

    for tspec in reg.get("topics") or []:
        tid = str(tspec.get("id") or "")
        cat = str(tspec.get("category") or "")
        live_rel = str(tspec.get("lastLiveRelease") or running_rel)
        staged_rel = tspec.get("stagedInRelease")
        # If staged release is ALREADY running, promote it to live_rel
        if staged_rel and staged_rel == running_rel:
            live_rel = staged_rel
            staged_rel = None

        eff_ms = act_times.get(live_rel) or rel_info.get("effectiveAtMs") or (now_ms - 3600_000)
        eff_iso = datetime.fromtimestamp(eff_ms / 1000.0, timezone.utc).isoformat().replace("+00:00", "Z")
        eff_local = datetime.fromtimestamp(eff_ms / 1000.0, TZ_SHANGHAI).strftime("%Y-%m-%d %H:%M")
        soak_hours = round(max(0.0, (now_ms - eff_ms) / 3_600_000.0), 2)
        req_soak_hours = crit_soak_h if cat in crit_cats else std_soak_h

        m_entry = manifest_topics.get(tid) or {}
        sha_map = m_entry.get("sha256") or {}
        topic_sha = next(iter(sha_map.values()), "")[:16]
        sha_ok = not any(m.endswith(rel) for m in (rel_info.get("patchShaMismatches") or []) for rel in (m_entry.get("files") or []))

        sub_report = get_slice(eff_ms, eff_iso)
        intent_rows: list[dict[str, Any]] = []
        any_fail = False
        for it in tspec.get("designIntents") or []:
            verdict, ev = run_intent_check(str(it.get("check") or ""), sub_report)
            if verdict == "FAIL":
                any_fail = True
            intent_rows.append({
                "id": it.get("id"),
                "patch": it.get("patch"),
                "title": it.get("title"),
                "verdict": verdict,
                "evidence": ev,
            })

        # Count real user messages since this topic took effect
        user_msgs = 0
        mconn = ro_connect(DATA_DIR / "messages.db")
        if mconn is not None:
            try:
                user_msgs = mconn.execute(
                    "SELECT COUNT(*) FROM messages WHERE at >= ? AND role = 'user' AND text IS NOT NULL AND text != '' AND text NOT LIKE '[Scheduled routine%'",
                    (eff_ms,),
                ).fetchone()[0]
            finally:
                mconn.close()

        prev = prev_topics.get(tid) if isinstance(prev_topics.get(tid), dict) else {}
        reentered_reason: str | None = None
        if prev.get("status") == "graduated":
            if base_changed:
                reentered_reason = f"上游基准版本升级 ({prev_queue.get('baseVersion')} -> {manifest.get('baseVersion')})"
            elif prev.get("graduatedSha256") and topic_sha and prev.get("graduatedSha256") != topic_sha:
                reentered_reason = "专题补丁 SHA-256 发生变更，自动重新入队"
            elif any_fail:
                reentered_reason = "常态巡检检出设计意图违背，自动重新入队"

        blockers: list[str] = []
        if any_fail:
            blockers.append("存在未达成设计意图(FAIL)")
        if staged_rel:
            blockers.append(f"含待激活热更改动({staged_rel})尚未生效")
        if not sha_ok:
            blockers.append("manifest SHA-256 失配")
        if soak_hours < req_soak_hours:
            blockers.append(f"生效浸泡不足({soak_hours:.1f}h / 需 {req_soak_hours:.0f}h)")
        if user_msgs < min_user_msgs:
            blockers.append(f"真实交互覆盖不足({user_msgs} / 需 {min_user_msgs} 条)")

        if any_fail:
            status = "needs_fix"
        elif staged_rel:
            status = "pending_activation"
        elif not blockers:
            status = "graduated"
        else:
            status = "active_watch"

        row = {
            "id": tid,
            "title": tspec.get("title"),
            "category": cat,
            "liveRelease": live_rel,
            "stagedRelease": staged_rel,
            "effectiveAt": eff_local,
            "soakHours": soak_hours,
            "requiredSoakHours": req_soak_hours,
            "realUserInteractions": user_msgs,
            "sha256": topic_sha,
            "status": status,
            "reenteredReason": reentered_reason,
            "exitBlockers": blockers,
            "intents": intent_rows,
        }
        results.append(row)
        new_queue_topics[tid] = {
            "status": status,
            "liveRelease": live_rel,
            "stagedRelease": staged_rel,
            "effectiveAt": eff_local,
            "soakHours": soak_hours,
            "requiredSoakHours": req_soak_hours,
            "graduatedSha256": topic_sha if status == "graduated" else prev.get("graduatedSha256"),
            "graduatedAt": (prev.get("graduatedAt") or now_dt.isoformat()) if status == "graduated" else None,
            "lastAuditedAt": now_dt.isoformat(),
            "exitBlockers": blockers,
        }

    if update_queue_state:
        atomic_write_json(TOPIC_QUEUE_STATE_PATH, {
            "schemaVersion": 1,
            "baseVersion": manifest.get("baseVersion"),
            "runningReleaseId": running_rel,
            "updatedAt": now_dt.isoformat(),
            "topics": new_queue_topics,
        })

    return {
        "generatedAt": now_dt.strftime("%Y-%m-%d %H:%M %Z"),
        "runningReleaseId": running_rel,
        "latestHotUpdate": rel_info.get("manifestLatestHotUpdate"),
        "exitThresholds": th,
        "summary": dict(Counter(r["status"] for r in results)),
        "topics": results,
    }


def render_all_topics_markdown(audit: dict[str, Any]) -> str:
    th = audit["exitThresholds"]
    lines = [
        f"# OpenMausBot 全补丁集（TOPIC-01～TOPIC-11）全量设计意图审查与审核序列门槛报告（{audit['generatedAt']}）",
        "",
        f"- **当前运行版本**：`{audit['runningReleaseId']}`（最新待激活构建包：`{audit['latestHotUpdate']}`）",
        f"- **全队列状态分布**：`{json.dumps(audit['summary'], ensure_ascii=False)}`",
        "",
        "## 一、退出审核序列的四道硬门槛（Exit Gate）与自动重入规则",
        "",
        f"1. **零意图违背**：自该专题最新线上版本生效起，全部声明的设计意图检查项 `0 FAIL`；",
        f"2. **足额生效浸泡 + 真实使用覆盖**：普通 UI/IDE/导航专题稳定运行 **≥ {th.get('standardSoakHours', 24)} 小时**，核心运行态/热更/上下文/记忆/桌面壳专题稳定运行 **≥ {th.get('criticalInfraSoakHours', 72)} 小时**，且生效后经历 **≥ {th.get('minRealUserInteractions', 3)} 条真实用户交互**（严禁零流量空转混毕业）；",
        "3. **无待生效改动且 SHA 稳定**：`manifest.json` 补丁文件 SHA-256 100% 校验通过，且当前无已构建待激活的热更包触及该专题；",
        "4. **自动重入熔断**：毕业退出高频审核序列（`graduated`）≠ 永久盲区——只要出现**补丁 SHA-256 变更 / 上游基准版本升级 / 常态巡检命中归属域 P0/P1 退化**，立即自动拉回 `active_watch` 或 `needs_fix`。",
        "",
        "## 二、全量 11 专题补丁逐项审查结果（各自从自身生效节点起算）",
        "",
        "| 专题 | 线上生效版本 / 起点 | 已浸泡 / 门槛 | 队列状态 | 设计意图实测结论 | 距退出门槛还差什么 |",
        "| :--- | :--- | :---: | :---: | :--- | :--- |",
    ]
    status_label = {
        "graduated": "✅ 已毕业退出",
        "active_watch": "🟡 观察浸泡中",
        "pending_activation": "🟠 待新版生效",
        "needs_fix": "🔴 待修(意图未达)",
    }
    for t in audit["topics"]:
        verdicts = "；".join(f"`{i['verdict']}` {i['title']}（{i['evidence']}）" for i in t["intents"])
        block_txt = "已满足全部退出门槛" if not t["exitBlockers"] else "；".join(t["exitBlockers"])
        lines.append(
            f"| **{t['id']}** {t['title'][:18]} | `{t['liveRelease']}`<br>{t['effectiveAt']} | `{t['soakHours']:.1f}h / {t['requiredSoakHours']:.0f}h` | {status_label.get(t['status'], t['status'])} | {verdicts} | {block_txt} |"
        )
    lines.extend([
        "",
        "## 三、全量审查收口建议",
        "",
        "- **立即可优先收口**：`TOPIC-05`（房间多成员并行车道与工具预算）已实证 `needs_fix`，需经 `PATCH-045` 修复后重新从 `045` 生效节点起算浸泡；",
        "- **待激活切换后起算**：被 `v0.1.181-hotupdate-044` 触及的 `TOPIC-02 / 06 / 07 / 08 / 09 / 10 / 11` 处于 `pending_activation`，待闲时自动排空切到 `044` 后，自动从 `044` 启动时刻起算 30 分钟稳定期与 24h/72h 退出门槛；",
        "- **预计首批自然毕业退出**：未受 `044` 触及且当前全 `PASS` 的 `TOPIC-01`（UI/KaTeX）、`TOPIC-03`（标签页/分屏）、`TOPIC-04`（商视口/气泡），满 24h 浸泡且无回归后将自动毕业退出高频审核序列。",
        "",
    ])
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(description="Dual-cadence OpenMausBot runtime replay & post-patch stabilization watcher.")
    sub = parser.add_subparsers(dest="command")

    # Legacy/default flags on root parser so `--days 4 --write-report auto` continues to work directly
    parser.add_argument("--days", type=int, default=4, help="Lookback window in days (default: 4, clamped >= patch effective time)")
    parser.add_argument("--window-minutes", type=int, default=None, help="Lookback window in minutes (overrides --days, clamped >= patch effective time)")
    parser.add_argument("--since-effective", action="store_true", help="Audit the exact window from current patch effective boot time to now")
    parser.add_argument("--allow-pre-effective", action="store_true", help="Opt-in: allow lookback before current patch effective boot time")
    parser.add_argument("--write-report", type=Path, default=None, help="Write markdown report to path or 'auto'")
    parser.add_argument("--export-samples", action="store_true", help="Also extract redacted semantic conversation/assignment/tool/memory sample pack")
    parser.add_argument("--json", action="store_true", help="Print structured JSON summary to stdout")

    p_tick = sub.add_parser("tick", help="Run one 30-min adaptive stabilization / steady-state check cycle.")
    p_tick.add_argument("--verbose", action="store_true")
    p_tick.add_argument("--dry-run", action="store_true")

    p_status = sub.add_parser("status", help="Inspect watcher & stabilization state.")
    p_status.add_argument("--json", action="store_true")

    p_all = sub.add_parser("audit-all", help="Audit all topical patches (TOPIC-01..TOPIC-11) against design intents & review-queue exit gates.")
    p_all.add_argument("--write-report", type=Path, default=None, help="Write markdown report to path or 'auto'")
    p_all.add_argument("--json", action="store_true")

    p_inst = sub.add_parser("install-agent", help="Install & load 30-minute macOS LaunchAgent.")
    p_inst.add_argument("--interval", type=int, default=1800)

    sub.add_parser("uninstall-agent", help="Unload & remove macOS LaunchAgent.")

    args = parser.parse_args()
    if args.command == "tick":
        return cmd_tick(verbose=args.verbose, dry_run=args.dry_run)
    if args.command == "status":
        return cmd_status(as_json=args.json)
    if args.command == "audit-all":
        audit = audit_all_topics(update_queue_state=True)
        md = render_all_topics_markdown(audit)
        if args.write_report is not None:
            now_dt = datetime.now(TZ_SHANGHAI)
            out_path = (
                DEFAULT_REPORT_DIR / f"{now_dt.strftime('%Y-%m-%d')}-full-patchset-topic-audit.md"
                if str(args.write_report) == "auto"
                else args.write_report.expanduser().resolve()
            )
            out_path.parent.mkdir(parents=True, exist_ok=True)
            out_path.write_text(md, encoding="utf-8")
            print(f"REPORT_WRITTEN: {out_path}")
        if args.json:
            print(json.dumps(audit, indent=2, ensure_ascii=False))
        else:
            print(md)
        return 0
    if args.command == "install-agent":
        return cmd_install_agent(interval=args.interval)
    if args.command == "uninstall-agent":
        return cmd_uninstall_agent()

    report = collect_report(
        window_minutes=args.window_minutes,
        days=args.days,
        since_effective=args.since_effective,
        allow_pre_effective=args.allow_pre_effective,
    )
    md = render_markdown(report)
    now_dt = datetime.now(TZ_SHANGHAI)
    if args.write_report is not None:
        out_path = (
            DEFAULT_REPORT_DIR / f"{now_dt.strftime('%Y-%m-%d')}-runtime-replay-audit.md"
            if str(args.write_report) == "auto"
            else args.write_report.expanduser().resolve()
        )
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(md, encoding="utf-8")
        print(f"REPORT_WRITTEN: {out_path}")
    if args.export_samples:
        since_ms = int(report["windowStartMs"])
        samples = extract_semantic_samples(since_ms)
        SAMPLES_DIR.mkdir(parents=True, exist_ok=True)
        spath = SAMPLES_DIR / f"{now_dt.strftime('%Y-%m-%d-%H%M')}-samples.md"
        smd = render_samples_markdown(report, samples)
        spath.write_text(smd, encoding="utf-8")
        print(f"SAMPLES_WRITTEN: {spath}")
        if not args.json:
            print(smd)
    if args.json:
        print(json.dumps(report, indent=2, ensure_ascii=False))
    elif not args.export_samples:
        print(md)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
