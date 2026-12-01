"use strict";
/* BRIDGELOG 30/11: one `bridge gather` line when a batch closes; no text, no phone, no chat id. */
const test = require("node:test");
const assert = require("node:assert");
const path = require("node:path");
const { Batcher } = require(path.join(__dirname, "batch.js"));

function run(steps, tickAfter) {
  let t = 1000; const b = new Batcher({ now: () => t });
  const lines = []; const log = console.log; console.log = (m) => lines.push(String(m));
  try {
    for (const [dt, kind, body, id] of steps) {
      t += dt;
      b.onEvent({ sender: "84905123456", kind, body, photo_id: id, msg_id: id });
    }
    t += tickAfter; b.tick();
  } finally { console.log = log; }
  return lines.filter((l) => l.startsWith("bridge gather"));
}

test("BRIDGELOG quick_close line has all fields and no content", () => {
  const g = run([[0, "text", "Cho thue 2PN Son Tra 15tr/thang", "m1"], [2.5, "image", "", "p1"], [4, "image", "", "p2"]], 9);
  assert.strictEqual(g.length, 1, g.join("|"));
  assert.match(g[0], /^bridge gather channel=zalo chat=[0-9a-f]{6} texts=1 photos=2 has_price=1 photo_after_text=1 reason=quick_close first_last_ms=6500 last_close_ms=9000 gaps_ms=2500,4000$/);
  assert.ok(!g[0].includes("84905123456") && !g[0].includes("Son Tra"));
});

test("BRIDGELOG gaps capped at 20, reason silence", () => {
  const steps = []; for (let i = 0; i < 30; i++) steps.push([1, "image", "", `p${i}`]);
  const g = run(steps, 16);
  assert.ok(g[0].includes(" reason=silence ") && g[0].includes(" photos=30 "));
  assert.strictEqual(g[0].split("gaps_ms=")[1].split(",").length, 20);
});
