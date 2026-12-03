#!/usr/bin/env node
/**
 * Sync local model provider settings (especially Antigravity runtime, isolated
 * sign-in & default model selection) and safe non-secret preferences into the
 * isolated OpenMausBot sandbox (`openmausbot-sandbox/sandbox-data` &
 * `sandbox-userdata`), and populate realistic sample project files in the
 * default workspace for IDE testing.
 *
 * Design guarantees:
 * - Strictly writes ONLY inside `<workspace>/openmausbot-sandbox/{sandbox-data,sandbox-userdata}`.
 * - Reads `~/.openmausbot` and `~/Library/Application Support/OpenMausBot` strictly READ-ONLY.
 * - Syncs Antigravity's installed runtime (APFS clone) and minimal profile sign-in/settings
 *   files ONLY, while keeping Antigravity conversations, brain, logs, daemon, and summaries
 *   completely isolated from live OpenMausBot.
 * - Never copies third-party API keys, MCP server headers/env, vaults, live bots, or live chats.
 * - Does NOT pre-install synthetic bot instances or fake conversations (cleans up any legacy
 *   synthetic `sandbox-bot-*` / `sandbox-demo-thread-*` entries if present).
 * - Refuses to mutate `bots.json` / `messages.db` while the sandbox is running.
 */

import { execFileSync } from "node:child_process";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { fileURLToPath } from "node:url";
import zlib from "node:zlib";

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);
const PATCHES_ROOT = path.resolve(__dirname, "..");
const BOT_ROOT = path.resolve(PATCHES_ROOT, "..");
const SANDBOX_DIR = path.join(BOT_ROOT, "openmausbot-sandbox");
const SANDBOX_APP = path.join(SANDBOX_DIR, "OpenMausBot-Sandbox.app");
const SANDBOX_SRC = path.join(SANDBOX_DIR, "sandbox-src");
const SANDBOX_DATA = path.join(SANDBOX_DIR, "sandbox-data");
const SANDBOX_USERDATA = path.join(SANDBOX_DIR, "sandbox-userdata");

const LIVE_DATA = path.join(os.homedir(), ".openmausbot");
const LIVE_APP_SUPPORT = path.join(os.homedir(), "Library", "Application Support", "OpenMausBot");

const LEGACY_SYNTHETIC_BOT_IDS = new Set(["sandbox-bot-qa-0001", "sandbox-bot-arch-0002"]);
const LEGACY_SYNTHETIC_THREAD_IDS = [
  "sandbox-demo-thread-ide",
  "sandbox-thread-qa-0001",
  "sandbox-thread-arch-0002",
];

const SECRET_KEY_PATTERN = /(key|token|secret|password|passwd|auth|cookie|credential|header|env|bearer|private)/i;

function assertIsolatedTarget(targetPath) {
  const resolved = path.resolve(targetPath);
  const allowedRoots = [path.resolve(SANDBOX_DATA), path.resolve(SANDBOX_USERDATA)];
  const inAllowed = allowedRoots.some((root) => resolved === root || resolved.startsWith(`${root}${path.sep}`));
  if (!inAllowed) {
    throw new Error(`Refusing to write outside isolated sandbox directories: ${resolved}`);
  }
  if (!resolved.includes(`${path.sep}openmausbot-sandbox${path.sep}`)) {
    throw new Error(`Target path is not inside openmausbot-sandbox: ${resolved}`);
  }
}

function isSandboxRunning() {
  try {
    const out = execFileSync("ps", ["-axo", "command="], { encoding: "utf8" });
    return out.includes(`${SANDBOX_APP}/`) || out.includes(SANDBOX_SRC);
  } catch {
    return false;
  }
}

function stripSecretKeys(value) {
  if (Array.isArray(value)) return value.map(stripSecretKeys);
  if (!value || typeof value !== "object") return value;
  const out = {};
  for (const [k, v] of Object.entries(value)) {
    if (SECRET_KEY_PATTERN.test(k)) continue;
    out[k] = stripSecretKeys(v);
  }
  return out;
}

function readJsonIfExists(filePath) {
  try {
    if (!fs.existsSync(filePath)) return null;
    return JSON.parse(fs.readFileSync(filePath, "utf8"));
  } catch {
    return null;
  }
}

