#!/usr/bin/env bash
set -euo pipefail

# Fast cross-device pull & incremental chase-update script for OpenMausBot hot-update bundles.
# Compatible with any macOS $HOME username (never hardcodes /Users/wangyiliang).
#
# Usage:
#   ./scripts/pull-and-apply.sh [options]
#
# Options:
#   --repo <owner/repo>       GitHub repo (default: 123rrr4tttt/openmausbot-plugin-system)
#   --data-dir <path>         OpenMausBot data dir (default: $HOME/.openmausbot)
#   --tag <tag|latest>        Release tag to fetch (default: latest)
#   --drain-reload            Trigger atomic-turn drain reload after apply (default when app is running)
#   --no-reload               Apply bundle without triggering drain-reload
#   --force                   Re-apply even if local active.json already matches remote
#   --dry-run                 Check remote version, download & verify SHA-256 in temp dir, do NOT mutate data-dir
#   --install-agent [sec]     Install optional macOS LaunchAgent for periodic chase-update (default: 1800s)
#   --uninstall-agent         Remove the periodic chase-update LaunchAgent

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"
REMOTE_REPO="${OMB_REMOTE_REPO:-123rrr4tttt/openmausbot-plugin-system}"
DATA_DIR="${OMB_DATA_DIR:-$HOME/.openmausbot}"
TARGET_TAG="latest"
RELOAD_MODE="auto"
FORCE=0
DRY_RUN=0
ACTION="pull"
AGENT_INTERVAL=1800
AGENT_LABEL="com.openmausbot.remote-plugin-sync"
AGENT_PLIST="$HOME/Library/LaunchAgents/${AGENT_LABEL}.plist"

while [[ $# -gt 0 ]]; do
  case "$1" in
    --repo)
      REMOTE_REPO="${2:-}"
      shift 2
      ;;
    --data-dir)
      DATA_DIR="${2:-}"
      shift 2
      ;;
    --tag)
      TARGET_TAG="${2:-latest}"
      shift 2
      ;;
    --drain-reload)
      RELOAD_MODE="drain"
      shift
      ;;
    --no-reload)
      RELOAD_MODE="none"
      shift
      ;;
    --force)
      FORCE=1
      shift
      ;;
    --dry-run)
      DRY_RUN=1
      shift
      ;;
    --install-agent)
      ACTION="install-agent"
      if [[ $# -ge 2 && "$2" =~ ^[0-9]+$ ]]; then
        AGENT_INTERVAL="$2"
        shift 2
      else
        shift
      fi
      ;;
    --uninstall-agent)
      ACTION="uninstall-agent"
      shift
      ;;
    -h|--help)
      sed -n '1,22p' "$0"
      exit 0
      ;;
    *)
      echo "Error: Unknown option: $1" >&2
      exit 2
      ;;
  esac
done

export PATH="/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin:/usr/sbin:/sbin:${PATH:-}"

if [[ "$ACTION" == "uninstall-agent" ]]; then
  launchctl bootout "gui/$(id -u)/${AGENT_LABEL}" 2>/dev/null || true
  rm -f "$AGENT_PLIST"
  echo "Removed LaunchAgent: $AGENT_PLIST"
  exit 0
fi

if [[ "$ACTION" == "install-agent" ]]; then
  mkdir -p "$HOME/Library/LaunchAgents" "$DATA_DIR/local-updates"
  SCRIPT_ABS="$(cd "$SCRIPT_DIR" && pwd)/$(basename "$0")"
  LOG_FILE="$DATA_DIR/local-updates/remote-plugin-sync.log"
  cat >"$AGENT_PLIST" <<EOF
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
  <key>EnvironmentVariables</key>
  <dict>
    <key>PATH</key>
    <string>/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin:/usr/sbin:/sbin</string>
    <key>HOME</key>
    <string>${HOME}</string>
  </dict>
  <key>Label</key>
  <string>${AGENT_LABEL}</string>
  <key>LimitLoadToSessionType</key>
  <string>Aqua</string>
  <key>ProcessType</key>
  <string>Background</string>
  <key>ProgramArguments</key>
  <array>
    <string>/bin/bash</string>
    <string>${SCRIPT_ABS}</string>
    <string>--repo</string>
    <string>${REMOTE_REPO}</string>
    <string>--data-dir</string>
    <string>${DATA_DIR}</string>
  </array>
  <key>RunAtLoad</key>
  <true/>
  <key>StandardErrorPath</key>
  <string>${LOG_FILE}</string>
  <key>StandardOutPath</key>
  <string>${LOG_FILE}</string>
  <key>StartInterval</key>
  <integer>${AGENT_INTERVAL}</integer>
</dict>
</plist>
EOF
  launchctl bootout "gui/$(id -u)/${AGENT_LABEL}" 2>/dev/null || true
  launchctl bootstrap "gui/$(id -u)" "$AGENT_PLIST"
  echo "Installed & started LaunchAgent: $AGENT_PLIST (interval=${AGENT_INTERVAL}s)"
  exit 0
