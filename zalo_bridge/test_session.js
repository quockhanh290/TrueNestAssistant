// Test chấp nhận ZALOLISTEN (docs/design/zalolisten-2026-11-24.md, L1-L6). Viết trước khi có code, Codex không sửa.
// Chạy: node zalo_bridge/test_session.js  -> in "N/N pass", mã thoát 0 khi xanh.
// FakeListener chép hành vi zca-js 2.2.0 dist/apis/listen.js (EventEmitter, start({retryOnClose}), closed(code, reason)).
"use strict";
const assert = require("node:assert");
const EventEmitter = require("node:events");
const fs = require("node:fs");
const os = require("node:os");
const path = require("node:path");

const tests = [];
function test(name, fn) { tests.push({ name, fn }); }
function S() { return require("./session.js"); }

const SECRET = "c-SECRET-COOKIE";
const CREDS = { cookie: [{ key: "zpw_sek", value: SECRET }], imei: "imei-SECRET", userAgent: "UA/SECRET" };
function zaloErr(message) { return Object.assign(new Error(message), { name: "ZaloApiError" }); }

class FakeListener extends EventEmitter {
  constructor() { super(); this.starts = []; }
  start(opts) { this.starts.push(opts); }
}
function rig() {
  const t = { now: 0, timers: [], intervals: [], logs: [], ops: [] };
  const api = { listener: new FakeListener() };
  const deps = {
    log: (s) => t.logs.push(String(s)),
    notifyOps: (s) => { t.ops.push(String(s)); return Promise.resolve(true); },
    now: () => t.now,
    setTimer: (fn, ms) => { t.timers.push({ fn, ms }); return t.timers.length; },
    setIntervalFn: (fn, ms) => { t.intervals.push({ fn, ms }); return t.intervals.length; },
    clearIntervalFn: () => {},
  };
  return { t, api, deps };
}
function tickWatch(t, ms) { t.now += ms; for (const i of t.intervals) i.fn(); }

// ---------------------------------------------------------------- L1 / L2 / L4
test("L1 errorTag has name, code and ZaloApiError message, never secrets", () => {
  const { errorTag } = S();
  assert.strictEqual(errorTag(Object.assign(new Error("x"), { code: "ECONNRESET" })), "Error:ECONNRESET");
  assert.strictEqual(errorTag(zaloErr("Đăng nhập thất bại")), "ZaloApiError: Đăng nhập thất bại");
  const long = errorTag(zaloErr("y".repeat(200)));
  assert.ok(long.length <= "ZaloApiError: ".length + 80, long);
  const leak = errorTag(Object.assign(new TypeError("fetch failed"), { cookie: SECRET, imei: CREDS.imei }));
  assert.ok(!leak.includes("SECRET"), leak);
  assert.ok(leak.startsWith("TypeError"), leak);
});

test("L2 only explicit auth rejections are 'rejected'; network and unknown are 'retry'", () => {
  const { classifyLoginError } = S();
  for (const m of ["Đăng nhập thất bại", "Missing required params", "Khởi tạo ngữ cảnh thất bại."]) {
    assert.strictEqual(classifyLoginError(zaloErr(m)), "rejected", m);
  }
  for (const code of ["ECONNRESET", "ETIMEDOUT", "ENOTFOUND", "EAI_AGAIN"]) {
    assert.strictEqual(classifyLoginError(Object.assign(new Error("net"), { code })), "retry", code);
  }
  assert.strictEqual(classifyLoginError(new TypeError("fetch failed")), "retry");
  assert.strictEqual(classifyLoginError(zaloErr("Something else")), "retry");
  assert.strictEqual(classifyLoginError(new Error("weird")), "retry");
});

test("L4 backoff 5s doubling, capped at 300s", () => {
  const { backoffMs } = S();
  assert.deepStrictEqual([0, 1, 2, 3, 4, 5, 6, 9].map(backoffMs),
    [5000, 10000, 20000, 40000, 80000, 160000, 300000, 300000]);
});