function copyFileSafe(src, dst, mode = 0o600, { clone = false } = {}) {
  if (!fs.existsSync(src)) return false;
  assertIsolatedTarget(dst);
  fs.mkdirSync(path.dirname(dst), { recursive: true });
  if (fs.existsSync(dst)) {
    try {
      fs.chmodSync(dst, 0o600);
    } catch {
      // Ignore if already writable or special
    }
  }
  if (clone) {
    try {
      fs.copyFileSync(src, dst, fs.constants.COPYFILE_FICLONE);
    } catch {
      fs.copyFileSync(src, dst);
    }
  } else {
    fs.copyFileSync(src, dst);
  }
  fs.chmodSync(dst, mode);
  return true;
}

function copyDirSafe(src, dst) {
  if (!fs.existsSync(src) || !fs.statSync(src).isDirectory()) return false;
  assertIsolatedTarget(dst);
  fs.rmSync(dst, { recursive: true, force: true });
  fs.cpSync(src, dst, { recursive: true });
  return true;
}

/**
 * Sync minimal Antigravity profile sign-in & settings files from live into sandbox.
 * Deliberately excludes conversations/, brain/, log/, crashes/, daemon/, cache/,
 * mcp/, omb-skills/, annotations/, implicit/, and conversation_summaries.db* so
 * sandbox Antigravity stays isolated from live sessions.
 */
function syncAntigravityProfiles() {
  const liveAgRoot = path.join(LIVE_DATA, "providers", "antigravity");
  if (!fs.existsSync(liveAgRoot) || !fs.statSync(liveAgRoot).isDirectory()) return [];

  const allowFiles = [
    ["antigravity-acp", "acp_token.json"],
    ["antigravity-acp", "antigravity-oauth-token"],
    ["antigravity-acp", "settings.json"],
    ["antigravity-acp", "installation_id"],
    ["config", "config.json"],
    ["config", ".migrated"],
  ];

  const syncedProfiles = [];
  for (const entry of fs.readdirSync(liveAgRoot, { withFileTypes: true })) {
    if (!entry.isDirectory() || !/^[a-f0-9]{64}$/i.test(entry.name)) continue;
    const srcProfile = path.join(liveAgRoot, entry.name);
    const dstProfile = path.join(SANDBOX_DATA, "providers", "antigravity", entry.name);
    assertIsolatedTarget(dstProfile);
    fs.mkdirSync(path.join(dstProfile, "antigravity-acp"), { recursive: true, mode: 0o700 });
    fs.mkdirSync(path.join(dstProfile, "config"), { recursive: true, mode: 0o700 });
    fs.chmodSync(dstProfile, 0o700);
    fs.chmodSync(path.join(dstProfile, "antigravity-acp"), 0o700);

    let copiedCount = 0;
    for (const relParts of allowFiles) {
      const srcFile = path.join(srcProfile, ...relParts);
      const dstFile = path.join(dstProfile, ...relParts);
      if (copyFileSafe(srcFile, dstFile, 0o600)) copiedCount += 1;
    }
    if (copiedCount > 0) {
      syncedProfiles.push(`${entry.name.slice(0, 8)}… (${copiedCount} files)`);
    }
  }
  return syncedProfiles;
}

/**
 * Clone the active managed Antigravity CLI release from `~/.openmausbot/tools/antigravity-acp`
 * into `sandbox-data/tools/antigravity-acp` via APFS copy-on-write (`COPYFILE_FICLONE`) when
 * the sandbox does not already have a valid active release installed. Avoids a ~220 MB
 * re-download on first boot or after sandbox reset while preserving full file isolation.
 */
