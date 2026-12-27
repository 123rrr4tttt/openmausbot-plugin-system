#!/usr/bin/env bash
set -euo pipefail

# Build a lightweight, verified local hot-update bundle (ui/ + server/) from clean v0.1.181 + manifest.json patches.
# Does NOT copy or re-sign /Applications/OpenMausBot.app — keeps the installed app's CDHash & macOS TCC permissions intact!
#
# Usage:
#   ./scripts/build-local-update.sh [release-id] [--publish-remote]
#   OMB_AUTO_PUBLISH_REMOTE=1 ./scripts/build-local-update.sh [release-id]

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PATCHES_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"
BOT_ROOT="$(cd "$PATCHES_ROOT/.." && pwd)"
MANIFEST="$PATCHES_ROOT/manifest.json"
APPLY_SCRIPT="$SCRIPT_DIR/apply-patches.sh"
UPDATER_SCRIPT="$SCRIPT_DIR/apply-local-update.py"
SANDBOX_SRC="$BOT_ROOT/openmausbot-sandbox/sandbox-src"

BASE_COMMIT="$(node -e 'console.log(JSON.parse(require("fs").readFileSync(process.argv[1],"utf8")).baseCommit)' "$MANIFEST")"
BASE_VERSION="$(node -e 'console.log(JSON.parse(require("fs").readFileSync(process.argv[1],"utf8")).baseVersion)' "$MANIFEST")"

PUBLISH_REMOTE="${OMB_AUTO_PUBLISH_REMOTE:-0}"
SKIP_TESTS="${OMB_SKIP_TESTS:-0}"
RELEASE_ID=""
while [[ $# -gt 0 ]]; do
  case "$1" in
    --publish-remote)
      PUBLISH_REMOTE=1
      shift
      ;;
    --skip-tests)
      SKIP_TESTS=1
      shift
      ;;
    -h|--help)
      sed -n '1,12p' "$0"
      exit 0
      ;;
    -*)
      echo "Error: Unknown option: $1" >&2
      exit 2
      ;;
    *)
      if [[ -z "$RELEASE_ID" ]]; then
        RELEASE_ID="$1"
        shift
      else
        echo "Error: Unexpected positional argument: $1" >&2
        exit 2
      fi
      ;;
  esac
done

RELEASE_ID="${RELEASE_ID:-${BASE_VERSION}-hotupdate-$(date +%Y%m%d-%H%M%S)}"
UPDATE_SUBDIR="${OMB_UPDATE_SUBDIR:-updates}"
UPDATE_DIR="$PATCHES_ROOT/$UPDATE_SUBDIR/$RELEASE_ID"

if [[ ! -d "$SANDBOX_SRC/.git" || ! -d "$SANDBOX_SRC/node_modules" ]]; then
  echo "Error: Expected git repo & node_modules at $SANDBOX_SRC" >&2
  exit 1
fi
if [[ -e "$UPDATE_DIR" ]]; then
  echo "Error: Update directory already exists: $UPDATE_DIR" >&2
  exit 1
fi

mkdir -p "$UPDATE_DIR"
TMP_BUILD="$(mktemp -d /tmp/omb-hotupdate-build.XXXXXX)"
cleanup() {
  rm -rf "$TMP_BUILD" || true
  if [[ ! -f "$UPDATE_DIR/update-manifest.json" ]]; then
    rm -rf "$UPDATE_DIR" || true
  fi
}
trap cleanup EXIT

NODE_MAJOR="$(node -p 'Number(process.versions.node.split(".")[0])' 2>/dev/null || echo 0)"
if [[ "$NODE_MAJOR" -lt 24 && -x "$HOME/.local/node-v24/bin/node" ]]; then
  export PATH="$HOME/.local/node-v24/bin:$PATH"
  NODE_MAJOR="$(node -p 'Number(process.versions.node.split(".")[0])' 2>/dev/null || echo 0)"
