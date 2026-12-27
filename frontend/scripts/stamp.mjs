// Records what the built files were made from, so a Python test can tell if they're stale.
import { createHash } from "node:crypto";
import { readFileSync, readdirSync, writeFileSync } from "node:fs";

const files = [
  "index.html",
  "package-lock.json",
  "vite.config.ts",
  ...["public", "src"].flatMap((dir) =>
    readdirSync(dir, { recursive: true, withFileTypes: true })
      .filter((entry) => entry.isFile())
      .map((entry) => `${entry.parentPath}/${entry.name}`.replaceAll("\\", "/")),
  ),
].sort();
const hash = createHash("sha256");
for (const file of files) hash.update(file).update("\0").update(readFileSync(file)).update("\0");
writeFileSync("../src/mockingbull/web/static/source.sha256", hash.digest("hex") + "\n");
