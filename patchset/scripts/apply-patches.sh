#!/usr/bin/env bash
set -euo pipefail

# Apply tracked OpenMausBot patches from manifest.json onto a clean isolated source checkout.
# Usage:
#   ./scripts/apply-patches.sh <target-source-dir> [--include-ready] [--check-only]

if [[ $# -lt 1 ]]; then
  echo "Usage: $0 <target-source-dir> [--include-ready] [--check-only]" >&2
  exit 2
fi

TARGET_DIR="$1"
shift

INCLUDE_READY=0
CHECK_ONLY=0
for arg in "$@"; do
  case "$arg" in
    --include-ready) INCLUDE_READY=1 ;;
    --check-only) CHECK_ONLY=1 ;;
    *) echo "Unknown option: $arg" >&2; exit 2 ;;
  esac
done

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT_DIR="$(cd "$SCRIPT_DIR/.." && pwd)"
MANIFEST="$ROOT_DIR/manifest.json"

if [[ ! -d "$TARGET_DIR/.git" ]]; then
  echo "Error: $TARGET_DIR is not a git repository." >&2
  exit 1
fi

if [[ -n "$(git -C "$TARGET_DIR" status --porcelain)" ]]; then
  echo "Error: $TARGET_DIR working tree is dirty. Use a clean checkout or branch." >&2
  exit 1
fi

node - "$MANIFEST" "$ROOT_DIR" "$TARGET_DIR" "$INCLUDE_READY" "$CHECK_ONLY" <<'EOF'
const fs = require("node:fs");
const path = require("node:path");
const { execFileSync } = require("node:child_process");

const [manifestPath, rootDir, targetDir, includeReadyRaw, checkOnlyRaw] = process.argv.slice(2);
const includeReady = includeReadyRaw === "1";
const checkOnly = checkOnlyRaw === "1";

const manifest = JSON.parse(fs.readFileSync(manifestPath, "utf8"));
const allowedStatuses = new Set(includeReady ? ["applied", "ready"] : ["applied"]);

const selected = manifest.patches.filter((p) => allowedStatuses.has(p.status));
if (selected.length === 0) {
  console.log("No matching patches to apply.");
  process.exit(0);
}

for (const entry of selected) {
  console.log(`==> [${entry.id}] ${entry.title} (${entry.status})`);
  for (const rel of entry.files) {
    const abs = path.join(rootDir, rel);
    if (!fs.existsSync(abs)) {
      throw new Error(`Missing patch file: ${abs}`);
    }
    execFileSync("git", ["-C", targetDir, "apply", "--check", abs], { stdio: "inherit" });
    if (!checkOnly) {
      execFileSync("git", ["-C", targetDir, "apply", abs], { stdio: "inherit" });
      console.log(`    applied ${rel}`);
    } else {
      console.log(`    check passed ${rel}`);
    }
  }
}
console.log(checkOnly ? "All selected patches passed dry-run check." : "All selected patches applied cleanly.");
EOF
