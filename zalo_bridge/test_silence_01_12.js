"use strict";
/* SILENCE (Khanh 01/12): the Zalo bridge never drops a message without telling the broker.
 * A4 answer path fails (not nothing_waiting / no_session) -> one notice, no new batch
 * A5 over 20 events a minute -> one notice a minute
 * A6 handleMessage throws -> reportTrouble sends one notice
 * Chạy: node --test zalo_bridge/test_silence_01_12.js
 */
const test = require("node:test");
const assert = require("node:assert/strict");
const path = require("node:path");
const { createCore, RATE_NOTICE_TEXT, ANSWER_FAILED_TEXT, TROUBLE_TEXT } = require(path.join(__dirname, "core.js"));

const Z = "zalo-user-silence";

function harness({ answerResult } = {}) {
  let clock = 3_000_000;
  const h = { sent: [] };
  const deps = {
    now: () => clock,
    send: async (z, text) => { h.sent.push(text); },
    download: async () => Buffer.from("x"),
    dbCall: (...args) => (args[0] === "lookup" ? { ok: true, telegram_id: 111 } : { ok: false }),
    forwardPost: async () => ({ ok: true, photos_ok: 0, photos_failed: 0 }),
    tgSend: () => {},
    answerToBot: async () => answerResult,
    getRelayRows: async () => [],
    markRelaySent: async () => {},
    loadState: () => null, storeState: () => {},
  };
  h.core = createCore(deps);
  h.advance = (s) => { clock += s; };
  return h;
}

const text = (body) => ({ sender: Z, kind: "text", body, msg_id: "m" + Math.random() });

test("A4 a failed answer is told, not turned into a new post", async () => {
  const h = harness({ answerResult: { ok: false, error: "unknown" } });
  await h.core.handleMessage(Z, text("12tr nhé"), {});
  assert.deepEqual(h.sent, [ANSWER_FAILED_TEXT]);
});

test("A4 nothing_waiting still falls through to a new post (no notice)", async () => {
  const h = harness({ answerResult: { ok: false, error: "nothing_waiting" } });
  await h.core.handleMessage(Z, text("Cho thuê căn hộ 2PN Sơn Trà 15tr/tháng, liên hệ 0912345678"), {});
  assert.ok(!h.sent.includes(ANSWER_FAILED_TEXT));
});

test("A5 over the rate limit is told once a minute", async () => {
  const h = harness({ answerResult: { ok: true, kind: "callback" } });
  for (let i = 0; i < 30; i++) await h.core.handleMessage(Z, text("ok " + i), {});
  assert.equal(h.sent.filter((t) => t === RATE_NOTICE_TEXT).length, 1);
  h.advance(61);
  for (let i = 0; i < 3; i++) await h.core.handleMessage(Z, text("again " + i), {});
  assert.equal(h.sent.filter((t) => t === RATE_NOTICE_TEXT).length, 1, "new window: events pass again");
});

test("A6 reportTrouble sends one notice a minute", async () => {
  const h = harness({});
  assert.equal(await h.core.reportTrouble(Z), true);
  assert.equal(await h.core.reportTrouble(Z), false);
  assert.deepEqual(h.sent, [TROUBLE_TEXT]);
});
