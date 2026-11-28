"use strict";
/* Unit test for zalo_bridge/core.js with fake platform deps. */
const path = require("node:path");
const { createCore } = require(path.join(__dirname, "core.js"));

const LIST_A = "Cho thuê 2PN Sơn Trà 15tr/tháng, liên hệ 0912345678";
const Z = "zalo-user-9";
const results = [];
function check(name, cond, detail = "") {
  results.push([name, !!cond]);
  console.log((cond ? "PASS " : "FAIL ") + name + (detail ? `  [${detail}]` : ""));
}

let clock = 1_000_000;
let sent = [], tgSent = [], saves = [];
let storedState = null;
let linked = false;
let saveShouldFail = 0;   // next N forwardPost calls throw
let session = false, answers = [], relayRows = [], marked = [];

function makeDeps() {
  return {
    now: () => clock,
    send: async (z, text, quote) => { sent.push({ z, text, quote }); },
    download: async (url) => Buffer.from("img:" + url),
    dbCall: (...args) => {
      if (args[0] === "lookup") return { ok: true, telegram_id: linked ? 111 : null };
      if (args[0] === "redeem") { linked = true; return { ok: true, telegram_id: 111 }; }
      if (args[0] === "unlink") { linked = false; return { ok: true }; }
      return { ok: false };
    },
    forwardPost: async ({ tgId, text, photoBuffers }) => {
      if (saveShouldFail > 0) { saveShouldFail -= 1; throw new Error("boom"); }
      saves.push({ tgId, text, n: photoBuffers.length });
      return { ok: true, photos_ok: photoBuffers.length, photos_failed: 0 };
    },
    tgSend: (tg, text) => tgSent.push({ tg, text }),
    answerToBot: async (tgId, text) => {
      answers.push({ tgId, text });
      return session ? { ok: true, kind: /^\s*(?:\d+\.?|\d\uFE0F?\u20E3|\u{1F51F})\s*$/u.test(text) ? "callback" : "text" }
        : { ok: false, error: "no_session" };
    },
    getRelayRows: async () => relayRows,
    markRelaySent: async (id) => { marked.push(id); relayRows = relayRows.filter((r) => r.id !== id); },
    loadState: () => storedState,
    storeState: (obj) => { storedState = obj; },
  };
}

const ev = (kind, extra = {}) => ({ sender: Z, kind, ...extra });
const quote = { content: "x", msgType: "chat.text", msgId: "q1", cliMsgId: "c1",
                uidFrom: Z, ts: 1, ttl: 0, propertyExt: {} };