function syncAntigravityRuntimes() {
  const liveToolsRoot = path.join(LIVE_DATA, "tools", "antigravity-acp");
  if (!fs.existsSync(liveToolsRoot) || !fs.statSync(liveToolsRoot).isDirectory()) return null;

  const platformDir = `${process.platform}-${process.arch}`;
  const livePlatRoot = path.join(liveToolsRoot, platformDir);
  if (!fs.existsSync(livePlatRoot) || !fs.statSync(livePlatRoot).isDirectory()) return null;

  const sandboxPlatRoot = path.join(SANDBOX_DATA, "tools", "antigravity-acp", platformDir);
  assertIsolatedTarget(sandboxPlatRoot);

  // If sandbox already has a complete active release (e.g. a newer CLI version), keep it.
  const existingActive = readJsonIfExists(path.join(sandboxPlatRoot, "active.json"));
  if (typeof existingActive?.releaseId === "string" && /^[a-f0-9]{64}$/i.test(existingActive.releaseId)) {
    const existingRecord = readJsonIfExists(
      path.join(sandboxPlatRoot, "versions", existingActive.releaseId, ".install-complete.json"),
    );
    const existingBin = existingRecord?.executable?.name
      ? path.join(sandboxPlatRoot, "versions", existingActive.releaseId, existingRecord.executable.name)
      : null;
    if (existingBin && fs.existsSync(existingBin)) {
      return `existing (${existingRecord.version ?? existingActive.releaseId.slice(0, 8)})`;
    }
  }

  const liveActive = readJsonIfExists(path.join(livePlatRoot, "active.json"));
  if (typeof liveActive?.releaseId !== "string" || !/^[a-f0-9]{64}$/i.test(liveActive.releaseId)) {
    return null;
  }

  const releaseId = liveActive.releaseId;
  const liveReleaseDir = path.join(livePlatRoot, "versions", releaseId);
  const liveRecord = readJsonIfExists(path.join(liveReleaseDir, ".install-complete.json"));
  if (!liveRecord || !fs.existsSync(liveReleaseDir)) return null;

  const sandboxReleaseDir = path.join(sandboxPlatRoot, "versions", releaseId);
  assertIsolatedTarget(sandboxReleaseDir);
  if (fs.existsSync(sandboxReleaseDir)) {
    try {
      fs.chmodSync(sandboxReleaseDir, 0o700);
    } catch {
      // Ignore
    }
    fs.rmSync(sandboxReleaseDir, { recursive: true, force: true });
  }
  fs.mkdirSync(sandboxReleaseDir, { recursive: true, mode: 0o700 });

  for (const entry of fs.readdirSync(liveReleaseDir, { withFileTypes: true })) {
    if (!entry.isFile()) continue;
    const srcFile = path.join(liveReleaseDir, entry.name);
    const dstFile = path.join(sandboxReleaseDir, entry.name);
    const srcMode = fs.statSync(srcFile).mode & 0o777;
    copyFileSafe(srcFile, dstFile, srcMode || 0o644, { clone: true });
  }
  // Seal directory to match Antigravity CLI release permissions
  if (process.platform !== "win32") {
    fs.chmodSync(sandboxReleaseDir, 0o555);
  }

  copyFileSafe(path.join(livePlatRoot, "active.json"), path.join(sandboxPlatRoot, "active.json"), 0o600);
  if (!fs.existsSync(path.join(sandboxPlatRoot, "cli-first.json"))) {
    copyFileSafe(path.join(livePlatRoot, "cli-first.json"), path.join(sandboxPlatRoot, "cli-first.json"), 0o600);
  }
  return `cloned (${liveRecord.version ?? releaseId.slice(0, 8)})`;
}

/** Read live default bot's modelSelection (strictly instanceId/model/variant/effort) from ~/.openmausbot. */
function readLiveDefaultModelSelection() {
  const liveBots = readJsonIfExists(path.join(LIVE_DATA, "bots.json"));
  if (!Array.isArray(liveBots) || liveBots.length === 0) return null;

  const defaultBotMeta = readJsonIfExists(path.join(LIVE_DATA, "default-bot.json"));
  const defaultBotId = defaultBotMeta?.places?.[""];
  const candidate =
    liveBots.find((b) => b?.id && b.id === defaultBotId && b.modelSelection?.instanceId && b.modelSelection?.model) ??
    liveBots.find((b) => b?.name === "MausBot" && b.modelSelection?.instanceId && b.modelSelection?.model) ??
    liveBots.find((b) => b?.modelSelection?.instanceId === "antigravity" && b.modelSelection?.model);

  if (!candidate?.modelSelection) return null;
  const ms = candidate.modelSelection;
  const clean = { instanceId: String(ms.instanceId), model: String(ms.model) };
  if (typeof ms.variant === "string" && ms.variant.trim()) clean.variant = ms.variant.trim();
  if (typeof ms.effort === "string" && ms.effort.trim()) clean.effort = ms.effort.trim();
  return clean;
}

