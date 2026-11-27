"use strict";
/* CHANNELQ (c) — Khanh 27/11 "huy ở bên này thì hiện ở đó chứ".
 * Chạy: node --test zalo_bridge/test_channelq.js
 * /huy gõ trên Zalo: gửi tới bot (answerToBot trả kind "cancel"), lô đang gom bị huỷ im lặng như BO,
 * cầu không tự nói gì (câu "đã huỷ" của bot là tin duy nhất), không ack lô, không câu hết hạn.
 */
const test = require("node:test");
const assert = require("node:assert/strict");
const path = require("node:path");
const { createCore } = require(path.join(__dirname, "core.js"));

const Z = "zalo-user-cq";

function harness(answer) {
  let clock = 3_000_000;
  const h = { sent: [], saves: [], answers: [] };
  const deps = {
    now: () => clock,
    send: async (z, text, quote) => { h.sent.push({ z, text, quote }); },
    download: async (url) => Buffer.from("img:" + url),
    dbCall: (...args) => (args[0] === "lookup" ? { ok: true, telegram_id: 222 } : { ok: false }),
    forwardPost: async ({ text, photoBuffers }) => {
      h.saves.push({ text, n: photoBuffers.length });
      return { ok: true, photos_ok: photoBuffers.length, photos_failed: 0 };
    },
    tgSend: () => {},
    answerToBot: async (tgId, text) => {
      h.answers.push(text);
      if (/^\s*\/huy\s*$/i.test(text)) return { ok: true, kind: "cancel" };
      return answer || { ok: false, error: "no_session" };
    },
    getRelayRows: async () => [],
    markRelaySent: async () => {},
    loadState: () => null, storeState: () => {},
  };
  h.core = createCore(deps);
  h.advance = (s) => { clock += s; };
  return h;
}

const txt = (id, body) => ({ sender: Z, kind: "text", body, msg_id: id });
const quiet = async (fn) => {
  const orig = console.log; console.log = () => {};
  try { return await fn(); } finally { console.log = orig; }
};

test("/huy giữa lô đang gom: huỷ lô im lặng, không chuyển bài, cầu không tự nói gì", async () => {
  const h = harness();
  await quiet(async () => {
    await h.core.handleMessage(Z, txt("p1", "Cho thuê 2PN Sơn Trà 12tr/tháng, liên hệ 0912345678 nhé anh"));
    const nSent = h.sent.length;          // ack "đang đọc tin" của lô
    await h.core.handleMessage(Z, txt("h1", "/huy"));
    assert.deepEqual(h.sent.slice(nSent), [], "cầu không gửi câu nào: câu báo của bot là tin duy nhất");
    h.advance(60);
    await h.core.tick();
  });
  assert.ok(h.answers.includes("/huy"), "gửi /huy tới bot");
  assert.deepEqual(h.saves, [], "lô bị huỷ, chữ '/huy' không nối vào bài");
});

test("/HUY không có lô, không phiên: không câu hết hạn, không ack", async () => {
  const h = harness();
  await quiet(async () => {
    await h.core.handleMessage(Z, txt("h2", " /HUY "));
    h.advance(60);
    await h.core.tick();
  });
  assert.deepEqual(h.answers, [" /HUY "]);
  assert.deepEqual(h.sent, [], "không câu nào từ cầu");
  assert.deepEqual(h.saves, []);
});
