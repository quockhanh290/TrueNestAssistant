/* TrueNest Zalo intake bridge v2.
 *
 * A dedicated Zalo personal account (NEVER Khanh's main account)
 * receives listing forwards via 1:1 DM. v2 (spec: BRIDGE_V2.md):
 * messages are grouped by the batching engine (batch.js, port of the
 * Python engine); each closed batch is handed to the broker bot through
 * save_cli.py -> bridge_save.forward_to_bot, and the bot reads it exactly
 * like a post forwarded in Telegram. The listing reaches the inventory only
 * when the broker taps save on the bot's card (Khanh 23/11). State persists in
 * <data>/bridge-state.json so open batches survive restarts.
 *
 * Run: node bridge.js (uses saved credentials, or waits for the admin page to start QR pairing)
 *
 * Env:
 *   BOT_DB_PATH        (optional, sqlite db path)
 *   ZALO_BRIDGE_DATA   (optional, dir for credentials+state; default ./data)
 */

const fs = require("node:fs");
const os = require("node:os");
const path = require("node:path");
const https = require("node:https");
const { Zalo, ThreadType, LoginQRCallbackEventType } = require("zca-js");
const { createCore } = require("./core.js");
const { dbCall, saveDeps } = require("./pyio.js");
const { createSendQueue } = require("./throttle.js");
const { pair } = require("./pairing.js");
const { bridgeKey, createQrState, createQrServer } = require("./qrserver.js");
const { loginWithQr } = require("./qrlogin.js");
const { backoffMs, loginSaved, watchListener } = require("./session.js");
const { createStatus } = require("./status.js");
const groupProbe = require("./groupprobe.js");
const { logMsgio } = require("./msgio.js");

// ---- config ----
const ROOT = path.resolve(__dirname, "..");
const DATA = process.env.ZALO_BRIDGE_DATA || path.join(__dirname, "data");
const CRED_PATH = path.join(DATA, "zalo-credentials.json");
const STATE_PATH = path.join(DATA, "bridge-state.json");
const TOKEN_TXT = path.join(ROOT, "token.txt");

fs.mkdirSync(DATA, { recursive: true, mode: 0o700 });
const status = createStatus({ path: path.join(DATA, "status.json"), now: Date.now, fs });
setInterval(() => status.beat(), 30000);

function readBotToken() {
  try {
    return fs.readFileSync(TOKEN_TXT, "utf8").trim().split(/\s+/)[0];
  } catch {
    return "";
  }
}
// The token is only used to SEND pairing notices (never polled here).
const BOT_TOKEN = readBotToken() || process.env.TELEGRAM_BOT_TOKEN || process.env.BOT_TOKEN || "";
const ADMIN_ID = process.env.ADMIN_TELEGRAM_ID || "";
const QR_PORT = Number(process.env.ZALO_BRIDGE_PORT) || 8797;
if (!BOT_TOKEN) {
  console.error("token.txt missing - cannot notify Telegram. Exiting.");
  process.exit(1);
}

// ---- telegram notify ----
function telegramRequest(token, method, body, contentType) {
  return new Promise((resolve, reject) => {
    const req = https.request(
      { hostname: "api.telegram.org", path: `/bot${token}/${method}`, method: "POST",
        headers: { "Content-Type": contentType, "Content-Length": body.length } },
      (res) => {
        const chunks = [];
        res.on("data", (chunk) => chunks.push(chunk));
        res.on("end", () => {
          try {
            const result = JSON.parse(Buffer.concat(chunks).toString("utf8"));
            if (!result.ok) return reject(new Error("Telegram request failed"));
            resolve(result.result);
          } catch { reject(new Error("Telegram response invalid")); }
        });
      });
    req.on("error", () => reject(new Error("Telegram request failed")));
    req.end(body);
  });
}

function sendText(token, chatId, text) {
  const body = Buffer.from(JSON.stringify({ chat_id: chatId, text }));
  return telegramRequest(token, "sendMessage", body, "application/json");
}

function tgSend(chatId, text) {
  void sendText(BOT_TOKEN, chatId, text).catch(() => {});
}

// ---- state persistence (atomic) ----
function loadState() {
  try { return JSON.parse(fs.readFileSync(STATE_PATH, "utf8")); }
  catch { return null; }
}
function storeState(obj) {
  const tmp = STATE_PATH + ".tmp";
  fs.writeFileSync(tmp, JSON.stringify(obj), { mode: 0o600 });
  fs.renameSync(tmp, STATE_PATH);
}

