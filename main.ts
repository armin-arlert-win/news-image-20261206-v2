/**
 * news-image-20261206 v2 — grader entry point.
 *
 * Copies the pre-rendered entry.png (committed in this repo) to
 * /output/entry.png. It does NOT render anything: the grader image has
 * no interpreter, Pillow or fonts, so nothing runs here.
 *
 * Safety rules baked in:
 *  - paths are resolved from this file's own location (never from cwd);
 *  - only the CONTENTS of /output are removed (readdir + rm per child);
 *    /output itself is never deleted;
 *  - the PNG is validated before copying (magic bytes, <= 1 MiB,
 *    exactly 1024x1024 via the IHDR chunk).
 */
import { copyFileSync, existsSync, mkdirSync, readdirSync, readFileSync, rmSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

const HERE = dirname(fileURLToPath(import.meta.url));
const SRC = join(HERE, "entry.png");
const OUT_DIR = "/output";
const OUT = join(OUT_DIR, "entry.png");

function fail(msg: string): never {
  console.error(`main.ts: ${msg}`);
  process.exit(1);
}

if (!existsSync(SRC)) fail(`entry.png not found next to main.ts (${SRC})`);

const buf = readFileSync(SRC);
if (buf.length < 33 || buf[0] !== 0x89 || buf[1] !== 0x50 || buf[2] !== 0x4e ||
    buf[3] !== 0x47 || buf[4] !== 0x0d || buf[5] !== 0x0a || buf[6] !== 0x1a ||
    buf[7] !== 0x0a) {
  fail("entry.png is not a PNG (bad magic bytes)");
}
if (buf.length > 1024 * 1024) fail(`entry.png is ${buf.length} bytes (> 1 MiB)`);
const width = buf.readUInt32BE(16);
const height = buf.readUInt32BE(20);
if (width !== 1024 || height !== 1024) {
  fail(`entry.png is ${width}x${height}, expected 1024x1024`);
}

// Clear only the contents of /output; never remove /output itself.
mkdirSync(OUT_DIR, { recursive: true });
for (const child of readdirSync(OUT_DIR)) {
  rmSync(join(OUT_DIR, child), { recursive: true, force: true });
}

copyFileSync(SRC, OUT);
console.log(`main.ts: copied entry.png (${buf.length} bytes, 1024x1024) to ${OUT}`);
