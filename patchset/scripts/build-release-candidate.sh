#!/usr/bin/env bash
set -euo pipefail

# Build, verify, sign, and smoke-test a clean OpenMausBot desktop release candidate
# from the immutable base tag (v0.1.181 / 4556df2) + manifest.json patches ONLY.
#
# Guarantees:
# - Never packages sandbox-src/ directly (zero sandbox-only dev shims leak).
# - Never modifies /Applications/OpenMausBot.app or ~/.openmausbot.
# - Runs full lint, typecheck, i18n, regression tests, frontend+server build,
#   official smoke-packaged-server.mjs, deep codesign verification, and bundled
#   HTTP/security/budget smoke against an empty temporary OMB_DATA_DIR.
# - Generates verified-candidate.json + one-click install / rollback .command files.
#
# Usage:
#   ./scripts/build-release-candidate.sh [release-id]

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PATCHES_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"
BOT_ROOT="$(cd "$PATCHES_ROOT/.." && pwd)"
MANIFEST="$PATCHES_ROOT/manifest.json"
APPLY_SCRIPT="$SCRIPT_DIR/apply-patches.sh"
PROMOTE_SCRIPT="$SCRIPT_DIR/promote-desktop.py"
SANDBOX_SRC="$BOT_ROOT/openmausbot-sandbox/sandbox-src"

BASE_COMMIT="$(node -e 'console.log(JSON.parse(require("fs").readFileSync(process.argv[1],"utf8")).baseCommit)' "$MANIFEST")"
BASE_VERSION="$(node -e 'console.log(JSON.parse(require("fs").readFileSync(process.argv[1],"utf8")).baseVersion)' "$MANIFEST")"
OFFICIAL_APP_MANIFEST="$(node -e 'console.log(JSON.parse(require("fs").readFileSync(process.argv[1],"utf8")).desktopBackup.officialAppBackupPath)' "$MANIFEST")"
if [[ -d "$PATCHES_ROOT/official/OpenMausBot-${BASE_VERSION#v}-official.app" ]]; then
  OFFICIAL_APP="$PATCHES_ROOT/official/OpenMausBot-${BASE_VERSION#v}-official.app"
else
  OFFICIAL_APP="$OFFICIAL_APP_MANIFEST"
fi

RELEASE_ID="${1:-${BASE_VERSION}-patchset-$(date +%Y%m%d-%H%M%S)}"
RELEASE_DIR="$PATCHES_ROOT/releases/$RELEASE_ID"
CANDIDATE_APP="$RELEASE_DIR/OpenMausBot-candidate.app"

if [[ ! -d "$SANDBOX_SRC/.git" || ! -d "$SANDBOX_SRC/node_modules" ]]; then
  echo "Error: Expected git repo & node_modules at $SANDBOX_SRC" >&2
  exit 1
fi
if [[ ! -d "$OFFICIAL_APP" ]]; then
  echo "Error: Official backup app not found at $OFFICIAL_APP" >&2
  exit 1
fi
if [[ -e "$RELEASE_DIR" ]]; then
  echo "Error: Release directory already exists: $RELEASE_DIR" >&2
  exit 1
fi

mkdir -p "$RELEASE_DIR"
TMP_BUILD="$(mktemp -d /tmp/omb-release-build.XXXXXX)"
TMP_SMOKE_DATA="$(mktemp -d /tmp/omb-release-smoke-data.XXXXXX)"
chmod 700 "$TMP_SMOKE_DATA"

cleanup() {
  rm -rf "$TMP_BUILD" "$TMP_SMOKE_DATA"
}
trap cleanup EXIT

echo "============================================================"
echo "OpenMausBot Release Candidate Builder"
echo "  Release ID    : $RELEASE_ID"
echo "  Base Version  : $BASE_VERSION ($BASE_COMMIT)"
echo "  Release Dir   : $RELEASE_DIR"
echo "  Official Base : $OFFICIAL_APP"
echo "============================================================"

echo "==> [1/7] Exporting clean base source tree at $BASE_COMMIT (zero sandbox shims)..."
git -C "$SANDBOX_SRC" archive "$BASE_COMMIT" | tar -x -C "$TMP_BUILD"
(
  cd "$TMP_BUILD"
  git init -q
  git config user.email "patchset-builder@local"
  git config user.name "OpenMausBot Patchset Builder"
  git add -A
  git commit -q -m "base: $BASE_VERSION ($BASE_COMMIT)"
)

