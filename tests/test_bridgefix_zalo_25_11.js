// Test chấp nhận BRIDGEFIX phía cầu Zalo (docs/design/bridgefix-2026-11-25.md F2, F2b, F3 log, F8).
// Viết trước code, Codex không sửa. Chạy: node tests/test_bridgefix_zalo_25_11.js (pytest gọi qua
// tests/test_bridgefix_25_11.py::test_zalo_core_bridgefix_node_tests). Mã thoát 0 khi xanh.
//
// Hợp đồng (chọn ở lượt test, xem docstring tests/test_bridgefix_25_11.py):
// - hàng relay từ getRelayRows có quote_ref (chuỗi JSON quoteData hoặc null) và styles_json
//   (chuỗi JSON [[start,len,st]...] hoặc null); row.text đã là chữ cuối (Python dựng, có sẵn khối
//   "Gõ số để chọn:") -> core gửi nguyên row.text, không nối "\n{n}. nhãn".
// - core.tick gọi deps.send(zaloId, text, quote, styles) với quote = JSON.parse(quote_ref) | null,
//   styles = JSON.parse(styles_json) | null. send lỗi khi có styles -> gửi lại đúng 1 lần chữ trần
//   (styles null), log "bridge send styles=fallback".
// - forwardPost({tgId, text, photoBuffers, srcRef}): srcRef = JSON.stringify(quoteData mốc của lô).
// - answerToBot(tgId, text, quoteIds, srcRef): srcRef = JSON.stringify(raw.quoteData) | null.
// - log câu trả lời: "bridge answer kind=… quote=… why=…". quote_ref/quoteData không bao giờ ghi log.
"use strict";
const assert = require("node:assert");
const fs = require("node:fs");
const path = require("node:path");
const ZB = path.join(__dirname, "..", "zalo_bridge");
const { createCore } = require(path.join(ZB, "core.js"));

const tests = [];
function test(name, fn) { tests.push({ name, fn }); }
const Z = "zalo-user-25";
const QUOTE = { msgId: "SECRET_MSG_77", cliMsgId: "c77", content: "tin gốc", ts: 1 };

function rig({ sendImpl, answer } = {}) {
  const t = { sent: [], marked: [], answers: [], forwards: [], relayRows: [], clock: 1_000_000 };
  t.deps = {
    now: () => t.clock,
    send: async (...args) => {
      t.sent.push(args);
      if (sendImpl) return sendImpl(args, t.sent.length);
      return { message: { msgId: 555 } };
    },
    download: async () => null,
    dbCall: (cmd) => (cmd === "lookup" ? { ok: true, telegram_id: 111 } : { ok: false }),
    forwardPost: async (arg) => { t.forwards.push(arg); return { ok: true, photos_ok: 0, photos_failed: 0 }; },
    tgSend: () => {},
    answerToBot: async (...args) => { t.answers.push(args); return answer || { ok: false }; },
    getRelayRows: async () => t.relayRows,
    markRelaySent: async (...args) => { t.marked.push(args); t.relayRows = []; },
    loadState: () => null,
    storeState: () => {},
  };
  t.core = createCore(t.deps);
  return t;
}

async function captureLogs(fn) {
  const out = [];
  const orig = { log: console.log, error: console.error, warn: console.warn };
  console.log = (...a) => out.push(a.join(" "));
  console.error = (...a) => out.push(a.join(" "));
  console.warn = (...a) => out.push(a.join(" "));
  try { await fn(); } finally { Object.assign(console, orig); }
  return out.join("\n");
}

const CARD_TEXT = "Em tóm tắt lại tin này nhé:\n💰 Giá: 12tr\nGõ số để chọn:\n1. Đúng rồi, lưu tin";

test("F2/F8 tick sends row.text unchanged with parsed quote and styles", async () => {
  const t = rig();
  t.relayRows = [{ id: 7, recipient: Z, text: CARD_TEXT, options: [{ n: 1, label: "Đúng rồi, lưu tin", data: "cfm:save:x" }],
                   quote_ref: JSON.stringify(QUOTE), styles_json: JSON.stringify([[0, 26, "b"]]) }];
  await t.core.tick();
  assert.strictEqual(t.sent.length, 1);
  const [z, text, quote, styles] = t.sent[0];
  assert.strictEqual(z, Z);
  assert.strictEqual(text, CARD_TEXT, "không nối thêm số lựa chọn lần hai");
  assert.deepStrictEqual(quote, QUOTE);
  assert.deepStrictEqual(styles, [[0, 26, "b"]]);
  assert.deepStrictEqual(t.marked, [[7, "555"]]);
});

