"use strict";
/* Python one-shot calls of the Zalo bridge (pairing links + hand-off to the bot).
 *
 * Kept out of bridge.js so the round-trip test can drive the real code
 * path without zca-js. The CLIs resolve the repo root from their own file
 * path, so the bridge may be started from any working directory.
 *
 * Env: TRUENEST_PYTHON (default "python" on Windows, "python3" elsewhere),
 *      BOT_DB_PATH (inherited by the CLIs).
 */
const fs = require("node:fs");
const os = require("node:os");
const path = require("node:path");
const { execFile, execFileSync } = require("node:child_process");

const DB_CLI = path.join(__dirname, "db_cli.py");
const SAVE_CLI = path.join(__dirname, "save_cli.py");
const PYTHON = process.env.TRUENEST_PYTHON || (process.platform === "win32" ? "python" : "python3");
const PY_ENV = { ...process.env, PYTHONIOENCODING: "utf-8" };

function lastJson(out) {
  return JSON.parse(String(out).trim().split("\n").pop());
}

function dbCall(...args) {
  try {
    return lastJson(execFileSync(PYTHON, [DB_CLI, ...args], {
      encoding: "utf8", timeout: 15000, env: PY_ENV,
    }));
  } catch (e) {
    console.error("dbCall failed:", e.message);
    return { ok: false, error: "db_unreachable" };
  }
}

function saveCli(args) {
  return new Promise((resolve) => {
    execFile(PYTHON, [SAVE_CLI, ...args], { timeout: 120000, env: PY_ENV },
      (err, stdout) => {
        if (err) { console.error("saveCli failed:", err.message); return resolve(null); }
        try { resolve(lastJson(stdout)); } catch { resolve(null); }
      });
  });
}

async function withTempPhotos(photoBuffers, fn) {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), "zalo-bridge-"));
  try {
    photoBuffers.forEach((buf, i) =>
      fs.writeFileSync(path.join(dir, String(i).padStart(3, "0") + ".jpg"), buf));
    return await fn(dir);
  } finally {
    fs.rmSync(dir, { recursive: true, force: true });
  }
}

const saveDeps = {
  async forwardPost({ tgId, text, photoBuffers }) {
    const tdir = fs.mkdtempSync(path.join(os.tmpdir(), "zb-t-"));
    const txtFile = path.join(tdir, "t.txt");
    fs.writeFileSync(txtFile, text || "", "utf8");
    try {
      return await withTempPhotos(photoBuffers, (dir) =>
        saveCli(["forward", "--tg", String(tgId), "--text-file", txtFile, "--photos", dir]));
    } finally {
      fs.rmSync(tdir, { recursive: true, force: true });
    }
  },
};

module.exports = { PYTHON, dbCall, saveCli, saveDeps };
