"use strict";
/* ZALO-GATEFIX (d): the short-chat sentence uses the broker's own address; anh/chị until chosen. */
const path = require("node:path");
const { createCore } = require(path.join(__dirname, "..", "zalo_bridge", "core.js"));
const Z = "zalo-user-88";
const results = [];
function check(name, cond, detail = "") { results.push([name, !!cond]); console.log((cond ? "PASS " : "FAIL ") + name + (detail ? `  [${detail}]` : "")); }
async function run(pronoun) {
  let clock = 1_000_000; const sent = [];
  const deps = {
    now: () => clock,
    send: async (z, text) => { sent.push(text); },
    download: async () => Buffer.from("x"),
    dbCall: (...a) => (a[0] === "lookup" ? { ok: true, telegram_id: 222 }
      : a[0] === "pronoun" ? { ok: true, pronoun } : { ok: false }),
    forwardPost: async () => ({ ok: true, photos_ok: 0, photos_failed: 0 }),
    tgSend: () => {}, answerToBot: async () => ({ ok: false }), getRelayRows: async () => [], markRelaySent: async () => {},
    loadState: () => null, storeState: () => {},
  };
  const core = createCore(deps);
  await core.handleMessage(Z, { sender: Z, kind: "text", body: "ok bạn", msg_id: "s1" }, {});
  return sent.pop();
}
(async () => {
  const want = (p) => `Dạ em chưa rõ ${p} cần em làm gì ạ 🙂 Muốn thêm căn, ${p} chuyển tiếp tin đăng (chữ + ảnh) vào đây giúp em nhé.`;
  check("chosen chị -> chị", (await run("chị")) === want("chị"));
  check("chosen anh -> anh", (await run("anh")) === want("anh"));
  check("not chosen -> anh/chị", (await run("")) === want("anh/chị"));
  const fails = results.filter((r) => !r[1]);
  console.log(`\n${results.length - fails.length}/${results.length} pass`);
  process.exit(fails.length ? 1 : 0);
})().catch((e) => { console.error("ERR", e); process.exit(1); });