/** Sync local model settings & safe non-secret preferences from ~/.openmausbot -> sandbox-data. */
function syncLocalConfigs() {
  const synced = [];

  // 1. Merge safe fields from ~/.openmausbot/config.json -> sandbox-data/config.json
  const liveCfg = readJsonIfExists(path.join(LIVE_DATA, "config.json"));
  const sandboxCfgPath = path.join(SANDBOX_DATA, "config.json");
  const sandboxCfg = readJsonIfExists(sandboxCfgPath) ?? {};
  if (liveCfg && typeof liveCfg === "object") {
    const nextCfg = { ...sandboxCfg };
    const safeTopSections = [
      "profile",
      "onboarding",
      "features",
      "newBots",
      "decider",
      "helpers",
      "imageGen",
      "tts",
      "live",
      "budgets",
      "cacheKeepWarm",
    ];
    for (const section of safeTopSections) {
      if (liveCfg[section] && typeof liveCfg[section] === "object") {
        nextCfg[section] = stripSecretKeys(liveCfg[section]);
      }
    }
    if (liveCfg.instances && typeof liveCfg.instances === "object") {
      const safeInstances = {};
      for (const [id, inst] of Object.entries(liveCfg.instances)) {
        if (!inst || typeof inst !== "object") continue;
        const clean = {};
        if (typeof inst.driver === "string") clean.driver = inst.driver;
        if (typeof inst.displayName === "string") clean.displayName = inst.displayName;
        if (typeof inst.icon === "string") clean.icon = inst.icon;
        if (typeof inst.access === "string") clean.access = inst.access;
        if (inst.config && typeof inst.config === "object") {
          const cleanCfg = stripSecretKeys(inst.config);
          if (Object.keys(cleanCfg).length > 0) clean.config = cleanCfg;
        }
        if (Object.keys(clean).length > 0) safeInstances[id] = clean;
      }
      if (Object.keys(safeInstances).length > 0) nextCfg.instances = safeInstances;
    }
    assertIsolatedTarget(sandboxCfgPath);
    fs.writeFileSync(sandboxCfgPath, `${JSON.stringify(nextCfg, null, 2)}\n`);
    fs.chmodSync(sandboxCfgPath, 0o600);
    synced.push("config.json (profile/onboarding/features/instances)");
  }

  // 2. Sync language preference
  if (copyFileSafe(path.join(LIVE_DATA, "person-languages.json"), path.join(SANDBOX_DATA, "person-languages.json"), 0o600)) {
    synced.push("person-languages.json");
  }

  // 3. Sync provider engine metadata & model catalogs
  const liveProviders = path.join(LIVE_DATA, "providers");
  const sandboxProviders = path.join(SANDBOX_DATA, "providers");
  if (copyFileSafe(path.join(liveProviders, "engine-status.json"), path.join(sandboxProviders, "engine-status.json"), 0o600)) {
    synced.push("providers/engine-status.json");
  }
  if (copyFileSafe(path.join(liveProviders, "engine-updates.json"), path.join(sandboxProviders, "engine-updates.json"), 0o600)) {
    synced.push("providers/engine-updates.json");
  }
  if (copyDirSafe(path.join(liveProviders, "engine-models"), path.join(sandboxProviders, "engine-models"))) {
    synced.push("providers/engine-models/");
  }
  if (copyDirSafe(path.join(liveProviders, "model-manifest"), path.join(sandboxProviders, "model-manifest"))) {
    synced.push("providers/model-manifest/");
  }

  // 4. Sync Antigravity isolated sign-in/settings & managed CLI runtime (APFS clone)
  const agProfiles = syncAntigravityProfiles();
  if (agProfiles.length > 0) {
    synced.push(`providers/antigravity (${agProfiles.join(", ")})`);
  }
  const agRuntime = syncAntigravityRuntimes();
  if (agRuntime) {
    synced.push(`tools/antigravity-acp (${agRuntime})`);
  }

  // 5. Sync non-secret Electron desktop UI prefs (dismissed banners, window size, CLI probe cache)
  for (const name of ["desktop-prefs.json", "window-state.json", "engine-probes.json"]) {
    if (copyFileSafe(path.join(LIVE_APP_SUPPORT, name), path.join(SANDBOX_USERDATA, name), 0o600)) {
      synced.push(`sandbox-userdata/${name}`);
    }
  }

  return synced;
}

function isFactoryDefaultModel(ms) {
  if (!ms || typeof ms !== "object") return true;
  if (ms.instanceId === "chatgpt" && ms.model === "gpt-6-astra") return true;
  if (ms.instanceId === "claude" && ms.model === "claude-sonnet-5") return true;
  return false;
}

