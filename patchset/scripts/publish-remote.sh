#!/usr/bin/env bash
set -euo pipefail

# Publish lightweight OpenMausBot plugin/patch authoritative sources to the private GitHub repo
# and distribute the verified hot-update bundle via GitHub Releases (+ SHA256SUMS + latest-manifest.json).
#
# Usage:
#   ./scripts/publish-remote.sh [--release-id <id>] [--source-only] [--force-release] [--dry-run]

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PATCHES_ROOT="${OMB_PATCHES_ROOT:-$(cd "$SCRIPT_DIR/.." && pwd)}"
BOT_ROOT="$(cd "$PATCHES_ROOT/.." && pwd)"
DATA_DIR="${OMB_DATA_DIR:-$HOME/.openmausbot}"
PLUGINS_ROOT="${OMB_PLUGINS_ROOT:-$HOME/Desktop/科学/项目/05-案例、原型与验证/openmausbot-plugins}"
REMOTE_REPO="${OMB_REMOTE_REPO:-123rrr4tttt/openmausbot-plugin-system}"
SYNC_DIR="${OMB_REMOTE_SYNC_DIR:-$DATA_DIR/remote-sync/openmausbot-plugin-system}"
LOCK_DIR="$DATA_DIR/local-updates/remote-publish.lock"
SCANNER="$SCRIPT_DIR/secret-scan.py"

RELEASE_ID=""
SOURCE_ONLY=0
FORCE_RELEASE=0
DRY_RUN=0

while [[ $# -gt 0 ]]; do
  case "$1" in
    --release-id)
      RELEASE_ID="${2:-}"
      shift 2
      ;;
    --source-only)
      SOURCE_ONLY=1
      shift
      ;;
    --force-release)
      FORCE_RELEASE=1
      shift
      ;;
    --dry-run)
      DRY_RUN=1
      shift
      ;;
    --repo)
      REMOTE_REPO="${2:-}"
      shift 2
      ;;
    -h|--help)
      sed -n '1,12p' "$0"
      exit 0
      ;;
    *)
      if [[ -z "$RELEASE_ID" ]]; then
        RELEASE_ID="$1"
        shift
      else
        echo "Error: Unknown argument: $1" >&2
        exit 2
      fi
      ;;
  esac
done

export PATH="/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin:/usr/sbin:/sbin:${PATH:-}"

for cmd in gh git python3 rsync tar shasum; do
  if ! command -v "$cmd" >/dev/null 2>&1; then
    echo "Error: Required command not found: $cmd" >&2
    exit 1
  fi
done

mkdir -p "$(dirname "$LOCK_DIR")" "$(dirname "$SYNC_DIR")"

# Atomic lock with stale-PID recovery
acquire_lock() {
  if mkdir "$LOCK_DIR" 2>/dev/null; then
    echo "$$" > "$LOCK_DIR/pid"
    return 0
  fi
  if [[ -f "$LOCK_DIR/pid" ]]; then
    local old_pid
    old_pid="$(cat "$LOCK_DIR/pid" 2>/dev/null || true)"
    if [[ -n "$old_pid" ]] && ! kill -0 "$old_pid" 2>/dev/null; then
      rm -rf "$LOCK_DIR"
      if mkdir "$LOCK_DIR" 2>/dev/null; then
        echo "$$" > "$LOCK_DIR/pid"
        return 0
      fi
    fi
  fi
  echo "Error: Another publish-remote.sh process is running (lock: $LOCK_DIR)" >&2
  exit 1
}

TMP_STAGE=""
cleanup() {
  [[ -n "$TMP_STAGE" && -d "$TMP_STAGE" ]] && rm -rf "$TMP_STAGE"
  rm -rf "$LOCK_DIR" 2>/dev/null || true
}
acquire_lock
trap cleanup EXIT

# Resolve release ID from active.json if not explicitly specified
if [[ "$SOURCE_ONLY" -eq 0 && -z "$RELEASE_ID" ]]; then
  if [[ -f "$DATA_DIR/local-updates/active.json" ]]; then
    RELEASE_ID="$(python3 - "$DATA_DIR/local-updates/active.json" <<'PY'
import json, sys
data = json.load(open(sys.argv[1], encoding="utf-8"))
print(str(data.get("releaseId") or "").strip())
PY
)"
  fi
fi