fi
ELECTRON_NODE_BIN="$SANDBOX_SRC/node_modules/electron/dist/Electron.app/Contents/MacOS/Electron"
if [[ "$NODE_MAJOR" -lt 24 && -x "$ELECTRON_NODE_BIN" ]]; then
  mkdir -p "$TMP_BUILD/.node24-bin"
  cat > "$TMP_BUILD/.node24-bin/node" <<SHIM
#!/bin/bash
ELECTRON_RUN_AS_NODE=1 exec "$ELECTRON_NODE_BIN" "\$@"
SHIM
  chmod +x "$TMP_BUILD/.node24-bin/node"
  export PATH="$TMP_BUILD/.node24-bin:$PATH"
  export ELECTRON_RUN_AS_NODE=1
fi

echo "============================================================"
echo "OpenMausBot Local Hot-Update Builder (Zero Re-Sign)"
echo "  Release ID    : $RELEASE_ID"
echo "  Base Version  : $BASE_VERSION ($BASE_COMMIT)"
echo "  Update Dir    : $UPDATE_DIR"
echo "============================================================"

echo "==> [1/5] Exporting clean base source tree at $BASE_COMMIT..."
git -C "$SANDBOX_SRC" archive "$BASE_COMMIT" | tar -x -C "$TMP_BUILD"
(
  cd "$TMP_BUILD"
  git init -q
  git config user.email "patchset-builder@local"
  git config user.name "OpenMausBot Patchset Builder"
  git add -A
  git commit -q -m "base: $BASE_VERSION ($BASE_COMMIT)"
)

echo "==> [2/5] Verifying patch SHA-256 & applying approved patches..."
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
    if (actual !== expected) throw new Error(`SHA-256 mismatch for ${rel}`);
    console.log(`    OK ${entry.id}: ${rel} (${actual.slice(0, 12)}…)`);
  }
}
EOF
"$APPLY_SCRIPT" "$TMP_BUILD" --include-ready

echo "==> [3/5] Cloning node_modules via APFS copy-on-write..."
cp -cR "$SANDBOX_SRC/node_modules" "$TMP_BUILD/node_modules"
if [[ -d "$SANDBOX_SRC/packages/phone-protocol/node_modules" ]]; then
  mkdir -p "$TMP_BUILD/packages/phone-protocol"
  cp -cR "$SANDBOX_SRC/packages/phone-protocol/node_modules" "$TMP_BUILD/packages/phone-protocol/node_modules"
fi