// ---- zca message -> normalized engine event ----
function quoteDataOf(data) {
  if (!data || data.msgId === undefined) return null;
  return {
    content: typeof data.content === "string" ? data.content : "",
    msgType: data.msgType, propertyExt: data.propertyExt,
    uidFrom: data.uidFrom, msgId: data.msgId, cliMsgId: data.cliMsgId,
    ts: data.ts, ttl: data.ttl,
  };
}

// SILENCE A6: a failed handleMessage used to be only console.error (or nothing); the broker now hears about it.
function handleFailed(core, sender, e) {
  console.error("handleMessage:", e && e.message);
  Promise.resolve(core.reportTrouble && core.reportTrouble(sender)).catch(() => {});
}

function normalize(api, core, msg) {
  // ZALOGROUP probe (off by default): one structure-only log line per group message, then stop.
  if (msg.type === ThreadType.Group && groupProbe.enabled()) { groupProbe.logGroupProbe(msg); return; }
  if (msg.isSelf) return;
  logMsgio("in", msg.type === ThreadType.Group ? "group"
    : (typeof (msg.data && msg.data.content) === "string" ? "text" : String((msg.data && msg.data.msgType) || "media")),
  msg.data && msg.data.msgId, console.log, msg.data && msg.data.ts);
  if (msg.type === ThreadType.Group) {           // SILENCE3: never answer in the group; tell the sender privately
    const gsender = String((msg.data && msg.data.uidFrom) || "");
    if (gsender) Promise.resolve(core.handleGroupMessage(gsender)).catch(() => {});
    return;
  }
  if (msg.type !== ThreadType.User) return;      // 1:1 DM only
  const data = msg.data || {};
  const sender = String(data.uidFrom || msg.threadId || "");
  if (!sender) return;
  const raw = { quoteData: quoteDataOf(data), name: data.senderName || "" };
  // BRIDGEREPLY: ids of the message the broker quoted (never logged)
  const q = data.quote;
  if (q && typeof q === "object") {
    raw.replyTo = [q.globalMsgId, q.cliMsgId]
      .filter((v) => v !== undefined && v !== null && String(v) !== "").map(String);
  }
  const msgId = String(data.msgId || "");

  const content = data.content;
  if (typeof content === "string") {
    core.handleMessage(sender, { sender, kind: "text", body: content, msg_id: msgId }, raw)
      .catch((e) => handleFailed(core, sender, e));
    return;
  }
  // photo/video/file messages: content is an object with an href
  const atts = Array.isArray(data.attachments) && data.attachments.length
    ? data.attachments : null;
  const items = atts || (content && typeof content === "object" ? [content] : []);
  if (!items.length) {
    core.handleMessage(sender, { sender, kind: "sticker", msg_id: msgId }, raw)
      .catch((e) => handleFailed(core, sender, e));
    return;
  }
  const capSource = (content && typeof content === "object" ? content : null) || items[0] || {};
  const caption = String(capSource.title || capSource.description
    || (items[0] && (items[0].title || items[0].description)) || "").trim();
  let captionTaken = false;
  items.forEach((att, i) => {
    const url = att.href || att.hdUrl || att.hd_url || "";
    const typeStr = String(att.type || data.msgType || "");
    let kind = "document";
    if (/photo|image/i.test(typeStr) || (!atts && /photo|image/i.test(String(data.msgType || "")))) kind = "image";
    else if (/video/i.test(typeStr)) kind = "video";
    const pid = String(att.msgId || att.id || (items.length > 1 ? `${msgId}:${i}` : msgId));
    if (kind === "image" && url) core.notePhotoUrl(pid, url);
    const ev = { sender, kind, photo_id: pid, msg_id: items.length > 1 ? `${msgId}:${i}` : msgId };
    // BRIDGEFIX3: the text a broker typed under a photo (zca-js TAttachmentContent title /
    // description) rides on the FIRST image event only; log its length, never the text.
    if (kind === "image" && !captionTaken && caption) {
      ev.caption = caption;
      captionTaken = true;
      console.log(`bridge caption len=${caption.length}`);
    }
    core.handleMessage(sender, ev, raw).catch((e) => handleFailed(core, sender, e));
  });
}

let tickTimer = null;

