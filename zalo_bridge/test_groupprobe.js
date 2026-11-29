"use strict";
const test = require("node:test");
const assert = require("node:assert");
const path = require("node:path");
const { enabled, probeRecord, logGroupProbe, uidHash } = require(path.join(__dirname, "groupprobe.js"));

const SECRET = ["Nguyen Van A", "0905123456", "https://f.zalo.me/photo.jpg", "Cho thuê 2PN Sơn Trà"];
const msg = { threadId: "9988776655", isSelf: false, data: {
  uidFrom: "123456789012345678", senderName: SECRET[0], msgId: "m1", ts: "1",
  content: "Cho thuê 2PN Sơn Trà 0905123456", msgType: "webchat" } };

test("off by default, on only with 1", () => {
  assert.strictEqual(enabled({}), false);
  assert.strictEqual(enabled({ ZALO_GROUP_PROBE: "0" }), false);
  assert.strictEqual(enabled({ ZALO_GROUP_PROBE: "1" }), true);
});

test("record has structure only, no content", () => {
  const lines = []; logGroupProbe(msg, (l) => lines.push(l), 0);
  assert.strictEqual(lines.length, 1);
  const r = JSON.parse(lines[0]);
  assert.strictEqual(r.kind, "zalo_group_probe");
  assert.deepStrictEqual(r.uidFrom, { present: true, len: 18 });
  assert.strictEqual(r.uidHash, uidHash("123456789012345678"));
  assert.deepStrictEqual(r.dataKeys, ["content", "msgId", "msgType", "senderName", "ts", "uidFrom"]);
  assert.strictEqual(r.msgType, "text");
  assert.strictEqual(r.textLen, msg.data.content.length);
  assert.strictEqual(r.at, "1970-01-01T00:00:00.000Z");
  for (const s of [...SECRET, "123456789012345678", "0905123456"]) assert.ok(!lines[0].includes(s), s);
});

test("album, image, sticker, missing uid", () => {
  const album = probeRecord({ threadId: "t", data: { uidFrom: "1", content: { href: "u" },
    attachments: [{ href: "a" }, { href: "b" }, { href: "c" }] } });
  assert.strictEqual(album.msgType, "album"); assert.strictEqual(album.photoCount, 3);
  const img = probeRecord({ threadId: "t", data: { uidFrom: "1", msgType: "chat.photo", content: { href: "u" } } });
  assert.strictEqual(img.msgType, "image"); assert.strictEqual(img.photoCount, 1);
  const st = probeRecord({ threadId: "t", isSelf: true, data: { msgType: "chat.sticker", content: { id: 5 } } });
  assert.strictEqual(st.msgType, "sticker"); assert.strictEqual(st.isSelf, true);
  assert.deepStrictEqual(st.uidFrom, { present: false, len: 0 }); assert.strictEqual(st.uidHash, "");
});
