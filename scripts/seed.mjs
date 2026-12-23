// Rebuild the mock data:  npm run seed
// Drops all tables and re-creates the 300 consumers / 1,500 reviews. Needs `npm run dev` to have run once (for the venv).
import { spawnSync } from "node:child_process";
import { existsSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

const backend = join(dirname(fileURLToPath(import.meta.url)), "..", "backend");
const python = join(backend, ".venv", process.platform === "win32" ? "Scripts/python.exe" : "bin/python");
if (!existsSync(python)) {
  console.error("✖ Back-end environment not found. Run `npm run dev` once first, then try again.");
  process.exit(1);
}
const r = spawnSync(python, ["-m", "app.seed", "--reset", ...process.argv.slice(2)], { cwd: backend, stdio: "inherit" });
process.exit(r.status ?? 1);