fi

for cmd in gh python3 tar shasum; do
  if ! command -v "$cmd" >/dev/null 2>&1; then
    echo "Error: Required command not found: $cmd" >&2
    exit 1
  fi
done

# Resolve apply-local-update.py from repo or sibling scripts/
APPLY_SCRIPT=""
for cand in \
  "$SCRIPT_DIR/apply-local-update.py" \
  "$REPO_ROOT/patchset/scripts/apply-local-update.py" \
  "$REPO_ROOT/scripts/apply-local-update.py"; do
  if [[ -f "$cand" ]]; then
    APPLY_SCRIPT="$cand"
    break
  fi
done
if [[ -z "$APPLY_SCRIPT" ]]; then
  echo "Error: apply-local-update.py not found near $SCRIPT_DIR" >&2
  exit 1
fi

TMP_DIR="$(mktemp -d "${TMPDIR:-/tmp}/omb-remote-pull.XXXXXX")"
cleanup() {
  rm -rf "$TMP_DIR"
}
trap cleanup EXIT

echo "============================================================"
echo "OpenMausBot Remote Plugin & Hot-Update Puller"
echo "  Repo      : $REMOTE_REPO"
echo "  Tag       : $TARGET_TAG"
echo "  Data Dir  : $DATA_DIR"
echo "  Dry Run   : $DRY_RUN"
echo "============================================================"

# Step 1: Fetch lightweight latest-manifest.json first to avoid unnecessary bundle download
DL_ARGS=(--repo "$REMOTE_REPO" --dir "$TMP_DIR")
if [[ "$TARGET_TAG" != "latest" ]]; then
  gh release download "$TARGET_TAG" "${DL_ARGS[@]}" -p "latest-manifest.json" -p "SHA256SUMS"
else
  gh release download "${DL_ARGS[@]}" -p "latest-manifest.json" -p "SHA256SUMS"
fi

if [[ ! -f "$TMP_DIR/latest-manifest.json" || ! -f "$TMP_DIR/SHA256SUMS" ]]; then
  echo "Error: Release is missing latest-manifest.json or SHA256SUMS." >&2
  exit 1
fi

# Step 2: Compare remote manifest against local active.json
COMPARE_OUT="$(python3 - "$TMP_DIR/latest-manifest.json" "$DATA_DIR/local-updates/active.json" "$FORCE" <<'PY'
import json, sys
from pathlib import Path

remote = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
active_path = Path(sys.argv[2])
force = sys.argv[3] == "1"

r_id = str(remote.get("releaseId") or remote.get("tag") or "")
r_srv = str(remote.get("serverEntrySha256") or "").lower()
r_ui = str(remote.get("uiIndexSha256") or "").lower()
r_asset = str(remote.get("bundleAsset") or f"{r_id}.tar.gz")
r_sha = str(remote.get("bundleSha256") or "").lower()
r_tag = str(remote.get("tag") or r_id)

local_id = ""
local_srv = ""
local_ui = ""
if active_path.is_file():
    try:
        act = json.loads(active_path.read_text(encoding="utf-8"))
        local_id = str(act.get("releaseId") or "")
        local_srv = str(act.get("serverEntrySha256") or "").lower()
        local_ui = str(act.get("uiIndexSha256") or "").lower()
    except Exception:
        pass

up_to_date = (
    not force
    and local_id == r_id
    and bool(r_srv)
    and local_srv == r_srv
    and (not r_ui or local_ui == r_ui)
)
print(json.dumps({
    "upToDate": up_to_date,
    "remoteTag": r_tag,
    "remoteReleaseId": r_id,
    "bundleAsset": r_asset,
    "bundleSha256": r_sha,
    "localReleaseId": local_id or "(none)",
}))
PY
)"

eval "$(python3 - "$COMPARE_OUT" <<'PY'
import json, shlex, sys
d = json.loads(sys.argv[1])
for k, v in d.items():
    print(f"CMP_{k}={shlex.quote(str(v))}")
PY
)"

echo "  Local     : $CMP_localReleaseId"
echo "  Remote    : $CMP_remoteReleaseId (tag=$CMP_remoteTag)"

if [[ "$CMP_upToDate" == "True" && "$DRY_RUN" -eq 0 ]]; then
  echo "==> Already up to date ($CMP_remoteReleaseId). Nothing to download."
  exit 0
fi

# Step 3: Download the latest bundle asset
echo "==> Downloading bundle: $CMP_bundleAsset ..."
gh release download "$CMP_remoteTag" --repo "$REMOTE_REPO" --dir "$TMP_DIR" -p "$CMP_bundleAsset"

BUNDLE_FILE="$TMP_DIR/$CMP_bundleAsset"
if [[ ! -f "$BUNDLE_FILE" ]]; then
  echo "Error: Downloaded bundle not found: $BUNDLE_FILE" >&2
  exit 1
