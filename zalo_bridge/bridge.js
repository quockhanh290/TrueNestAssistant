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
 * Run: node bridge.js (uses saved credentials, or pairs through the ops bot)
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

// ---- config ----
const ROOT = path.resolve(__dirname, "..");
const DATA = process.env.ZALO_BRIDGE_DATA || path.join(__dirname, "data");
const CRED_PATH = path.join(DATA, "zalo-credentials.json");
const STATE_PATH = path.join(DATA, "bridge-state.json");
const TOKEN_TXT = path.join(ROOT, "token.txt");

fs.mkdirSync(DATA, { recursive: true, mode: 0o700 });

function readBotToken() {
  try {
    return fs.readFileSync(TOKEN_TXT, "utf8").trim().split(/\s+/)[0];
  } catch {
    return "";
  }
}
// The token is only used to SEND pairing notices (never polled here).
const BOT_TOKEN = readBotToken() || process.env.TELEGRAM_BOT_TOKEN || process.env.BOT_TOKEN || "";
const OPS_BOT_TOKEN = process.env.OPS_BOT_TOKEN || "";
const ADMIN_ID = process.env.ADMIN_TELEGRAM_ID || "";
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

function opsSendPhoto(chatId, png, caption) {
  const boundary = `----TrueNest${Date.now().toString(16)}`;
  const before = Buffer.from(
    `--${boundary}\r\nContent-Disposition: form-data; name="chat_id"\r\n\r\n${chatId}\r\n` +
    `--${boundary}\r\nContent-Disposition: form-data; name="caption"\r\n\r\n${caption}\r\n` +
    `--${boundary}\r\nContent-Disposition: form-data; name="photo"; filename="qr.png"\r\n` +
    "Content-Type: image/png\r\n\r\n",
  );
  const after = Buffer.from(`\r\n--${boundary}--\r\n`);
  return telegramRequest(
    OPS_BOT_TOKEN,
    "sendPhoto",
    Buffer.concat([before, Buffer.from(png), after]),
    `multipart/form-data; boundary=${boundary}`,
  );
}

function opsDeleteMessage(chatId, messageId) {
  const body = Buffer.from(JSON.stringify({ chat_id: chatId, message_id: messageId }));
  return telegramRequest(OPS_BOT_TOKEN, "deleteMessage", body, "application/json");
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

function normalize(api, core, msg) {
  if (msg.isSelf) return;
  if (msg.type !== ThreadType.User) return;      // 1:1 DM only
  const data = msg.data || {};
  const sender = String(data.uidFrom || msg.threadId || "");
  if (!sender) return;
  const raw = { quoteData: quoteDataOf(data), name: data.senderName || "" };
  const msgId = String(data.msgId || "");

  const content = data.content;
  if (typeof content === "string") {
    core.handleMessage(sender, { sender, kind: "text", body: content, msg_id: msgId }, raw)
      .catch((e) => console.error("handleMessage:", e.message));
    return;
  }
  // photo/video/file messages: content is an object with an href
  const atts = Array.isArray(data.attachments) && data.attachments.length
    ? data.attachments : null;
  const items = atts || (content && typeof content === "object" ? [content] : []);
  if (!items.length) {
    core.handleMessage(sender, { sender, kind: "sticker", msg_id: msgId }, raw)
      .catch(() => {});
    return;
  }
  items.forEach((att, i) => {
    const url = att.href || att.hdUrl || att.hd_url || "";
    const typeStr = String(att.type || data.msgType || "");
    let kind = "document";
    if (/photo|image/i.test(typeStr) || (!atts && /photo|image/i.test(String(data.msgType || "")))) kind = "image";
    else if (/video/i.test(typeStr)) kind = "video";
    const pid = String(att.msgId || att.id || (items.length > 1 ? `${msgId}:${i}` : msgId));
    if (kind === "image" && url) core.notePhotoUrl(pid, url);
    core.handleMessage(sender,
      { sender, kind, photo_id: pid, msg_id: items.length > 1 ? `${msgId}:${i}` : msgId },
      raw).catch((e) => console.error("handleMessage:", e.message));
  });
}

async function main() {
  const zalo = new Zalo();

  let api;
  if (!fs.existsSync(CRED_PATH)) {
    const result = await pair({
      adminId: ADMIN_ID,
      loginQR: async (onQr) => {
        let qrWork = Promise.resolve();
        const pairedApi = await zalo.loginQR({}, (event, data) => {
          if (event === LoginQRCallbackEventType.QR_GENERATED && data?.qrCode) {
            const encoded = data.qrCode.split(",")[1] || data.qrCode;
            qrWork = qrWork.then(() => onQr(Buffer.from(encoded, "base64")));
            return qrWork;
          }
          return undefined;
        });
        await qrWork;
        return pairedApi;
      },
      sendPhoto: OPS_BOT_TOKEN ? opsSendPhoto : null,
      deleteMessage: opsDeleteMessage,
      saveCredentials: async (pairedApi) => {
        fs.writeFileSync(CRED_PATH, JSON.stringify(pairedApi.getContext?.() || {}), { mode: 0o600 });
        fs.chmodSync(CRED_PATH, 0o600);
      },
      log: console.log,
      setTimer: setTimeout,
    });
    if (!result.ok) {
      console.log(`Zalo pairing stopped: ${result.reason}`);
      process.exit(0);
    }
    api = result.api;
  } else {
    try {
      const creds = JSON.parse(fs.readFileSync(CRED_PATH, "utf8"));
      api = await zalo.login(creds);
    }
    catch {
      if (OPS_BOT_TOKEN && ADMIN_ID) {
        await sendText(
          OPS_BOT_TOKEN,
          ADMIN_ID,
          "Cầu Zalo mất phiên đăng nhập. Xoá tệp phiên rồi khởi động lại dịch vụ để quét QR mới.",
        ).catch(() => {});
      }
      process.exit(1);
    }
  }

  const sendQueue = createSendQueue({ minGapMs: 2000, perMinute: 20 });
  const core = createCore({
    send: async (zaloId, text, quote) => {
      const payload = quote ? { msg: text, quote } : { msg: text };
      await sendQueue.enqueue(() => api.sendMessage(payload, zaloId, ThreadType.User));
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
  setInterval(() => core.tick().catch((e) => console.error("tick:", e.message)), 1000);
  api.listener.start();
  console.log("Zalo bridge v2 listening (1:1 DMs only, posts handed to the Telegram bot).");
}

main().catch((e) => {
  console.error("fatal: Zalo bridge stopped");
  process.exit(1);
});
