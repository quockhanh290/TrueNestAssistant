"use strict";
/* ACCEPTANCE BRIDGEFIX3 (Khanh 27/11, .coord/bridgefix3/spec.md) — viết trước code, người code không sửa tệp này.
 * Chạy: node --test zalo_bridge/test_bridgefix3.js
 *
 * Mục 1: chú thích ảnh Zalo (content.title, hoặc description khi title rỗng) phải tới bot cùng ảnh.
 *   Đường hẹp nhất: lấy nguyên phần "// ---- zca message -> normalized engine event ----" tới
 *   "function startListening" của bridge.js (quoteDataOf + normalize + mọi hàm phụ đặt trong khoảng đó), chạy trong
 *   vm với ThreadType giả, nối vào core.js thật. bridge.js không require được (đọc token, mở cổng, process.exit).
 *   => Người code giữ normalize(api, core, msg) và hàm phụ của nó trong khoảng đó; chỉ dùng ThreadType, console,
 *      require (nếu cần) như hiện nay.
 * Mục 3: core.handleMessage khi answerToBot trả không ok -> log "bridge answer drop why=<error>"; câu trả lời ngắn
 *   (số, hoặc có trích tin cầu) + no_session -> đúng 1 câu báo hết hạn; bài dài vẫn vào lô.
 */
const test = require("node:test");
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const vm = require("node:vm");
const { createCore } = require(path.join(__dirname, "core.js"));

const CAP = "Cho thuê căn hộ 2PN Sơn Trà 15tr/tháng, full nội thất, liên hệ 0912345678";
const Z = "zalo-user-bf3";
const EXPIRED = /^Câu hỏi này đã hết hạn trả lời ở đây\. (Anh|Chị|Anh\/chị|Anh\/Chị) mở bot TrueNest trên Telegram để trả lời, hoặc gửi lại bài vào đây nhé\.$/;

function captureLogs() {
  const lines = [];
  const orig = console.log;
  console.log = (...a) => { lines.push(a.map(String).join(" ")); };
  return { lines, restore: () => { console.log = orig; } };
}

function loadNormalize(logs) {
  const src = fs.readFileSync(path.join(__dirname, "bridge.js"), "utf8");
  const a = src.indexOf("// ---- zca message -> normalized engine event ----");
  const b = src.indexOf("function startListening");
  assert.ok(a >= 0 && b > a, "bridge.js phải giữ khối normalize giữa hai mốc (xem đầu tệp test)");
  const sandbox = {
    ThreadType: { User: 0, Group: 1 }, require, logMsgio: require(path.join(__dirname, "msgio.js")).logMsgio, // BRIDGEKEEP: normalize() now logs via msgio.js; the slice does not include the top-level require
    console: { log: (...x) => logs.push(x.map(String).join(" ")), error: () => {}, warn: () => {} },
  };
  vm.createContext(sandbox);
  vm.runInContext(src.slice(a, b) + "\n;globalThis.__normalize = normalize;", sandbox);
  return sandbox.__normalize;
}

function harness({ session = false, answerResult = null } = {}) {
  let clock = 2_000_000;
  const h = { sent: [], saves: [], answers: [], events: [] };
  const deps = {
    now: () => clock,
    send: async (z, text, quote) => { h.sent.push({ z, text, quote }); },
    download: async (url) => Buffer.from("img:" + url),
    dbCall: (...args) => (args[0] === "lookup" ? { ok: true, telegram_id: 111 } : { ok: false }),
    forwardPost: async ({ text, photoBuffers }) => {
      h.saves.push({ text, n: photoBuffers.length });
      return { ok: true, photos_ok: photoBuffers.length, photos_failed: 0 };
    },
    tgSend: () => {},
    answerToBot: async (tgId, text, replyTo) => {
      h.answers.push({ text, replyTo });
      if (answerResult) return answerResult;
      return session ? { ok: true, kind: "callback" } : { ok: false, error: "no_session" };
    },
    getRelayRows: async () => [],
    markRelaySent: async () => {},
    loadState: () => null, storeState: () => {},
  };
  const core = createCore(deps);
  h.core = core;
  h.spy = {   // what normalize hands to the engine
    handleMessage: (s, ev, raw) => { h.events.push(ev); return core.handleMessage(s, ev, raw); },
    notePhotoUrl: (id, url) => core.notePhotoUrl(id, url),
    handleUndo: core.handleUndo, tick: core.tick,
  };
  h.advance = (s) => { clock += s; };
  return h;
}

const settle = async () => { for (let i = 0; i < 30; i++) await new Promise((r) => setImmediate(r)); };

function photoMsg(id, content, attachments) {
  const data = { uidFrom: Z, msgId: id, msgType: "chat.photo", content };
  if (attachments) data.attachments = attachments;
  return { isSelf: false, type: 0, threadId: Z, data };
}

async function runPhotos(msgs) {
  const h = harness();
  const nlogs = [];
  const normalize = loadNormalize(nlogs);
  const cap = captureLogs();
  try {
    for (const m of msgs) { normalize(null, h.spy, m); await settle(); }
    h.advance(16);
    await h.core.tick();
    await settle();
  } finally { cap.restore(); }
  h.logs = nlogs.concat(cap.lines);
  return h;
}

const count = (s, sub) => s.split(sub).length - 1;

