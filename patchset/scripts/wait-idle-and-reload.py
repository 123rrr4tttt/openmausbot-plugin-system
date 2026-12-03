#!/usr/bin/env python3
"""
Temporary external idle-watcher scaffold for OpenMausBot hot-update activation.

Watches the local OpenMausBot server (default http://127.0.0.1:8799) without interrupting
any running bot, room, routine, or handoff. Once ALL active atomic turns and queued
messages remain completely idle for `--quiet-streak` consecutive checks (default 4 x 5s = 20s),
sends a graceful SIGTERM ONLY to the utility server child PID so Electron's built-in
serverSupervisor respawns it (~1s) with the staged hot-update bundle (zero window close,
zero .app re-sign, permissions preserved).
"""
from __future__ import annotations

import argparse
import json
import os
import signal
import subprocess
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime
from pathlib import Path

PID_FILE = Path("/tmp/omb-idle-reload-watch.pid")
LOG_FILE = Path("/tmp/omb-idle-reload-watch.log")


def ts() -> str:
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def log(msg: str) -> None:
    line = f"[{ts()}] {msg}"
    print(line, flush=True)


def http_json(url: str, timeout: float = 3.0) -> dict | None:
    try:
        with urllib.request.urlopen(url, timeout=timeout) as resp:
            if resp.status != 200:
                return None
            return json.loads(resp.read().decode("utf-8"))
    except Exception:
        return None


def read_json(path: Path) -> dict | None:
    try:
        if not path.is_file():
            return None
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return None


def is_node_service_pid(pid: int) -> bool:
    try:
        out = subprocess.check_output(["ps", "-p", str(pid), "-o", "args="], text=True).strip()
        return "OpenMausBot Helper" in out and "NodeService" in out
    except Exception:
        return False


def collect_busy_state(port: int) -> tuple[bool, list[str]]:
    """Returns (api_ok, list_of_busy_descriptions). Empty list means completely idle."""
    freeze = http_json(f"http://127.0.0.1:{port}/api/move/freeze")
    bots_resp = http_json(f"http://127.0.0.1:{port}/api/bots")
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

    return True, busy


def already_running_target(data_dir: Path, target_release: str) -> bool:
    updates = data_dir / "local-updates"
    active = read_json(updates / "active.json")
    status = read_json(updates / "reload-status.json")
    if not isinstance(status, dict):
        return False
    if status.get("runningReleaseId") != target_release:
        return False
    if isinstance(active, dict) and active.get("serverEntrySha256"):
        return str(status.get("runningServerEntrySha256") or "").lower() == str(active["serverEntrySha256"]).lower()
    return True