/** Remove any legacy synthetic non-UUID bots/threads and sync live default modelSelection onto stock sandbox bots. */
function cleanupLegacySyntheticBots(liveDefaultModelSelection) {
  const botsPath = path.join(SANDBOX_DATA, "bots.json");
  let primaryBotId = null;
  let updatedModelBots = [];

  if (fs.existsSync(botsPath)) {
    const parsed = readJsonIfExists(botsPath);
    if (Array.isArray(parsed)) {
      const cleaned = parsed
        .filter((bot) => bot && !LEGACY_SYNTHETIC_BOT_IDS.has(bot.id))
        .map((bot) => {
          const next = { ...bot };
          if (Array.isArray(next.tasks)) {
            next.tasks = next.tasks.filter((t) => t && !LEGACY_SYNTHETIC_THREAD_IDS.includes(t.threadId));
          }
          if (LEGACY_SYNTHETIC_THREAD_IDS.includes(next.threadId)) {
            next.threadId = next.mainThreadKept?.id ?? next.tasks?.[0]?.threadId ?? next.threadId;
          }
          if (liveDefaultModelSelection && (next.defaultBot || next.name === "MausBot" || isFactoryDefaultModel(next.modelSelection))) {
            next.modelSelection = { ...liveDefaultModelSelection };
            updatedModelBots.push(next.name ?? next.id);
          }
          return next;
        });

      const primary = cleaned.find((b) => b?.defaultBot || b?.name === "MausBot" || b?.chiefOfStaff) ?? cleaned[0];
      if (primary?.id) primaryBotId = primary.id;

      assertIsolatedTarget(botsPath);
      fs.writeFileSync(botsPath, JSON.stringify(cleaned));
      fs.chmodSync(botsPath, 0o600);
    }
  }

  // Clean up legacy synthetic rows from messages.db if present
  const dbPath = path.join(SANDBOX_DATA, "messages.db");
  if (fs.existsSync(dbPath)) {
    try {
      const inList = LEGACY_SYNTHETIC_THREAD_IDS.map((id) => `'${id}'`).join(", ");
      const sql = [
        "BEGIN TRANSACTION;",
        `DELETE FROM messages WHERE thread_id IN (${inList});`,
        `DELETE FROM thread_state WHERE thread_id IN (${inList});`,
        "COMMIT;",
      ].join("\n");
      execFileSync("sqlite3", [dbPath], { input: `${sql}\n`, stdio: ["pipe", "pipe", "pipe"] });
    } catch {
      // Ignore if messages table does not exist yet
    }
  }

  // Clean up legacy synthetic bot workspace dirs
  for (const botId of LEGACY_SYNTHETIC_BOT_IDS) {
    const oldDir = path.join(SANDBOX_DATA, "workspaces", botId);
    if (fs.existsSync(oldDir)) {
      assertIsolatedTarget(oldDir);
      fs.rmSync(oldDir, { recursive: true, force: true });
    }
  }

  return { primaryBotId, updatedModelBots };
}

