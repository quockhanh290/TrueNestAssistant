"use strict";
/* Zalo bridge v2 core — testable brain, wired to zca-js by bridge.js.
 *
 * Khanh 23/11: the bridge is only a new SOURCE of forwarded posts. A closed
 * batch is handed to the broker bot (save_cli.py forward -> bridge_save.
 * forward_to_bot); the bot reads it exactly like a post forwarded in
 * Telegram (AI/parser, duplicate question, multi-unit split, summary card)
 * and the listing reaches the inventory only when the broker taps save
 * there. So the bridge asks nothing and undoes nothing: late photos, merge
 * and delete are all decided in Telegram. Every bridge message quotes the
 * broker's anchor message.
 *
 * deps = {
 *   send(zaloId, text, quote|null) -> Promise,
 *   download(url) -> Promise<Buffer|null>,
 *   dbCall(...args) -> object            (pairing link lookup/unlink),
 *   forwardPost({tgId, text, photoBuffers}) -> Promise<result|null>,
 *   tgSend(tgId, text),
 *   loadState() -> object|null, storeState(obj),
 *   now() -> seconds,
 * }
 */
const { Batcher, batchToDict, batchFromDict, isPairingCode, isSocialGreeting } = require("./batch.js");
const { offTopicText, shortChatText, OFFTOPIC_INTERVAL, HELP_START, DEFAULT_PRONOUN } = require("./offtopic.js");

const OUTBOX_BACKOFF = [60, 300, 900];
const RATE_LIMIT = 20;
const GUIDE_INTERVAL = 3600;
const ACK_TEXT = "⏳ Em đã nhận, đang đọc tin…";
// BRIDGEFIX3: one fixed sentence when a short answer finds no live session (Telegram holds the question).
const EXPIRED_ANSWER_TEXT = "Câu hỏi này đã hết hạn trả lời ở đây. Anh/chị mở bot TrueNest trên Telegram để trả lời, hoặc gửi lại bài vào đây nhé.";

// SILENCE A4/A5/A6 (Khanh 01/12): the bridge never drops a message without telling the broker.
const RATE_NOTICE_TEXT = "Anh/chị gửi nhanh quá, em chưa nhận được các tin vừa rồi ạ. Anh/chị chờ 1 phút rồi gửi lại những tin đó giúp em nhé.";
const ANSWER_FAILED_TEXT = "Em chưa nhận được câu trả lời, anh/chị gửi lại hoặc mở Telegram giúp em.";
const TROUBLE_TEXT = "Em gặp trục trặc, anh/chị gửi lại giúp em.";
// SILENCE3 (Khanh 02/12): a broker's message in a Zalo group (the bridge reads 1:1 only) is answered
// privately once a day; a bot that is down (stale heartbeat) is told once per outage.
const GROUP_TEXT = "Em chưa đọc được tin trong nhóm Zalo. Anh/chị gửi riêng bài cho em ở đây giúp em nhé.";
const BUSY_TEXT = "Em đang bận một chút, tin của anh/chị em đã nhận và sẽ xử lý ngay khi em quay lại.";
const HEARTBEAT_CACHE_S = 10;

const GUIDE_TEXT =
  "Chào anh/chị 👋 Em là Daisy, trợ lý TrueNest.\n\n" +
  "Để liên kết: mở bot TrueNest trên Telegram, gửi /linkzalo để lấy mã, " +
  "rồi gửi mã đó vào đây.\n\n" +
  "Sau khi liên kết, anh/chị chuyển tiếp tin vào đây, em chuyển sang bot " +
  "Telegram; anh/chị trả lời em ở đó và bấm lưu thì tin mới vào kho.";