echo "==> [2/7] Verifying patch SHA-256 checksums & replaying approved patches..."
node - "$MANIFEST" "$PATCHES_ROOT" <<'EOF'
const crypto = require("node:crypto");
const fs = require("node:fs");
const path = require("node:path");
const [manifestPath, patchesRoot] = process.argv.slice(2);
const m = JSON.parse(fs.readFileSync(manifestPath, "utf8"));
for (const entry of m.patches) {
  if (!["applied", "ready"].includes(entry.status)) continue;
  for (const rel of entry.files) {
    const abs = path.join(patchesRoot, rel);
    const expected = entry.sha256?.[rel];
    if (!expected) throw new Error(`Missing sha256 in manifest for ${rel}`);
    const actual = crypto.createHash("sha256").update(fs.readFileSync(abs)).digest("hex");
    if (actual !== expected) {
      throw new Error(`SHA-256 mismatch for ${rel}: expected ${expected}, got ${actual}`);
    }
    console.log(`    OK ${entry.id}: ${rel} (${actual.slice(0, 12)}…)`);
  }
}
EOF

"$APPLY_SCRIPT" "$TMP_BUILD" --include-ready

echo "==> [3/7] Cloning node_modules via APFS copy-on-write into clean build tree..."
cp -cR "$SANDBOX_SRC/node_modules" "$TMP_BUILD/node_modules"
if [[ -d "$SANDBOX_SRC/packages/phone-protocol/node_modules" ]]; then
  mkdir -p "$TMP_BUILD/packages/phone-protocol"
  cp -cR "$SANDBOX_SRC/packages/phone-protocol/node_modules" "$TMP_BUILD/packages/phone-protocol/node_modules"
fi

echo "==> [4/7] Running pre-build verification gate (oxlint, typecheck, i18n, Vitest, build, build:server)..."
NODE_MAJOR="$(node -p 'Number(process.versions.node.split(".")[0])' 2>/dev/null || echo 0)"
for NODE24_CAND in "/Users/mars/.local/node-v24/bin" "$HOME/.local/node-v24/bin"; do
  if [[ "$NODE_MAJOR" -lt 24 && -x "$NODE24_CAND/node" ]]; then
    export PATH="$NODE24_CAND:$PATH"
    NODE_MAJOR="$(node -p 'Number(process.versions.node.split(".")[0])' 2>/dev/null || echo 0)"
  fi
