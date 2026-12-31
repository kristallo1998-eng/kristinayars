// Хэши ассетов Cloudflare Pages в формате wrangler 3 (src/pages/hash.ts):
// blake3(base64(содержимое) + расширение), первые 32 hex-символа.
import fs from "node:fs";
import path from "node:path";
import { createRequire } from "node:module";

const require = createRequire(import.meta.url);
const { hash } = require(path.join(
  process.env.HOME || "", ".cache/cf-deploy/node_modules/blake3-wasm"
));

const root = process.argv[2];
if (!root) process.exit(1);

const out = {};
function walk(dir) {
  for (const ent of fs.readdirSync(dir, { withFileTypes: true })) {
    const abs = path.join(dir, ent.name);
    if (ent.isDirectory()) {
      walk(abs);
    } else if (ent.isFile()) {
      const rel = path.relative(root, abs).split(path.sep).join("/");
      const ext = path.extname(rel).substring(1);
      const b64 = fs.readFileSync(abs).toString("base64");
      out[rel] = hash(b64 + ext).toString("hex").slice(0, 32);
    }
  }
}
walk(root);
process.stdout.write(JSON.stringify(out));
