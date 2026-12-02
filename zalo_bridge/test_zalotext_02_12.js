"use strict";
/* ZALOTEXT (Khanh 02/12): the bridge must not drop a listing's text.
 * - 300 real RID posts, each sent alone as a text event -> none may end as an empty text
 * - photo + text without markers -> the text reaches the bot
 * - a short first greeting with no markers is still ignored
 * Chạy: node --test zalo_bridge/test_zalotext_02_12.js
 */
const test = require("node:test");
const assert = require("node:assert/strict");
const path = require("node:path");
const { Batcher, hasListingMarkers } = require(path.join(__dirname, "batch.js"));
const items = require(path.join(__dirname, "..", "scripts", "e2e", "fixtures", "rid_texts.json")).items;

// what core.forwardPost sends: forward_text when the batch has it, else the old combined_text
const sentText = (b) => (b.forward_text !== undefined ? b.forward_text : b.combined_text);

function run(events) {
  let t = 1000;
  const bt = new Batcher({ now: () => t });
  const acts = [];
  let i = 0;
  for (const ev of events) {
    i += 1;
    acts.push(...bt.onEvent({ sender: "z1", msg_id: "m" + i, ...ev }));
    t += 1;
  }
  t += 600;
  acts.push(...bt.tick());
  return acts;
}
const flushed = (acts) => acts.filter((a) => a[0] === "flush" || a[0] === "ask_supplement").map((a) => a[1]);

test("300 RID posts: none ends as empty text", () => {
  assert.equal(items.length, 300);
  const empty = [];
  items.forEach((it, i) => {
    const bs = flushed(run([{ kind: "text", body: it.text }]));
    const txt = bs.map(sentText).join("");
    if (!txt.trim()) empty.push(i);
  });
  assert.deepEqual(empty, []);
});

test("markers: the forms from the real posts", () => {
  for (const s of [
    "Rent: 10,500,000 VND/month", "STUDIO APARTMENT FOR RENT – CAM LE, DA NANG ₫6,500,000",
    "giá 6.500.000đ", "₫18", "VND/month", "cho thuê /tháng", "1-BEDROOM APARTMENT", "căn 2BR", "studio",
    "Hai Chau", "Son Tra", "Ngu Hanh Son", "Cam Le", "Thanh Khe", "Lien Chieu", "Hoa Vang", "Hoi An",
    "gọi 0905 123 456", "gọi 0905.123.456", "gọi +84 905 123 456", "gọi 84905123456",
  ]) assert.equal(hasListingMarkers(s), true, s);
  for (const s of ["ok anh nhé", "cảm ơn em", "hôm nay trời đẹp quá", "mình ở tầng 12 nha"]) {
    assert.equal(hasListingMarkers(s), false, s);
  }
});

test("photo + text without markers: the text reaches the bot", () => {
  const acts = run([
    { kind: "image", photo_id: "p1" },
    { kind: "text", body: "ok anh nhé" },
    { kind: "text", body: "Em gửi anh căn này, chủ nhà rất dễ tính và thân thiện" },
  ]);
  const bs = flushed(acts);
  assert.equal(bs.length, 1);
  assert.match(sentText(bs[0]), /chủ nhà rất dễ tính/);
});

test("long note without photo reaches the bot; short note without photo does not", () => {
  const long = "Căn này chủ nhà cho nuôi thú cưng và đã sửa lại bếp rất đẹp luôn nhé anh";
  let bs = flushed(run([{ kind: "text", body: long }]));
  assert.match(bs.map(sentText).join(""), /nuôi thú cưng/);
  bs = flushed(run([{ kind: "text", body: "Giá 5tr" }, { kind: "text", body: "ok anh nhé" }]));
  assert.doesNotMatch(bs.map(sentText).join(""), /ok anh/);
});

test("a short first greeting is still ignored", () => {
  const acts = run([{ kind: "text", body: "chào anh" }]);
  assert.equal(flushed(acts).length, 0);
  assert.ok(acts.some((a) => a[0] === "ignore_chat"));
});