echo "==> [4/5] Running verification gate + Vite/Server build..."
(
  cd "$TMP_BUILD"
  unset OMB_COMPOSIO_BROKER_URL OMB_DATA_DIR OMB_PORT OMB_DESKTOP_PARENT OMB_DESKTOP_LAUNCH_ID OMB_STATIC_DIR OMB_LOCAL_UPDATE_RELEASE OMB_RESOURCES_PATH OMB_SKILLS_DIR
  # Dynamically collect all lintable source files and test suites touched by the patchset relative to base.
  LINT_FILES=(
    scripts/desktop-server-entry.mjs
    server/context-domain.ts
    server/memory-promotion.ts
    server/local-update-drain.ts
    server/workspace-explorer.ts
  )
  while IFS= read -r f; do
    [[ -f "$f" ]] && LINT_FILES+=("$f")
  done < <(git diff --name-only HEAD~0 2>/dev/null || true)
  while IFS= read -r f; do
    [[ -f "$f" ]] && LINT_FILES+=("$f")
  done < <(git status --porcelain | awk '{print $NF}' | grep -E '\.(ts|tsx|mjs)$' || true)
  # Deduplicate LINT_FILES
  DEDUP_LINT=()
  for f in "${LINT_FILES[@]}"; do
    skip=0
    for e in "${DEDUP_LINT[@]+"${DEDUP_LINT[@]}"}"; do
      [[ "$e" == "$f" ]] && { skip=1; break; }
    done
    [[ "$skip" -eq 0 ]] && DEDUP_LINT+=("$f")
  done
  pnpm exec oxlint --deny-warnings "${DEDUP_LINT[@]}"
  pnpm typecheck
  pnpm i18n:check

  TEST_FILES=(
    scripts/desktop-server-entry.test.ts
    server/tool-list-budget.test.ts
    server/drivers/own-mcp-session-budget.test.ts
    server/mcp-tool-schema.test.ts
    server/workspace-explorer.test.ts
    server/routes/workspace-explorer.test.ts
    src/lib/workspace-explorer.test.ts
    src/lib/workspace-explorer-open.test.ts
    src/lib/workspace-explorer-selection.test.ts
    src/lib/drafts.test.ts
    src/lib/room-feed.test.ts
    src/lib/transcript-expansion.test.ts
    src/lib/transcript-follow.test.ts
    src/lib/activity-runs.test.ts
    src/state/fork-panel.test.ts
    src/hooks/use-transcript-viewport.test.ts
    src/hooks/use-transcript-viewport.reopen.test.ts
    src/components/ChatView.progress-lines.test.ts
    src/components/ChatView.rows-hold-still.test.ts
    src/components/ToolActivity.test.ts
    src/components/WorkspaceExplorer.test.ts
    src/lib/workspace-explorer-thread-state.test.ts
    src/lib/window-peers.test.ts
    src/components/renderer-perf.test.ts
    src/components/GroupView.render-count.test.ts
    src/components/HeaderThreadTabs.dom.test.ts
    src/components/SplitTabWorkspace.dom.test.ts
    src/components/room-decoupled-tabs-ide.dom.test.ts
    src/components/RoomHeader.test.ts
    src/components/thread-tab-groups.test.ts
    src/components/thread-tabs.test.ts
    src/components/ChatHeadPill.test.ts
    src/components/ThreadSwitcherPill.dom.test.ts
    src/components/ForkPanel.focus.test.ts
    src/components/inbox/InboxPanel.dom.test.ts
    src/components/inbox/InboxEverywhere.dom.test.ts
    src/components/ComputerPanel.simple.test.ts
    src/components/FilePreviewPanel.dom.test.ts
    src/components/HtmlFilePreview.test.ts
    src/components/MarkdownFilePreview.test.ts
    src/lib/markdown-anchors.test.ts
    src/components/RichTable.test.ts
    src/components/touch-actions.test.ts
    server/local-update-drain.test.ts
    server/drivers/acp/quiet-status.test.ts
    server/connector-swr.test.ts
    server/drivers/acp-session-reuse.test.ts
    server/room-parallel-lanes.test.ts
    server/host/room-jobs.test.ts
    server/room-queue.test.ts
    server/drivers/prompt-split-leaves.test.ts
    server/skill-contextualization.test.ts
    src/components/App.window-card-clip.test.ts
    server/imported-skills.test.ts
    server/routes/bots-create.test.ts
    server/new-bot-defaults.test.ts
    server/skill-review.test.ts
    server/skills.test.ts
    server/checkpoints-pool.test.ts
    server/side-jobs-guard.test.ts
    src/state/live-reply-cjk.test.ts
    server/drivers/agents-catalog-wire.test.ts
    server/host/room-sessions.test.ts
    server/connector-proxy.test.ts
    server/context-scope.test.ts
    server/memory-promotion.test.ts
    server/memory-forget.test.ts
    server/drivers/session-idle.test.ts
    server/team-memory.test.ts
    server/recall.test.ts
    server/conversation-kernel.test.ts
    server/thread-snapshot.test.ts
    src/state/conversation-quotient.test.ts
    server/skill-burger/script/run.test.ts
    server/skill-burger/script/burger.test.ts
    server/skill-burger/script/security-and-governance.test.ts
    server/browser-engine.test.ts
    server/browser-sites.test.ts
    server/browser/chrome/resolve.test.ts
    server/browser/chrome/launcher.test.ts
    server/browser/engines.test.ts
    server/browser/pane/pane.test.ts
    server/browser/passkey-notice.test.ts
    server/host/browser-retirement.test.ts
    server/host/browser.test.ts
    src/components/BrowserSettingsRows.test.ts
    src/components/SettingsModal.keys.dom.test.ts
  )
  # Auto-discover any newly added *.test.ts(x) (status '??') so new patch suites are never silently omitted.
  while IFS= read -r f; do
    if [[ "$f" == *.test.ts || "$f" == *.test.tsx ]] && [[ -f "$f" ]]; then
      TEST_FILES+=("$f")
    fi
  done < <(git status --porcelain | awk '$1 == "??" {print $NF}' || true)
  DEDUP_TESTS=()
  for f in "${TEST_FILES[@]}"; do
    [[ ! -f "$f" ]] && continue
    skip=0
    for e in "${DEDUP_TESTS[@]+"${DEDUP_TESTS[@]}"}"; do
      [[ "$e" == "$f" ]] && { skip=1; break; }
    done
    [[ "$skip" -eq 0 ]] && DEDUP_TESTS+=("$f")
  done
  if [[ "$SKIP_TESTS" != "1" ]]; then
    pnpm exec vitest run --testTimeout=60000 "${DEDUP_TESTS[@]}"
  else
    echo "==> [4/5] Skipping full Vitest suite (--skip-tests)"
  fi
  pnpm build
  pnpm build:server
  node scripts/smoke-packaged-server.mjs
)

