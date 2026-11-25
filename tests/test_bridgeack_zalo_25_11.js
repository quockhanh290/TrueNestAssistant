// Test chấp nhận BRIDGEACK (Khanh quyết 25/11 tối, popup): cầu Zalo báo MỘT dòng ngắn ngay khi nhận
// tin đầu tiên của một lô, để môi giới biết cầu đang chạy (thử thật 21:19 VN: im ~37 giây tới thẻ tóm tắt).
// Đặc tả: docs/design/bridgeack-2026-11-25.md. Viết trước code, Codex không sửa.
// Chạy: node tests/test_bridgeack_zalo_25_11.js (pytest gọi qua tests/test_bridgeack_25_11.py). Thoát 0 khi xanh.
"use strict";
const assert = require("node:assert");
const path = require("node:path");
const ZB = path.join(__dirname, "..", "zalo_bridge");
const { createCore, ACK_TEXT } = require(path.join(ZB, "core.js"));

const tests = [];
function test(name, fn) { tests.push({ name, fn }); }
const Z = "zalo-user-ack-4242";
const QUOTE = { msgId: "SECRET_MSG_99", cliMsgId: "c99", content: "tin gốc bí mật", ts: 1 };
const LONG = "Cho thuê căn hộ 2PN Sơn Trà giá 12tr/tháng, nội thất đầy đủ, liên hệ chủ nhà. ".repeat(5);
const SHORT_LISTING = "Studio Hải Châu 6tr";   // ≤300 ký tự: đi qua answerToBot trước, không phải câu trả lời

function rig({ answer, sendImpl, state } = {}) {
  const t = { sent: [], forwards: [], answers: [], clock: 1_000_000, stored: state || null };
  t.deps = {
    now: () => t.clock,
    send: async (...args) => {
      t.sent.push(args);
      if (sendImpl) return sendImpl(args, t.sent.length);
      return { message: { msgId: 555 } };
    },
    download: async () => Buffer.from("x"),
    dbCall: (cmd) => (cmd === "lookup" ? { ok: true, telegram_id: 111 } : { ok: false }),
    forwardPost: async (arg) => { t.forwards.push(arg); return { ok: true, photos_ok: 0, photos_failed: 0 }; },
    tgSend: () => {},
    answerToBot: async (...args) => { t.answers.push(args); return answer || { ok: false }; },
    getRelayRows: async () => [],
    markRelaySent: async () => {},
    loadState: () => (t.stored ? JSON.parse(JSON.stringify(t.stored)) : null),
    storeState: (s) => { t.stored = JSON.parse(JSON.stringify(s)); },
  };
  t.core = createCore(t.deps);
  return t;
}
const acks = (t) => t.sent.filter((a) => a[1] === ACK_TEXT);
const text = (body, id) => ({ sender: Z, kind: "text", body, msg_id: id });
const photo = (id) => ({ sender: Z, kind: "image", photo_id: id, msg_id: id });
async function closeBatch(t) {
  for (let i = 0; i < 8 && !t.forwards.length; i++) { t.clock += 30; await t.core.tick(); }
}
async function captureLogs(fn) {
  const out = [];
  const orig = { log: console.log, error: console.error, warn: console.warn };
  console.log = (...a) => out.push(a.join(" "));
  console.error = (...a) => out.push(a.join(" "));
  console.warn = (...a) => out.push(a.join(" "));
  try { await fn(); } finally { Object.assign(console, orig); }
  return out;
}

test("ACK text: hằng xuất ra, ngắn, không xưng hô, không chữ cấm", async () => {
  assert.strictEqual(typeof ACK_TEXT, "string");
  assert.ok(ACK_TEXT.length > 0 && ACK_TEXT.length <= 60, ACK_TEXT);
  // cầu không biết xưng hô môi giới chọn -> không dùng anh/chị (BRIDGEFIX follow-up)
  for (const w of ["anh/chị", "Anh/chị", "anh", "chị", "bấm", "Bấm", "http", "Telegram", "mini app", "Trang chính"]) {
    assert.ok(!ACK_TEXT.includes(w), "chữ cấm: " + w);
  }
});

test("A1 tin bài dài mở lô -> đúng 1 dòng báo NGAY trong handleMessage (chưa tick), trích tin của môi giới", async () => {
  const t = rig();
  await t.core.handleMessage(Z, text(LONG, "m1"), { quoteData: QUOTE });
  assert.strictEqual(acks(t).length, 1, JSON.stringify(t.sent.map((a) => a[1])));
  const [z, , quote] = acks(t)[0];
  assert.strictEqual(z, Z);
  assert.deepStrictEqual(quote, QUOTE, "trích đúng tin môi giới vừa gửi");
  assert.strictEqual(t.forwards.length, 0, "báo trước khi chuyển");
});

test("A1b tin bài ngắn (≤300 ký tự, answerToBot trả không phải câu trả lời) vẫn được báo 1 lần", async () => {
  const t = rig();
  await t.core.handleMessage(Z, text(SHORT_LISTING, "m1b"), { quoteData: QUOTE });
  assert.strictEqual(t.answers.length, 1);
  assert.strictEqual(acks(t).length, 1);
});