test("F2 no quote_ref / no styles_json -> null quote and null styles", async () => {
  const t = rig();
  t.relayRows = [{ id: 8, recipient: Z, text: "Đã lưu ✅ Căn 2PN", options: [], quote_ref: null, styles_json: null }];
  await t.core.tick();
  assert.strictEqual(t.sent.length, 1);
  assert.ok(t.sent[0][2] == null && t.sent[0][3] == null, JSON.stringify(t.sent[0]));
});

test("F8 send error with styles -> one plain resend, log styles=fallback", async () => {
  const t = rig({ sendImpl: (args) => { if (args[3]) throw new Error("bad style"); return { message: { msgId: 9 } }; } });
  t.relayRows = [{ id: 9, recipient: Z, text: CARD_TEXT, options: [], quote_ref: JSON.stringify(QUOTE),
                   styles_json: JSON.stringify([[0, 3, "b"]]) }];
  const logs = await captureLogs(() => t.core.tick());
  assert.strictEqual(t.sent.length, 2, "đúng một lần gửi lại");
  assert.strictEqual(t.sent[1][1], CARD_TEXT);
  assert.ok(t.sent[1][3] == null, "lần hai không styles");
  assert.deepStrictEqual(t.sent[1][2], QUOTE, "vẫn trích dẫn");
  assert.ok(/bridge send styles=fallback/.test(logs), logs);
  assert.deepStrictEqual(t.marked, [[9, "9"]]);
});

test("F2 quote_ref never logged", async () => {
  const t = rig({ sendImpl: () => { throw new Error("network"); } });
  t.relayRows = [{ id: 10, recipient: Z, text: "x", options: [], quote_ref: JSON.stringify(QUOTE), styles_json: null }];
  const logs = await captureLogs(() => t.core.tick());
  assert.ok(!logs.includes("SECRET_MSG_77"), logs);
});

test("F2b answerToBot gets the answer's own quoteData as srcRef; log has why", async () => {
  const t = rig({ answer: { ok: true, kind: "remind", quote: "none", why: "need_quote" } });
  const logs = await captureLogs(() => t.core.handleMessage(Z, { sender: Z, kind: "text", body: "2", msg_id: "m1" },
    { quoteData: QUOTE, replyTo: [] }));
  assert.strictEqual(t.answers.length, 1);
  assert.strictEqual(t.answers[0][3], JSON.stringify(QUOTE), "tham số thứ 4 = srcRef");
  assert.ok(/bridge answer kind=remind quote=none why=need_quote/.test(logs), logs);
  assert.ok(!logs.includes("SECRET_MSG_77"));
});

test("F2 forwardPost carries srcRef = quoteData of the batch text", async () => {
  const t = rig();
  const long = "Cho thuê căn hộ 2PN Sơn Trà giá 12tr/tháng, nội thất đầy đủ, liên hệ chủ nhà. ".repeat(5);
  await t.core.handleMessage(Z, { sender: Z, kind: "text", body: long, msg_id: "m2" }, { quoteData: QUOTE });
  for (let i = 0; i < 6 && !t.forwards.length; i++) { t.clock += 300; await t.core.tick(); }
  assert.strictEqual(t.forwards.length, 1, "lô đã đóng và chuyển");
  assert.strictEqual(t.forwards[0].srcRef, JSON.stringify(QUOTE));
});

// F8 (Khanh 25/11): chuyển thành công thì KHÔNG gửi câu báo nào (thẻ tóm tắt tới ngay sau);
// chỉ khi có ảnh tải lỗi mới gửi đúng một câu, và câu đó không chứa chữ cấm.
const FORBIDDEN = ["bấm", "Bấm", "👆", "👇", "http", "Trang chính", "mini app", "web app", "Telegram"];
async function flushWith(result) {
  const t = rig();
  t.deps.forwardPost = async (arg) => { t.forwards.push(arg); return result; };
  t.core = createCore(t.deps);
  const long = "Cho thuê căn hộ 2PN Sơn Trà giá 12tr/tháng, nội thất đầy đủ, liên hệ chủ nhà. ".repeat(5);
  await t.core.handleMessage(Z, { sender: Z, kind: "text", body: long, msg_id: "m8" }, { quoteData: QUOTE });
  const before = t.sent.length;
  for (let i = 0; i < 6 && !t.forwards.length; i++) { t.clock += 300; await t.core.tick(); }
  assert.strictEqual(t.forwards.length, 1, "lô đã đóng và chuyển");
  return t.sent.slice(before).map((a) => String(a[1]));
}

