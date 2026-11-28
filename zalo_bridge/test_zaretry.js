"use strict";
/* ZARETRY 28/11: a failed Zalo relay send is counted, not retried every tick forever. */
const test = require("node:test");
const assert = require("node:assert");
const path = require("node:path");
const { createCore } = require(path.join(__dirname, "core.js"));

const Z = "zalo-user-9";

function rig({ failSends = 99, permanentFirst = false } = {}) {
  const t = { sent: [], tg: [], marked: [], failedCalls: [], rows: [], attempts: 0, logs: [] };
  let sends = 0;
  t.deps = {
    now: () => 1_000_000,
    send: async (z, text) => {
      sends += 1; t.sent.push({ z, text });
      if (sends <= failSends) {
        const e = new Error("Zalo api down: secret body " + text);
        if (permanentFirst) e.permanent = true; else e.code = 500;
        throw e;
      }
      return { message: { msgId: 77 } };
    },
    download: async () => Buffer.alloc(0),
    dbCall: () => ({ ok: true, telegram_id: 111 }),
    forwardPost: async () => ({ ok: true }),
    tgSend: (tg, text) => t.tg.push({ tg, text }),
    answerToBot: async () => ({ ok: false }),
    // mirrors db: a row leaves the pending list once failed or sent
    getRelayRows: async () => t.rows.map((r) => ({ ...r, attempts: t.attempts })),
    markRelaySent: async (id) => { t.marked.push(id); t.rows = []; },
    markRelayFailed: async (id, code, permanent) => {
      t.attempts += 1;
      t.failedCalls.push({ id, code, permanent });
      const failed = permanent || t.attempts >= 3;
      if (failed) t.rows = [];
      return failed ? { ok: true, failed: true, tg_id: 111, note: "NOTE-ZALO" } : { ok: true, failed: false };
    },
    loadState: () => null, storeState: () => {},
  };
  t.rows = [{ id: 5, recipient: "84905123456zz", broker_id: 111, text: "Câu hỏi cần trả lời", options: [] }];
  t.core = createCore(t.deps);
  return t;
}

test("ZARETRY three failed sends -> markRelayFailed x3, Telegram fallback once, no retake", async () => {
  const t = rig();
  const warn = console.warn; const lines = [];
  console.warn = (m) => lines.push(String(m));
  try {
    await t.core.tick(); await t.core.tick(); await t.core.tick();
    await t.core.tick(); await t.core.tick();
  } finally { console.warn = warn; }
  assert.strictEqual(t.sent.length, 3, "sent exactly 3 times, not every tick");
  assert.deepStrictEqual(t.failedCalls.map((c) => c.code), ["500", "500", "500"]);
  assert.strictEqual(t.failedCalls[2].permanent, false);
  assert.strictEqual(t.tg.length, 1);
  assert.strictEqual(t.tg[0].tg, 111);
  assert.strictEqual(t.tg[0].text, "NOTE-ZALO\n\nCâu hỏi cần trả lời");
  assert.strictEqual(t.marked.length, 0);
  assert.strictEqual(lines.length, 3);
  assert.ok(lines[0].includes("code=500") && lines[0].includes("to=***"+"6zz".slice(0,3)), lines[0]);
  assert.ok(lines[2].includes("try=3"), lines[2]);
  const log = lines.join("\n");
  assert.ok(!log.includes("Câu hỏi") && !log.includes("secret") && !log.includes("84905123456"), log);
});

test("ZARETRY permanent error fails at once", async () => {
  const t = rig({ permanentFirst: true });
  await t.core.tick(); await t.core.tick();
  assert.strictEqual(t.sent.length, 1);
  assert.strictEqual(t.failedCalls[0].permanent, true);
  assert.strictEqual(t.tg.length, 1);
});

test("ZARETRY send ok -> markRelaySent, no failure", async () => {
  const t = rig({ failSends: 0 });
  await t.core.tick();
  assert.deepStrictEqual(t.marked, [5]);
  assert.strictEqual(t.failedCalls.length, 0);
  assert.strictEqual(t.tg.length, 0);
});

test("ZARETRY second try succeeds -> no Telegram fallback", async () => {
  const t = rig({ failSends: 1 });
  await t.core.tick(); await t.core.tick();
  assert.strictEqual(t.failedCalls.length, 1);
  assert.deepStrictEqual(t.marked, [5]);
  assert.strictEqual(t.tg.length, 0);
});

test("ZARETRY pyio exposes markRelayFailed over the worker", () => {
  const src = require("node:fs").readFileSync(path.join(__dirname, "pyio.js"), "utf8");
  assert.ok(/markRelayFailed\(rowId, code, permanent\)[\s\S]{0,120}"relay_failed"/.test(src));
});

function errRig(err) {
  const t = rig();
  t.deps.send = async () => { t.sends = (t.sends || 0) + 1; throw err; };
  t.core = createCore(t.deps);
  return t;
}
const zerr = (msg, code) => Object.assign(new Error(msg), { name: "ZcaApiError", code: code || null });

test("ZARETRY local validation error (no code) fails at once", async () => {
  const t = errRig(zerr("Missing message content"));
  await t.core.tick();
  assert.strictEqual(t.failedCalls.length, 1);
  assert.strictEqual(t.failedCalls[0].permanent, true);
});

test("ZARETRY server code retries unless listed in ZALO_PERMANENT_CODES", async () => {
  const t = errRig(zerr("blocked", 114));
  await t.core.tick();
  assert.strictEqual(t.failedCalls[0].permanent, false);
});

test("ZARETRY session lost is not counted and not marked failed", async () => {
  const t = errRig(zerr("Cookie is not available"));
  const warn = console.warn; const lines = [];
  console.warn = (m) => lines.push(String(m));
  try { await t.core.tick(); await t.core.tick(); } finally { console.warn = warn; }
  assert.strictEqual(t.failedCalls.length, 0);
  assert.strictEqual(t.tg.length, 0);
  assert.ok(lines[0].includes("class=session"), lines[0]);
});

test("ZARETRY ZALO_PERMANENT_CODES env makes a server code permanent", async () => {
  const prev = process.env.ZALO_PERMANENT_CODES;
  process.env.ZALO_PERMANENT_CODES = "114, 215";
  try {
    delete require.cache[require.resolve("./core.js")];
    const fresh = require("./core.js");
    const t = rig();
    t.deps.send = async () => { throw zerr("not friend", 215); };
    t.core = fresh.createCore(t.deps);
    await t.core.tick();
    assert.strictEqual(t.failedCalls[0].permanent, true);
    assert.strictEqual(t.failedCalls[0].code, "215");
  } finally {
    if (prev === undefined) delete process.env.ZALO_PERMANENT_CODES; else process.env.ZALO_PERMANENT_CODES = prev;
    delete require.cache[require.resolve("./core.js")];
  }
});
