// Test chấp nhận cầu Zalo trên VPS (đặc tả docs/design/zalo-vps-2026-11-23.md, Z4 + Z5).
// Viết trước khi có code. Chạy: node zalo_bridge/test_vps.js  -> in "N/N pass", mã thoát 0 khi xanh.
"use strict";
const assert = require("node:assert");

const tests = [];
function test(name, fn) { tests.push({ name, fn }); }

function fakeClock() {
  const c = { t: 0 };
  c.now = () => c.t;
  c.sleep = async (ms) => { c.t += Math.max(0, ms); };
  return c;
}

// ---------------------------------------------------------------- Z4 hàng chờ gửi
test("Z4 every start is >= 2 s after the previous one and order is kept", async () => {
  const { createSendQueue } = require("./throttle.js");
  const c = fakeClock();
  const q = createSendQueue({ now: c.now, sleep: c.sleep });
  const starts = [];
  const all = [];
  for (let i = 0; i < 6; i++) all.push(q.enqueue(async () => { starts.push([i, c.t]); return i; }));
  const got = await Promise.all(all);
  assert.deepStrictEqual(got, [0, 1, 2, 3, 4, 5]);
  assert.deepStrictEqual(starts.map((s) => s[0]), [0, 1, 2, 3, 4, 5]);
  for (let i = 1; i < starts.length; i++) assert.ok(starts[i][1] - starts[i - 1][1] >= 2000, JSON.stringify(starts));
});

test("Z4 never more than 20 starts in any 60 s window (minGap 0)", async () => {
  const { createSendQueue } = require("./throttle.js");
  const c = fakeClock();
  const q = createSendQueue({ minGapMs: 0, perMinute: 20, now: c.now, sleep: c.sleep });
  const starts = [];
  await Promise.all(Array.from({ length: 45 }, () => q.enqueue(async () => { starts.push(c.t); })));
  assert.strictEqual(starts.length, 45);
  for (let i = 0; i < starts.length; i++) {
    const inWin = starts.filter((t) => t >= starts[i] && t < starts[i] + 60000).length;
    assert.ok(inWin <= 20, `window from ${starts[i]} has ${inWin}`);
  }
  assert.ok(starts[44] >= 120000, "45 sends at 20/min need >= 2 full minutes");
});

test("Z4 a failing send rejects only itself and the queue keeps going", async () => {
  const { createSendQueue } = require("./throttle.js");
  const c = fakeClock();
  const q = createSendQueue({ now: c.now, sleep: c.sleep });
  const a = q.enqueue(async () => { throw new Error("zalo down"); });
  const b = q.enqueue(async () => "ok");
  await assert.rejects(a, /zalo down/);
  assert.strictEqual(await b, "ok");
  assert.strictEqual(q.pending(), 0);
});

// ---------------------------------------------------------------- Z5 ghép nối qua bot ops
const SECRET = Buffer.from("SECRETQRBYTES-1234567890");

function pairDeps(qrCount, outcome, extra = {}) {
  const ev = { sent: [], deleted: [], timers: [], logs: [], saved: 0, loginCalled: 0 };
  let nextId = 100;
  const deps = {
    adminId: 4242,
    loginQR: async (onQr) => {
      ev.loginCalled++;
      for (let i = 0; i < qrCount; i++) {
        const r = onQr(Buffer.concat([SECRET, Buffer.from(String(i))]));
        if (r && typeof r.then === "function") await r;
      }
      if (outcome === "fail") throw new Error("qr expired");
      return { ctx: "api" };
    },
    sendPhoto: async (chatId, png, caption) => {
      const id = nextId++;
      ev.sent.push({ chatId, png, caption, id });
      return { message_id: id };
    },
    deleteMessage: async (chatId, id) => { ev.deleted.push({ chatId, id }); },
    saveCredentials: async () => { ev.saved++; },
    log: (m) => { ev.logs.push(String(m)); },
    setTimer: (fn, ms) => { ev.timers.push({ fn, ms }); },
    ...extra,
  };
  return { deps, ev };
}