echo "==> [5/5] Packaging hot-update bundle + one-click launchers (no .app re-sign)..."
cp -R "$TMP_BUILD/dist" "$UPDATE_DIR/ui"
cp -R "$TMP_BUILD/dist-server" "$UPDATE_DIR/server"
if [[ -d "$TMP_BUILD/skills" ]]; then
  cp -R "$TMP_BUILD/skills" "$UPDATE_DIR/skills"
  find "$UPDATE_DIR/skills" \( -name '.DS_Store' -o -name '._*' \) -delete 2>/dev/null || true
fi

node - "$MANIFEST" "$UPDATE_DIR" "$RELEASE_ID" <<'EOF'
const crypto = require("node:crypto");
const fs = require("node:fs");
const path = require("node:path");
const [manifestPath, updateDir, releaseId] = process.argv.slice(2);
const m = JSON.parse(fs.readFileSync(manifestPath, "utf8"));
const included = m.patches.filter((p) => ["applied", "ready"].includes(p.status));
const sha256 = (p) => crypto.createHash("sha256").update(fs.readFileSync(p)).digest("hex");
const skillsRoot = path.join(updateDir, "skills");
const skillsFilesSha256 = {};
function walkSkills(dir) {
  for (const entry of fs.readdirSync(dir, { withFileTypes: true }).sort((a, b) => a.name.localeCompare(b.name))) {
    if (entry.name === ".DS_Store" || entry.name.startsWith("._")) continue;
    const abs = path.join(dir, entry.name);
    const st = fs.lstatSync(abs);
    if (st.isSymbolicLink()) throw new Error(`Refusing symlink in bundled skills overlay: ${abs}`);
    if (st.isDirectory()) walkSkills(abs);
    else if (st.isFile()) {
      const rel = path.relative(skillsRoot, abs).split(path.sep).join("/");
      skillsFilesSha256[rel] = sha256(abs);
    }
  }
}
if (fs.existsSync(skillsRoot)) walkSkills(skillsRoot);
const sortedSkillKeys = Object.keys(skillsFilesSha256).sort();
if (sortedSkillKeys.length > 0) {
  // Bind bundled skills digest into server/index.js before computing serverEntrySha256:
  // - pure UI changes keep serverEntrySha256 unchanged (zero server restart);
  // - skills/ changes bump serverEntrySha256 so auto-update-watcher & drain-reload reload bundledSkills at boot.
  const canonicalSkills = JSON.stringify(Object.fromEntries(sortedSkillKeys.map((k) => [k, skillsFilesSha256[k]])));
  const skillsOverlayDigest = crypto.createHash("sha256").update(canonicalSkills).digest("hex");
  fs.appendFileSync(path.join(updateDir, "server", "index.js"), `\n// omb-skills-overlay-sha256:${skillsOverlayDigest}\n`);
}
const serverRoot = path.join(updateDir, "server");
const serverFilesSha256 = {};
function walk(dir) {
  for (const entry of fs.readdirSync(dir, { withFileTypes: true }).sort((a, b) => a.name.localeCompare(b.name))) {
    const abs = path.join(dir, entry.name);
    if (entry.isDirectory()) walk(abs);
    else if (entry.isFile() && /\.(?:js|mjs|ts)$/i.test(entry.name)) {
      const rel = path.relative(serverRoot, abs).split(path.sep).join("/");
      serverFilesSha256[rel] = sha256(abs);
    }
  }
}
walk(serverRoot);
const releaseNumMatch = /(?:hotupdate|patchset)-(\d+)/i.exec(releaseId);
const patchNums = included.map((p) => {
  const mm = /PATCH-(\d+)/i.exec(p.id);
  return mm ? Number(mm[1]) : 0;
});
const manifestLevel = typeof m.patchLevel === "number" ? m.patchLevel : 0;
const patchLevel = Math.max(manifestLevel, releaseNumMatch ? Number(releaseNumMatch[1]) : 0, ...patchNums);
const updateManifest = {
  schemaVersion: 1,
  releaseId,
  baseVersion: m.baseVersion.replace(/^v/i, ""),
  baseCommit: m.baseCommit,
  patchLevel,
  patches: included.map((p) => p.id),
  uiIndexSha256: sha256(path.join(updateDir, "ui", "index.html")),
  serverEntrySha256: sha256(path.join(updateDir, "server", "index.js")),
  serverFilesSha256,
  ...(Object.keys(skillsFilesSha256).length ? { skillsFilesSha256 } : {}),
  builtAt: new Date().toISOString(),
};
fs.writeFileSync(path.join(updateDir, "update-manifest.json"), JSON.stringify(updateManifest, null, 2) + "\n");
EOF

