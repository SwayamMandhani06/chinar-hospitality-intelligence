/**
 * Normal local development launcher for Chinar Hospitality Intelligence.
 * Starts or verifies PostgreSQL (port 5433), FastAPI backend (port 8001),
 * and Next.js frontend (port 3001) without resetting or reimporting data.
 */

import { spawn, spawnSync } from "node:child_process";
import { existsSync } from "node:fs";
import net from "node:net";
import path from "node:path";
import process from "node:process";

const ROOT = process.cwd();
const isWin = process.platform === "win32";
const pythonBin = path.join(ROOT, ".venv", isWin ? "Scripts" : "bin", isWin ? "python.exe" : "python");

function checkFile(rel, hint) {
  if (!existsSync(path.join(ROOT, rel))) {
    console.error(`[chinar] Missing ${rel}. ${hint}`);
    process.exit(1);
  }
}

function isPortListening(port) {
  return new Promise((resolve) => {
    const sock = new net.Socket();
    sock.setTimeout(800);
    sock.once("connect", () => {
      sock.destroy();
      resolve(true);
    });
    sock.once("timeout", () => {
      sock.destroy();
      resolve(false);
    });
    sock.once("error", () => {
      resolve(false);
    });
    sock.connect(port, "127.0.0.1");
  });
}

function ensurePortFree(port, name) {
  return new Promise((resolve, reject) => {
    const srv = net.createServer();
    srv.once("error", (err) => {
      reject(
        new Error(
          `Port ${port} (${name}) is already in use (${err.code}). Stop the conflicting process before running npm run dev.`,
        ),
      );
    });
    srv.once("listening", () => {
      srv.close(() => resolve());
    });
    srv.listen(port, "127.0.0.1");
  });
}

function prefixStream(stream, tag, out) {
  let buf = "";
  stream.on("data", (chunk) => {
    buf += chunk.toString();
    const lines = buf.split(/\r?\n/);
    buf = lines.pop() ?? "";
    for (const line of lines) {
      if (line.length > 0) out.write(`[${tag}] ${line}\n`);
    }
  });
  stream.on("end", () => {
    if (buf.length > 0) out.write(`[${tag}] ${buf}\n`);
  });
}

async function main() {
  checkFile(".env", "Copy .env.example to .env and configure local database passwords.");
  checkFile("frontend/.env.local", "Copy frontend/.env.example to frontend/.env.local.");
  checkFile(path.relative(ROOT, pythonBin), "Create the .venv Python environment first.");

  const pgUp = await isPortListening(5433);
  if (!pgUp) {
    console.log("[chinar] PostgreSQL is not listening on 127.0.0.1:5433. Starting existing Compose service...");
    const res = spawnSync(
      "docker",
      ["compose", "-p", "chinar-intelligence", "-f", "compose.yaml", "up", "-d", "--wait", "postgres"],
      { cwd: ROOT, stdio: "inherit" },
    );
    if (res.status !== 0) {
      console.error(
        "[chinar] Could not start PostgreSQL via Docker Compose. Ensure Docker Desktop is running.",
      );
      process.exit(res.status ?? 1);
    }
  } else {
    console.log("[chinar] PostgreSQL detected on 127.0.0.1:5433.");
  }

  try {
    await ensurePortFree(8001, "FastAPI backend");
    await ensurePortFree(3001, "Next.js frontend");
  } catch (err) {
    console.error(`[chinar] ${err.message}`);
    process.exit(1);
  }

  console.log("[chinar] Starting FastAPI (http://127.0.0.1:8001) and Next.js (http://127.0.0.1:3001)...");

  const api = spawn(
    pythonBin,
    [
      "-m",
      "uvicorn",
      "app.main:create_app",
      "--factory",
      "--app-dir",
      "backend",
      "--host",
      "127.0.0.1",
      "--port",
      "8001",
    ],
    {
      cwd: ROOT,
      env: { ...process.env, PYTHONPATH: `${ROOT}${path.delimiter}${path.join(ROOT, "backend")}` },
      stdio: ["ignore", "pipe", "pipe"],
    },
  );

  const npmCmd = isWin ? "npm.cmd" : "npm";
  const web = spawn(npmCmd, ["run", "dev"], {
    cwd: path.join(ROOT, "frontend"),
    shell: isWin,
    stdio: ["ignore", "pipe", "pipe"],
  });

  prefixStream(api.stdout, "api", process.stdout);
  prefixStream(api.stderr, "api", process.stderr);
  prefixStream(web.stdout, "web", process.stdout);
  prefixStream(web.stderr, "web", process.stderr);

  let exiting = false;
  function shutdown(code = 0) {
    if (exiting) return;
    exiting = true;
    for (const child of [api, web]) {
      if (child.exitCode === null) {
        child.kill("SIGTERM");
      }
    }
    setTimeout(() => process.exit(code), 300);
  }

  process.on("SIGINT", () => shutdown(0));
  process.on("SIGTERM", () => shutdown(0));

  api.on("exit", (code) => {
    if (!exiting) {
      console.error(`[chinar] Backend exited with code ${code}. Stopping frontend...`);
      shutdown(code ?? 1);
    }
  });
  web.on("exit", (code) => {
    if (!exiting) {
      console.error(`[chinar] Frontend exited with code ${code}. Stopping backend...`);
      shutdown(code ?? 1);
    }
  });
}

main();
