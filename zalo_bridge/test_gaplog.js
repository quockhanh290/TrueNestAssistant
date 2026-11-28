"use strict";
/* GAPLOG 28/11: one gather event line per photo/text event; no text, no phone number. */
const test = require("node:test");
const assert = require("node:assert");
const path = require("node:path");
const { Batcher } = require(path.join(__dirname, "batch.js"));

test("GAPLOG photo then price text: gap, photos_so_far, has_price", () => {
  let t = 1000; const b = new Batcher({ now: () => t });
  const lines = []; const log = console.log; console.log = (m) => lines.push(String(m));
  try {
    b.onEvent({ sender: "84905123456", kind: "image", photo_id: "p1", msg_id: "m1" });
    t += 2.5;
    b.onEvent({ sender: "84905123456", kind: "text", body: "Cho thuê 2PN Sơn Trà 15tr/tháng", msg_id: "m2" });
  } finally { console.log = log; }
  const g = lines.filter((l) => l.startsWith("gather event"));
  assert.strictEqual(g.length, 2, lines.join("|"));
  assert.strictEqual(g[0], "gather event batch=1 kind=photo t_ms=1000000 gap_ms=0 photos_so_far=1 has_price=0");
  assert.strictEqual(g[1], "gather event batch=1 kind=text t_ms=1002500 gap_ms=2500 photos_so_far=1 has_price=1");
  assert.ok(!g.join("").includes("84905123456") && !g.join("").includes("Sơn Trà"));
});

test("GAPLOG duplicate and reaction events are not logged", () => {
  const b = new Batcher({ now: () => 5 });
  const lines = []; const log = console.log; console.log = (m) => lines.push(String(m));
  try {
    b.onEvent({ sender: "z", kind: "image", photo_id: "p1", msg_id: "m1" });
    b.onEvent({ sender: "z", kind: "image", photo_id: "p1", msg_id: "m1" });
    b.onEvent({ sender: "z", kind: "reaction", msg_id: "m9" });
  } finally { console.log = log; }
  assert.strictEqual(lines.filter((l) => l.startsWith("gather event")).length, 1);
});
