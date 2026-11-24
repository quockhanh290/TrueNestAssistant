// Test chấp nhận BRIDGEMON lượt 1 (docs/design/bridgemon-2026-11-24.md, M1 + M3). Viết trước code, Codex không sửa.
// Chạy: node zalo_bridge/test_status.js  -> in "N/N pass", mã thoát 0 khi xanh.
"use strict";
const assert = require("node:assert");
const fs = require("node:fs");
const os = require("node:os");
const path = require("node:path");

const tests = [];
function test(name, fn) { tests.push({ name, fn }); }
function M() { return require("./status.js"); }

function tmpFile() {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), "bridgemon-"));
  return path.join(dir, "status.json");
}
function read(p) { return JSON.parse(fs.readFileSync(p, "utf8")); }
function clock(ms) { const c = { ms }; c.now = () => c.ms; return c; }

// ---------------------------------------------------------------- M1 status.js
test("M1 set writes exactly v/state/since/updated_at/code/tag in whole seconds", () => {
  const p = tmpFile(); const c = clock(1700000000999);
  const st = M().createStatus({ path: p, now: c.now, fs });
  st.set("connecting", { code: 1006 });
  const j = read(p);
  assert.deepStrictEqual(Object.keys(j).sort(), ["code", "since", "state", "tag", "updated_at", "v"]);
  assert.deepStrictEqual(j, { v: 1, state: "connecting", since: 1700000000, updated_at: 1700000000, code: "1006", tag: null });
});

