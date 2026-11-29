"use strict";
/* ZALOGROUP probe (measure only). With ZALO_GROUP_PROBE=1 the bridge writes ONE JSON log line per
 * group message and stops: no forward to the bot, no send, no reaction, no seen-mark, no other API
 * call. The line holds structure only: ids' presence/length, key NAMES of msg.data, counts.
 * Never text, names, phone numbers or URLs. Off by default (old behavior: group messages dropped). */

const crypto = require("node:crypto");

// uidHash lets the summary script match a sender to a linked Zalo id without the id in the log.
function uidHash(uid) {
  return crypto.createHash("sha256").update(String(uid)).digest("hex").slice(0, 16);
}

function enabled(env) {
  return String((env || process.env).ZALO_GROUP_PROBE || "") === "1";
}

function kindOf(data) {
  const content = data.content;
  const mt = String(data.msgType || "");
  const atts = Array.isArray(data.attachments) ? data.attachments : [];
  if (typeof content === "string") return "text";
  if (atts.length > 1) return "album";
  if (/photo|image/i.test(mt) || atts.some((a) => /photo|image/i.test(String((a && a.type) || "")))) return "image";
  if (/sticker/i.test(mt)) return "sticker";
  if (/video/i.test(mt)) return "video";
  if (/file/i.test(mt)) return "file";
  if (content && typeof content === "object") return "object";
  return "other";
}

function probeRecord(msg, now) {
  const data = (msg && msg.data) || {};
  const uid = data.uidFrom;
  const has = uid !== undefined && uid !== null && String(uid) !== "";
  const atts = Array.isArray(data.attachments) ? data.attachments : [];
  const kind = kindOf(data);
  const photos = kind === "album" ? atts.length : kind === "image" ? Math.max(atts.length, 1) : 0;
  return {
    kind: "zalo_group_probe",
    threadId: String((msg && msg.threadId) || ""),
    uidFrom: { present: has, len: has ? String(uid).length : 0 },
    uidHash: has ? uidHash(uid) : "",
    msgType: kind,
    dataKeys: Object.keys(data).sort(),
    textLen: typeof data.content === "string" ? data.content.length : 0,
    photoCount: photos,
    isSelf: !!(msg && msg.isSelf),
    at: new Date(now === undefined ? Date.now() : now).toISOString(),
  };
}

function logGroupProbe(msg, log, now) {
  (log || console.log)(JSON.stringify(probeRecord(msg, now)));
}

module.exports = { enabled, uidHash, probeRecord, logGroupProbe, kindOf };
