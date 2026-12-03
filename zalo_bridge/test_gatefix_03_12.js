"use strict";
/* ZALO-GATEFIX G4 (Khanh 03/12): a short text that is neither a post, a greeting, an answer nor
 * off-topic ("ok", no open batch) used to be classed ignore_chat and dropped without a word
 * (batch.js onEvent "!b" branch, core.js "ignore_chat: silent"). It now gets one fixed sentence,
 * at most once per OFFTOPIC_INTERVAL per sender, like the off-topic answer.
 * Written red-first against main a4eead1b. Run: node zalo_bridge/test_gatefix_03_12.js */
const path = require("node:path");
const { createCore } = require(path.join(__dirname, "core.js"));
const { OFFTOPIC_INTERVAL, TEXTS } = require(path.join(__dirname, "offtopic.js"));

const Z = "zalo-user-gatefix";
const results = [];
function check(name, cond, detail = "") {
  results.push([name, !!cond]);
  console.log((cond ? "PASS " : "FAIL ") + name + (detail ? `  [${detail}]` : ""));
}

(async () => {
  let clock = 2_000_000;
  let sent = [];
  let stored = null;
  const deps = {
    now: () => clock,
    send: async (z, text, q) => { sent.push({ z, text, q }); },
    download: async () => Buffer.from("x"),
    dbCall: (...a) => (a[0] === "lookup" ? { ok: true, telegram_id: 8214 } : { ok: false }),
    forwardPost: async () => ({ ok: true, photos_ok: 0, photos_failed: 0 }),
    tgSend: () => {},
    // the bot has no question waiting for this broker (the common case)
    answerToBot: async () => ({ ok: false, error: "nothing_waiting" }),
    getRelayRows: async () => [],
    markRelaySent: async () => {},
    loadState: () => stored,
    storeState: (o) => { stored = o; },
  };
  const core = createCore(deps);
  const ev = (body, id) => ({ sender: Z, kind: "text", body, msg_id: id });

  await core.handleMessage(Z, ev("ok", "k1"), {});
  check("'ok' with no open batch gets exactly one answer", sent.length === 1, JSON.stringify(sent));
  const answer = sent.length ? sent[0].text : "";
  check("the answer is not the off-topic sentence", answer && !answer.startsWith(TEXTS.vi), answer);
  check("the answer never says 'tin nhắn trên'", !answer.includes("tin nhắn trên"), answer);

  clock += 5;
  await core.handleMessage(Z, ev("ok", "k2"), {});
  clock += 5;
  await core.handleMessage(Z, ev("Dạ", "k3"), {});
  check("a second short text within the interval stays silent", sent.length === 1, JSON.stringify(sent));

  clock += OFFTOPIC_INTERVAL + 1;
  await core.handleMessage(Z, ev("ok", "k4"), {});
  check("after the interval the sentence is given again", sent.length === 2, JSON.stringify(sent));

  // a real post still goes into a batch, no extra sentence
  clock += OFFTOPIC_INTERVAL + 1;
  const before = sent.length;
  await core.handleMessage(Z, ev("Cho thuê căn hộ 2PN Sơn Trà 12tr/tháng full nội thất", "p1"), {});
  check("a post is not answered by the short-text sentence",
    !sent.slice(before).some((s) => s.text === answer), JSON.stringify(sent.slice(before)));

  const fails = results.filter((r) => !r[1]);
  console.log(`\n${results.length - fails.length}/${results.length} pass`);
  process.exit(fails.length ? 1 : 0);
})().catch((e) => { console.error("ERR", e); process.exit(1); });
