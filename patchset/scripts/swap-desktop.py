#!/usr/bin/env python3
"""Swap a tested build with the installed app, but never while it uses this path."""
import ctypes
import json
import os
import plistlib
from pathlib import Path
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
APP = Path("/Applications/OpenMausBot.app")
OFFICIAL = HERE / "OpenMausBot-0.1.181-official.app"
PATCHED = HERE / "OpenMausBot-0.1.181-gemini.app"
READY = HERE / "verified-candidate.json"
TEAM_REQ = ('identifier "com.openmausbot.app" and anchor apple generic'
            ' and certificate 1[field.1.2.840.113635.100.6.2.6] exists'
            ' and certificate leaf[field.1.2.840.113635.100.6.1.13] exists'
            ' and certificate leaf[subject.OU] = "993D98NH4J"')
BASE = "0.1.181"

def run(*args):
    return subprocess.run(args, check=True, text=True, capture_output=True)

def verify(path, *, official):
    if path.is_symlink() or not path.is_dir():
        raise ValueError(f"未找到有效应用：{path}")
    with (path / "Contents/Info.plist").open("rb") as f:
        info = plistlib.load(f)
    if (info["CFBundleIdentifier"], info["CFBundleShortVersionString"]) != ("com.openmausbot.app", BASE):
        raise ValueError(f"目标不是 OpenMausBot {BASE}，未更换：{path}")
    run("/usr/bin/codesign", "--verify", "--deep", "--strict", str(path))
    if official:
        run("/usr/bin/codesign", "--verify", "--strict", "-R", "=" + TEAM_REQ, str(path))
    detail = run("/usr/bin/codesign", "--display", "--verbose=4", str(path)).stderr.splitlines()
    if official:
        if "TeamIdentifier=993D98NH4J" not in detail:
            raise ValueError("未能确认原开发者签名。")
    else:
        digest = next((x.split("=", 1)[1] for x in detail if x.startswith("CDHash=")), None)
        expected = json.loads(READY.read_text())["cdhash"]
        if not digest or digest != expected or "Signature=adhoc" not in detail:
            raise ValueError("临时版不符合已验收的签名，未更换。")

def require_quit():
    prefix = str(APP) + "/"
    running = [s for s in run("/bin/ps", "-axo", "comm=").stdout.splitlines()
               if s.strip().startswith(prefix)]
    if running:
        raise ValueError("OpenMausBot 仍在运行。请用 ⌘Q 完全退出，再双击这个文件。")

def swap(mode):
    if mode not in {"install", "restore"}:
        raise ValueError("未知操作。")
    require_quit()
    installing = mode == "install"
    verify(OFFICIAL, official=True)
    verify(APP, official=installing)
    source = PATCHED if installing else OFFICIAL
    verify(source, official=not installing)
    staging = Path(tempfile.mkdtemp(prefix=".openmausbot-swap-", dir=str(APP.parent)))
    copied = staging / APP.name
    run("/bin/cp", "-cR", str(source), str(copied))
    verify(copied, official=not installing)
    require_quit()
    libc = ctypes.CDLL(None, use_errno=True)
    atomic_swap = libc.renamex_np
    atomic_swap.argtypes = (ctypes.c_char_p, ctypes.c_char_p, ctypes.c_uint)
    atomic_swap.restype = ctypes.c_int
    def exchange():
        if atomic_swap(os.fsencode(copied), os.fsencode(APP), 0x00000002) != 0:
            e = ctypes.get_errno()
            raise OSError(e, os.strerror(e))
    exchange()
    try:
        verify(APP, official=not installing)
    except Exception:
        exchange()
        raise
    print(f"已{'安装 Gemini 修复临时版' if installing else '恢复签名正式版'}。原应用保留在：{copied}")
    if not installing:
        run("/usr/bin/open", "-a", str(APP))
        print("已打开正式版；可在应用内按正常方式检查更新。")

if __name__ == "__main__":
    try:
        if len(sys.argv) != 2:
            raise ValueError("请从同目录的安装或恢复入口启动。")
        swap(sys.argv[1])
    except (OSError, ValueError, KeyError, subprocess.CalledProcessError) as e:
        detail = e.stderr.strip() if isinstance(e, subprocess.CalledProcessError) and e.stderr else str(e)
        print(f"操作未完成：{detail}", file=sys.stderr)
        sys.exit(1)