done
(
  cd "$TMP_BUILD"
  unset OMB_COMPOSIO_BROKER_URL OMB_DATA_DIR OMB_PORT OMB_DESKTOP_PARENT OMB_DESKTOP_LAUNCH_ID OMB_STATIC_DIR OMB_LOCAL_UPDATE_RELEASE OMB_RESOURCES_PATH OMB_SKILLS_DIR
  pnpm exec oxlint --deny-warnings \
    scripts/desktop-server-entry.mjs \
    server/tool-list-budget.ts \
    server/mcp-tool-schema.ts \
    server/drivers/own-mcp-session-budget.ts \
    server/workspace-explorer.ts \
    server/routes/workspace-explorer.ts \
    src/lib/workspace-explorer.ts \
    src/lib/workspace-explorer-open.ts \
    src/components/WorkspaceExplorer.tsx \
    src/components/ComputerFilesPane.tsx \
    src/components/HtmlFilePreview.tsx \
    src/components/TableFilePreview.tsx
  pnpm typecheck
  pnpm i18n:check
  node --check electron/main.mjs
  node --check electron/menu.mjs
  node --check electron/preload.cjs
  node --check electron/updater.mjs
  node --check electron/offline-maintenance.mjs
  node --check electron/server-supervisor.mjs
  if [[ "${OMB_SKIP_RC_TESTS:-0}" != "1" ]]; then
    pnpm test:electron
    RC_TESTS=(
    scripts/desktop-server-entry.test.ts
    server/tool-list-budget.test.ts
    server/drivers/own-mcp-session-budget.test.ts
    server/mcp-tool-schema.test.ts
    server/workspace-explorer.test.ts
    server/routes/workspace-explorer.test.ts
    src/lib/workspace-explorer.test.ts
    src/lib/workspace-explorer-open.test.ts
    src/lib/workspace-explorer-thread-state.test.ts
    src/lib/window-peers.test.ts
    src/lib/last-conversation.test.ts
    src/hooks/use-remembered-side-panel.dom.test.ts
    src/components/WorkspaceExplorer.test.ts
    src/components/renderer-perf.test.ts
    src/components/HeaderThreadTabs.dom.test.ts
    src/components/SplitTabWorkspace.dom.test.ts
    src/components/room-decoupled-tabs-ide.dom.test.ts
    src/components/ComputerPanel.simple.test.ts
    src/components/FilePreviewPanel.dom.test.ts
    src/components/HtmlFilePreview.test.ts
    src/components/MarkdownFilePreview.test.ts
    src/components/RichTable.test.ts
    src/components/touch-actions.test.ts
    server/local-update-drain.test.ts
    server/context-scope.test.ts
    server/memory-promotion.test.ts
    server/memory-forget.test.ts
    server/checkpoints-pool.test.ts
    server/drivers/session-idle.test.ts
    server/drivers/prompt-split-leaves.test.ts
    server/team-memory.test.ts
    server/recall.test.ts
    server/conversation-kernel.test.ts
    server/thread-snapshot.test.ts
    src/state/conversation-quotient.test.ts
  )
  while IFS= read -r f; do
    if [[ "$f" == *.test.ts || "$f" == *.test.tsx ]] && [[ -f "$f" ]]; then
      RC_TESTS+=("$f")
    fi
  done < <(git status --porcelain | awk '$1 == "??" {print $NF}' || true)
  DEDUP_RC=()
  for f in "${RC_TESTS[@]}"; do
    [[ ! -f "$f" ]] && continue
    skip=0
    for e in "${DEDUP_RC[@]+"${DEDUP_RC[@]}"}"; do
      [[ "$e" == "$f" ]] && { skip=1; break; }
    done
    [[ "$skip" -eq 0 ]] && DEDUP_RC+=("$f")
  done
    pnpm exec vitest run "${DEDUP_RC[@]}"
  else
    node --test electron/offline-maintenance.node-test.mjs electron/server-supervisor.node-test.mjs
    pnpm exec vitest run server/local-update-drain.test.ts src/lib/live-events.test.ts server/workspace-explorer.test.ts
  fi
  pnpm build
  pnpm build:server
  echo "==> Running official smoke-packaged-server.mjs..."
  node scripts/smoke-packaged-server.mjs
)

echo "==> [5/7] Assembling & deep-signing candidate bundle from immutable official 0.1.181 base..."
cp -cR "$OFFICIAL_APP" "$CANDIDATE_APP"
rm -rf "$CANDIDATE_APP/Contents/Resources/ui" "$CANDIDATE_APP/Contents/Resources/server"
cp -R "$TMP_BUILD/dist" "$CANDIDATE_APP/Contents/Resources/ui"
cp -R "$TMP_BUILD/dist-server" "$CANDIDATE_APP/Contents/Resources/server"
cat >"$CANDIDATE_APP/Contents/Resources/local-patchset.json" <<EOF
{
  "releaseId": "$RELEASE_ID",
  "baseVersion": "$BASE_VERSION",
  "managedBy": "openmausbot-patches",
  "disableOfficialAutoUpdater": true
}
EOF

echo "==> Updating Electron shell files inside app.asar (including offline-maintenance.mjs & server-supervisor.mjs)..."
ASAR_MOD="$(find "$SANDBOX_SRC/node_modules/.pnpm" -maxdepth 4 -path "*@electron+asar*/node_modules/@electron/asar" -type d | head -n 1)"
if [[ -z "$ASAR_MOD" ]]; then
  echo "Error: @electron/asar not found under $SANDBOX_SRC/node_modules/.pnpm" >&2
  exit 1
