"use strict";
/* Driver for tests/test_bridges_draft_23_11.py: runs the real Zalo bridge
 * core (core.js + batch.js) with the real Python IO (pyio.js -> db_cli.py /
 * save_cli.py -> bridge_save.py) against BOT_DB_PATH. Only the Zalo network
 * side is faked: messages arrive as calls, photo "URLs" are local files.
 *
 * Usage: node bridge_zalo_driver.js <zalo_id> <pairing_code> <listing text> <photo>...
 * Prints one JSON line: {sent:[...], tgSent:[...]}.
 */
const fs = require("node:fs");
const path = require("node:path");
const { createCore } = require(path.join(__dirname, "..", "zalo_bridge", "core.js"));
const { dbCall, saveDeps } = require(path.join(__dirname, "..", "zalo_bridge", "pyio.js"));

const [zaloId, code, text, ...photos] = process.argv.slice(2);
let clock = 2_000_000;
let state = null;
const sent = [];
const tgSent = [];

const core = createCore({
  now: () => clock,
  send: async (z, body, quote) => { sent.push({ z, body, quoted: !!quote }); },
  download: async (url) => fs.readFileSync(url),
  dbCall,
  ...saveDeps,
  tgSend: (tg, body) => tgSent.push({ tg, body }),
  loadState: () => state,
  storeState: (obj) => { state = obj; },
});

const quote = { content: text, msgType: "chat.text", msgId: "z1", cliMsgId: "c1",
                uidFrom: zaloId, ts: 1, ttl: 0, propertyExt: {} };

(async () => {
  await core.handleMessage(zaloId, { sender: zaloId, kind: "text", body: code, msg_id: "z0" }, {});
  await core.handleMessage(zaloId, { sender: zaloId, kind: "text", body: text, msg_id: "z1" },
                           { quoteData: quote });
  photos.forEach((p, i) => core.notePhotoUrl(`ph${i}`, p));
  for (let i = 0; i < photos.length; i++) {
    await core.handleMessage(zaloId, { sender: zaloId, kind: "image", photo_id: `ph${i}`,
                                       msg_id: `zp${i}` }, {});
  }
  clock += 16;                // 15 s of silence closes the batch
  await core.tick();
  console.log(JSON.stringify({ sent, tgSent }));
})().catch((e) => { console.error("ERR", e); process.exit(1); });