/** Generate a crisp 320x180 RGBA PNG without external dependencies. */
function buildDemoPngBuffer() {
  const width = 320;
  const height = 180;
  const stride = width * 4 + 1;
  const raw = Buffer.alloc(stride * height);

  for (let y = 0; y < height; y += 1) {
    const rowStart = y * stride;
    raw[rowStart] = 0;
    for (let x = 0; x < width; x += 1) {
      const px = rowStart + 1 + x * 4;
      let r = 20;
      let g = 24;
      let b = 36;
      const a = 255;

      if (y < 24) {
        r = 30; g = 36; b = 52;
      } else if (x >= 12 && x < 104 && y >= 34 && y < 168) {
        r = 34; g = 48; b = 74;
        if (y >= 48 && y < 62 && x >= 22 && x < 92) { r = 68; g = 132; b = 244; }
        else if (y >= 72 && y < 96 && x >= 22 && x < 84) { r = 49; g = 66; b = 98; }
      } else if (x >= 114 && x < 236 && y >= 34 && y < 168) {
        r = 28; g = 52; b = 48;
        if (y >= 48 && y < 56 && x >= 126 && x < 216) { r = 72; g = 199; b = 142; }
        else if (y >= 66 && y < 74 && x >= 126 && x < 198) { r = 120; g = 214; b = 176; }
        else if (y >= 84 && y < 92 && x >= 126 && x < 224) { r = 92; g = 166; b = 232; }
        else if (y >= 102 && y < 110 && x >= 126 && x < 186) { r = 190; g = 148; b = 244; }
      } else if (x >= 244 && x < 308 && y >= 34 && y < 168) {
        r = 38; g = 36; b = 62;
        if ((y >= 48 && y < 56) || (y >= 64 && y < 72) || (y >= 80 && y < 88) || (y >= 96 && y < 104)) {
          if (x >= 254 && x < 296) { r = 142; g = 138; b = 212; }
        }
      }

      raw[px] = r; raw[px + 1] = g; raw[px + 2] = b; raw[px + 3] = a;
    }
  }

  const crcTable = new Uint32Array(256);
  for (let n = 0; n < 256; n += 1) {
    let c = n;
    for (let k = 0; k < 8; k += 1) c = (c & 1) ? (0xedb88320 ^ (c >>> 1)) : (c >>> 1);
    crcTable[n] = c >>> 0;
  }
  const crc32 = (buf) => {
    let c = 0xffffffff;
    for (let i = 0; i < buf.length; i += 1) c = crcTable[(c ^ buf[i]) & 0xff] ^ (c >>> 8);
    return (c ^ 0xffffffff) >>> 0;
  };
  const chunk = (type, data) => {
    const typeBuf = Buffer.from(type, "ascii");
    const lenBuf = Buffer.alloc(4);
    lenBuf.writeUInt32BE(data.length, 0);
    const crcBuf = Buffer.alloc(4);
    crcBuf.writeUInt32BE(crc32(Buffer.concat([typeBuf, data])), 0);
    return Buffer.concat([lenBuf, typeBuf, data, crcBuf]);
  };

  const ihdr = Buffer.alloc(13);
  ihdr.writeUInt32BE(width, 0);
  ihdr.writeUInt32BE(height, 4);
  ihdr[8] = 8; ihdr[9] = 6; ihdr[10] = 0; ihdr[11] = 0; ihdr[12] = 0;

  return Buffer.concat([
    Buffer.from([0x89, 0x50, 0x4e, 0x47, 0x0d, 0x0a, 0x1a, 0x0a]),
    chunk("IHDR", ihdr),
    chunk("IDAT", zlib.deflateSync(raw, { level: 6 })),
    chunk("IEND", Buffer.alloc(0)),
  ]);
}

function writeSeedFile(absPath, content, mode = 0o644) {
  assertIsolatedTarget(absPath);
  fs.mkdirSync(path.dirname(absPath), { recursive: true });
  fs.writeFileSync(absPath, content);
  fs.chmodSync(absPath, mode);
}