test("M1 file is 0600 and written atomically (no .tmp left behind)", () => {
  const p = tmpFile(); const c = clock(5000);
  const st = M().createStatus({ path: p, now: c.now, fs });
  st.set("unpaired");
  assert.ok(!fs.existsSync(p + ".tmp"));
  if (process.platform !== "win32") assert.strictEqual(fs.statSync(p).mode & 0o777, 0o600);
  const src = fs.readFileSync(path.join(__dirname, "status.js"), "utf8");
  assert.ok(/renameSync\(/.test(src), "write must be tmp + rename");
});

test("M1 same state keeps since; new state moves since; tag/code updated", () => {
  const p = tmpFile(); const c = clock(10000);
  const st = M().createStatus({ path: p, now: c.now, fs });
  st.set("retrying", { tag: "Error:ECONNRESET" });
  c.ms = 70000; st.set("retrying", { tag: "Error:ETIMEDOUT" });
  let j = read(p);
  assert.strictEqual(j.since, 10); assert.strictEqual(j.updated_at, 70); assert.strictEqual(j.tag, "Error:ETIMEDOUT");
  c.ms = 90000; st.set("connected");
  j = read(p);
  assert.strictEqual(j.state, "connected"); assert.strictEqual(j.since, 90); assert.strictEqual(j.tag, null); assert.strictEqual(j.code, null);
});

test("M1 a restarted process keeps since when the first state equals the stored one", () => {
  const p = tmpFile(); const c = clock(100000);
  M().createStatus({ path: p, now: c.now, fs }).set("lost", { tag: "ZaloApiError: Đăng nhập thất bại" });
  c.ms = 400000;
  const st2 = M().createStatus({ path: p, now: c.now, fs });
  st2.set("lost", { tag: "ZaloApiError: Đăng nhập thất bại" });
  assert.strictEqual(read(p).since, 100, "restart must not create a new outage");
  c.ms = 500000; st2.set("connecting");
  assert.strictEqual(read(p).since, 500);
});

test("M1 unknown state throws; the seven known states are accepted", () => {
  const p = tmpFile(); const c = clock(0);
  const st = M().createStatus({ path: p, now: c.now, fs });
  assert.throws(() => st.set("broken"));
  for (const s of ["connecting", "connected", "retrying", "unpaired", "lost", "verify", "kicked"]) st.set(s);
});

test("M1 beat only moves updated_at, and writes nothing before the first set", () => {
  const p = tmpFile(); const c = clock(1000);
  const st = M().createStatus({ path: p, now: c.now, fs });
  st.beat();
  assert.ok(!fs.existsSync(p), "no file before any state is known");
  st.set("connected");
  c.ms = 31000; st.beat();
  const j = read(p);
  assert.strictEqual(j.since, 1); assert.strictEqual(j.updated_at, 31); assert.strictEqual(j.state, "connected");
});

test("M1 a restarted process does not refresh the old file with beat() before its own first set", () => {
  const p = tmpFile(); const c = clock(1000);
  M().createStatus({ path: p, now: c.now, fs }).set("connected");
  c.ms = 900000;
  const st2 = M().createStatus({ path: p, now: c.now, fs });
  st2.beat();
  assert.strictEqual(read(p).updated_at, 1, "old 'connected' must age, so OPSACT can see a hung start");
  st2.set("connecting");
  c.ms = 930000; st2.beat();
  assert.strictEqual(read(p).updated_at, 930);
});

test("M1 tag is scrubbed again (digit runs >= 6) and write errors are swallowed", () => {
  const p = tmpFile(); const c = clock(0);
  const st = M().createStatus({ path: p, now: c.now, fs });
  st.set("lost", { tag: "ZaloApiError: Failed to fetch server info: uid 123456789" });
  assert.ok(!read(p).tag.includes("123456789"));
  assert.ok(read(p).tag.includes("<num>"));
  const broken = { ...fs, writeFileSync: () => { throw Object.assign(new Error("EACCES"), { code: "EACCES" }); } };
  const st2 = M().createStatus({ path: tmpFile(), now: c.now, fs: broken });
  st2.set("connected"); st2.beat();
});

test("M1 snapshot returns the current object; status.js never prints", () => {
  const p = tmpFile(); const c = clock(2000);
  const st = M().createStatus({ path: p, now: c.now, fs });
  st.set("kicked", { code: 3003 });
  assert.deepStrictEqual(st.snapshot(), read(p));
  const src = fs.readFileSync(path.join(__dirname, "status.js"), "utf8");
  assert.ok(!/console\.(log|info|warn|error)/.test(src));
});

// ---------------------------------------------------------------- M3 bridge.js
test("M3 bridge.js writes DATA/status.json, beats every 30 s, and maps every login outcome to a state", () => {
  const src = fs.readFileSync(path.join(__dirname, "bridge.js"), "utf8");
  assert.ok(/require\(["']\.\/status\.js["']\)/.test(src));
  assert.ok(/createStatus\(/.test(src) && /status\.json/.test(src));
  assert.ok(/\.beat\(\)[\s\S]{0,40}30000|30000[\s\S]{0,80}\.beat\(\)/.test(src) || /setInterval\([^)]*beat[^)]*,\s*30000/.test(src),
    "status.beat() every 30000 ms");
  for (const s of ["unpaired", "retrying", "lost", "verify"]) {
    assert.ok(new RegExp(`\\.set\\(\\s*["']${s}["']`).test(src), `bridge.js must set state '${s}'`);
  }
  assert.ok(/onState\s*:/.test(src), "watchListener gets onState from bridge.js");
});

test("M3 bridge.js no longer messages the ops bot", () => {
  const src = fs.readFileSync(path.join(__dirname, "bridge.js"), "utf8");
  assert.ok(!/OPS_BOT_TOKEN/.test(src), "OPS_BOT_TOKEN must be gone");
  assert.ok(!/notifyOps/.test(src), "notifyOps must be gone");
  assert.ok(/tgSend/.test(src), "the broker-bot sender stays");
});

(async () => {
  let pass = 0;
  for (const t of tests) {
    try { await t.fn(); pass += 1; console.log("PASS", t.name); }
    catch (e) { console.log("FAIL", t.name, "-", (e && e.message || String(e)).split("\n")[0]); }
  }
  console.log(`${pass}/${tests.length} pass`);
  process.exit(pass === tests.length ? 0 : 1);
})();
