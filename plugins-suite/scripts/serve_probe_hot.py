#!/usr/bin/env python3
"""Launch the OpenMausBot Probe live hot-reload HTTP + SSE daemon (`127.0.0.1:17790`).

Usage:
  python3 scripts/serve_probe_hot.py
  python3 scripts/serve_probe_hot.py --port 17790 --read-only
  python3 scripts/serve_probe_hot.py --no-auto-bundle
"""
from __future__ import annotations

import argparse
from pathlib import Path
import signal
import sys
import threading
from types import FrameType
from typing import Optional

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from omb_plugins.probe.daemon import (  # noqa: E402
    DEFAULT_POLL_INTERVAL,
    DEFAULT_PROBE_DAEMON_PORT,
    ProbeDaemonServer,
)


def build_arg_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Serve Probe Topological Studio with real-time SSE hot-reload on 127.0.0.1:17790.",
    )
    parser.add_argument(
        "--host",
        default="127.0.0.1",
        help="Loopback bind host (default: 127.0.0.1).",
    )
    parser.add_argument(
        "--port",
        type=int,
        default=DEFAULT_PROBE_DAEMON_PORT,
        help=f"HTTP listen port (default: {DEFAULT_PROBE_DAEMON_PORT}; pass 0 for random port).",
    )
    parser.add_argument(
        "--read-only",
        action="store_true",
        help="Enforce read-only mode (decline POST /api/probe/progress with HTTP 403).",
    )
    parser.add_argument(
        "--no-auto-bundle",
        action="store_true",
        help="Disable automatic refresh of ui-suite/live-data.json and Probe-Topological-Studio.html.",
    )
    parser.add_argument(
        "--poll-interval",
        type=float,
        default=DEFAULT_POLL_INTERVAL,
        help=f"Watcher polling interval in seconds (default: {DEFAULT_POLL_INTERVAL}).",
    )
    parser.add_argument(
        "--ui-suite-dir",
        type=Path,
        default=None,
        help="Optional override path for the ui-suite directory.",
    )
    return parser


def main(argv: Optional[list[str]] = None) -> int:
    args = build_arg_parser().parse_args(argv)
    auto_bundle = not bool(args.no_auto_bundle)

    server = ProbeDaemonServer(
        host=args.host,
        port=args.port,
        read_only=bool(args.read_only),
        ui_suite_dir=args.ui_suite_dir,
        poll_interval=args.poll_interval,
        auto_bundle=auto_bundle,
    )

    def _handle_signal(_signum: int, _frame: Optional[FrameType]) -> None:
        threading.Thread(target=server.shutdown, daemon=True).start()

    signal.signal(signal.SIGINT, _handle_signal)
    signal.signal(signal.SIGTERM, _handle_signal)

    mode = "read-only" if server.read_only else "read-write"
    bundle_label = "auto-bundle=on" if server.auto_bundle else "auto-bundle=off"
    print(
        f"[probe-hot-daemon] listening on {server.base_url} ({mode}, {bundle_label}, "
        f"poll={server.poll_interval:.2f}s)\n"
        f"  Studio UI : {server.base_url}/studio\n"
        f"  SSE Stream: {server.base_url}/api/probe/events",
        flush=True,
    )
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.shutdown()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