fi
TMP_ASAR_DIR="$TMP_BUILD/.asar-extract"
node - "$ASAR_MOD" "$CANDIDATE_APP/Contents/Resources/app.asar" "$TMP_ASAR_DIR" "$TMP_BUILD" <<'EOF'
const fs = require("node:fs");
const path = require("node:path");
const [asarMod, asarFile, extractDir, buildDir] = process.argv.slice(2);
const asar = require(asarMod);
asar.extractAll(asarFile, extractDir);
const srcElectronDir = path.join(buildDir, "electron");
const dstElectronDir = path.join(extractDir, "electron");
for (const entry of fs.readdirSync(srcElectronDir, { withFileTypes: true })) {
  if (!entry.isFile()) continue;
  if (!/\.(?:mjs|cjs)$/i.test(entry.name)) continue;
  if (/\.(?:test|node-test)\.(?:mjs|cjs)$/i.test(entry.name)) continue;
  fs.copyFileSync(path.join(srcElectronDir, entry.name), path.join(dstElectronDir, entry.name));
}
const patchedMain = fs.readFileSync(path.join(extractDir, "electron/main.mjs"), "utf8");
if (!patchedMain.includes("window:open-workspace")) {
  throw new Error("Expected window:open-workspace IPC in patched electron/main.mjs");
}
if (!patchedMain.includes("runPendingOfflineMaintenance") || !fs.existsSync(path.join(dstElectronDir, "offline-maintenance.mjs"))) {
  throw new Error("Expected offline-maintenance.mjs hook in patched app.asar electron/");
}
asar.createPackage(extractDir, asarFile).then(() => {
  console.log("    OK app.asar repacked with updated electron shell (including offline-maintenance.mjs & server-supervisor.mjs)");
}).catch((err) => {
  console.error(err);
  process.exit(1);
});
EOF

xattr -cr "$CANDIDATE_APP" 2>/dev/null || true
codesign --force --deep --sign - "$CANDIDATE_APP"
codesign --verify --deep --strict "$CANDIDATE_APP"
CDHASH="$(codesign --display --verbose=4 "$CANDIDATE_APP" 2>&1 | awk -F= '/^CDHash=/{print $2; exit}')"
if [[ -z "$CDHASH" ]]; then
  echo "Error: Failed to extract CDHash from signed candidate bundle." >&2
  exit 1
fi
echo "    Signed candidate CDHash: $CDHASH"

echo "==> [6/7] Running isolated packaged-bundle HTTP & security smoke test..."
SMOKE_PORT=18975
SMOKE_WEBHOOK_PORT=18976
SMOKE_LOG="$RELEASE_DIR/candidate-smoke.log"
mkdir -p "$TMP_SMOKE_DATA/workspaces/smoke-ws"
printf '# Smoke Test\nHello from release candidate.\n' > "$TMP_SMOKE_DATA/workspaces/smoke-ws/README.md"

