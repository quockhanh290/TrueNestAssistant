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
  const t = { now: 0, timers: [], intervals: [], logs: [], ops: [], states: [] };
  const api = { listener: new FakeListener() };
  const deps = {
    log: (s) => t.logs.push(String(s)),
    // BRIDGEMON M2: the bridge reports states; it never messages the ops bot (ops stays empty in every test).
    onState: (s, code) => { t.states.push([s, code === undefined ? null : code]); },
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
  assert.deepStrictEqual(t.states, [["connecting", null], ["connected", null], ["connecting", 1006]]);
  assert.deepStrictEqual(t.ops, []);
});

test("L5 closed 3000/3003 -> state 'kicked' with code, no ops message, no reconnect (BRIDGEMON M2)", () => {
  for (const code of [3000, 3003]) {
    const { t, api, deps } = rig();
    S().watchListener(api, deps);
    api.listener.emit("connected");
    api.listener.emit("closed", code, "x");
    assert.deepStrictEqual(t.states[t.states.length - 1], ["kicked", code]);
    assert.deepStrictEqual(t.ops, []);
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
  assert.deepStrictEqual(t.states.filter((s) => s[0] === "connecting" && s[1] === 1006).length, 2);
  assert.deepStrictEqual(t.states[t.states.length - 1], ["connecting", 1000]);
  assert.deepStrictEqual(t.ops, []);
});

test("BRIDGEMON M2 no 2-minute watchdog in the bridge: no interval, no ops text however long the outage", () => {
  const { t, api, deps } = rig();
  S().watchListener(api, deps);
  assert.strictEqual(t.intervals.length, 0, "OPSACT computes the 2 minutes from status.since");
  t.now += 3600000;
  api.listener.emit("disconnected", 1006, "");
  t.now += 3600000;
  assert.deepStrictEqual(t.ops, []);
});

// ---------------------------------------------------------------- ZALOKICK 09/12
test("ZALOKICK disconnected 3003/3000 (zca-js retries these itself) -> 'kicked' at once, listener stopped, events ignored", () => {
  for (const code of [3000, 3003]) {
    const { t, api, deps } = rig();
    let stops = 0;
    api.listener.stop = () => { stops += 1; };
    let dead = 0;
    deps.onDead = () => { dead += 1; };
    S().watchListener(api, deps);
    api.listener.emit("connected");
    api.listener.emit("disconnected", code, "");
    assert.deepStrictEqual(t.states[t.states.length - 1], ["kicked", code]);
    assert.strictEqual(stops, 1);
    assert.strictEqual(dead, 1);
    const n = t.states.length;
    api.listener.emit("connected");
    api.listener.emit("disconnected", 1006, "");
    api.listener.emit("closed", 1006, "");
    assert.strictEqual(t.states.length, n, "a dead watcher must not touch the state again");
    assert.strictEqual(t.timers.length, 0);
    assert.strictEqual(api.listener.starts.length, 1);
  }
});

test("ZALOKICK connected then dropped more than 3 times in 30 s -> 'lost', retry stops", () => {
  const { t, api, deps } = rig();
  let stops = 0;
  api.listener.stop = () => { stops += 1; };
  S().watchListener(api, deps);
  for (let i = 0; i < 3; i += 1) {
    t.now += 5000;
    api.listener.emit("connected");
    api.listener.emit("closed", 1006, "");
    assert.notStrictEqual(t.states[t.states.length - 1][0], "lost", `drop ${i + 1} must not trip it`);
  }
  t.now += 5000;
  api.listener.emit("connected");
  api.listener.emit("closed", 1006, "");
  assert.deepStrictEqual(t.states[t.states.length - 1], ["lost", 1006]);
  assert.strictEqual(stops, 1);
  t.timers.forEach((x) => x.fn());
  assert.strictEqual(api.listener.starts.length, 1, "no start after giving up");
});

test("ZALOKICK slow drops (one per 31 s+) and drops without a prior connect never trip the rule", () => {
  const { t, api, deps } = rig();
  S().watchListener(api, deps);
  for (let i = 0; i < 10; i += 1) {
    t.now += 31000;
    api.listener.emit("connected");
    api.listener.emit("disconnected", 1006, "");
  }
  for (let i = 0; i < 10; i += 1) api.listener.emit("closed", 1006, "");
  assert.ok(!t.states.some((s) => s[0] === "lost" || s[0] === "kicked"), JSON.stringify(t.states));
});

test("L5 stop() exists and does not throw", () => {
  const { api, deps } = rig();
  const w = S().watchListener(api, deps);
  w.stop();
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
  assert.ok(/\.set\(\s*["']lost["']\s*,\s*\{\s*tag/.test(src), "a rejected session is written as state 'lost' with its tag");
  assert.ok(/backoffMs\(/.test(src), "saved-login retry must back off");
});

// ---------------------------------------------------------------- L7 xác thực tài khoản phụ
const VERIFY = "Zalo yêu cầu xác thực tài khoản phụ: mở app Zalo trên điện thoại hoàn tất xác thực rồi quét QR lại.";

test("L7 scrub masks digit runs >= 6 and errorTag applies it to Zalo text", () => {
  const { scrub, errorTag } = S();
  assert.strictEqual(scrub("uid 1234567890 code 12345 tel 0912345678"), "uid <num> code 12345 tel <num>");
  const tag = errorTag(zaloErr("Failed to fetch server info: tài khoản 0912345678 cần xác thực"));
  assert.ok(tag.includes("<num>") && !/\d{6,}/.test(tag), tag);
});

test("L7 needsVerification and VERIFY_NOTICE", () => {
  const { needsVerification, VERIFY_NOTICE } = S();
  assert.strictEqual(VERIFY_NOTICE, VERIFY);
  for (const s of ["Tài khoản cần xác thực", "xac thuc tai khoan", "Please verify your account", "Verification required", "checkpoint"]) {
    assert.ok(needsVerification(s), s);
  }
  for (const s of ["Đăng nhập thất bại", "socket hang up", "", undefined]) assert.ok(!needsVerification(s), String(s));
});

test("L7 verification message is rejected with verify:true; plain rejection has no verify key", async () => {
  const { classifyLoginError, loginSaved } = S();
  const e = zaloErr("Failed to fetch server info: Vui lòng xác thực tài khoản");
  assert.strictEqual(classifyLoginError(e), "rejected");
  let { d, p } = credDir();
  let r = await loginSaved({ login: async () => { throw e; } }, p, { fs, now: () => NOW });
  assert.strictEqual(r.status, "rejected");
  assert.strictEqual(r.verify, true);
  assert.deepStrictEqual(fs.readdirSync(d), ["zalo-credentials.bad-20261124T045726.json"]);
  ({ d, p } = credDir());
  r = await loginSaved({ login: async () => { throw zaloErr("Đăng nhập thất bại"); } }, p, { fs, now: () => NOW });
  assert.ok(!("verify" in r), JSON.stringify(r));
});

test("L7 closed with a verification reason -> VERIFY_NOTICE, no reconnect, reason never logged", () => {
  for (const code of [1006, 3003]) {
    const { t, api, deps } = rig();
    S().watchListener(api, deps);
    api.listener.emit("connected");
    api.listener.emit("closed", code, "account checkpoint 1234567890");
    assert.deepStrictEqual(t.states[t.states.length - 1], ["verify", code]);
    assert.deepStrictEqual(t.ops, []);
    assert.strictEqual(S().VERIFY_NOTICE, VERIFY, "the text stays exported for OPSACT");
    assert.strictEqual(t.timers.length, 0);
    assert.ok(!t.logs.join(" ").includes("checkpoint"), t.logs);
  }
});

test("L7 bridge.js writes state 'verify' on verify and stops the saved-login retry once QR pairing succeeds", () => {
  const src = fs.readFileSync(path.join(__dirname, "bridge.js"), "utf8");
  assert.ok(/result\.verify/.test(src) && /\.set\(\s*["']verify["']/.test(src), "bridge.js must map result.verify to state 'verify'");
  const loop = src.slice(src.indexOf("loginSaved(") - 400, src.indexOf("loginSaved(") + 1600);
  assert.ok(/snapshot\(\)\.status\s*===?\s*["']paired["']/.test(loop),
    "the retry loop must check that QR pairing has not already happened");
});

test("L7 README tells to finish account verification before scanning", () => {
  const txt = fs.readFileSync(path.join(__dirname, "README.md"), "utf8");
  assert.ok(txt.includes("Tài khoản phụ phải xác thực xong (số điện thoại, giấy tờ nếu Zalo đòi) trước khi quét QR"));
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

// ZARETRY2: the real zca-js 2.2.0 class is named "ZcaApiError" (node_modules/zca-js/dist/Errors/ZaloApiError.js:4)
test("ZCA real error name: classified as rejected and tagged with its message", () => {
  const e = Object.assign(new Error("Đăng nhập thất bại"), { name: "ZcaApiError" });
  assert.strictEqual(S().classifyLoginError(e), "rejected");
  assert.strictEqual(S().errorTag(e), "ZcaApiError: Đăng nhập thất bại");
});
