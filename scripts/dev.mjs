// One command to run Glow Lab:  npm run dev
// First run: creates a Python venv, installs back-end + front-end dependencies.
// Every run: starts FastAPI (port 8000) and Vite (port 5173) together. Ctrl+C stops both.

import { spawn, spawnSync } from "node:child_process";
import { createHash } from "node:crypto";
import { existsSync, readFileSync, writeFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

const root = join(dirname(fileURLToPath(import.meta.url)), "..");
const backend = join(root, "backend");
const frontend = join(root, "frontend");
const isWin = process.platform === "win32";
const venvPython = join(backend, ".venv", isWin ? "Scripts/python.exe" : "bin/python");
const npm = isWin ? "npm.cmd" : "npm";
// Only .cmd files need a shell on Windows. Running python.exe through a shell breaks on
// paths with spaces (this project lives in "Built Projects").
const needsShell = (cmd) => isWin && cmd.endsWith(".cmd");

function run(cmd, args, cwd) {
  const r = spawnSync(cmd, args, { cwd, stdio: "inherit", shell: needsShell(cmd) });
  if (r.status !== 0) {
    console.error(`\n✖ "${cmd} ${args.join(" ")}" failed. See the message above.`);
    process.exit(r.status ?? 1);
  }
}

function findPython() {
  for (const cmd of isWin ? ["py", "python"] : ["python3", "python"]) {
    const r = spawnSync(cmd, ["--version"], { encoding: "utf8" });
    if (r.status === 0) return cmd;
  }
  console.error("✖ Python 3.10+ not found. Install it from https://www.python.org/downloads/");
  process.exit(1);
}

// --- Back end setup (venv + pip, re-run only when requirements.txt changes) ---
if (!existsSync(venvPython)) {
  console.log("▸ Creating Python virtual environment…");
  run(findPython(), ["-m", "venv", ".venv"], backend);
}
const reqFile = join(backend, "requirements.txt");
const stamp = join(backend, ".venv", ".requirements.hash");
const reqHash = createHash("sha256").update(readFileSync(reqFile)).digest("hex");
if (!existsSync(stamp) || readFileSync(stamp, "utf8") !== reqHash) {
  console.log("▸ Installing back-end dependencies…");
  run(venvPython, ["-m", "pip", "install", "--disable-pip-version-check", "-q", "-r", "requirements.txt"], backend);
  writeFileSync(stamp, reqHash);
}

// --- Front end setup ---
if (!existsSync(join(frontend, "node_modules"))) {
  console.log("▸ Installing front-end dependencies…");
  run(npm, ["install", "--no-audit", "--no-fund"], frontend);
}

// --- Start both servers ---
console.log("\n✨ Glow Lab starting");
console.log("   App:      http://localhost:5173");
console.log("   API docs: http://localhost:8000/docs\n");

const children = [
  spawn(venvPython, ["-m", "uvicorn", "app.main:app", "--reload", "--host", "127.0.0.1", "--port", "8000"], {
    cwd: backend,
    stdio: "inherit",
  }),
  spawn(npm, ["run", "dev"], { cwd: frontend, stdio: "inherit", shell: needsShell(npm) }),
];

let stopping = false;
function stopAll(code = 0) {
  if (stopping) return;
  stopping = true;
  for (const c of children) {
    if (isWin) spawnSync("taskkill", ["/pid", String(c.pid), "/T", "/F"], { stdio: "ignore" });
    else c.kill("SIGTERM");
  }
  process.exit(code);
}
children.forEach((c) => c.on("exit", (code) => stopAll(code ?? 0)));
process.on("SIGINT", () => stopAll(0));
process.on("SIGTERM", () => stopAll(0));
