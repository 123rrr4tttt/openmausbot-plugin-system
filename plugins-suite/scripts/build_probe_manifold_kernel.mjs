#!/usr/bin/env node
/**
 * Build single-source pure kernel `openmausbot-src/shared/probe-manifold/index.ts`
 * into zero-dependency standalone IIFE `ui-suite/probe-manifold-kernel.js`
 * (`window.ProbeManifoldKernel`) with deterministic `@source-sha256` header (`docs/14` §4.2).
 *
 * Canonical composite SHA-256 formula (identical in Node & Python):
 *   files = sorted(f for f in os.listdir(kernel_dir) if f.endswith(".ts") and not f.endswith(".test.ts"))
 *   h = hashlib.sha256()
 *   for f in files:
 *       h.update(f"{f}\n".encode("utf-8"))
 *       h.update((kernel_dir / f).read_bytes())
 *       h.update(b"\n")
 *   sha256_hex = h.hexdigest()
 */

import { createHash } from "node:crypto";
import { existsSync, readdirSync, readFileSync, writeFileSync } from "node:fs";
import { createRequire } from "node:module";
import { dirname, join, resolve } from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";

const SCRIPT_DIR = dirname(fileURLToPath(import.meta.url));
export const REPO_ROOT = resolve(SCRIPT_DIR, "..");
export const KERNEL_DIR = join(REPO_ROOT, "openmausbot-src", "shared", "probe-manifold");
export const ENTRY_FILE = join(KERNEL_DIR, "index.ts");
export const OUT_FILE = join(REPO_ROOT, "ui-suite", "probe-manifold-kernel.js");

export function computeKernelSourceSha256(kernelDir = KERNEL_DIR) {
  const files = readdirSync(kernelDir)
    .filter((f) => f.endsWith(".ts") && !f.endsWith(".test.ts"))
    .sort();
  const hash = createHash("sha256");
  for (const name of files) {
    hash.update(`${name}\n`, "utf8");
    hash.update(readFileSync(join(kernelDir, name)));
    hash.update("\n", "utf8");
  }
  return hash.digest("hex");
}

async function loadEsbuild() {
  const candidates = [
    join(REPO_ROOT, "openmausbot-src", "node_modules", "esbuild"),
    ...(process.env.OMB_NODE_MODULES ? [join(process.env.OMB_NODE_MODULES, "esbuild")] : []),
  ];
  const req = createRequire(import.meta.url);
  for (const cand of candidates) {
    if (existsSync(cand)) {
      const resolved = req.resolve(cand);
      return import(pathToFileURL(resolved).href);
    }
  }
  return import("esbuild");
}

export async function buildProbeManifoldKernel({ minify = true } = {}) {
  const sha256 = computeKernelSourceSha256(KERNEL_DIR);
  const esbuild = await loadEsbuild();
  const header = `/* @source-sha256: ${sha256} */`;
  const footer = [
    "if (typeof window !== 'undefined') { window.ProbeManifoldKernel = ProbeManifoldKernel; }",
    "if (typeof globalThis !== 'undefined') { globalThis.ProbeManifoldKernel = ProbeManifoldKernel; }",
  ].join("\n");

  const result = await esbuild.build({
    entryPoints: [ENTRY_FILE],
    bundle: true,
    write: false,
    format: "iife",
    globalName: "ProbeManifoldKernel",
    platform: "browser",
    target: ["es2022"],
    charset: "utf8",
    minify,
    legalComments: "none",
    banner: { js: header },
    footer: { js: footer },
  });

  const code = result.outputFiles[0].text;
  writeFileSync(OUT_FILE, code, "utf8");
  return { sha256, bytes: Buffer.byteLength(code, "utf8"), outFile: OUT_FILE };
}

export function checkProbeManifoldKernelSync() {
  const expected = computeKernelSourceSha256(KERNEL_DIR);
  if (!existsSync(OUT_FILE)) {
    return { ok: false, expected, actual: null, reason: "missing bundle" };
  }
  const firstLine = readFileSync(OUT_FILE, "utf8").split(/\r?\n/, 1)[0] ?? "";
  const m = firstLine.match(/^\/\*\s*@source-sha256:\s*([0-9a-f]{64})\s*\*\/$/);
  const actual = m ? m[1] : null;
  return { ok: actual === expected, expected, actual };
}

if (import.meta.url === pathToFileURL(process.argv[1] ?? "").href) {
  if (process.argv.includes("--check")) {
    const status = checkProbeManifoldKernelSync();
    if (!status.ok) {
      console.error(`Kernel bundle out of sync: expected=${status.expected}, actual=${status.actual}`);
      process.exit(1);
    }
    console.log(`OK @source-sha256=${status.expected}`);
  } else {
    const minify = !process.argv.includes("--no-minify");
    const info = await buildProbeManifoldKernel({ minify });
    console.log(`Built ${info.outFile} (${info.bytes} bytes) · @source-sha256: ${info.sha256}`);
  }
}