cat >"$UPDATE_DIR/安装热更新.command" <<EOF
#!/usr/bin/env bash
set -euo pipefail
UPDATE_DIR="\$(cd "\$(dirname "\${BASH_SOURCE[0]}")" && pwd)"
python3 "$UPDATER_SCRIPT" apply "\$UPDATE_DIR"
EOF

cat >"$UPDATE_DIR/安全排空并重载热更新.command" <<EOF
#!/usr/bin/env bash
set -euo pipefail
UPDATE_DIR="\$(cd "\$(dirname "\${BASH_SOURCE[0]}")" && pwd)"
python3 "$UPDATER_SCRIPT" apply "\$UPDATE_DIR" --drain-reload
EOF

cat >"$UPDATE_DIR/回退上一更新.command" <<EOF
#!/usr/bin/env bash
set -euo pipefail
python3 "$UPDATER_SCRIPT" rollback
EOF

cat >"$UPDATE_DIR/清除热更新回内置版.command" <<EOF
#!/usr/bin/env bash
set -euo pipefail
python3 "$UPDATER_SCRIPT" clear
EOF

chmod 755 "$UPDATE_DIR/安装热更新.command" "$UPDATE_DIR/安全排空并重载热更新.command" "$UPDATE_DIR/回退上一更新.command" "$UPDATE_DIR/清除热更新回内置版.command"
echo "==> Local hot-update ready: $UPDATE_DIR/安全排空并重载热更新.command"

if [[ "$PUBLISH_REMOTE" == "1" ]]; then
  if [[ -f "$SCRIPT_DIR/publish-remote.sh" ]]; then
    echo "==> [publish-remote] Syncing $RELEASE_ID to remote..."
    if ! /bin/bash "$SCRIPT_DIR/publish-remote.sh" --release-id "$RELEASE_ID"; then
      echo "Warning: Remote publish failed for $RELEASE_ID (local hot-update bundle preserved at $UPDATE_DIR)." >&2
    fi
  else
    echo "Warning: OMB_AUTO_PUBLISH_REMOTE/--publish-remote requested, but $SCRIPT_DIR/publish-remote.sh was not found." >&2
  fi
fi