function startListening(api, onDead) {
  const sendQueue = createSendQueue({ minGapMs: 2000, perMinute: 20 });
  const core = createCore({
    send: async (zaloId, text, quote, styles) => {
      const payload = { msg: text };
      if (quote) payload.quote = quote;
      if (styles) payload.styles = styles;
      const res = await sendQueue.enqueue(() => api.sendMessage(payload, zaloId, ThreadType.User));
      logMsgio("out", "text", res && res.message ? res.message.msgId : "");
      return res;
    },
    download: async (url) => {
      try {
        const res = await fetch(url);
        if (!res.ok) return null;
        return Buffer.from(await res.arrayBuffer());
      } catch { return null; }
    },
    dbCall,
    tgSend,
    loadState,
    storeState,
    ...saveDeps,
  });

  api.listener.on("message", (msg) => normalize(api, core, msg));
  // message recall (undo) — supported by zca-js listener; harmless if absent
  if (typeof api.listener.on === "function") {
    api.listener.on("undo", (msg) => {
      const data = msg?.data || {};
      const sender = String(data.uidFrom || msg?.threadId || "");
      const target = String(data.msgId || "");
      if (sender && target) {
        core.handleUndo(sender, target).catch((e) => console.error("undo:", e.message));
      }
    });
  }
  if (tickTimer) clearInterval(tickTimer);
  tickTimer = setInterval(() => core.tick().catch((e) => console.error("tick:", e.message)), 1000);
  watchListener(api, {
    log: console.log,
    onState: (state, code, tag) => status.set(state, { code, tag }),
    setTimer: setTimeout,
    now: Date.now,
    // ZALOKICK: a kicked / lost / verify session stops the listener; the bridge then waits for a QR like a
    // fresh start (Quản trị › Cầu Zalo POST /zalo/pair is accepted again) without restarting the service.
    onDead: () => { if (tickTimer) { clearInterval(tickTimer); tickTimer = null; } if (onDead) onDead(); },
  });
  console.log("Zalo bridge v2 listening (1:1 DMs only, posts handed to the Telegram bot).");
}

async function main() {
  const zalo = new Zalo();
  const qrState = createQrState({});
  qrState.setStatus("unpaired");

  // Admin page (Quản trị › Cầu Zalo) starts pairing; the QR lives only in qrState (memory).
  async function startPairing() {
    let pairingCredentials = null;
    const result = await pair({
      adminId: "admin-page",
      loginQR: async (onQr) => {
        const { api, creds } = await loginWithQr(zalo, LoginQRCallbackEventType, onQr);
        pairingCredentials = creds;
        return api;
      },
      sendPhoto: async (_chat, png) => ({ message_id: qrState.show(png) }),
      deleteMessage: async (_chat, id) => { qrState.hide(id); },
      saveCredentials: async () => {
        fs.writeFileSync(CRED_PATH, JSON.stringify(pairingCredentials), { mode: 0o600 });
        fs.chmodSync(CRED_PATH, 0o600);
      },
      log: console.log,
      setTimer: setTimeout,
    });
    if (!result.ok) {
      console.log(`Zalo pairing stopped: ${result.reason}`);
      qrState.setStatus("failed");
      status.set("unpaired");
      return;
    }
    qrState.setStatus("paired");
    startListening(result.api, () => qrState.setStatus("unpaired"));
  }

  const qrServer = createQrServer({
    state: qrState,
    key: bridgeKey(BOT_TOKEN),
    startPairing,
    log: console.log,
  });
  await qrServer.listen(QR_PORT);

  if (!fs.existsSync(CRED_PATH)) {
    status.set("unpaired");
  } else {
    let attempt = 0;
    while (fs.existsSync(CRED_PATH)) {
      if (qrState.snapshot().status === "paired") break;
      const result = await loginSaved(zalo, CRED_PATH, { fs, now: Date.now });
      if (qrState.snapshot().status === "paired") break;
      if (result.api) {
        qrState.setStatus("paired");
        startListening(result.api, () => qrState.setStatus("unpaired"));
        break;
      }
      if (result.status === "rejected") {
        qrState.setStatus("unpaired");
        if (result.verify) status.set("verify", { tag: result.tag });
        else status.set("lost", { tag: result.tag });
        break;
      }

      status.set("retrying", { tag: result.tag });
      const delay = backoffMs(attempt);
      console.log(`zalo saved login failed ${result.tag}, retry in ${delay / 1000}s`);
      attempt += 1;
      await new Promise((resolve) => setTimeout(resolve, delay));
      if (qrState.snapshot().status === "paired") break;
    }
  }
}

main().catch((e) => {
  console.error("fatal: Zalo bridge stopped");
  process.exit(1);
});
