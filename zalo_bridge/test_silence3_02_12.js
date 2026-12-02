"use strict";
/* SILENCE3 (Khanh 02/12), Zalo side:
 * C1 a message in a Zalo group -> one private line a day to the (linked) sender, nothing to the group,
 *    the once-a-day counter survives a restart
 * C3 the main bot's heartbeat is stale -> one "em đang bận" line per outage, again after a recovery,
 *    nothing when no heartbeat row exists
 * Chạy: node --test zalo_bridge/test_silence3_02_12.js
 */
const test = require("node:test");
const assert = require("node:assert/strict");
const path = require("node:path");
const { createCore, GROUP_TEXT, BUSY_TEXT } = require(path.join(__dirname, "core.js"));

const Z = "zalo-user-s3";

function harness({ saved = null, linked = true } = {}) {
  let clock = 1_800_000_000 + 10 * 3600;         // some mid-day in Vietnam
  let stale = null;                              // what the heartbeat helper reports: null = fresh / none
  let stored = saved;
  const h = { sent: [] };
  const deps = {
    now: () => clock,
    send: async (z, text) => { h.sent.push({ z, text }); },
    download: async () => Buffer.from("x"),
    dbCall: (...args) => {
      if (args[0] === "lookup") return linked ? { ok: true, telegram_id: 111 } : { ok: true, telegram_id: null };
      if (args[0] === "stale_beat") return { ok: true, stale_at: stale };
      return { ok: false };
    },
    forwardPost: async () => ({ ok: true, photos_ok: 0, photos_failed: 0 }),
    tgSend: () => {},
    answerToBot: async () => ({ ok: true, kind: "callback" }),
    getRelayRows: async () => [],
    markRelaySent: async () => {},
    loadState: () => stored, storeState: (o) => { stored = JSON.parse(JSON.stringify(o)); },
  };
  h.core = createCore(deps);
  h.advance = (s) => { clock += s; };
  h.setStale = (v) => { stale = v; };
  h.state = () => stored;
  h.texts = () => h.sent.map((x) => x.text);
  return h;
}
const text = (body) => ({ sender: Z, kind: "text", body, msg_id: "m" + Math.random() });

test("C1 group message: one private line a day, a second one the same day is silent, next day again", async () => {
  const h = harness();
  assert.equal(await h.core.handleGroupMessage(Z), true);
  assert.deepEqual(h.sent, [{ z: Z, text: GROUP_TEXT }]);
  assert.equal(await h.core.handleGroupMessage(Z), false);
  h.advance(3600);
  assert.equal(await h.core.handleGroupMessage(Z), false);
  assert.equal(h.sent.length, 1, "same day: still one");
  h.advance(24 * 3600);
  assert.equal(await h.core.handleGroupMessage(Z), true);
  assert.equal(h.sent.length, 2, "next day: told again");
});

test("C1 the exact approved sentence", () => {
  assert.equal(GROUP_TEXT, "Em chưa đọc được tin trong nhóm Zalo. Anh/chị gửi riêng bài cho em ở đây giúp em nhé.");
});

test("C1 the once-a-day counter survives a restart", async () => {
  const h = harness();
  await h.core.handleGroupMessage(Z);
  const h2 = harness({ saved: h.state() });       // same clock origin, loads the persisted state
  assert.equal(await h2.core.handleGroupMessage(Z), false);
  assert.equal(h2.sent.length, 0);
});

test("C1 a sender that is not a linked broker gets nothing (and is not looked up again that day)", async () => {
  const h = harness({ linked: false });
  assert.equal(await h.core.handleGroupMessage(Z), false);
  assert.equal(h.sent.length, 0);
});

test("C3 stale heartbeat: one busy line per outage, again after recovery, message still processed", async () => {
  const h = harness();
  h.setStale(1000);                               // outage 1
  await h.core.handleMessage(Z, text("xin chào"), {});
  h.advance(20);
  await h.core.handleMessage(Z, text("xin chào lần nữa"), {});
  assert.equal(h.texts().filter((t) => t === BUSY_TEXT).length, 1);
  h.advance(20);
  h.setStale(null);                               // bot back
  await h.core.handleMessage(Z, text("ok"), {});
  assert.equal(h.texts().filter((t) => t === BUSY_TEXT).length, 1);
  h.advance(20);
  h.setStale(2000);                               // outage 2 has a different last beat
  await h.core.handleMessage(Z, text("lại"), {});
  h.advance(20);
  await h.core.handleMessage(Z, text("lại nữa"), {});
  assert.equal(h.texts().filter((t) => t === BUSY_TEXT).length, 2);
});

test("C3 no heartbeat row (fresh DB) or a fresh one: silent", async () => {
  const h = harness();
  h.setStale(null);
  await h.core.handleMessage(Z, text("xin chào"), {});
  assert.ok(!h.texts().includes(BUSY_TEXT));
});

test("C3 the busy line is not sent to an unlinked sender", async () => {
  const h = harness({ linked: false });
  h.setStale(1000);
  await h.core.handleMessage(Z, text("xin chào"), {});
  assert.ok(!h.texts().includes(BUSY_TEXT));
});

test("C3 exact approved sentence", () => {
  assert.equal(BUSY_TEXT, "Em đang bận một chút, tin của anh/chị em đã nhận và sẽ xử lý ngay khi em quay lại.");
});