test("F8 successful hand-off sends no receipt to Zalo", async () => {
  const texts = await flushWith({ ok: true, photos_ok: 2, photos_failed: 0 });
  assert.deepStrictEqual(texts, [], "không còn câu 'Đã chuyển sang Telegram…'");
});

test("F8 failed photos: one short notice, no forbidden words", async () => {
  const texts = await flushWith({ ok: true, photos_ok: 1, photos_failed: 2 });
  assert.deepStrictEqual(texts, ["⚠️ 2 ảnh không tải được, anh/chị gửi lại giúp em nhé."], JSON.stringify(texts));
  for (const w of FORBIDDEN) assert.ok(!texts[0].includes(w), w);
});

test("F2/F8 bridge.js passes quote + styles to api.sendMessage; pyio passes src_ref", () => {
  const bridge = fs.readFileSync(path.join(ZB, "bridge.js"), "utf8");
  assert.ok(/send:\s*async\s*\([^)]*styles[^)]*\)[\s\S]{0,400}styles/.test(bridge), "send(z, text, quote, styles)");
  const pyio = fs.readFileSync(path.join(ZB, "pyio.js"), "utf8");
  assert.ok(/forwardPost\([^)]*srcRef[\s\S]{0,300}src_ref/.test(pyio), "pyio.forwardPost gửi src_ref");
  assert.ok(/answerToBot\([^)]*srcRef[^)]*\)[\s\S]{0,200}src_ref/.test(pyio), "pyio.answerToBot gửi src_ref");
});

// J (F2: "quote_ref không bao giờ ghi log"; lượt test bổ sung 25/11). save_cli lỗi (hết giờ / thoát khác 0):
// node ghép cả dòng lệnh vào err.message ("Command failed: python save_cli.py forward ... --src-ref {...}").
// pyio.saveCli in nguyên err.message -> quoteData (src_ref) lọt vào log. ĐỎ hiện tại vì đúng chỗ đó.
test("J saveCli failure never logs src_ref / quote content", async () => {
  const cp = require("node:child_process");
  const realExecFile = cp.execFile;
  const logged = [];
  const realErr = console.error, realLog = console.log, realWarn = console.warn;
  cp.execFile = (file, args, opts, cb) => {
    const e = new Error("Command failed: " + [file, ...args].join(" ") + " | Traceback: boom");
    e.code = 1;
    setImmediate(() => cb(e, "", "Traceback: boom"));
    return { on() {} };
  };
  const pyioPath = path.join(ZB, "pyio.js");
  delete require.cache[require.resolve(pyioPath)];
  try {
    const pyio = require(pyioPath);
    console.error = (...a) => logged.push(a.map(String).join(" "));
    console.warn = console.error;
    const out = await pyio.saveDeps.forwardPost({ tgId: 111, text: "tin gốc", photoBuffers: [],
      srcRef: JSON.stringify(QUOTE) });
    assert.strictEqual(out, null, "lỗi save_cli -> null như cũ");
  } finally {
    console.error = realErr; console.warn = realWarn; console.log = realLog;
    cp.execFile = realExecFile;
    delete require.cache[require.resolve(pyioPath)];
  }
  assert.ok(logged.length > 0, "vẫn ghi một dòng lỗi");
  const all = logged.join(" | ");
  for (const bad of ["SECRET_MSG_77", "--src-ref", "tin gốc", "cliMsgId"]) {
    assert.ok(!all.includes(bad), "log lộ: " + bad);
  }
});

(async () => {
  let pass = 0;
  for (const t of tests) {
    try { await t.fn(); pass++; console.log(`PASS ${t.name}`); }
    catch (e) { console.log(`FAIL ${t.name}: ${e.message.split("\n")[0]}`); }
  }
  console.log(`${pass}/${tests.length} pass`);
  process.exit(pass === tests.length ? 0 : 1);
})();