test("A2 chữ + 8 ảnh cùng lô -> chỉ 1 dòng báo; sau khi chuyển cũng không thêm câu nào", async () => {
  const t = rig();
  await t.core.handleMessage(Z, text(LONG, "m2"), { quoteData: QUOTE });
  for (let i = 0; i < 8; i++) {
    t.core.notePhotoUrl(`p${i}`, `https://x/p${i}.jpg`);
    await t.core.handleMessage(Z, photo(`p${i}`), {});
  }
  await closeBatch(t);
  assert.strictEqual(t.forwards.length, 1);
  assert.strictEqual(t.forwards[0].photoBuffers.length, 8);
  assert.strictEqual(acks(t).length, 1);
  assert.strictEqual(t.sent.length, 1, "không có câu nào khác: " + JSON.stringify(t.sent.map((a) => a[1])));
});

test("A3 ảnh tới trước chữ (lô mở bằng ảnh) -> 1 dòng báo", async () => {
  const t = rig();
  t.core.notePhotoUrl("q0", "https://x/q0.jpg");
  await t.core.handleMessage(Z, photo("q0"), { quoteData: QUOTE });
  await t.core.handleMessage(Z, text(LONG, "m3"), {});
  assert.strictEqual(acks(t).length, 1);
});

test("A4 không mở lô -> không báo: câu trả lời qua cầu, chuyện phiếm ngắn, mã liên kết, chưa liên kết", async () => {
  const ans = rig({ answer: { ok: true, kind: "option", quote: "matched" } });
  await ans.core.handleMessage(Z, text("1", "a1"), { quoteData: QUOTE });
  assert.strictEqual(acks(ans).length, 0, "câu trả lời");

  const chat = rig();
  await chat.core.handleMessage(Z, text("ok cảm ơn", "c1"), {});
  assert.strictEqual(acks(chat).length, 0, "chuyện phiếm");

  const pair = rig();
  await pair.core.handleMessage(Z, text("ZN-ABCDEF", "z1"), {});
  assert.strictEqual(acks(pair).length, 0, "mã liên kết");

  const unl = rig();
  unl.deps.dbCall = () => ({ ok: false });
  unl.core = require(path.join(ZB, "core.js")).createCore(unl.deps);
  await unl.core.handleMessage(Z, text(LONG, "u1"), {});
  assert.strictEqual(acks(unl).length, 0, "chưa liên kết");
});

test("A5 mỗi lô một lần: lô sau khi lô trước đã chuyển thì báo lại", async () => {
  const t = rig();
  await t.core.handleMessage(Z, text(LONG, "m5a"), {});
  await closeBatch(t);
  assert.strictEqual(t.forwards.length, 1);
  await t.core.handleMessage(Z, text(LONG.replace("12tr", "15tr"), "m5b"), {});
  assert.strictEqual(acks(t).length, 2);
});

test("A6 khởi động lại cầu giữa lô -> không báo lần hai cho cùng lô", async () => {
  const t = rig();
  await t.core.handleMessage(Z, text(LONG, "m6"), {});
  assert.strictEqual(acks(t).length, 1);
  t.core = createCore(t.deps);   // nạp lại từ storeState
  t.core.notePhotoUrl("r0", "https://x/r0.jpg");
  await t.core.handleMessage(Z, photo("r0"), {});
  assert.strictEqual(acks(t).length, 1, JSON.stringify(t.sent.map((a) => a[1])));
});

test("A7 gửi dòng báo lỗi -> lô vẫn gom và chuyển bình thường, không gửi lại dòng báo", async () => {
  const t = rig({ sendImpl: (args) => { if (args[1] === ACK_TEXT) throw new Error("zalo down"); return { message: { msgId: 1 } }; } });
  await captureLogs(async () => {
    await t.core.handleMessage(Z, text(LONG, "m7"), {});
    await t.core.handleMessage(Z, photo("s0"), {});
    await closeBatch(t);
  });
  assert.strictEqual(t.forwards.length, 1, "lô vẫn chuyển");
  assert.strictEqual(acks(t).length, 1, "thử gửi đúng 1 lần");
});

test("L log mốc: bắt đầu gom, dòng báo, kết thúc gom, từng ảnh; không lộ mã/nội dung", async () => {
  const t = rig();
  const logs = await captureLogs(async () => {
    await t.core.handleMessage(Z, text(LONG, "m9"), { quoteData: QUOTE });
    for (let i = 0; i < 3; i++) {
      t.core.notePhotoUrl(`L${i}`, `https://x/secretpath${i}.jpg`);
      await t.core.handleMessage(Z, photo(`L${i}`), {});
    }
    await closeBatch(t);
  });
  const all = logs.join("\n");
  assert.ok(/bridge gather start batch=\d+/.test(all), all);
  assert.ok(/bridge ack batch=\d+ ms=\d+ ok=1/.test(all), all);
  const end = all.match(/bridge gather end batch=\d+ reason=[a-z_]+ photos=(\d+) waited_ms=(\d+)/);
  assert.ok(end, all);
  assert.strictEqual(end[1], "3");
  assert.ok(Number(end[2]) >= 1000, "waited_ms tính từ lúc mở lô theo đồng hồ deps.now: " + end[2]);
  const photoLines = logs.filter((l) => /bridge photo \d+\/3 ms=\d+ ok=[01]/.test(l));
  assert.strictEqual(photoLines.length, 3, all);
  for (const bad of [Z, "SECRET_MSG_99", "tin gốc", "secretpath", "Sơn Trà", "m9", "L0"]) {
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
