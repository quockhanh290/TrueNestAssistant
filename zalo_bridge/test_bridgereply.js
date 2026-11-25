// Test chấp nhận BRIDGEREPLY phía cầu Zalo (docs/design/bridgereply-2026-11-24.md R1 + R5). Viết trước code, Codex không sửa.
// Chạy: node zalo_bridge/test_bridgereply.js  -> in "N/N pass", mã thoát 0 khi xanh.
"use strict";
const assert = require("node:assert");
const fs = require("node:fs");
const path = require("node:path");
const { createCore } = require("./core.js");

const tests = [];
function test(name, fn) { tests.push({ name, fn }); }
const Z = "zalo-user-7";

function rig({ sendResult } = {}) {
  const t = { sent: [], marked: [], answers: [], relayRows: [] };
  t.deps = {
    now: () => 1_000_000,
    send: async (z, text, quote) => { t.sent.push({ z, text, quote }); return sendResult; },
    download: async () => null,
    dbCall: (cmd) => (cmd === "lookup" ? { ok: true, telegram_id: 111 } : { ok: false }),
    forwardPost: async () => ({ ok: true, photos_ok: 0, photos_failed: 0 }),
    tgSend: () => {},
    answerToBot: async (...args) => { t.answers.push(args); return { ok: true, kind: "callback", quote: "matched" }; },
    getRelayRows: async () => t.relayRows,
    markRelaySent: async (...args) => { t.marked.push(args); t.relayRows = []; },
    loadState: () => null,
    storeState: () => {},
  };
  t.core = createCore(t.deps);
  return t;
}

// ---------------------------------------------------------------- R1 lưu mã tin đã gửi
test("R1 tick sends final row.text unchanged and passes msgId to markRelaySent", async () => {
  const t = rig({ sendResult: { message: { msgId: 987654321 }, attachment: [] } });
  t.relayRows = [{ id: 41, recipient: Z, text: "Thẻ", options: [{ n: 4, label: "Lưu", data: "x" }] }];
  await t.core.tick();
  assert.strictEqual(t.sent[0].text, "Thẻ");
  assert.deepStrictEqual(t.marked, [[41, "987654321"]]);
});

test("R1 tick still marks the row sent when the send result has no msgId", async () => {
  const t = rig({ sendResult: undefined });
  t.relayRows = [{ id: 42, recipient: Z, text: "Câu", options: [] }];
  await t.core.tick();
  assert.deepStrictEqual(t.marked, [[42, null]]);
});

test("R1 bridge.js send returns the api.sendMessage result; pyio forwards ext_id", () => {
  const bridge = fs.readFileSync(path.join(__dirname, "bridge.js"), "utf8");
  assert.ok(/send:\s*async[\s\S]{0,200}return\s+await\s+sendQueue\.enqueue/.test(bridge),
    "send must return the queued api.sendMessage result");
  const pyio = fs.readFileSync(path.join(__dirname, "pyio.js"), "utf8");
  assert.ok(/markRelaySent\(\s*rowId\s*,\s*extId\s*\)[\s\S]{0,120}ext_id:\s*extId/.test(pyio));
});

// ---------------------------------------------------------------- R5 trích dẫn đi xuống
test("R5 a quoted text answer passes raw.replyTo to answerToBot", async () => {
  const t = rig();
  await t.core.handleMessage(Z, { sender: Z, kind: "text", body: "5", msg_id: "m1" },
    { quoteData: null, replyTo: ["7002", "c-9"] });
  assert.deepStrictEqual(t.answers, [[111, "5", ["7002", "c-9"]]]);
});

test("R5 an unquoted answer passes an empty list", async () => {
  const t = rig();
  await t.core.handleMessage(Z, { sender: Z, kind: "text", body: "2", msg_id: "m2" }, {});
  assert.deepStrictEqual(t.answers, [[111, "2", []]]);
});

test("R5 bridge.js reads data.quote globalMsgId + cliMsgId; pyio sends quote_ids", () => {
  const bridge = fs.readFileSync(path.join(__dirname, "bridge.js"), "utf8");
  assert.ok(/replyTo/.test(bridge) && /quote[\s\S]{0,80}globalMsgId/.test(bridge) && /cliMsgId/.test(bridge));
  assert.ok(!/console\.(log|error)\([^)]*globalMsgId/.test(bridge), "never log the ids");
  const pyio = fs.readFileSync(path.join(__dirname, "pyio.js"), "utf8");
  assert.ok(/answerToBot\(\s*tgId\s*,\s*text\s*,\s*quoteIds\s*,\s*srcRef\s*\)[\s\S]{0,200}quote_ids:\s*quoteIds[\s\S]{0,80}src_ref:\s*srcRef/.test(pyio));
});

(async () => {
  let pass = 0;
  for (const t of tests) {
    try { await t.fn(); pass += 1; console.log("PASS", t.name); }
    catch (e) { console.log("FAIL", t.name, "-", (e && e.message || String(e)).split("\n")[0]); }
  }
  console.log(`${pass}/${tests.length} pass`);
  process.exit(pass === tests.length ? 0 : 1);
})();
