#!/usr/bin/env bash
set -euo pipefail

# Rebuild the long-term isolated OpenMausBot sandbox app bundle from a clean official backup
# and a verified stacked source build (dist/ + dist-server/), without touching /Applications/OpenMausBot.app
# or the live ~/.openmausbot user data directory.
#
# Usage:
#   ./rebuild-sandbox.sh <built-source-dir> [patches-label]

if [[ $# -lt 1 ]]; then
  echo "Usage: $0 <built-source-dir> [patches-label]" >&2
  exit 2
fi

BUILT_SRC="$1"
PATCHES_LABEL="${2:-PATCH-001+PATCH-002+PATCH-003}"

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PATCHES_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"
BOT_ROOT="$(cd "$PATCHES_ROOT/.." && pwd)"
SANDBOX_DIR="$BOT_ROOT/openmausbot-sandbox"
SANDBOX_APP="$SANDBOX_DIR/OpenMausBot-Sandbox.app"
OFFICIAL_APP="/Users/wangyiliang/.openmausbot/task-workspaces/5b0e6230-55c3-4c7d-b3bf-9e9b32786214/7382df2c-f131-4385-8f07-a02935053c53/desktop-gemini/OpenMausBot-0.1.181-official.app"

if [[ ! -d "$BUILT_SRC/dist" || ! -d "$BUILT_SRC/dist-server" ]]; then
  echo "Error: $BUILT_SRC must contain built dist/ and dist-server/ directories." >&2
  exit 1
fi

if [[ ! -d "$OFFICIAL_APP" ]]; then
  echo "Error: Official OpenMausBot 0.1.181 backup not found at $OFFICIAL_APP" >&2
  exit 1
fi

# Refuse to overwrite while the sandbox app itself is running.
if ps -axo comm= | grep -Fq "$SANDBOX_APP/"; then
  echo "Error: OpenMausBot-Sandbox.app is currently running. Stop it first before rebuilding." >&2
  exit 1
fi

mkdir -p "$SANDBOX_DIR" "$SANDBOX_DIR/sandbox-data" "$SANDBOX_DIR/sandbox-userdata" "$SANDBOX_DIR/sandbox-logs"

TMP_APP="$SANDBOX_DIR/.OpenMausBot-Sandbox.staging.$$.app"
rm -rf "$TMP_APP"
trap 'rm -rf "$TMP_APP"' EXIT

echo "==> Copying clean official 0.1.181 base into staging bundle..."
cp -cR "$OFFICIAL_APP" "$TMP_APP"

echo "==> Replacing Resources/ui and Resources/server with stacked build..."
rm -rf "$TMP_APP/Contents/Resources/ui" "$TMP_APP/Contents/Resources/server"
cp -R "$BUILT_SRC/dist" "$TMP_APP/Contents/Resources/ui"
cp -R "$BUILT_SRC/dist-server" "$TMP_APP/Contents/Resources/server"

# Strip extended attributes and ad-hoc deep-sign for isolated local execution.
xattr -cr "$TMP_APP" 2>/dev/null || true
echo "==> Ad-hoc signing staged sandbox bundle..."
codesign --force --deep --sign - "$TMP_APP"
echo "==> Verifying deep signature integrity..."
codesign --verify --deep --strict "$TMP_APP"

CDHASH="$(codesign --display --verbose=4 "$TMP_APP" 2>&1 | awk -F= '/^CDHash=/{print $2; exit}')"
if [[ -z "$CDHASH" ]]; then
  echo "Error: Failed to read CDHash from signed sandbox bundle." >&2
  exit 1
fi

rm -rf "$SANDBOX_APP"
mv "$TMP_APP" "$SANDBOX_APP"
trap - EXIT

node - "$SANDBOX_DIR/sandbox-build-meta.json" "$SANDBOX_APP" "$OFFICIAL_APP" "$BUILT_SRC" "$PATCHES_LABEL" "$CDHASH" <<'EOF'
const fs = require("node:fs");
const [outFile, appPath, officialApp, builtSrc, patches, cdhash] = process.argv.slice(2);
const meta = {
  baseVersion: "0.1.181",
  patches,
  appPath,
  officialBackupPath: officialApp,
  builtFrom: builtSrc,
  cdhash,
  signature: "adhoc",
  builtAt: new Date().toISOString(),
  isolation: {
    dataDir: "sandbox-data",
    userDataDir: "sandbox-userdata",
    webhookPort: 18800,
    expectedDesktopPortWhenLiveRunning: 18799,
  },
};
fs.writeFileSync(outFile, JSON.stringify(meta, null, 2) + "\n");
EOF

echo "==> Sandbox rebuilt successfully: $SANDBOX_APP (CDHash: $CDHASH)"
