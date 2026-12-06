"use strict";
/* BRIDGEKEEP 06/12: one log line per message in/out, to measure silent gaps later
 * (e.g. while the bridge is stopped by a deploy). Same shape as whatsapp_bridge/bridge.py msgio_line:
 *   msgio <UTC time> ch=zalo dir=in|out kind=<type> id=<last 8 chars of the message id>
 * (+ lag=<s> on incoming messages when Zalo gives the send time).
 * Never the message text, never a user id or phone number. */

function msgioLine(dir, kind, msgId, now, sentAtMs) {
  const t = new Date(now === undefined ? Date.now() : now).toISOString().replace(/\.\d{3}Z$/, "Z");
  const mid = msgId === undefined || msgId === null ? "" : String(msgId);
  const short = mid ? mid.slice(-8) : "-";
  const k = String(kind || "").toLowerCase().replace(/[^a-z_]/g, "").slice(0, 16) || "-";
  const nowMs = now === undefined ? Date.now() : now;
  const sent = Number(sentAtMs);
  // lag = seconds between Zalo's send time (data.ts) and arrival here: a large lag means Zalo delivered it late
  const lag = Number.isFinite(sent) && sent > 0 ? ` lag=${Math.max(0, Math.round((nowMs - sent) / 1000))}` : "";
  return `msgio ${t} ch=zalo dir=${dir} kind=${k} id=${short}${lag}`;
}

function logMsgio(dir, kind, msgId, log = console.log, sentAtMs) {
  try { log(msgioLine(dir, kind, msgId, undefined, sentAtMs)); } catch { /* logging must never break the message flow */ }
}

module.exports = { msgioLine, logMsgio };