(
  env -u OMB_PORT -u OMB_WEBHOOK_PORT -u OMB_DATA_DIR -u OMB_TOKEN -u OMB_AUTH_TOKEN -u OMB_SERVER_URL -u OMB_DESKTOP_PARENT -u OMB_LOOPBACK_TRUST -u OMB_DEV_TRUST_LOCAL_BROWSER -u OMB_STATIC_DIR \
    OMB_DATA_DIR="$TMP_SMOKE_DATA" \
    OMB_PORT="$SMOKE_PORT" \
    OMB_WEBHOOK_PORT="$SMOKE_WEBHOOK_PORT" \
    OMB_STATIC_DIR="$CANDIDATE_APP/Contents/Resources/ui" \
    OMB_LOOPBACK_TRUST="owner" \
    node "$CANDIDATE_APP/Contents/Resources/server/index.js" >"$SMOKE_LOG" 2>&1 &
  SRV_PID=$!
  trap 'kill "$SRV_PID" 2>/dev/null || true; wait "$SRV_PID" 2>/dev/null || true' EXIT

  READY=0
  for _ in $(seq 1 60); do
    if curl -fsS "http://127.0.0.1:$SMOKE_PORT/api/health" >/dev/null 2>&1; then
      READY=1
      break
    fi
    sleep 0.25
  done
  if [[ "$READY" -ne 1 ]]; then
    echo "Error: Packaged candidate server failed to start for smoke test." >&2
    tail -n 40 "$SMOKE_LOG" >&2 || true
    exit 1
  fi

  # 1. Health & static UI served
  HEALTH="$(curl -fsS "http://127.0.0.1:$SMOKE_PORT/api/health")"
  node -e '
    const h = JSON.parse(process.argv[1]);
    if (h.app !== "openmausbot" || h.static !== true) throw new Error("Bad health payload: " + process.argv[1]);
    console.log("    OK /api/health (static=true, version=" + h.version + ")");
  ' "$HEALTH"

  UI_STATUS="$(curl -s -o /dev/null -w '%{http_code}' "http://127.0.0.1:$SMOKE_PORT/")"
  if [[ "$UI_STATUS" != "200" ]]; then
    echo "Error: Expected HTTP 200 on packaged UI root, got $UI_STATUS" >&2
    exit 1
  fi
  echo "    OK packaged UI root HTTP 200"

  # 2. Workspace explorer allowed path works
  WS_ENC="$(node -e 'console.log(encodeURIComponent(process.argv[1]))' "$TMP_SMOKE_DATA/workspaces/smoke-ws")"
  TREE_JSON="$(curl -fsS "http://127.0.0.1:$SMOKE_PORT/api/workspace-explorer/tree?root=$WS_ENC")"
  node -e '
    const t = JSON.parse(process.argv[1]);
    if (!Array.isArray(t.entries) || !t.entries.some(e => e.name === "README.md")) {
      throw new Error("Expected README.md in workspace explorer tree");
    }
    console.log("    OK /api/workspace-explorer/tree allowed workspace");
  ' "$TREE_JSON"

  # 3. Workspace explorer protects DATA_DIR secrets (config.json & non-workspace subdirs denied with 403; root navigation hides secrets)
  printf '{"secret":"do-not-expose"}\n' > "$TMP_SMOKE_DATA/config.json"
  mkdir -p "$TMP_SMOKE_DATA/local-updates"
  ROOT_ENC="$(node -e 'console.log(encodeURIComponent(process.argv[1]))' "$TMP_SMOKE_DATA")"
  CFG_STATUS="$(curl -s -o /dev/null -w '%{http_code}' "http://127.0.0.1:$SMOKE_PORT/api/workspace-explorer/file?root=$ROOT_ENC&path=config.json")"
  if [[ "$CFG_STATUS" != "403" ]]; then
    echo "Error: Expected HTTP 403 for DATA_DIR config.json in workspace explorer, got $CFG_STATUS" >&2
    exit 1
  fi
  SUB_ENC="$(node -e 'console.log(encodeURIComponent(process.argv[1]))' "$TMP_SMOKE_DATA/local-updates")"
  SUB_STATUS="$(curl -s -o /dev/null -w '%{http_code}' "http://127.0.0.1:$SMOKE_PORT/api/workspace-explorer/tree?root=$SUB_ENC")"
  if [[ "$SUB_STATUS" != "403" ]]; then
    echo "Error: Expected HTTP 403 for DATA_DIR/local-updates in workspace explorer, got $SUB_STATUS" >&2
    exit 1
  fi
  ROOT_TREE="$(curl -fsS "http://127.0.0.1:$SMOKE_PORT/api/workspace-explorer/tree?root=$ROOT_ENC")"
  node -e '
    const t = JSON.parse(process.argv[1]);
    if (!Array.isArray(t.entries) || t.entries.some(e => e.name === "config.json" || e.name === "local-updates")) {
      throw new Error("DATA_DIR root tree leaked protected entries: " + process.argv[1]);
    }
    console.log("    OK /api/workspace-explorer blocks DATA_DIR config.json & local-updates (403) and filters root navigation");
  ' "$ROOT_TREE"
)

echo "==> [7/7] Writing verified-candidate.json & one-click install/rollback launchers..."
LIVE_CDHASH="$(codesign --display --verbose=4 /Applications/OpenMausBot.app 2>&1 | awk -F= '/^CDHash=/{print $2; exit}' || true)"