function seedSampleWorkspaceFiles(workspaceDir) {
  writeSeedFile(
    path.join(workspaceDir, "README.md"),
    `# OpenMausBot 隔离测试沙盒 · IDE 示例工作区

本目录提供多类型示例文件，用于快速测试右侧栏 IDE 的布局切换、拖拽分栏、多标签预览与编辑保存能力（不预装额外假机器人或假对话）。

## 快捷验收清单

| 测试场景 | 推荐打开文件 | 预期效果 |
| --- | --- | --- |
| 默认布局（内容紧邻对话） | 拖宽右侧栏打开 \`README.md\` | 屏幕顺序为：对话流 → 文件内容 → 目录树 |
| 2×2 布局切换与一键对调 | 工具栏对调按钮 / 布局菜单 | 支持内容左·目录右、目录左·内容右、上下分屏 |
| 代码高亮与行号编辑 | \`src/components/SplitPane.tsx\` | 皮肤自校准图标 + Shiki 高亮 + Zed 状态栏 |
| 同名标签消歧 | 同时打开 \`src/index.ts\` 与 \`src/components/index.ts\` | 标签自动带父目录名消歧 |
| SVG 实时草稿预览 | \`assets/architecture-diagram.svg\` | 预览 / 源码 / 编辑三态切换 |
| PNG 图片预览 | \`assets/sample-preview.png\` | 棋盘格认证 Blob 预览 |
| 权限位保留保存 | \`scripts/check.sh\` (\`0755\`) | 保存后保持可执行权限 |
| 点文件开关 | \`.env.example\` | 眼睛按钮显示 / 隐藏 |
| 二进制拦截保护 | \`fixtures/sample-binary.bin\` | 安全拦截并提示访达定位 |
`,
  );

  writeSeedFile(
    path.join(workspaceDir, "docs/layout-checklist.md"),
    `# IDE 布局与视觉验收清单

1. **默认布局**：宽幅下「对话流 → 文件内容 → 目录树」，内容紧邻对话不隔断。
2. **一键对调**：点击工具栏 \`⇄\` / \`⇅\` 瞬间互换目录与内容位置。
3. **窄栏上下分屏**：默认 400px 窄侧栏切到「目录上·内容下」或「内容上·目录下」，同时看到目录与满宽代码。
4. **拖拽分割线**：拖动分割线调节宽度/高度，双击重置当前轴，切换明暗皮肤确认对比度清晰。
`,
  );

  writeSeedFile(
    path.join(workspaceDir, "docs/architecture.md"),
    `# 沙盒项目架构说明

\`\`\`mermaid
flowchart LR
  Chat["左侧对话流"] --> Editor["文件内容 / 编辑器 (紧邻对话)"]
  Editor <-->|可拖拽分割线| Tree["目录树 (左/右/上/下)"]
\`\`\`
`,
  );

  writeSeedFile(
    path.join(workspaceDir, "src/index.ts"),
    `import { createSplitLayout, swapLayout, type SplitLayout } from "./components/index";

export interface SandboxSession {
  id: string;
  layout: SplitLayout;
  openFiles: string[];
}

export function bootDemoSession(): SandboxSession {
  const initial = createSplitLayout("tree-right");
  return {
    id: "sandbox-ide-demo",
    layout: initial.layout,
    openFiles: ["README.md", "src/components/SplitPane.tsx"],
  };
}

export function flipSessionLayout(session: SandboxSession): SandboxSession {
  return { ...session, layout: swapLayout(session.layout) };
}
`,
  );

  writeSeedFile(
    path.join(workspaceDir, "src/components/index.ts"),
    `export { createSplitLayout, swapLayout, clampPaneSize, type SplitLayout, type SplitConfig } from "./SplitPane";\n`,
  );

  writeSeedFile(
    path.join(workspaceDir, "src/components/SplitPane.tsx"),
    `export type SplitLayout = "tree-right" | "tree-left" | "tree-top" | "tree-bottom";

export interface SplitConfig {
  layout: SplitLayout;
  treeSize: number;
  minTreeSize: number;
  maxTreeSize: number;
}

export function createSplitLayout(layout: SplitLayout = "tree-right"): SplitConfig {
  const horizontal = layout === "tree-right" || layout === "tree-left";
  return {
    layout,
    treeSize: horizontal ? 220 : 190,
    minTreeSize: horizontal ? 160 : 110,
    maxTreeSize: horizontal ? 460 : 420,
  };
}

export function swapLayout(layout: SplitLayout): SplitLayout {
  switch (layout) {
    case "tree-right": return "tree-left";
    case "tree-left": return "tree-right";
    case "tree-top": return "tree-bottom";
    case "tree-bottom": return "tree-top";
  }
}

export function clampPaneSize(config: SplitConfig, requested: number): number {
  if (!Number.isFinite(requested)) return config.treeSize;
  return Math.round(Math.min(config.maxTreeSize, Math.max(config.minTreeSize, requested)));
}
`,
  );

  writeSeedFile(
    path.join(workspaceDir, "src/styles/theme.css"),
    `:root {
  --ide-accent: var(--color-accent);
  --ide-edge: var(--color-edge);
}

.ide-split[data-layout="tree-right"] {
  display: flex;
  flex-direction: row;
}
`,
  );

  writeSeedFile(
    path.join(workspaceDir, "config/settings.json"),
    `${JSON.stringify({ sandbox: true, defaultLayout: "tree-right", patchset: ["PATCH-001", "PATCH-002", "PATCH-003", "PATCH-004", "PATCH-005"] }, null, 2)}\n`,
  );

  writeSeedFile(
    path.join(workspaceDir, "scripts/check.sh"),
    `#!/usr/bin/env bash\nset -euo pipefail\necho "Sandbox sample script (0755 mode preserved on edit/save)"\n`,
    0o755,
  );

  writeSeedFile(
    path.join(workspaceDir, "assets/architecture-diagram.svg"),
    `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 640 220" width="640" height="220">
  <rect width="640" height="220" rx="16" fill="#131722"/>
  <rect x="20" y="24" width="160" height="172" rx="10" fill="#1f293d" stroke="#3b82f6" stroke-width="1.5"/>
  <text x="100" y="102" text-anchor="middle" fill="#e2e8f0" font-family="system-ui,sans-serif" font-size="15" font-weight="600">对话流 (Chat)</text>
  <text x="100" y="126" text-anchor="middle" fill="#94a3b8" font-family="system-ui,sans-serif" font-size="11">左侧提问与审阅</text>
  <rect x="196" y="24" width="276" height="172" rx="10" fill="#172f2c" stroke="#10b981" stroke-width="2"/>
  <text x="334" y="102" text-anchor="middle" fill="#ecfdf5" font-family="system-ui,sans-serif" font-size="15" font-weight="600">文件内容 / 编辑器</text>
  <text x="334" y="126" text-anchor="middle" fill="#6ee7b7" font-family="system-ui,sans-serif" font-size="11">默认紧邻对话 · 视线零跨越</text>
  <rect x="488" y="24" width="132" height="172" rx="10" fill="#23203d" stroke="#818cf8" stroke-width="1.5"/>
  <text x="554" y="102" text-anchor="middle" fill="#e0e7ff" font-family="system-ui,sans-serif" font-size="15" font-weight="600">目录树</text>
  <text x="554" y="126" text-anchor="middle" fill="#a5b4fc" font-family="system-ui,sans-serif" font-size="11">可切左/右/上/下</text>
</svg>\n`,
  );

  writeSeedFile(path.join(workspaceDir, "assets/sample-preview.png"), buildDemoPngBuffer());

  writeSeedFile(
    path.join(workspaceDir, "data/metrics.csv"),
    `module,before_bytes,after_bytes,tools_count,dropped_at_55kb\nagents,38888,17541,57,0\nbrowser,10796,6331,32,0\ndata,4817,1611,5,0\ncomputer,143800,26706,62,0\ncomposio,23269,2704,7,0\n`,
  );

  writeSeedFile(
    path.join(workspaceDir, "fixtures/sample-binary.bin"),
    Buffer.from([0x00, 0x61, 0x73, 0x6d, 0x01, 0x00, 0x00, 0x00, 0xde, 0xad, 0xbe, 0xef, 0x00, 0xff]),
  );

  writeSeedFile(
    path.join(workspaceDir, ".env.example"),
    `# Dotfile fixture for testing the "Show dotfiles" toggle\nSANDBOX_MODE=isolated\nDEFAULT_IDE_LAYOUT=tree-right\n`,
  );
}

