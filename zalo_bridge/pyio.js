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
const { execFile, execFileSync, spawn } = require("node:child_process");
const readline = require("node:readline");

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
        if (err) { console.error("saveCli failed:", err.code || err.name || "command"); return resolve(null); }
        try { resolve(lastJson(stdout)); } catch { resolve(null); }
      });
  });
}

class PythonWorker {
  constructor() { this.proc = null; this.pending = new Map(); this.seq = 0; }
  setReferenced(on) {
    if (!this.proc) return;
    const method = on ? "ref" : "unref";
    if (this.proc[method]) this.proc[method]();
    if (this.proc.stdin[method]) this.proc.stdin[method]();
    if (this.proc.stdout[method]) this.proc.stdout[method]();
  }
  start() {
    if (this.proc) return;
    const proc = spawn(PYTHON, [SAVE_CLI, "worker"], {
      env: PY_ENV, stdio: ["pipe", "pipe", "inherit"],
    });
    // The Zalo listener/tick owns the service lifetime. A short-lived CLI
    // driver must be able to exit even though this reusable worker is idle.
    this.setReferenced(false);
    this.proc = proc;
    readline.createInterface({ input: proc.stdout }).on("line", (line) => {
      try {
        const msg = JSON.parse(line); const done = this.pending.get(msg.id);
        if (done) {
          this.pending.delete(msg.id); done.resolve(msg.result);
          if (!this.pending.size) this.setReferenced(false);
        }
      } catch { /* a malformed worker line is ignored */ }
    });
    proc.on("exit", () => {
      if (this.proc === proc) this.proc = null;
      for (const done of this.pending.values()) done.resolve(null);
      this.pending.clear();
    });
  }
  request(cmd, fields = {}) {
    this.start();
    this.setReferenced(true);
    const id = ++this.seq;
    return new Promise((resolve) => {
      this.pending.set(id, { resolve });
      this.proc.stdin.write(JSON.stringify({ id, cmd, ...fields }) + "\n", (err) => {
        if (err) { this.pending.delete(id); resolve(null); }
      });
    });
  }
}

const worker = new PythonWorker();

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
  async forwardPost({ tgId, text, photoBuffers, srcRef }) {
    const src_ref = srcRef;
    const tdir = fs.mkdtempSync(path.join(os.tmpdir(), "zb-t-"));
    const txtFile = path.join(tdir, "t.txt");
    fs.writeFileSync(txtFile, text || "", "utf8");
    try {
      return await withTempPhotos(photoBuffers, (dir) =>
        saveCli(["forward", "--tg", String(tgId), "--text-file", txtFile, "--photos", dir,
          ...(src_ref ? ["--src-ref", src_ref] : [])]));
    } finally {
      fs.rmSync(tdir, { recursive: true, force: true });
    }
  },
  answerToBot(tgId, text, quoteIds, srcRef) {
    return worker.request("answer", { tg_id: tgId, text, quote_ids: quoteIds || [], src_ref: srcRef });
  },
  getRelayRows() { return worker.request("relay_pending"); },
  markRelaySent(rowId, extId) { return worker.request("relay_sent", { row_id: rowId, ext_id: extId }); },
  markRelayFailed(rowId, code, permanent) {
    return worker.request("relay_failed", { row_id: rowId, code, permanent: !!permanent });
  },
};

module.exports = { PYTHON, dbCall, saveCli, saveDeps, PythonWorker };