fi

# Step 4: Strict SHA-256 verification (both SHA256SUMS and latest-manifest.json)
echo "==> Verifying SHA-256 integrity..."
ACTUAL_SHA="$(shasum -a 256 "$BUNDLE_FILE" | awk '{print tolower($1)}')"
SUMS_SHA="$(awk -v f="$CMP_bundleAsset" '$2 == f || $2 == "*"f {print tolower($1); exit}' "$TMP_DIR/SHA256SUMS")"
MANIFEST_SHA="$(printf '%s' "$CMP_bundleSha256" | tr '[:upper:]' '[:lower:]')"

if [[ -z "$SUMS_SHA" || "$ACTUAL_SHA" != "$SUMS_SHA" ]]; then
  echo "Error: SHA256SUMS mismatch! expected=$SUMS_SHA actual=$ACTUAL_SHA" >&2
  exit 1
fi
if [[ -n "$MANIFEST_SHA" && "$ACTUAL_SHA" != "$MANIFEST_SHA" ]]; then
  echo "Error: latest-manifest.json bundleSha256 mismatch! expected=$MANIFEST_SHA actual=$ACTUAL_SHA" >&2
  exit 1
fi
echo "    OK bundle SHA-256 verified: ${ACTUAL_SHA}"

# Step 5: Extract & verify inner update-manifest.json
EXTRACT_DIR="$TMP_DIR/bundle"
mkdir -p "$EXTRACT_DIR"
tar -xzf "$BUNDLE_FILE" -C "$EXTRACT_DIR"

python3 - "$EXTRACT_DIR" <<'PY'
import hashlib, json, sys
from pathlib import Path

bdir = Path(sys.argv[1])
m = json.loads((bdir / "update-manifest.json").read_text(encoding="utf-8"))
def sha(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()

if m.get("uiIndexSha256") and sha(bdir / "ui" / "index.html").lower() != m["uiIndexSha256"].lower():
    raise SystemExit("Extracted ui/index.html SHA-256 mismatch!")
if m.get("serverEntrySha256") and sha(bdir / "server" / "index.js").lower() != m["serverEntrySha256"].lower():
    raise SystemExit("Extracted server/index.js SHA-256 mismatch!")
srv_map = m.get("serverFilesSha256") or {}
for rel, exp in srv_map.items():
    if sha(bdir / "server" / rel).lower() != exp.lower():
        raise SystemExit(f"Extracted server/{rel} SHA-256 mismatch!")
skills_dir = bdir / "skills"
skills_map = m.get("skillsFilesSha256")
if skills_dir.is_dir() or isinstance(skills_map, dict):
    if not skills_dir.is_dir() or not isinstance(skills_map, dict) or not skills_map:
        raise SystemExit("Extracted skills overlay requires both skills/ directory and non-empty skillsFilesSha256!")
    actual_skills = {}
    for fp in sorted(skills_dir.rglob("*")):
        if fp.name == ".DS_Store" or fp.name.startswith("._"):
            continue
        if fp.is_symlink():
            raise SystemExit(f"Refusing symlink in extracted skills overlay: {fp}")
        if fp.is_file():
            actual_skills[fp.relative_to(skills_dir).as_posix()] = sha(fp)
    if len(actual_skills) != len(skills_map):
        raise SystemExit("Extracted skillsFilesSha256 count mismatch!")
    for rel, exp in skills_map.items():
        if actual_skills.get(rel, "").lower() != str(exp).lower():
            raise SystemExit(f"Extracted skills/{rel} SHA-256 mismatch!")
print(f"    OK extracted bundle verified ({len(srv_map)} server files + {len(skills_map or {})} skills files + ui/index.html)")
PY

if [[ "$DRY_RUN" -eq 1 ]]; then
  echo "==> [DRY RUN] Verification passed. Would run:"
  echo "    python3 \"$APPLY_SCRIPT\" apply \"$EXTRACT_DIR\" --data-dir \"$DATA_DIR\""
  exit 0
fi

# Step 6: Apply via apply-local-update.py (with safe reload handling)
APPLY_CMD=(python3 "$APPLY_SCRIPT" apply "$EXTRACT_DIR" --data-dir "$DATA_DIR")
if [[ "$RELOAD_MODE" == "drain" ]]; then
  APPLY_CMD+=(--drain-reload)
elif [[ "$RELOAD_MODE" == "auto" ]]; then
  if pgrep -f "/Applications/OpenMausBot.app/Contents/MacOS/OpenMausBot" >/dev/null 2>&1; then
    APPLY_CMD+=(--drain-reload --timeout 180)
  fi
fi

echo "==> Applying hot-update $CMP_remoteReleaseId to $DATA_DIR ..."
"${APPLY_CMD[@]}"
echo "==> Pull and apply complete."