// ---------------------------------------------------------------- L3
function credDir() {
  const d = fs.mkdtempSync(path.join(os.tmpdir(), "zl-"));
  const p = path.join(d, "zalo-credentials.json");
  fs.writeFileSync(p, JSON.stringify(CREDS));
  return { d, p };
}
const NOW = Date.UTC(2026, 10, 24, 4, 57, 26);   // 2026-11-24T04:57:26Z

test("L3 ok login returns api and keeps the file", async () => {
  const { p } = credDir();
  let got = null;
  const zalo = { login: async (c) => { got = c; return { me: "api" }; } };
  const r = await S().loginSaved(zalo, p, { fs, now: () => NOW });
  assert.deepStrictEqual(r.api, { me: "api" });
  assert.deepStrictEqual(got, CREDS);
  assert.ok(fs.existsSync(p));
});

test("L3 network error: status retry, file untouched", async () => {
  const { d, p } = credDir();
  const zalo = { login: async () => { throw Object.assign(new Error("socket hang up"), { code: "ECONNRESET" }); } };
  const r = await S().loginSaved(zalo, p, { fs, now: () => NOW });
  assert.deepStrictEqual(r, { status: "retry", tag: "Error:ECONNRESET" });
  assert.deepStrictEqual(fs.readdirSync(d), ["zalo-credentials.json"]);
});

test("L3 auth rejection: file renamed to .bad-<UTC stamp>.json (0600), only one bad copy kept", async () => {
  const { d, p } = credDir();
  fs.writeFileSync(path.join(d, "zalo-credentials.bad-20261120T010101.json"), "{}");
  const zalo = { login: async () => { throw zaloErr("Đăng nhập thất bại"); } };
  const r = await S().loginSaved(zalo, p, { fs, now: () => NOW });
  assert.deepStrictEqual(r, { status: "rejected", tag: "ZaloApiError: Đăng nhập thất bại" });
  assert.deepStrictEqual(fs.readdirSync(d).sort(), ["zalo-credentials.bad-20261124T045726.json"]);
  const bad = path.join(d, "zalo-credentials.bad-20261124T045726.json");
  assert.deepStrictEqual(JSON.parse(fs.readFileSync(bad, "utf8")), CREDS);
  if (process.platform !== "win32") assert.strictEqual(fs.statSync(bad).mode & 0o777, 0o600);
});

test("L3 corrupt JSON counts as rejected (file moved aside, not deleted)", async () => {
  const { d, p } = credDir();
  fs.writeFileSync(p, "{not json");
  const zalo = { login: async () => { throw new Error("must not be called"); } };
  const r = await S().loginSaved(zalo, p, { fs, now: () => NOW });
  assert.strictEqual(r.status, "rejected");
  assert.deepStrictEqual(fs.readdirSync(d), ["zalo-credentials.bad-20261124T045726.json"]);
});

// ---------------------------------------------------------------- L5
test("L5 starts with retryOnClose and logs each event without ids or reasons", () => {
  const { t, api, deps } = rig();
  S().watchListener(api, deps);
  assert.deepStrictEqual(api.listener.starts, [{ retryOnClose: true }]);
  api.listener.emit("connected");
  api.listener.emit("disconnected", 1006, "reason-uid-123456789");
  api.listener.emit("error", Object.assign(new Error("boom"), { code: "ECONNRESET" }));
  assert.ok(t.logs.includes("zalo listener connected"), t.logs);
  assert.ok(t.logs.includes("zalo listener disconnected code=1006"), t.logs);
  assert.ok(t.logs.includes("zalo listener error Error:ECONNRESET"), t.logs);
  assert.ok(!t.logs.join("\n").includes("reason-uid"), t.logs);
});