# Locate bundle directory
BUNDLE_DIR=""
if [[ "$SOURCE_ONLY" -eq 0 && -n "$RELEASE_ID" ]]; then
  if [[ -d "$PATCHES_ROOT/updates/$RELEASE_ID" && -f "$PATCHES_ROOT/updates/$RELEASE_ID/update-manifest.json" ]]; then
    BUNDLE_DIR="$PATCHES_ROOT/updates/$RELEASE_ID"
  elif [[ -d "$DATA_DIR/local-updates/bundles/$RELEASE_ID" && -f "$DATA_DIR/local-updates/bundles/$RELEASE_ID/update-manifest.json" ]]; then
    BUNDLE_DIR="$DATA_DIR/local-updates/bundles/$RELEASE_ID"
  else
    echo "Error: Verified bundle for release '$RELEASE_ID' not found in updates/ or local-updates/bundles/." >&2
    exit 1
  fi
fi

echo "============================================================"
echo "OpenMausBot Plugin System Remote Publisher"
echo "  Remote Repo  : $REMOTE_REPO"
echo "  Sync Dir     : $SYNC_DIR"
echo "  Release ID   : ${RELEASE_ID:-<source-only>}"
echo "  Bundle Dir   : ${BUNDLE_DIR:-<none>}"
echo "  Dry Run      : $DRY_RUN"
echo "============================================================"

# Verify remote repository exists (public publishing explicitly approved by user; secret-scan gate stays enforced)
IS_PRIVATE="$(gh repo view "$REMOTE_REPO" --json isPrivate --jq '.isPrivate' 2>/dev/null || echo "MISSING")"
if [[ "$IS_PRIVATE" == "MISSING" ]]; then
  echo "Error: Remote repository $REMOTE_REPO does not exist." >&2
  exit 1
fi
if [[ "$IS_PRIVATE" != "true" ]]; then
  echo "Note: Publishing to public repository $REMOTE_REPO (isPrivate=$IS_PRIVATE); secret-scan gate remains active."
fi

# Ensure local sync checkout exists and is up-to-date
if [[ ! -d "$SYNC_DIR/.git" ]]; then
  rm -rf "$SYNC_DIR"
  gh repo clone "$REMOTE_REPO" "$SYNC_DIR" -- --depth 1 2>/dev/null || {
    mkdir -p "$SYNC_DIR"
    git -C "$SYNC_DIR" init -b main
    git -C "$SYNC_DIR" remote add origin "https://github.com/${REMOTE_REPO}.git"
  }
else
  git -C "$SYNC_DIR" fetch origin main --depth 1 2>/dev/null || true
  if git -C "$SYNC_DIR" rev-parse --verify origin/main >/dev/null 2>&1; then
    git -C "$SYNC_DIR" checkout -B main origin/main >/dev/null 2>&1 || true
  fi
fi

mkdir -p "$SYNC_DIR/patchset" "$SYNC_DIR/plugins-suite" "$SYNC_DIR/scripts"

echo "==> [1/5] Syncing lightweight patchset authoritative sources..."
rsync -a --delete \
  --include='/README.md' \
  --include='/manifest.json' \
  --include='/patch-intents.json' \
  --include='/patches/***' \
  --include='/scripts/***' \
  --include='/docs/***' \
  --include='/records/***' \
  --exclude='.DS_Store' \
  --exclude='__pycache__/' \
  --exclude='*.pyc' \
  --exclude='*' \
  "$PATCHES_ROOT/" "$SYNC_DIR/patchset/"

if [[ -f "$BOT_ROOT/PATCHSET_LEDGER.md" ]]; then
  cp "$BOT_ROOT/PATCHSET_LEDGER.md" "$SYNC_DIR/patchset/PATCHSET_LEDGER.md"
fi

if [[ -d "$PLUGINS_ROOT" ]]; then
  echo "==> [2/5] Syncing lightweight functorial plugins-suite authoritative sources..."
  rsync -a --delete \
    --exclude='openmausbot-src/' \
    --exclude='node_modules/' \
    --exclude='.git/' \
    --exclude='.pytest_cache/' \
    --exclude='__pycache__/' \
    --exclude='*.pyc' \
    --exclude='.DS_Store' \
    --exclude='context-sheaf-store.json' \
    "$PLUGINS_ROOT/" "$SYNC_DIR/plugins-suite/"
else
  echo "==> [2/5] Skipping plugins-suite sync (directory not found at $PLUGINS_ROOT)."
fi

# Mirror top-level operational scripts for direct access on other devices
for s in publish-remote.sh pull-and-apply.sh install-from-remote.sh secret-scan.py apply-local-update.py; do
  if [[ -f "$PATCHES_ROOT/scripts/$s" ]]; then
    cp "$PATCHES_ROOT/scripts/$s" "$SYNC_DIR/scripts/$s"
    chmod 755 "$SYNC_DIR/scripts/$s"
  fi