(async () => {
  const core = createCore(makeDeps());

  // 1) unlinked -> guide once
  await core.handleMessage(Z, ev("text", { body: "hello", msg_id: "a0" }), {});
  check("unlinked gets guide", sent.length === 1 && sent[0].text.includes("/linkzalo"));

  // 2) pairing
  sent = [];
  await core.handleMessage(Z, ev("text", { body: "ZN-ABC234", msg_id: "a1" }), {});
  check("pairing links + confirms", linked && sent.some((s) => s.text.includes("Đã liên kết")));
  check("pairing notifies telegram", tgSent.length === 1);

  // 3) forward text + 2 photos -> silence -> handed to the bot (it asks + saves in Telegram)
  sent = [];
  core.notePhotoUrl("p1", "http://x/1.jpg");
  core.notePhotoUrl("p2", "http://x/2.jpg");
  await core.handleMessage(Z, ev("text", { body: LIST_A, msg_id: "a2" }), { quoteData: quote });
  await core.handleMessage(Z, ev("image", { photo_id: "p1", msg_id: "a3" }), {});
  await core.handleMessage(Z, ev("image", { photo_id: "p2", msg_id: "a4" }), {});
  check("no hand-off before batch closes", saves.length === 0);
  clock += 16;
  await core.tick();
  check("handed to bot on flush", saves.length === 1 && saves[0].n === 2
    && saves[0].text === LIST_A, JSON.stringify(saves));
  check("successful hand-off has no receipt", !sent.some((s) => s.text.includes("Đã chuyển sang Telegram")));

  // 4) late photos -> no bridge question: handed to the bot, which joins them
  sent = [];
  core.notePhotoUrl("p3", "http://x/3.jpg");
  clock += 60;
  await core.handleMessage(Z, ev("image", { photo_id: "p3", msg_id: "a5" }), { quoteData: quote });
  clock += 16;
  await core.tick();
  check("late photos: no GOP/MOI question", !sent.some((s) => /GỘP|MỚI/.test(s.text)));
  check("late photos handed to bot", saves.length === 2 && saves[1].n === 1 && saves[1].text === "");

  // 5) HUY is not a bridge command any more: it is just text in a batch
  sent = [];
  await core.handleMessage(Z, ev("text", { body: "HUY", msg_id: "a7" }), {});
  check("HUY sends no undo reply", !sent.some((s) => /huỷ tin/i.test(s.text)));
  clock += 16;
  await core.tick();

  // 6) save failure -> outbox -> retry succeeds
  saves = []; sent = [];
  saveShouldFail = 1;
  await core.handleMessage(Z, ev("text", { body: LIST_A, msg_id: "a8" }), { quoteData: quote });
  clock += 16;
  await core.tick();
  check("failure not claimed saved", !sent.some((s) => s.text.includes("Đã chuyển sang Telegram")));
  check("failure notice sent", sent.some((s) => s.text.includes("trục trặc")));
  clock += 61;    // first backoff = 60s
  await core.tick();
  check("retry handed over", saves.length === 1);

  // 7) restart: open batch restored from stored state
  await core.handleMessage(Z, ev("text", { body: LIST_A, msg_id: "a9" }), {});
  const core2 = createCore(makeDeps());
  saves = [];
  clock += 16;
  await core2.tick();
  check("open batch survives restart + hands over", saves.length === 1);

  // 8) active bridge session: a number and short free text are bot answers,
  // not new listing batches.
  session = true; answers = [];
  await core.handleMessage(Z, ev("text", { body: " 2. ", msg_id: "qa1" }), {});
  await core.handleMessage(Z, ev("text", { body: "cọc 1 tháng", msg_id: "qa2" }), {});
  check("active session number + short text answer bot",
    answers.length === 2 && answers[0].text === " 2. " && answers[1].text === "cọc 1 tháng");

  // 9) Python has already built the final numbered text; core sends it once.
  sent = []; marked = [];
  const finalRelayText = "Chọn cách lưu\nGõ số để chọn:\n1. Đúng rồi\n2. Sửa giá";
  relayRows = [{ id: 41, recipient: Z, text: finalRelayText, options: [
    { n: 1, label: "Đúng rồi", data: "save" }, { n: 2, label: "Sửa giá", data: "edit" },
  ] }];
  await core.tick();
  const relayed = sent.filter((s) => s.text.startsWith("Chọn cách lưu"));
  check("relay sends final Zalo text unchanged once",
    relayed.length === 1 && relayed[0].text === finalRelayText
      && marked.length === 1 && marked[0] === 41);

  // 10) BRIDGEEMOJI (28/11): with no live session a keycap / ten-keycap answer gets the expired
  // notice like a plain "1" (core.js shortAnswer), instead of becoming a new listing batch.
  for (const typed of ["1", "1.", "1\uFE0F\u20E3", "\u{1F51F}"]) {
    session = false; sent = []; answers = [];
    await core.handleMessage(Z, ev("text", { body: typed, msg_id: "em" + typed.length }), {});
    check("no-session answer " + JSON.stringify(typed) + " gets expired notice",
      sent.length === 1 && sent[0].text.startsWith("Câu hỏi này đã hết hạn"));
  }
  session = false; sent = [];
  await core.handleMessage(Z, ev("text", { body: "1 phòng ngủ", msg_id: "em9" }), {});
  check("text starting with a digit is not a short answer",
    !sent.some((x) => x.text.startsWith("Câu hỏi này đã hết hạn")));

  const fails = results.filter((r) => !r[1]);
  console.log(`\n${results.length - fails.length}/${results.length} pass`);
  process.exit(fails.length ? 1 : 0);
})().catch((e) => { console.error("ERR", e); process.exit(1); });
