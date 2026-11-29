// build_info.json: ön yüz kaynaklarının SHA-256'sı (pytest build'in güncel olduğunu denetler;
// tests/test_ui_static.py aynı dosya kümesini ve satır sonu normalleştirmesini kullanır).
import { createHash } from "node:crypto";
import { readdirSync, readFileSync, statSync, writeFileSync } from "node:fs";
import { join, relative } from "node:path";

const ROOT = new URL("..", import.meta.url).pathname.replace(/^\/([A-Za-z]:)/, "$1");
const FILES = ["index.html", "package.json", "package-lock.json", "tsconfig.json", "vite.config.ts"];

function walk(dir) {
  return readdirSync(dir).flatMap((name) => {
    const path = join(dir, name);
    return statSync(path).isDirectory() ? walk(path) : [path];
  });
}

const paths = [...FILES.map((f) => join(ROOT, f)), ...walk(join(ROOT, "src"))]
  .map((p) => relative(ROOT, p).split("\\").join("/"))
  .sort();
const hash = createHash("sha256");
for (const rel of paths) {
  hash.update(rel + "\n");
  hash.update(readFileSync(join(ROOT, rel)).toString("utf8").replaceAll("\r\n", "\n"));
}
const info = { sources_sha256: hash.digest("hex"), files: paths.length };
writeFileSync(join(ROOT, "../src/bist/ui/static/build_info.json"), JSON.stringify(info, null, 1) + "\n");
console.log("build_info", info);