test("Z5 each QR goes only to the admin, replaces the previous one, and is deleted after 60 s", async () => {
  const { pair } = require("./pairing.js");
  const { deps, ev } = pairDeps(2, "ok");
  const r = await pair(deps);
  assert.strictEqual(r.ok, true);
  assert.strictEqual(ev.sent.length, 2);
  for (const s of ev.sent) {
    assert.strictEqual(s.chatId, 4242);
    assert.ok(/Zalo/.test(s.caption) && /60 giây/.test(s.caption), s.caption);
    assert.ok(Buffer.isBuffer(s.png) && s.png.length > 0);
  }
  assert.ok(ev.deleted.some((d) => d.id === ev.sent[0].id), "first QR deleted when the second arrives");
  assert.ok(ev.deleted.some((d) => d.id === ev.sent[1].id), "last QR deleted after the scan");
  assert.ok(ev.timers.length >= 2 && ev.timers.every((t) => t.ms === 60000), JSON.stringify(ev.timers.map((t) => t.ms)));
  assert.strictEqual(ev.saved, 1);
});

test("Z5 the timer really deletes a QR nobody scanned", async () => {
  const { pair } = require("./pairing.js");
  const { deps, ev } = pairDeps(1, "fail");
  const r = await pair(deps);
  assert.strictEqual(r.ok, false);
  ev.timers.forEach((t) => t.fn());
  await new Promise((res) => setImmediate(res));
  assert.ok(ev.deleted.some((d) => d.id === ev.sent[0].id));
  assert.strictEqual(ev.saved, 0);
});

test("Z5 stops after 3 QR codes and never sends the 4th", async () => {
  const { pair } = require("./pairing.js");
  const { deps, ev } = pairDeps(6, "ok");
  const r = await pair(deps);
  assert.deepStrictEqual([r.ok, r.reason], [false, "too_many_qr"]);
  assert.strictEqual(ev.sent.length, 3);
  assert.ok(ev.deleted.some((d) => d.id === ev.sent[2].id), "the QR still on screen is deleted");
  assert.strictEqual(ev.saved, 0);
});

test("Z5 without an admin channel it does not even start the login", async () => {
  const { pair } = require("./pairing.js");
  for (const extra of [{ adminId: 0 }, { sendPhoto: null }]) {
    const { deps, ev } = pairDeps(1, "ok", extra);
    const r = await pair(deps);
    assert.deepStrictEqual([r.ok, r.reason], [false, "no_admin_channel"]);
    assert.strictEqual(ev.loginCalled, 0);
  }
});

test("Z5 logs never contain the QR bytes or their base64", async () => {
  const { pair } = require("./pairing.js");
  const { deps, ev } = pairDeps(2, "ok");
  const orig = { log: console.log, error: console.error, warn: console.warn };
  const captured = [];
  console.log = console.error = console.warn = (...a) => captured.push(a.join(" "));
  try { await pair(deps); } finally { Object.assign(console, orig); }
  const all = ev.logs.concat(captured).join("\n");
  assert.ok(!all.includes("SECRETQRBYTES"), "raw QR bytes in log");
  assert.ok(!all.includes(SECRET.toString("base64").slice(0, 16)), "base64 QR in log");
});

// ---------------------------------------------------------------- Z4/Z5 nối vào bridge.js
test("bridge.js uses the queue for every send, pairs through pairing.js and never writes zalo-qr.png", () => {
  const src = require("node:fs").readFileSync(require("node:path").join(__dirname, "bridge.js"), "utf8");
  assert.ok(/require\(["']\.\/throttle(\.js)?["']\)/.test(src), "throttle.js not required");
  assert.ok(/require\(["']\.\/pairing(\.js)?["']\)/.test(src), "pairing.js not required");
  assert.ok(!src.includes("zalo-qr.png"), "QR still written to disk");
  const lines = src.split(/\r?\n/);
  lines.forEach((l, i) => {
    if (l.includes("api.sendMessage(")) {
      const ctx = lines.slice(Math.max(0, i - 2), i + 1).join("\n");
      assert.ok(/enqueue\(/.test(ctx), `api.sendMessage outside the queue at bridge.js:${i + 1}`);
    }
  });
});

(async () => {
  let pass = 0;
  for (const t of tests) {
    try { await t.fn(); pass++; console.log("ok  ", t.name); }
    catch (e) { console.log("FAIL", t.name, "\n     ", (e && e.message || String(e)).split("\n")[0]); }
  }
  console.log(`${pass}/${tests.length} pass`);
  process.exit(pass === tests.length ? 0 : 1);
})();