test("L5 closed 3000/3003 -> ops 'đăng nhập Zalo Web ở nơi khác?' with code, no reconnect", () => {
  for (const code of [3000, 3003]) {
    const { t, api, deps } = rig();
    S().watchListener(api, deps);
    api.listener.emit("connected");
    api.listener.emit("closed", code, "x");
    assert.deepStrictEqual(t.ops, [`Cầu Zalo bị ngắt (đăng nhập Zalo Web ở nơi khác?) — mã ${code}`]);
    assert.ok(t.logs.includes(`zalo listener closed code=${code}`), t.logs);
    assert.strictEqual(t.timers.length, 0, "must not schedule a reconnect");
    assert.strictEqual(api.listener.starts.length, 1);
  }
});

test("L5 other closes reconnect with growing backoff; connected resets it", () => {
  const { t, api, deps } = rig();
  S().watchListener(api, deps);
  api.listener.emit("closed", 1006, "");
  api.listener.emit("closed", 1006, "");
  assert.deepStrictEqual(t.timers.map((x) => x.ms), [5000, 10000]);
  t.timers[0].fn();
  assert.deepStrictEqual(api.listener.starts, [{ retryOnClose: true }, { retryOnClose: true }]);
  api.listener.emit("connected");
  api.listener.emit("closed", 1000, "");
  assert.strictEqual(t.timers[2].ms, 5000, "connected must reset the backoff");
  assert.deepStrictEqual(t.ops, []);
});

test("L5 no socket for > 2 minutes -> one ops notice with last code; reset after connected", () => {
  const { t, api, deps } = rig();
  S().watchListener(api, deps);
  assert.ok(t.intervals.length === 1 && t.intervals[0].ms === 30000, "watchdog every 30 s");
  tickWatch(t, 60000); tickWatch(t, 60000);
  assert.deepStrictEqual(t.ops, [], "not before 120 s");
  tickWatch(t, 30000);
  assert.deepStrictEqual(t.ops, ["Cầu Zalo không có kết nối tới Zalo quá 2 phút — mã none"]);
  tickWatch(t, 30000); tickWatch(t, 300000);
  assert.strictEqual(t.ops.length, 1, "once per outage");
  api.listener.emit("connected");
  tickWatch(t, 600000);
  assert.strictEqual(t.ops.length, 1, "connected: no notice");
  api.listener.emit("disconnected", 1006, "");
  tickWatch(t, 60000);
  assert.strictEqual(t.ops.length, 1);
  tickWatch(t, 90000);
  assert.deepStrictEqual(t.ops[1], "Cầu Zalo không có kết nối tới Zalo quá 2 phút — mã 1006");
});

test("L5 stop() clears the watchdog", () => {
  const { api, deps } = rig();
  let cleared = 0;
  deps.clearIntervalFn = () => { cleared += 1; };
  const w = S().watchListener(api, deps);
  w.stop();
  assert.strictEqual(cleared, 1);
});

test("L1-L5 session.js has no console output and no file deletion of the live session", () => {
  const src = fs.readFileSync(path.join(__dirname, "session.js"), "utf8");
  assert.ok(!/console\.(log|info|warn|error)/.test(src));
});

// ---------------------------------------------------------------- L6
test("L6 bridge.js wires session.js, never deletes the session file, no bare listener.start()", () => {
  const src = fs.readFileSync(path.join(__dirname, "bridge.js"), "utf8");
  assert.ok(/require\(["']\.\/session\.js["']\)/.test(src), "bridge.js must require ./session.js");
  assert.ok(/watchListener\(/.test(src) && /loginSaved\(/.test(src));
  assert.ok(!/listener\.start\(\s*\)/.test(src), "bare api.listener.start() must be gone");
  assert.ok(!/unlinkSync\(\s*CRED_PATH/.test(src), "bridge.js must not delete the saved session");
  assert.ok(src.includes("Cầu Zalo mất phiên đăng nhập ("), "ops message must carry the error tag");
  assert.ok(/backoffMs\(/.test(src), "saved-login retry must back off");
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