def run_watcher(args: argparse.Namespace) -> int:
    data_dir = Path(args.data_dir).expanduser().resolve()
    port = args.port
    target_release = args.target_release

    PID_FILE.write_text(f"{os.getpid()}\n", encoding="utf-8")
    try:
        health0 = http_json(f"http://127.0.0.1:{port}/api/health")
        initial_pid = int(health0["pid"]) if isinstance(health0, dict) and isinstance(health0.get("pid"), int) else None
        log(
            f"Watcher started (watcher_pid={os.getpid()}, port={port}, initial_server_pid={initial_pid}, "
            f"target={target_release}, quiet_streak={args.quiet_streak}x{args.interval}s)"
        )

        if already_running_target(data_dir, target_release):
            log(f"Target release {target_release} is already active; nothing to do.")
            return 0

        if args.initial_delay > 0:
            log(f"Initial settle delay {args.initial_delay}s so initiating turn completes cleanly...")
            time.sleep(args.initial_delay)

        deadline = time.time() + args.max_wait
        quiet_streak = 0
        last_summary = ""

        while time.time() < deadline:
            if already_running_target(data_dir, target_release):
                log(f"Target release {target_release} became active externally; exiting cleanly.")
                return 0

            health = http_json(f"http://127.0.0.1:{port}/api/health")
            current_pid = int(health["pid"]) if isinstance(health, dict) and isinstance(health.get("pid"), int) else None
            if initial_pid is not None and current_pid is not None and current_pid != initial_pid:
                log(f"Server PID changed externally ({initial_pid} -> {current_pid}); exiting watcher cleanly.")
                return 0

            ok, busy = collect_busy_state(port)
            if not ok:
                quiet_streak = 0
                summary = "server unreachable; waiting..."
            elif busy:
                quiet_streak = 0
                summary = f"busy ({len(busy)}): {', '.join(busy[:10])}" + (" ..." if len(busy) > 10 else "")
            else:
                quiet_streak += 1
                summary = f"all idle ({quiet_streak}/{args.quiet_streak})"

            if summary != last_summary or quiet_streak > 0:
                log(summary)
                last_summary = summary

            if quiet_streak >= args.quiet_streak:
                active = read_json(data_dir / "local-updates" / "active.json")
                if not isinstance(active, dict) or active.get("releaseId") != target_release:
                    log(f"Staged active.json no longer matches {target_release} (got {active.get('releaseId') if isinstance(active, dict) else None}); aborting restart.")
                    return 0

                if current_pid is None or not is_node_service_pid(current_pid):
                    log(f"Refusing to signal pid={current_pid}: failed OpenMausBot NodeService verification.")
                    return 1

                log(f"All turns idle for {args.quiet_streak * args.interval}s. Sending graceful SIGTERM to server pid={current_pid}...")
                os.kill(current_pid, signal.SIGTERM)

                # Wait up to 35s for serverSupervisor to respawn a fresh server PID.
                respawn_deadline = time.time() + 35
                while time.time() < respawn_deadline:
                    time.sleep(1.0)
                    h2 = http_json(f"http://127.0.0.1:{port}/api/health", timeout=2.0)
                    new_pid = int(h2["pid"]) if isinstance(h2, dict) and isinstance(h2.get("pid"), int) else None
                    if new_pid is not None and new_pid != current_pid:
                        st = read_json(data_dir / "local-updates" / "reload-status.json")
                        running_rel = st.get("runningReleaseId") if isinstance(st, dict) else None
                        log(f"SUCCESS: server respawned seamlessly ({current_pid} -> {new_pid}), runningReleaseId={running_rel}")
                        return 0

                log("WARNING: server did not respawn within 35s after SIGTERM; please check OpenMausBot.")
                return 1

            time.sleep(args.interval)

        log(f"Max wait ceiling ({args.max_wait}s) reached while threads remained busy; exiting without restart.")
        return 0
    finally:
        try:
            if PID_FILE.is_file() and PID_FILE.read_text(encoding="utf-8").strip() == str(os.getpid()):
                PID_FILE.unlink()
        except OSError:
            pass


def main() -> int:
    parser = argparse.ArgumentParser(description="Watch OpenMausBot until idle and respawn server child for hot-update.")
    parser.add_argument("--port", type=int, default=8799)
    parser.add_argument("--target-release", default="v0.1.181-hotupdate-026")
    parser.add_argument("--data-dir", default=str(Path.home() / ".openmausbot"))
    parser.add_argument("--interval", type=int, default=5)
    parser.add_argument("--quiet-streak", type=int, default=4)
    parser.add_argument("--initial-delay", type=int, default=15)
    parser.add_argument("--max-wait", type=int, default=14400)
    parser.add_argument("--daemonize", action="store_true")
    args = parser.parse_args()

    if args.daemonize:
        # Stop any previous watcher cleanly first.
        if PID_FILE.is_file():
            try:
                old_pid = int(PID_FILE.read_text(encoding="utf-8").strip())
                if old_pid != os.getpid():
                    os.kill(old_pid, signal.SIGTERM)
                    time.sleep(0.3)
            except Exception:
                pass
        LOG_FILE.parent.mkdir(parents=True, exist_ok=True)
        with LOG_FILE.open("a", encoding="utf-8") as lf:
            cmd = [
                sys.executable,
                str(Path(__file__).resolve()),
                "--port", str(args.port),
                "--target-release", args.target_release,
                "--data-dir", args.data_dir,
                "--interval", str(args.interval),
                "--quiet-streak", str(args.quiet_streak),
                "--initial-delay", str(args.initial_delay),
                "--max-wait", str(args.max_wait),
            ]
            proc = subprocess.Popen(
                cmd,
                stdin=subprocess.DEVNULL,
                stdout=lf,
                stderr=lf,
                start_new_session=True,
                close_fds=True,
            )
            print(f"SPAWNED_PID={proc.pid}")
            print(f"LOG_FILE={LOG_FILE}")
            print(f"PID_FILE={PID_FILE}")
        return 0

    return run_watcher(args)


if __name__ == "__main__":
    sys.exit(main())
