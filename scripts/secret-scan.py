#!/usr/bin/env python3
"""
Pre-push security, secret, PII, and bloat gate for OpenMausBot plugin-system remote sync.
Exits 0 only when the staged repository passes all checks; exits 1 on any violation.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
from pathlib import Path

FORBIDDEN_DIRS = {
    "official",
    "releases",
    "updates",
    "openmausbot-src",
    "node_modules",
    ".pytest_cache",
    "__pycache__",
}

FORBIDDEN_FILENAMES = {
    ".env",
    ".env.local",
    ".env.production",
    "config.json",
    "bots.json",
    "routines.json",
    "app-triggers.json",
    "auth.json",
    "credentials.json",
    "id_rsa",
    "id_ed25519",
    "id_ecdsa",
    "context-sheaf-store.json",
}

FORBIDDEN_EXTS = {
    ".pem",
    ".key",
    ".p12",
    ".pfx",
    ".dmg",
    ".pkg",
    ".sqlite",
    ".sqlite3",
    ".db",
    ".jsonl",
}

TEXT_CHECK_MAX_BYTES = 2 * 1024 * 1024

SECRET_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    ("github_pat", re.compile(r"\b(?:ghp|gho|ghu|ghs|ghr)_[A-Za-z0-9]{20,}\b")),
    ("github_fine_pat", re.compile(r"\bgithub_pat_[A-Za-z0-9_]{20,}\b")),
    ("openai_key", re.compile(r"\bsk-(?:proj-)?[A-Za-z0-9_-]{32,}\b")),
    ("anthropic_key", re.compile(r"\bsk-ant-[A-Za-z0-9_-]{20,}\b")),
    ("aws_access_key", re.compile(r"\bAKIA[0-9A-Z]{16}\b")),
    ("google_api_key", re.compile(r"\bAIza[0-9A-Za-z_-]{35}\b")),
    ("slack_token", re.compile(r"\bxox[baprs]-[0-9A-Za-z-]{10,}\b")),
    ("private_key_block", re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH |DSA |PGP )?PRIVATE KEY-----")),
    ("telegram_bot_token", re.compile(r"\b\d{8,10}:AA[A-Za-z0-9_-]{33}\b")),
    ("bearer_literal", re.compile(r"Authorization:\s*Bearer\s+[A-Za-z0-9._-]{28,}")),
]

ALLOWLIST_MARKER = "secret-scan:allow"
SYNTHETIC_FIXTURE_MARKERS = (
    "abcdefghijklmnopqrstuvwxyz0123456789",
    "ABCDEFGHIJKLMNOPQRSTUVWXYZ1234567890",
)


def is_binary_chunk(chunk: bytes) -> bool:
    return b"\x00" in chunk


def scan_root(root: Path, max_mb: float) -> dict:
    max_bytes = int(max_mb * 1024 * 1024)
    violations: list[dict] = []
    files_scanned = 0
    total_bytes = 0

    for dirpath, dirnames, filenames in os.walk(root):
        rel_dir = Path(dirpath).relative_to(root)
        if ".git" in dirnames:
            dirnames.remove(".git")

        for d in list(dirnames):
            if d in FORBIDDEN_DIRS:
                violations.append({
                    "type": "forbidden_dir",
                    "path": str((rel_dir / d).as_posix()),
                    "detail": f"Directory {d!r} must never be committed to Git.",
                })
                dirnames.remove(d)

        for fname in filenames:
            fpath = Path(dirpath) / fname
            rel_path = fpath.relative_to(root).as_posix()
            if fname == ".DS_Store":
                violations.append({
                    "type": "junk_file",
                    "path": rel_path,
                    "detail": ".DS_Store should be excluded.",
                })
                continue

            if fname in FORBIDDEN_FILENAMES or fname.startswith(".env."):
                violations.append({
                    "type": "forbidden_filename",
                    "path": rel_path,
                    "detail": f"Sensitive/runtime filename {fname!r} is forbidden.",
                })
                continue

            if fpath.suffix.lower() in FORBIDDEN_EXTS:
                violations.append({
                    "type": "forbidden_extension",
                    "path": rel_path,
                    "detail": f"Extension {fpath.suffix!r} is forbidden in Git.",
                })
                continue

            if fpath.is_symlink():
                continue

            try:
                size = fpath.stat().st_size
            except OSError as exc:
                violations.append({"type": "stat_error", "path": rel_path, "detail": str(exc)})
                continue

            files_scanned += 1
            total_bytes += size

            if size > max_bytes:
                violations.append({
                    "type": "file_too_large",
                    "path": rel_path,
                    "detail": f"{size / (1024 * 1024):.2f} MB exceeds limit {max_mb:.1f} MB.",
                })
                continue

            if size == 0 or size > TEXT_CHECK_MAX_BYTES:
                continue

            try:
                raw = fpath.read_bytes()
            except OSError as exc:
                violations.append({"type": "read_error", "path": rel_path, "detail": str(exc)})
                continue

            if is_binary_chunk(raw[:4096]):
                continue

            text = raw.decode("utf-8", errors="ignore")
            for lineno, line in enumerate(text.splitlines(), start=1):
                if ALLOWLIST_MARKER in line or any(m in line for m in SYNTHETIC_FIXTURE_MARKERS):
                    continue
                for rule_name, pattern in SECRET_PATTERNS:
                    if pattern.search(line):
                        violations.append({
                            "type": "secret_pattern",
                            "rule": rule_name,
                            "path": rel_path,
                            "line": lineno,
                            "detail": f"Matched secret rule {rule_name!r} at line {lineno}.",
                        })

    return {
        "root": str(root),
        "filesScanned": files_scanned,
        "totalBytes": total_bytes,
        "totalMB": round(total_bytes / (1024 * 1024), 2),
        "maxFileMB": max_mb,
        "passed": len(violations) == 0,
        "violationCount": len(violations),
        "violations": violations,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Pre-push secret & bloat scanner.")
    parser.add_argument("target", type=Path, help="Directory to scan.")
    parser.add_argument("--max-mb", type=float, default=10.0, help="Max allowed single file size in MB.")
    parser.add_argument("--json", action="store_true", help="Output JSON report.")
    args = parser.parse_args()

    target = args.target.expanduser().resolve()
    if not target.is_dir():
        print(f"Error: target directory not found: {target}", file=sys.stderr)
        return 2

    report = scan_root(target, args.max_mb)
    if args.json:
        print(json.dumps(report, indent=2, ensure_ascii=False))
    else:
        status = "PASS" if report["passed"] else "FAIL"
        print(
            f"[secret-scan] {status}: scanned {report['filesScanned']} files "
            f"({report['totalMB']} MB), violations={report['violationCount']}"
        )
        for v in report["violations"][:30]:
            loc = f"{v['path']}:{v['line']}" if "line" in v else v["path"]
            print(f"  - [{v['type']}] {loc} — {v['detail']}", file=sys.stderr)
        if report["violationCount"] > 30:
            print(f"  ... and {report['violationCount'] - 30} more violations", file=sys.stderr)

    return 0 if report["passed"] else 1


if __name__ == "__main__":
    sys.exit(main())
