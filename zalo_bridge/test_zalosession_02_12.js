"use strict";
/* ZALOSESSION (02/12), Zalo side: answerToBot says "status_notice" / "new_post" (not an answer)
 * -> the text goes to the gatherer (a short rented notice is kept, not dropped as chat) and is saved
 * on the flush; a real answer stays on the answer path.
 * Chạy: node --test zalo_bridge/test_zalosession_02_12.js
 */
const test = require("node:test");
const assert = require("node:assert/strict");
const path = require("node:path");
const { createCore } = require(path.join(__dirname, "core.js"));

const Z = "zalo-user-zs";
const STATUS = "căn này đã thuê rồi";
const POST = "Cho thuê căn hộ 2PN Sơn Trà 12tr/tháng, full nội thất, liên hệ 0905123456";

function harness(verdict) {
  let clock = 1_800_000_000;
  const h = { sent: [], saves: [], answers: [] };
  const deps = {
    now: () => clock,
    send: async (z, text) => { h.sent.push(text); },
    download: async () => Buffer.from("x"),
    dbCall: (...a) => (a[0] === "lookup" ? { ok: true, telegram_id: 111 } : { ok: false }),
    forwardPost: async ({ text }) => { h.saves.push(text); return { ok: true, photos_ok: 0, photos_failed: 0 }; },
    tgSend: () => {},
    answerToBot: async (tg, text) => { h.answers.push(text); return verdict(text); },
    getRelayRows: async () => [],
    markRelaySent: async () => {},
    loadState: () => null, storeState: () => {},
  };
  h.core = createCore(deps);
  h.advance = (s) => { clock += s; };
  return h;
}

const verdict = (text) => {
  if (text === STATUS) return { ok: false, error: "status_notice" };
  if (text === POST) return { ok: false, error: "new_post" };
  return { ok: true, kind: "text" };
};

async function flush(h) {
  for (let i = 0; i < 3; i++) { h.advance(20); await h.core.tick(); }
}

test("a short rented notice with the session open goes to the gatherer and is forwarded", async () => {
  const h = harness(verdict);
  await h.core.handleMessage(Z, { kind: "text", body: STATUS, msg_id: "m1" }, {});
  await flush(h);
  assert.deepEqual(h.saves, [STATUS]);
});

test("a short full post with the session open goes to the gatherer and is forwarded", async () => {
  const h = harness(verdict);
  await h.core.handleMessage(Z, { kind: "text", body: POST, msg_id: "m2" }, {});
  await flush(h);
  assert.deepEqual(h.saves, [POST]);
});

test("a real answer stays on the answer path, nothing gathered", async () => {
  const h = harness(verdict);
  await h.core.handleMessage(Z, { kind: "text", body: "12tr", msg_id: "m3" }, {});
  await flush(h);
  assert.deepEqual(h.answers, ["12tr"]);
  assert.deepEqual(h.saves, []);
});
