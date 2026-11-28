"use strict";
// WAGREET (Khanh 28/11): the real Zalo core handles the Meta greeting like WA.
const assert = require("node:assert");
const path = require("node:path");
const ZB = path.join(__dirname, "..", "zalo_bridge");
const { createCore } = require(path.join(ZB, "core.js"));
const { isSocialGreeting } = require(path.join(ZB, "batch.js"));

const Z = "zalo-wagreet";
const META_GREETING = "Hello! I am interested in learning more about your business.";
const POST = "Cho thuê căn hộ 2PN Sơn Trà 12tr/tháng, full nội thất, liên hệ 0905123456";
const QUOTE = { msgId: "zalo-source-1" };

function rig(linked = true) {
  const t = { now: 1_000, sent: [], forwards: [], answers: [] };
  const deps = {
    now: () => t.now,
    send: async (...args) => { t.sent.push(args); return { message: { msgId: "reply-1" } }; },
    download: async () => null,
    dbCall: (cmd) => cmd === "lookup" && linked ? { ok: true, telegram_id: 7281101 } : { ok: false },
    forwardPost: async (arg) => { t.forwards.push(arg); return { ok: true, photos_ok: 0, photos_failed: 0 }; },
    tgSend: () => {},
    answerToBot: async (...args) => { t.answers.push(args); return { ok: false, error: "no_session" }; },
    getRelayRows: async () => [],
    markRelaySent: async () => {},
    loadState: () => null,
    storeState: () => {},
  };
  t.core = createCore(deps);
  return t;
}

async function main() {
  const greeting = rig();
  await greeting.core.handleMessage(
    Z, { sender: Z, kind: "text", body: META_GREETING, msg_id: "zg1" }, { quoteData: QUOTE });
  // zalo_bridge/core.js: linked greeting template and recipient are exact.
  assert.deepStrictEqual(greeting.sent, [[
    Z, "Chào anh/chị 👋 Anh/chị chuyển tiếp tin căn (chữ + ảnh) vào đây nhé.", QUOTE,
  ]]);
  assert.deepStrictEqual(greeting.answers, [], "greeting is not a Q&A answer");
  assert.deepStrictEqual(greeting.forwards, [], "greeting is not forwarded");
  assert.ok(!greeting.sent[0][1].includes("đang đọc tin"));
  assert.ok(!greeting.sent[0][1].includes("không có chữ hay ảnh"));

  const listing = rig();
  await listing.core.handleMessage(
    Z, { sender: Z, kind: "text", body: POST, msg_id: "zp1" }, { quoteData: QUOTE });
  const t = listing;
  t.now += 16;
  await t.core.tick();
  assert.strictEqual(t.sent[0][1], "⏳ Em đã nhận, đang đọc tin…");
  assert.strictEqual(t.forwards.length, 1);
  assert.strictEqual(t.forwards[0].text, POST);

  const yes = [META_GREETING, "Xin chào!", "Alo alo", "Thank you."];
  const no = [POST, "Hello, căn 2PN giá 12tr", "Căn mới ở Mỹ Khê", ""];
  assert.deepStrictEqual(yes.map(isSocialGreeting), [true, true, true, true]);
  assert.deepStrictEqual(no.map(isSocialGreeting), [false, false, false, false]);
  console.log("2/2 pass");
}

main().catch((error) => { console.error(error); process.exit(1); });