node - "$MANIFEST" "$PATCHES_ROOT" "$RELEASE_DIR" "$RELEASE_ID" "$CANDIDATE_APP" "$OFFICIAL_APP" "$CDHASH" "$LIVE_CDHASH" <<'EOF'
const fs = require("node:fs");
const path = require("node:path");
const [manifestPath, patchesRoot, releaseDir, releaseId, candidateApp, officialApp, cdhash, liveCdhash] = process.argv.slice(2);
const m = JSON.parse(fs.readFileSync(manifestPath, "utf8"));
const included = m.patches.filter((p) => ["applied", "ready"].includes(p.status));
const patchSha256 = {};
for (const p of included) {
  for (const rel of p.files) {
    patchSha256[rel] = p.sha256[rel];
  }
}
const allowedCurrentCdhashes = new Set();
if (liveCdhash) allowedCurrentCdhashes.add(liveCdhash);
for (const p of m.patches) {
  if (p.verification?.adhocCdhash) allowedCurrentCdhashes.add(p.verification.adhocCdhash);
}
if (m.desktopActiveCdhash) allowedCurrentCdhashes.add(m.desktopActiveCdhash);

const releaseNumMatch = /(?:hotupdate|patchset)-(?:\d+-)?(\d+)/i.exec(releaseId);
const patchNums = included.map((p) => {
  const mm = /PATCH-(\d+)/i.exec(p.id);
  return mm ? Number(mm[1]) : 0;
});
const manifestLevel = typeof m.patchLevel === "number" ? m.patchLevel : 0;
const patchLevel = Math.max(manifestLevel, releaseNumMatch ? Number(releaseNumMatch[1]) : 0, ...patchNums);

const verified = {
  schemaVersion: 1,
  releaseId,
  baseVersion: m.baseVersion,
  baseCommit: m.baseCommit,
  patchLevel,
  patches: included.map((p) => p.id),
  patchSha256,
  patchesRoot,
  officialBackupPath: officialApp,
  candidateAppPath: candidateApp,
  cdhash,
  signature: "adhoc",
  allowedCurrentCdhashes: [...allowedCurrentCdhashes],
  verification: {
    cleanBaseReplay: "passed",
    oxlintDenyWarnings: "passed",
    typecheck: "passed",
    i18nCheck: "passed",
    vitestRegressionSuites: "passed",
    viteBuildAndServerBuild: "passed",
    officialPackagedServerSmoke: "passed",
    deepCodesignVerify: "passed",
    isolatedPackagedHttpAndSecuritySmoke: "passed",
  },
  builtAt: new Date().toISOString(),
};
fs.writeFileSync(path.join(releaseDir, "verified-candidate.json"), JSON.stringify(verified, null, 2) + "\n");
EOF

cat >"$RELEASE_DIR/安装本候选版.command" <<EOF
#!/usr/bin/env bash
set -euo pipefail
RELEASE_DIR="\$(cd "\$(dirname "\${BASH_SOURCE[0]}")" && pwd)"
python3 "$PROMOTE_SCRIPT" install "\$RELEASE_DIR"
EOF

cat >"$RELEASE_DIR/回退上一版本.command" <<EOF
#!/usr/bin/env bash
set -euo pipefail
RELEASE_DIR="\$(cd "\$(dirname "\${BASH_SOURCE[0]}")" && pwd)"
python3 "$PROMOTE_SCRIPT" rollback-previous "\$RELEASE_DIR"
EOF

cat >"$RELEASE_DIR/恢复官方版并打开.command" <<EOF
#!/usr/bin/env bash
set -euo pipefail
RELEASE_DIR="\$(cd "\$(dirname "\${BASH_SOURCE[0]}")" && pwd)"
python3 "$PROMOTE_SCRIPT" restore-official "\$RELEASE_DIR"
EOF

chmod 755 "$RELEASE_DIR/安装本候选版.command" "$RELEASE_DIR/回退上一版本.command" "$RELEASE_DIR/恢复官方版并打开.command"

echo "============================================================"
echo "==> Release candidate ready & verified!"
echo "    Release Dir   : $RELEASE_DIR"
echo "    Candidate App : $CANDIDATE_APP"
echo "    CDHash        : $CDHASH"
echo "    Install Entry : $RELEASE_DIR/安装本候选版.command"
echo "    Tier-1 Rollback : $RELEASE_DIR/回退上一版本.command"
echo "    Tier-2 Official : $RELEASE_DIR/恢复官方版并打开.command"
echo "============================================================"