function summaryOf(b) {
  const p = b.parsed;
  const bits = [];
  if (p.bedrooms) bits.push(`${p.bedrooms}PN`);
  if (p.district) bits.push(p.district);
  if (p.price_vnd) {
    bits.push(p.price_vnd >= 1_000_000
      ? `${Math.round((p.price_vnd / 1e6) * 100) / 100}tr`
      : `${p.price_vnd}đ`);
  }
  let head = bits.length ? bits.join(" ") : "Tin mới";
  if (!b.texts.length && b.photos.length) head = `${b.photos.length} ảnh (chưa có nội dung)`;
  let tail = b.photos.length && b.texts.length ? ` + ${b.photos.length} ảnh` : "";
  if (b.others.length) tail += ` (bỏ qua ${b.others.length} file/video — em chỉ nhận ảnh)`;
  return head + tail;
}

function createCore(deps) {
  const now = deps.now || (() => Date.now() / 1000);
  const qc = parseFloat(process.env.BRIDGE_QUICK_CLOSE);
  const batchOpts = { now, ...(Number.isFinite(qc) ? { quickClose: qc } : {}) };
  let state = deps.loadState() || {};
  const engines = new Map();
  for (const [s, snap] of Object.entries(state.engines || {})) {
    engines.set(s, Batcher.restore(snap, batchOpts));
  }
  const S = {
    photoUrls: state.photoUrls || {},          // photoId -> url
    anchors: state.anchors || {},              // "sender:batchId" -> quote
    acks: state.acks || {},                    // "sender:batchId" -> already attempted
    // [{sender, type, tgId, batch, attempts, nextAt}]; rows of the old save/append flow are dropped
    outbox: (state.outbox || []).filter((r) => r.type === "forward"),
    guideSent: state.guideSent || {},          // sender -> ts
    offtopicAt: state.offtopicAt || {},        // sender -> ts of the last off-topic answer
    shortAt: state.shortAt || {},              // sender -> ts of the last unclassified-short answer
    groupToldDay: state.groupToldDay || {},    // sender -> day number of the last "group" notice (SILENCE3)
    busyTold: state.busyTold || {},            // sender -> stale heartbeat value of the outage already told
  };
  const linkCache = new Map();                 // zaloId -> telegramId
  const rate = new Map();                      // zaloId -> [ts]
  const rateNotice = {};                       // zaloId -> ts of the last "slow down" / "trouble" notice (not persisted)

  function persist() {
    const snaps = {};
    for (const [s, e] of engines.entries()) snaps[s] = e.snapshot();
    deps.storeState({ engines: snaps, ...S });
  }

  function engine(sender) {
    let e = engines.get(sender);
    if (!e) { e = new Batcher(batchOpts); engines.set(sender, e); }
    return e;
  }

  function lookup(sender) {
    if (linkCache.has(sender)) return linkCache.get(sender);
    const r = deps.dbCall("lookup", sender);
    const tg = r && r.ok ? r.telegram_id : null;
    if (tg) linkCache.set(sender, tg);
    return tg;
  }

  function pronoun(tgId) {
    if (!tgId) return DEFAULT_PRONOUN;
    const r = deps.dbCall("pronoun", String(tgId));
    return r && r.ok && r.pronoun ? r.pronoun : DEFAULT_PRONOUN;
  }

  function quoteFor(sender, batch) {
    return S.anchors[`${sender}:${batch.batch_id}`] || null;
  }

  function noteAnchor(sender, batch, quoteData) {
    const key = `${sender}:${batch.batch_id}`;
    if (quoteData && !S.anchors[key]) S.anchors[key] = quoteData;
  }

  function logGatherEnd(b) {
    const waited = Math.max(0, Math.round((now() - b.started_at) * 1000));
    console.log(`bridge gather end batch=${b.batch_id} reason=${b.reason} photos=${b.photos.length} waited_ms=${waited}`);
  }

  async function downloadPhotos(b) {
    const buffers = [];
    let failed = 0;
    for (let i = 0; i < b.photos.length; i++) {
      const startedAt = now();
      let buf = null;
      try {
        const url = S.photoUrls[b.photos[i]];
        buf = url ? await deps.download(url) : null;
      } catch { buf = null; }
      const elapsed = Math.max(0, Math.round((now() - startedAt) * 1000));
      console.log(`bridge photo ${i + 1}/${b.photos.length} ms=${elapsed} ok=${buf ? 1 : 0}`);
      if (buf) buffers.push(buf); else failed += 1;
    }
    return { buffers, failed };
  }

  /* Hand one closed batch to the bot. true = fully handled. */
  async function doForward(sender, tgId, b, outboxRow = null) {
    const { buffers, failed } = await downloadPhotos(b);
    let result = null;
    try {
      const anchor = quoteFor(sender, b);
      result = await deps.forwardPost({ tgId, text: b.forward_text, photoBuffers: buffers,
        srcRef: anchor ? JSON.stringify(anchor) : null });
    } catch { result = null; }

    if (result && result.ok) {
      if (outboxRow) S.outbox = S.outbox.filter((r) => r !== outboxRow);
      const bad = (result.photos_failed || 0) + failed;
      if (bad) await deps.send(sender,
        `⚠️ ${bad} ảnh không tải được, anh/chị gửi lại giúp em nhé.`, quoteFor(sender, b));
      delete S.anchors[`${sender}:${b.batch_id}`];
      delete S.acks[`${sender}:${b.batch_id}`];
      persist();
      return true;
    }
    if (result && (result.error === "empty" || result.error === "no_broker")) {
      if (outboxRow) S.outbox = S.outbox.filter((r) => r !== outboxRow);
      await deps.send(sender,
        "⚠️ Đợt này không có chữ hay ảnh nào chuyển được ạ. Anh/chị gửi lại giúp em nhé.",
        quoteFor(sender, b));
      delete S.anchors[`${sender}:${b.batch_id}`];
      delete S.acks[`${sender}:${b.batch_id}`];
      persist();
      return true;
    }
    if (!outboxRow) {
      S.outbox.push({ sender, type: "forward", tgId, batch: batchToDict(b),
                      attempts: 0, nextAt: now() + OUTBOX_BACKOFF[0] });
      await deps.send(sender,
        "⏳ Chuyển tin đang gặp trục trặc, em sẽ tự thử lại và báo anh/chị ngay khi xong.",
        quoteFor(sender, b));
    }
    persist();
    return false;
  }

  async function handleActions(sender, tgId, actions) {
    for (const act of actions) {
      const [kind, x] = act;
      if (kind === "flush" || kind === "merge_into") {
        logGatherEnd(x);
        await doForward(sender, tgId, x);
      } else if (kind === "ask_supplement") {
        logGatherEnd(x);
        // Late photos: the bot's own intake decides where they belong.
        engine(sender).resolveSupplement(sender, false);
        await doForward(sender, tgId, x);
      } else if (kind === "immediate") {
        const ev = x;
        if (ev.kind === "keyword" && (ev.body || "").trim().toUpperCase() === "HUY LINK") {
          const r = deps.dbCall("unlink", sender);
          linkCache.delete(sender);
          await deps.send(sender, r && r.ok
            ? "✅ Đã hủy liên kết. Tin chuyển tiếp vào đây sẽ không vào kho nữa."
            : "Anh/chị chưa liên kết tài khoản nào.", null);
          if (r && r.ok && tgId) {
            deps.tgSend(tgId, "Đã hủy liên kết Zalo theo yêu cầu của anh/chị.");
          }
        }
        // pairing-code immediate is handled before the engine (see below)
      }
      else if (kind === "offtopic") {
        // BRIDGEOFFTOPIC (Khanh 28/11): one fixed sentence, at most once per 10 minutes per sender
        const t = now();
        const last = S.offtopicAt[sender];
        if (last === undefined || t - last >= OFFTOPIC_INTERVAL || t < last) {
          S.offtopicAt[sender] = t;
          await deps.send(sender, offTopicText(x.body || "", helpUrl()), x.quote || null);
        }
      }
      else if (kind === "short_chat") {
        const t = now();
        const last = S.shortAt[sender];
        if (last === undefined || t - last >= OFFTOPIC_INTERVAL || t < last) {
          S.shortAt[sender] = t;
          await deps.send(sender, shortChatText(x.body || "", pronoun(tgId)), x.quote || null);
        }
      }
      // cancel / ignore / ignore_chat / duplicate / retracted: silent
    }
    persist();
  }

  // FIX3 (28/11): the Help link of the off-topic answer, built by the Python side like the other
  // startapp links on the bridge (bridge_save.mini_app_link, BOT_USERNAME); kept once found.
  let helpUrlCache = null;
  function helpUrl() {
    if (helpUrlCache) return helpUrlCache;
    const r = deps.dbCall ? deps.dbCall("help_link", HELP_START) : null;
    helpUrlCache = r && r.ok && r.url ? String(r.url) : null;
    return helpUrlCache;
  }

  function rateOk(sender) {
    const t = now();
    const hits = (rate.get(sender) || []).filter((x) => t - x < 60);
    if (hits.length >= RATE_LIMIT) { rate.set(sender, hits); return false; }
    hits.push(t); rate.set(sender, hits);
    return true;
  }

  /* SILENCE3: the main bot's heartbeat is older than 2 minutes -> tell the broker once per outage
   * (the outage is identified by its last heartbeat value). The message itself is handled as usual
   * and waits in the shared DB for the bot. No heartbeat yet (fresh DB) = unknown = silent. */
  let beatCache = { at: -Infinity, stale: null };
  function staleBeat() {
    const t = now();
    if (t - beatCache.at < HEARTBEAT_CACHE_S && t >= beatCache.at) return beatCache.stale;
    let r = null;
    try { r = deps.dbCall("stale_beat", "bot"); } catch { r = null; }
    const stale = r && r.ok && r.stale_at !== null && r.stale_at !== undefined ? Number(r.stale_at) : null;
    beatCache = { at: t, stale };
    return stale;
  }
  async function noteBotBusy(sender) {
    try {
      const stale = staleBeat();
      if (stale === null || S.busyTold[sender] === stale) return;
      S.busyTold[sender] = stale;
      persist();
      await deps.send(sender, BUSY_TEXT, null);
    } catch (e) { console.error("noteBotBusy:", e && e.message); }
  }

  /* SILENCE3: a message in a Zalo group. Nothing goes to the group; a linked broker gets one private
   * line a day (day = Vietnam calendar day, kept in the persisted state). */
  async function handleGroupMessage(sender) {
    try {
      const day = Math.floor((now() + 7 * 3600) / 86400);
      if (S.groupToldDay[sender] === day) return false;
      S.groupToldDay[sender] = day;
      persist();
      if (!lookup(sender)) return false;
      await deps.send(sender, GROUP_TEXT, null);
      return true;
    } catch (e) {
      console.error("handleGroupMessage:", e && e.message);
      return false;
    }
  }

  /* ev: normalized batch event; raw: {quoteData} from the platform msg */
  async function handleMessage(sender, ev, raw = {}) {
    const enteredAt = now();
    if (!rateOk(sender)) {
      // SILENCE A5: over 20 events/minute used to be dropped without a word; tell the broker at most once a minute.
      const t = now();
      if (t - (rateNotice[sender] || 0) >= 60) {
        rateNotice[sender] = t;
        await deps.send(sender, RATE_NOTICE_TEXT, null);
      }
      return;
    }
    const text = ev.kind === "text" ? (ev.body || "").trim() : "";

    // pairing works for everyone, linked or not
    if (ev.kind === "text" && isPairingCode(text)) {
      const r = deps.dbCall("redeem", text.toUpperCase(), sender, raw.name || "");
      if (r && r.ok) {
        linkCache.set(sender, r.telegram_id);
        await deps.send(sender,
          "✅ Đã liên kết! Từ giờ anh/chị chuyển tiếp tin vào đây, em chuyển sang bot Telegram để anh/chị duyệt.", null);
        deps.tgSend(r.telegram_id,
          "🔗 Đã liên kết Zalo! Tin chuyển tiếp vào tài khoản Zalo nhận tin sẽ về đây như tin chuyển tiếp; bấm lưu trên thẻ thì tin mới vào kho.");
      } else {
        const why = r && r.error === "expired" ? "mã đã hết hạn (15 phút)"
          : r && r.error === "used" ? "mã đã được dùng rồi" : "mã không đúng";
        await deps.send(sender, `❌ ${why}. Mở bot Telegram gửi /linkzalo để lấy mã mới nhé.`, null);
      }
      return;
    }

    const tgId = lookup(sender);
    if (tgId) await noteBotBusy(sender);
    if (!tgId) {
      const t = now();
      if (t - (S.guideSent[sender] || 0) > GUIDE_INTERVAL) {
        S.guideSent[sender] = t;
        await deps.send(sender, GUIDE_TEXT, null);
        persist();
      }
      return;
    }

    if (ev.kind === "text" && isSocialGreeting(text)) {
      await deps.send(sender,
        "Chào anh/chị 👋 Anh/chị chuyển tiếp tin căn (chữ + ảnh) vào đây nhé.",
        raw.quoteData || null);
      return;
    }

    // Thử WA staging 27/11 07:05 (cùng lỗi ở Zalo): từ khoá HUY LINK / LUU / BO xét trước nhánh
    // phiên hỏi-đáp, không bị gửi sang bot như câu trả lời.
    const isKeyword = ev.kind === "text" && ["HUY LINK", "LUU", "BO"].includes(text.toUpperCase());
    if (ev.kind === "text" && !isKeyword && text.length <= 300 && deps.answerToBot) {
      const srcRef = raw.quoteData ? JSON.stringify(raw.quoteData) : null;
      const answerArgs = [tgId, ev.body || "", raw.replyTo || []];
      if (srcRef !== null) answerArgs.push(srcRef);
      const answered = await deps.answerToBot(...answerArgs);
      if (answered && answered.ok && answered.kind === "cancel") {
        // CHANNELQ (Khanh 27/11): /huy went to the bot (its "đã huỷ" note comes back here,
        // one message); a batch still collecting is cancelled silently, like BO.
        console.log("bridge answer kind=cancel quote=none why=none");
        ev = { ...ev, kind: "keyword", body: "BO" };
      } else if (answered && answered.ok) {
        console.log(`bridge answer kind=${answered.kind} quote=${answered.quote || "none"} why=${answered.why || "none"}`);
        return;
      }
      // BRIDGEFIX3: never swallow an answer silently; say why it was dropped (reason only).
      const why = String((answered && answered.error) || "unknown").replace(/[^\w]/g, "_");
      console.log(`bridge answer drop why=${why}`);
      const shortAnswer = /^\s*(?:\d+\.?|\d\uFE0F?\u20E3|\u{1F51F})\s*$/u.test(ev.body || "")
        || (Array.isArray(raw.replyTo) && raw.replyTo.length > 0);
      if (why === "no_session" && shortAnswer) {
        await deps.send(sender, EXPIRED_ANSWER_TEXT, null);
        return;
      }
      // SILENCE A4: a real failure of the answer path (the helper returned an error such as "command" or an
      // exception text) is told, not swallowed. "Not an answer" outcomes (nothing_waiting, no_session, empty,
      // source, no_broker) and a result without any error keep falling through to a new post as before.
      const NOT_AN_ANSWER = ["nothing_waiting", "no_session", "empty", "source", "no_broker",
        "status_notice", "new_post"];
      // ZALOSESSION (02/12): a rented / deposited notice or a short full post is for the gatherer and the
      // bot (the Python side asked the bot's own rules); the flag keeps a short notice out of ignore_chat.
      if (why === "status_notice") ev = { ...ev, meta: { ...(ev.meta || {}), status_notice: true } };
      if (answered && !answered.ok && answered.error && !NOT_AN_ANSWER.includes(why)) {
        await deps.send(sender, ANSWER_FAILED_TEXT, null);
        return;
      }
    }

    // keywords -> engine keyword events
    if (ev.kind === "text" && ["HUY LINK", "LUU", "BO"].includes(text.toUpperCase())) {
      ev = { ...ev, kind: "keyword", body: text.toUpperCase() };
    }

    const eng = engine(sender);
    const previous = eng.batches.get(sender);
    const actions = eng.onEvent(raw.quoteData ? { ...ev, quote: raw.quoteData } : ev);
    // anchor capture: whatever batch is open now belongs to this message
    const open = eng.batches.get(sender);
    if (open) noteAnchor(sender, open, raw.quoteData);
    if (open && (!previous || previous.batch_id !== open.batch_id)) {
      const key = `${sender}:${open.batch_id}`;
      console.log(`bridge gather start batch=${open.batch_id}`);
      if (!S.acks[key]) {
        S.acks[key] = true;
        persist();
        let ok = 1;
        try {
          await deps.send(sender, ACK_TEXT, raw.quoteData || null);
        } catch { ok = 0; }
        const elapsed = Math.max(0, Math.round((now() - enteredAt) * 1000));
        console.log(`bridge ack batch=${open.batch_id} ms=${elapsed} ok=${ok}`);
      }
    }
    await handleActions(sender, tgId, actions);
  }

  async function handleUndo(sender, undoneMsgId) {
    const tgId = lookup(sender);
    if (!tgId) return;
    const eng = engine(sender);
    const actions = eng.onEvent({ sender, kind: "retract",
      target_id: undoneMsgId, msg_id: `undo:${undoneMsgId}:${now()}` });
    await handleActions(sender, tgId, actions);
  }

  const relayInFlight = new Set();

  // ZARETRY: a failed relay send is counted in the DB (3 tries, 5 s / 30 s apart); the third
  // failure (or a permanent one) falls back to the broker's Telegram chat.
  const PERMANENT_CODES = new Set(String(process.env.ZALO_PERMANENT_CODES || "")
    .split(",").map((x) => x.trim()).filter(Boolean));
  // Classification, read from zca-js 2.2.0 (node_modules/zca-js/dist):
  //  - the lib never names server codes for sendMessage: a server refusal arrives as
  //    ZaloApiError(message, error_code) (utils.js:588-616, name "ZcaApiError" per
  //    Errors/ZaloApiError.js:4); blocked/not-friend/rate-limit codes are NOT in the source
  //    -> those go through ZALO_PERMANENT_CODES, anything else counts as retryable.
  //  - local validation errors have no code and can never succeed on retry (sendMessage.js:111,
  //    137,167,173,176,214,232,236,341) -> permanent.
  //  - no session/cookie/key (utils.js:73,233,235; session.js:5-9 login refusals) -> "session":
  //    not counted, the listener watcher owns re-login, the row is retried later.
  const LOCAL_PERMANENT = /^(Missing message content|Missing attachments|Failed to encrypt message|Invalid mentions|This kind of `webchat` quote|The `group\.poll` quote)/;
  const SESSION_LOST = /^(Cookie is not available|User agent is not available|getEncryptKey: didn't create|Đăng nhập thất bại|Missing required params|Khởi tạo ngữ cảnh thất bại)/;
  function classifySendError(err) {
    const msg = err && typeof err.message === "string" ? err.message : "";
    const hasCode = err && err.code !== undefined && err.code !== null && err.code !== "";
    if (SESSION_LOST.test(msg)) return "session";
    if (err && err.permanent === true) return "permanent";
    if (!hasCode && LOCAL_PERMANENT.test(msg)) return "permanent";
    if (hasCode && PERMANENT_CODES.has(String(err.code))) return "permanent";
    return "retry";
  }
  function relayErrorCode(err) {
    const raw = err && (err.code !== undefined && err.code !== null ? err.code : err.name);
    return String(raw || "send").replace(/[^A-Za-z0-9_.-]/g, "").slice(0, 32) || "send";
  }
  async function relayFailed(row, err) {
    const code = relayErrorCode(err);
    const kind = classifySendError(err);
    const permanent = kind === "permanent";
    const to = String(row.recipient || "");
    // no message text, no full number in the log
    console.warn(`bridge relay send failed row=${row.id} broker=${row.broker_id} to=***${to.slice(-3)}`
      + ` code=${code} class=${kind} try=${(Number(row.attempts) || 0) + 1}`);
    // session lost: not the recipient's fault, do not count towards the 3 tries
    if (kind === "session" || !deps.markRelayFailed) return;
    const out = await deps.markRelayFailed(row.id, code, permanent);
    if (out && out.failed && out.tg_id && deps.tgSend) {
      deps.tgSend(out.tg_id, `${out.note}

${row.text || ""}`);
    }
  }

  async function tick() {
    const t = now();
    if (deps.getRelayRows) {
      const rows = await deps.getRelayRows() || [];
      for (const row of rows) {
        if (!row.recipient) continue;
        if (relayInFlight.has(row.id)) continue;
        relayInFlight.add(row.id);
        let quote = null; let styles = null;
        try { quote = row.quote_ref ? JSON.parse(row.quote_ref) : null; } catch { quote = null; }
        try { styles = row.styles_json ? JSON.parse(row.styles_json) : null; } catch { styles = null; }
        let res = null; let sendErr = null;
        try {
          try {
            res = await deps.send(String(row.recipient), String(row.text || ""), quote, styles);
          } catch (err) {
            if (!styles) throw err;
            console.log("bridge send styles=fallback");
            res = await deps.send(String(row.recipient), String(row.text || ""), quote, null);
          }
        } catch (err) { sendErr = err || new Error("send"); }
        try {
          if (sendErr) {
            await relayFailed(row, sendErr);
          } else {
            const mid = res && res.message ? res.message.msgId : null;
            const extId = mid === undefined || mid === null || String(mid) === "" ? null : String(mid);
            if (deps.markRelaySent) await deps.markRelaySent(row.id, extId);
          }
        } catch { /* leave the row for the next tick */ }
        finally { relayInFlight.delete(row.id); }
      }
    }
    for (const [sender, eng] of [...engines.entries()]) {
      const tgId = lookup(sender);
      if (!tgId) continue;
      const acts = eng.tick();
      if (acts.length) await handleActions(sender, tgId, acts);
    }
    // outbox retries
    for (const row of [...S.outbox]) {
      if (row.nextAt > t) continue;
      const b = batchFromDict(row.batch);
      const ok = await doForward(row.sender, row.tgId, b, row);
      if (!ok) {
        row.attempts += 1;
        if (row.attempts > OUTBOX_BACKOFF.length) {
          S.outbox = S.outbox.filter((r) => r !== row);
          await deps.send(row.sender,
            "❌ Em không chuyển được đợt này sau nhiều lần thử. Anh/chị gửi lại giúp em nhé.",
            quoteFor(row.sender, b));
        } else {
          row.nextAt = t + OUTBOX_BACKOFF[row.attempts - 1];
        }
      }
    }
    persist();
  }

  /* SILENCE A6: handleMessage threw; tell the broker (at most once a minute), never throw again. */
  async function reportTrouble(sender) {
    try {
      const t = now();
      if (t - (rateNotice["t:" + sender] || 0) < 60) return false;
      rateNotice["t:" + sender] = t;
      await deps.send(sender, TROUBLE_TEXT, null);
      return true;
    } catch (e) {
      console.error("reportTrouble:", e && e.message);
      return false;
    }
  }

  return { handleMessage, handleUndo, tick, reportTrouble, handleGroupMessage,
           notePhotoUrl: (id, url) => { S.photoUrls[id] = url; } };
}

module.exports = { createCore, summaryOf, ACK_TEXT, RATE_NOTICE_TEXT, ANSWER_FAILED_TEXT, TROUBLE_TEXT, GROUP_TEXT, BUSY_TEXT };