// ------------------------------------------------------------------ mục 1
test("1: 1 ảnh + chú thích là bài -> 1 lô có chữ + ảnh", async () => {
  const h = await runPhotos([photoMsg("m1", { title: CAP, description: "", href: "http://x/1.jpg" })]);
  assert.equal(h.saves.length, 1, "đúng 1 lô tới bot");
  assert.equal(h.saves[0].n, 1, "lô có ảnh");
  assert.ok(h.saves[0].text.includes(CAP), `chú thích phải tới bot cùng ảnh (staging 15:24 mất chữ): ${JSON.stringify(h.saves)}`);
  const capLogs = h.logs.filter((l) => l.startsWith("bridge caption"));
  assert.deepEqual(capLogs, [`bridge caption len=${CAP.length}`], "log đúng một dòng 'bridge caption len=<n>'");
  assert.ok(!h.logs.some((l) => l.includes("0912345678") || l.includes("Sơn Trà")), "log không ghi nội dung");
});

test("1: album 3 ảnh (một tin) + chú thích -> chữ thêm đúng 1 lần, chỉ ảnh đầu mang caption", async () => {
  const atts = [1, 2, 3].map((i) => ({ href: `http://x/${i}.jpg`, msgId: `a${i}` }));
  const h = await runPhotos([photoMsg("m2", { title: CAP, href: "http://x/1.jpg" }, atts)]);
  assert.equal(h.saves.length, 1, "một lô");
  assert.equal(h.saves[0].n, 3, "đủ 3 ảnh");
  assert.equal(count(h.saves[0].text, CAP), 1, `chữ đúng 1 lần: ${JSON.stringify(h.saves[0].text)}`);
  const imgs = h.events.filter((e) => e.kind === "image");
  assert.equal(imgs[0].caption, CAP, "caption ở sự kiện ảnh THỨ NHẤT của tin");
  assert.ok(imgs.slice(1).every((e) => !e.caption), "các ảnh còn lại không có caption");
});

test("1: album 3 tin ảnh, chú thích chỉ ở tin đầu -> chữ đúng 1 lần", async () => {
  const msgs = [1, 2, 3].map((i) => photoMsg(`m3${i}`,
    { title: i === 1 ? CAP : "", description: "", href: `http://x/${i}.jpg` }));
  const h = await runPhotos(msgs);
  assert.equal(h.saves.length, 1);
  assert.equal(h.saves[0].n, 3);
  assert.equal(count(h.saves[0].text, CAP), 1, JSON.stringify(h.saves[0].text));
});

test("1: ảnh không chú thích -> như cũ (lô chỉ ảnh, không log caption)", async () => {
  const h = await runPhotos([photoMsg("m4", { title: "", description: "", href: "http://x/4.jpg" })]);
  assert.equal(h.saves.length, 1);
  assert.equal(h.saves[0].n, 1);
  assert.equal(h.saves[0].text, "", "không chữ");
  assert.ok(!h.logs.some((l) => l.startsWith("bridge caption")), "không log caption khi không có chú thích");
});

test("1: title rỗng, chữ ở description -> vẫn lấy được", async () => {
  const h = await runPhotos([photoMsg("m5", { title: "", description: CAP, href: "http://x/5.jpg" })]);
  assert.equal(h.saves.length, 1);
  assert.ok(h.saves[0].text.includes(CAP), JSON.stringify(h.saves));
});

// ------------------------------------------------------------------ mục 3
async function say(h, text, raw = {}) {
  const cap = captureLogs();
  try {
    await h.core.handleMessage(Z, { sender: Z, kind: "text", body: text, msg_id: "t" + Math.random() }, raw);
    h.advance(16);
    await h.core.tick();
    await settle();
  } finally { cap.restore(); }
  return cap.lines;
}

for (const [name, text, raw] of [
  ["số '1'", "1", {}],
  ["số ' 2. '", " 2. ", {}],
  ["câu ngắn có trích tin cầu", "cọc 1 tháng", { replyTo: ["9988"] }],
]) {
  test(`3: không phiên + ${name} -> log drop + đúng 1 câu báo, không vào lô`, async () => {
    const h = harness({ session: false });
    const logs = await say(h, text, raw);
    const drops = logs.filter((l) => l.startsWith("bridge answer drop"));
    assert.deepEqual(drops, ["bridge answer drop why=no_session"], `log drop không id, không nội dung: ${JSON.stringify(logs)}`);
    const notes = h.sent.filter((s) => EXPIRED.test(s.text));
    assert.equal(notes.length, 1, `đúng 1 câu báo hết hạn: ${JSON.stringify(h.sent.map((s) => s.text))}`);
    assert.equal(notes[0].z, Z, "báo trên chính kênh đó");
    assert.equal(h.saves.length, 0, "câu trả lời ngắn không thành bài mới");
  });
}

test("3: không phiên + bài (chữ dài) -> vào lô, không câu báo", async () => {
  const h = harness({ session: false });
  await say(h, CAP);
  assert.ok(!h.sent.some((s) => EXPIRED.test(s.text)), "bài mới không bị báo hết hạn");
  assert.equal(h.saves.length, 1, "bài vẫn vào lô như cũ");
  assert.ok(h.saves[0].text.includes(CAP));
});

test("3: có phiên -> như cũ (trả lời tới bot, không báo, không log drop)", async () => {
  const h = harness({ session: true });
  const logs = await say(h, "1");
  assert.equal(h.answers.length, 1);
  assert.ok(!h.sent.some((s) => EXPIRED.test(s.text)));
  assert.ok(!logs.some((l) => l.startsWith("bridge answer drop")));
  assert.equal(h.saves.length, 0);
});

test("3: lỗi khác no_session -> chỉ log drop với lý do, không câu báo", async () => {
  const h = harness({ answerResult: { ok: false, error: "empty" } });
  const logs = await say(h, "1");
  assert.ok(logs.includes("bridge answer drop why=empty"), JSON.stringify(logs));
  assert.ok(!h.sent.some((s) => EXPIRED.test(s.text)), "chỉ no_session mới báo hết hạn");
});