function seedSecondarySampleRepo(repoDir) {
  writeSeedFile(
    path.join(repoDir, "README.md"),
    `# 第二个示例项目目录（测试目录切换用）\n\n点击右侧栏顶部「选目录」选择本文件夹，即可测试工作区切换与「最近打开」记忆功能。\n`,
  );
  writeSeedFile(
    path.join(repoDir, "hello.py"),
    `def greet(layout: str = "tree-right") -> str:\n    return f"Testing OpenMausBot IDE in {layout} layout!"\n`,
  );
  writeSeedFile(
    path.join(repoDir, "query.sql"),
    `SELECT module, before_bytes, after_bytes FROM tool_budget_metrics ORDER BY before_bytes DESC;\n`,
  );
}

function main() {
  assertIsolatedTarget(SANDBOX_DATA);
  assertIsolatedTarget(SANDBOX_USERDATA);

  if (isSandboxRunning()) {
    console.error("错误：隔离测试版正在运行中，请先停止隔离测试版再同步配置与填充示例文件。");
    process.exit(1);
  }

  fs.mkdirSync(SANDBOX_DATA, { recursive: true });
  fs.mkdirSync(SANDBOX_USERDATA, { recursive: true });

  const synced = syncLocalConfigs();
  const liveDefaultModel = readLiveDefaultModelSelection();
  const { primaryBotId, updatedModelBots } = cleanupLegacySyntheticBots(liveDefaultModel);

  const seededDirs = [];
  if (primaryBotId) {
    const primaryWs = path.join(SANDBOX_DATA, "workspaces", primaryBotId);
    seedSampleWorkspaceFiles(primaryWs);
    seededDirs.push(primaryWs);
  }
  const extraRepo = path.join(SANDBOX_DATA, "workspaces", "ide-sample-repo");
  seedSecondarySampleRepo(extraRepo);
  seededDirs.push(extraRepo);

  console.log("==> 隔离测试版模型配置同步与示例项目填充完成（不预装额外假机器人）：");
  console.log(`    已同步本机配置 : ${synced.length > 0 ? synced.join(", ") : "(未检测到可同步的本机配置)"}`);
  if (liveDefaultModel) {
    const modelLabel = `${liveDefaultModel.instanceId} / ${liveDefaultModel.model}${liveDefaultModel.variant ? ` (${liveDefaultModel.variant})` : ""}`;
    console.log(`    默认模型已对齐 : ${modelLabel}${updatedModelBots.length > 0 ? ` -> [${updatedModelBots.join(", ")}]` : ""}`);
  }
  console.log(`    示例项目目录   : ${seededDirs.join(" | ")}`);
}

main();