done

# Package hot-update bundle & verify SHA256 if publishing a release
TARBALL=""
SHA_FILE=""
LATEST_MANIFEST=""
BUNDLE_SHA256=""
if [[ -n "$BUNDLE_DIR" ]]; then
  echo "==> [3/5] Verifying & packaging hot-update bundle ($RELEASE_ID)..."
  TMP_STAGE="$(mktemp -d /tmp/omb-remote-publish.XXXXXX)"
  BUNDLE_NAME="${RELEASE_ID}.tar.gz"
  TARBALL="$TMP_STAGE/$BUNDLE_NAME"
  SHA_FILE="$TMP_STAGE/SHA256SUMS"
  LATEST_MANIFEST="$TMP_STAGE/latest-manifest.json"

  # Verify bundle internal integrity before packaging
  python3 - "$BUNDLE_DIR" <<'PY'
import hashlib, json, sys
from pathlib import Path

bdir = Path(sys.argv[1])
manifest = json.loads((bdir / "update-manifest.json").read_text(encoding="utf-8"))
def sha(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()

ui_sha = sha(bdir / "ui" / "index.html")
srv_sha = sha(bdir / "server" / "index.js")
if manifest.get("uiIndexSha256") and ui_sha.lower() != manifest["uiIndexSha256"].lower():
    raise SystemExit("ui/index.html SHA-256 mismatch!")
if manifest.get("serverEntrySha256") and srv_sha.lower() != manifest["serverEntrySha256"].lower():
    raise SystemExit("server/index.js SHA-256 mismatch!")
srv_map = manifest.get("serverFilesSha256") or {}
for rel, exp in srv_map.items():
    got = sha(bdir / "server" / rel)
    if got.lower() != exp.lower():
        raise SystemExit(f"server/{rel} SHA-256 mismatch!")
skills_dir = bdir / "skills"
skills_map = manifest.get("skillsFilesSha256")
if skills_dir.is_dir() or isinstance(skills_map, dict):
    if not skills_dir.is_dir() or not isinstance(skills_map, dict) or not skills_map:
        raise SystemExit("skills overlay requires both skills/ directory and non-empty skillsFilesSha256!")
    actual_skills = {}
    for fp in sorted(skills_dir.rglob("*")):
        if fp.name == ".DS_Store" or fp.name.startswith("._"):
            continue
        if fp.is_symlink():
            raise SystemExit(f"Refusing symlink in skills overlay: {fp}")
        if fp.is_file():
            actual_skills[fp.relative_to(skills_dir).as_posix()] = sha(fp)
    if len(actual_skills) != len(skills_map):
        raise SystemExit("skillsFilesSha256 count mismatch!")
    for rel, exp in skills_map.items():
        if actual_skills.get(rel, "").lower() != str(exp).lower():
            raise SystemExit(f"skills/{rel} SHA-256 mismatch!")
print(f"    OK bundle integrity verified: {manifest.get('releaseId')} (server files={len(srv_map)}, skills files={len(skills_map or {})})")
PY

  TAR_ENTRIES=(ui server update-manifest.json)
  if [[ -d "$BUNDLE_DIR/skills" ]]; then
    TAR_ENTRIES=(ui server skills update-manifest.json)
  fi
  COPYFILE_DISABLE=1 tar -czf "$TARBALL" -C "$BUNDLE_DIR" "${TAR_ENTRIES[@]}"
  BUNDLE_SHA256="$(shasum -a 256 "$TARBALL" | awk '{print $1}')"
  BUNDLE_BYTES="$(stat -f%z "$TARBALL" 2>/dev/null || stat -c%s "$TARBALL")"
  (cd "$TMP_STAGE" && shasum -a 256 "$BUNDLE_NAME" > "$SHA_FILE")

  python3 - "$BUNDLE_DIR/update-manifest.json" "$LATEST_MANIFEST" "$SYNC_DIR/release-index.json" \
    "$REMOTE_REPO" "$RELEASE_ID" "$BUNDLE_NAME" "$BUNDLE_SHA256" "$BUNDLE_BYTES" <<'PY'
import json, sys
from datetime import datetime, timezone
from pathlib import Path

um = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
out_latest = Path(sys.argv[2])
out_index = Path(sys.argv[3])
repo, tag, asset_name, asset_sha, asset_bytes = sys.argv[4:9]

payload = {
    "schemaVersion": 1,
    "repo": repo,
    "tag": tag,
    "releaseId": um.get("releaseId", tag),
    "baseVersion": um.get("baseVersion", ""),
    "baseCommit": um.get("baseCommit", ""),
    "patchLevel": um.get("patchLevel", 0),
    "patches": um.get("patches", []),
    "uiIndexSha256": um.get("uiIndexSha256", ""),
    "serverEntrySha256": um.get("serverEntrySha256", ""),
    "bundleAsset": asset_name,
    "bundleSha256": asset_sha,
    "bundleBytes": int(asset_bytes),
    "builtAt": um.get("builtAt", ""),
    "publishedAt": datetime.now(timezone.utc).isoformat(),
}
out_latest.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
out_index.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
PY
  echo "    Packaged: $BUNDLE_NAME ($(awk -v b="$BUNDLE_BYTES" 'BEGIN{printf "%.2f MB", b/1048576}'), sha256=${BUNDLE_SHA256:0:16}...)"
else
  echo "==> [3/5] Source-only mode; skipping hot-update bundle packaging."
fi

echo "==> [4/5] Running pre-push secret & bloat scan gate..."
python3 "$SCANNER" "$SYNC_DIR" --max-mb 10

if [[ "$DRY_RUN" -eq 1 ]]; then
  echo "==> [5/5] Dry run complete. Git status in $SYNC_DIR:"
  git -C "$SYNC_DIR" status -sb
  exit 0
fi

echo "==> [5/5] Pushing authoritative source & publishing GitHub Release..."
git -C "$SYNC_DIR" config user.name "OpenMausBot Release Sync"
git -C "$SYNC_DIR" config user.email "release-sync@openmausbot.local"
git -C "$SYNC_DIR" add -A
if ! git -C "$SYNC_DIR" diff --cached --quiet; then
  COMMIT_MSG="sync: ${RELEASE_ID:-sources} ($(date -u +%Y-%m-%dT%H:%M:%SZ))"
  git -C "$SYNC_DIR" commit -q -m "$COMMIT_MSG"
  git -C "$SYNC_DIR" push -u origin main
  echo "    Git pushed: $(git -C "$SYNC_DIR" rev-parse --short HEAD)"
else
  echo "    Git already up to date; no source changes to push."
fi

if [[ -n "$BUNDLE_DIR" ]]; then
  NEED_UPLOAD=1
  if gh release view "$RELEASE_ID" --repo "$REMOTE_REPO" >/dev/null 2>&1; then
    if [[ "$FORCE_RELEASE" -eq 0 ]]; then
      REMOTE_SHA="$(gh release download "$RELEASE_ID" --repo "$REMOTE_REPO" -p "SHA256SUMS" -O - 2>/dev/null | awk '{print $1}' | head -n 1 || true)"
      if [[ -n "$REMOTE_SHA" && "$REMOTE_SHA" == "$BUNDLE_SHA256" ]]; then
        echo "    GitHub Release '$RELEASE_ID' already exists with matching SHA256; skipping upload."
        NEED_UPLOAD=0
      fi
    fi
    if [[ "$NEED_UPLOAD" -eq 1 ]]; then
      echo "    Updating existing GitHub Release '$RELEASE_ID'..."
      gh release upload "$RELEASE_ID" "$TARBALL" "$SHA_FILE" "$LATEST_MANIFEST" --repo "$REMOTE_REPO" --clobber
      gh release edit "$RELEASE_ID" --repo "$REMOTE_REPO" --latest >/dev/null 2>&1 || true
    fi
  else
    NOTES="$(python3 - "$LATEST_MANIFEST" <<'PY'
import json, sys
m = json.load(open(sys.argv[1], encoding="utf-8"))
patches = ", ".join(m.get("patches") or [])
print(
    f"Verified OpenMausBot hot-update bundle `{m['releaseId']}`.\n\n"
    f"- Base version: `v{m.get('baseVersion', '')}`\n"
    f"- Patch level: `{m.get('patchLevel', 0)}`\n"
    f"- Included patches: `{patches}`\n"
    f"- Bundle SHA-256: `{m.get('bundleSha256', '')}`\n"
    f"- Server entry SHA-256: `{m.get('serverEntrySha256', '')}`\n"
)
PY
)"
    gh release create "$RELEASE_ID" "$TARBALL" "$SHA_FILE" "$LATEST_MANIFEST" \
      --repo "$REMOTE_REPO" \
      --title "$RELEASE_ID" \
      --notes "$NOTES" \
      --latest
  fi
  echo "    Release URL: https://github.com/${REMOTE_REPO}/releases/tag/${RELEASE_ID}"
fi

echo "==> Done."
