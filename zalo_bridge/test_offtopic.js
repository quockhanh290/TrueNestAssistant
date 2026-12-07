"use strict";
/* BRIDGEOFFTOPIC (Khanh 28/11): off-topic short text on the Zalo bridge gets one fixed sentence. */
const path = require("node:path");
const { createCore } = require(path.join(__dirname, "core.js"));
const { TEXTS, DEFAULT_PRONOUN } = require(path.join(__dirname, "offtopic.js"));
// FIX3 (28/11): one plain line under the sentence opens the mini app's Help page.
const HELP_URL = "https://t.me/truenest_fix3_bot?startapp=help";
const VI_ANSWER = TEXTS.vi + "\nHướng dẫn: " + HELP_URL;
const EN_ANSWER = TEXTS.en + "\nGuide: " + HELP_URL;

const Z = "zalo-user-77";
const results = [];
function check(name, cond, detail = "") {
  results.push([name, !!cond]);
  console.log((cond ? "PASS " : "FAIL ") + name + (detail ? `  [${detail}]` : ""));
}
const quote = { content: "x", msgType: "chat.text", msgId: "q1", cliMsgId: "c1", uidFrom: Z, ts: 1, ttl: 0, propertyExt: {} };

(async () => {
  let clock = 1_000_000;
  let sent = [];
  let stored = null;
  const deps = {
    now: () => clock,
    send: async (z, text, q) => { sent.push({ z, text, q }); },
    download: async () => Buffer.from("x"),
    dbCall: (...a) => (a[0] === "lookup" ? { ok: true, telegram_id: 111 }
      : a[0] === "help_link" && a[1] === "help" ? { ok: true, url: HELP_URL } : { ok: false }),
    forwardPost: async () => ({ ok: true, photos_ok: 0, photos_failed: 0 }),
    tgSend: () => {},
    answerToBot: async () => ({ ok: false, error: "no_session" }),
    getRelayRows: async () => [],
    markRelaySent: async () => {},
    loadState: () => stored,
    storeState: (o) => { stored = o; },
  };
  const core = createCore(deps);
  const ev = (body, id) => ({ sender: Z, kind: "text", body, msg_id: id });

  await core.handleMessage(Z, ev("Hôm nay trời đẹp quá bạn ơi", "m1"), { quoteData: quote });
  check("short chat gets the Vietnamese sentence quoting the message",
    sent.length === 1 && sent[0].text === VI_ANSWER && sent[0].q === quote, JSON.stringify(sent));
  check("FIX3: help link is the last plain line, no number to type, no question",
    sent[0].text.split("\n").pop() === "Hướng dẫn: " + HELP_URL && !sent[0].text.includes("Gõ số")
    && !sent[0].text.replace(HELP_URL, "").includes("?") && !sent[0].text.includes("<b>")
    && !sent[0].text.includes("*"), sent[0].text);
  check("sentence names the rental scope", sent[0].text.includes("công việc thuê nhà"));

  await core.handleMessage(Z, ev("Bạn ăn cơm chưa", "m2"), {});
  check("second within 10 minutes is silent", sent.length === 1);

  clock += 599;
  await core.handleMessage(Z, ev("Bạn ăn cơm chưa", "m3"), {});
  check("599 s later still silent", sent.length === 1);

  clock += 2;
  await core.handleMessage(Z, ev("Bạn ăn cơm chưa", "m4"), {});
  check("601 s later answers again", sent.length === 2);

  sent = [];
  clock += 1000;
  await core.handleMessage(Z, ev("Hello, please tell me a joke", "m5"), {});
  check("English text gets the English sentence", sent.length === 1 && sent[0].text === EN_ANSWER, JSON.stringify(sent));

  sent = [];
  clock += 1000;
  await core.handleMessage(Z, ev("hôm nay trời đẹp quá", "f1"), {});
  clock += 300;
  await core.handleMessage(Z, ev("hôm nay trời đẹp quá", "f2"), {});
  check("FIX3: 'hôm nay trời đẹp quá' -> one answer with the Help link, second in 10 min silent",
    sent.length === 1 && sent[0].text === VI_ANSWER, JSON.stringify(sent));

  sent = [];
  clock += 1000;
  await core.handleMessage(Z, ev("Xin chào", "g1"), {});
  check("greeting keeps its own answer", sent.length === 1 && sent[0].text.startsWith("Chào anh/chị"));

  sent = [];
  const shortAnswers = [];
  for (const t of ["ok bạn", "Dạ em cảm ơn", "👍", "12345", "Khách cần phòng gần biển", "2PN Sơn Trà 12tr"]) {
    clock += 1000;
    await core.handleMessage(Z, ev(t, "q" + t.length), {});
    if (sent.length) shortAnswers.push(sent.pop().text);
  }
  const approvedShort = `Dạ em chưa rõ ${DEFAULT_PRONOUN} cần em làm gì ạ 🙂 Muốn thêm căn, `
    + `${DEFAULT_PRONOUN} chuyển tiếp tin đăng (chữ + ảnh) vào đây giúp em nhé.`;
  check("acks, emoji, numbers and short rental texts get the approved short-chat answer",
    shortAnswers.filter((text) => text === approvedShort).length === 4
      && !shortAnswers.some((text) => text.startsWith(TEXTS.vi)),
    JSON.stringify(shortAnswers));

  const fails = results.filter((r) => !r[1]);
  console.log(`\n${results.length - fails.length}/${results.length} pass`);
  process.exit(fails.length ? 1 : 0);
})().catch((e) => { console.error("ERR", e); process.exit(1); });
