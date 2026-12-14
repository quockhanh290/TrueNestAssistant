"""Channel-agnostic message batching engine for the intake bridges.

Brokers forward listings as SEQUENCES of messages (text and photos are
always separate events on WhatsApp Cloud API and always separate messages
on Zalo). This engine groups one sender's events into ONE batch so the
backend intake can process a whole listing at once.

Close-of-batch rules (content first, time as fallback):
  1. A second full-listing text arrives -> current batch flushes ("split").
  2. Broker sends LUU keyword -> flush with save intent. BO -> cancel.
  3. Silence for `silence` seconds since the last event -> flush.
     Quick close: a batch with >= 1 photo and a text that reads a price
     flushes after `quick_close` seconds of silence (reason "complete").
  4. Batch older than `hard_cap` seconds -> flush regardless. The cap is
     generous (180s) so a slow photo selection is never split; it only
     guards against a pathological endless stream.
A photo/media-only batch flushed within `supp_window` of the previous
flush for the same sender is flagged as a possible supplement
("ask_supplement") so the bridge can ask [Bổ sung vào căn vừa rồi]
[Căn mới] instead of guessing. Batches WITH their own listing text are
always new listings and never merge.

Robustness rules:
  - Duplicate platform events (Meta webhook retries share the same
    message id) are dropped via a bounded per-sender seen-set.
  - Identical texts and repeated photo ids inside a batch are deduped.
  - Videos, voice notes, documents, location pins and contact cards are
    collected as media (never silently dropped); captions on any media
    count as batch text.
  - A retract event (Zalo message recall) removes the targeted photo /
    media / text from the still-open batch.
  - HUY LINK cancels any open batch (nothing may flush under a dead link).
  - LUU with no open batch is a safe no-op.

The caller feeds normalized events (see Event) and periodically calls
tick() with the current virtual time; the engine returns action lists.
Photo bytes/download live outside the engine (media ids only here).
"""
from __future__ import annotations

import hashlib
import logging
import re
import time
from dataclasses import dataclass, field

# ------------------------------------------------------------------ parse

PRICE_RE = re.compile(
    r"(\d[\d.,\s]*)\s*(tỷ|ty|tr|triệu|trieu|million|k)\b", re.IGNORECASE
)
BED_RE = re.compile(r"(\d+)\s*(pn|phòng ngủ|phong ngu|bedrooms?|br)\b", re.IGNORECASE)
PHONE_RE = re.compile(r"(?<!\d)(0\d{9})(?!\d)")
DISTRICTS = [
    "Sơn Trà", "Hải Châu", "Ngũ Hành Sơn", "Cẩm Lệ", "Thanh Khê",
    "Liên Chiểu", "An Thượng", "Mỹ Khê", "Non Nước", "Hội An",
]
PAIRING_RE = re.compile(r"WA-[A-Z2-9]{6}|ZN-[A-Z2-9]{6}")
META_BUSINESS_GREETING = "hello! i am interested in learning more about your business."

SHORT_MAX = 40        # chars; a text this short with no markers = chat/note
MEDIA_KINDS = ("image", "video", "audio", "document", "location", "contact")
SEEN_KEEP = 300       # message ids remembered per sender for dedup


def parse_listing(text: str) -> dict:
    out = {}
    m = PRICE_RE.search(text or "")
    if m:
        try:
            num = float(m.group(1).replace(",", ".").replace(" ", ""))
        except ValueError:
            num = None    # e.g. "1.500.000k": not a usable price, skip it
        if num is not None:
            unit = m.group(2).lower()
            mult = {"tỷ": 1e9, "ty": 1e9, "tr": 1e6, "triệu": 1e6,
                    "trieu": 1e6, "million": 1e6, "k": 1e3}.get(unit, 1)
            out["price_vnd"] = int(num * mult)
    m = BED_RE.search(text or "")
    if m:
        out["bedrooms"] = int(m.group(1))
    m = PHONE_RE.search(text or "")
    if m:
        out["phone_in_text"] = m.group(1)
    for d in DISTRICTS:
        if re.search(re.escape(d), text or "", re.IGNORECASE):
            out["district"] = d
            break
    return out


def has_listing_markers(text: str) -> bool:
    return bool(parse_listing(text))


def is_pairing_code(text: str) -> bool:
    return bool(PAIRING_RE.fullmatch((text or "").strip().upper()))


def is_social_greeting(text: str) -> bool:
    """True only for a stand-alone greeting, never for a possible listing."""
    value = " ".join((text or "").strip().lower().split())
    plain = re.sub(r"[^\wÀ-ỹ/]+", " ", value, flags=re.UNICODE).strip()
    return value == META_BUSINESS_GREETING or bool(re.fullmatch(r"chào\s+\w+", plain)) or plain in {
        "hi", "hello", "hey", "xin chào", "chào", "chào anh chị",
        "chào em", "alo", "alo alo", "cảm ơn", "thank you",
    }


# BRIDGEOFFTOPIC (Khanh 28/11): a short text with no listing sign is answered with one fixed
# sentence, unless it is a plain acknowledgement or mentions a rental word (a short client
# request such as "khach can phong gan bien" is not chat).
_RENTAL_WORD_RE = re.compile(
    r"thuê|thue|căn|can ho|phòng|phong|nhà|studio|chung cư|khách|khach|apartment|rent"
    r"|room|house|flat|\bpn\b|\bbr\b", re.IGNORECASE)
_ACK_WORDS = frozenset((
    "ok", "oke", "okie", "oki", "okay", "dạ", "vâng", "ừ", "uh", "ạ", "được", "rồi", "đã",
    "nhé", "nha", "nhỉ", "thanks", "thank", "you", "thx", "tks", "thks", "cảm", "ơn",
    "em", "anh", "chị", "bạn", "mình", "ơi", "yes", "no", "không", "ko", "k", "vậy", "à", "ừm", "um",
    "hi", "hello", "hey", "chào", "alo", "good", "morning", "bye", "tạm", "biệt"))


# FBLINK2 12/12: a short Facebook link is never chat: it opens a batch so the bot answers a link alone with its
# FBLINK sentence (intake/fb_link.py), as it already does for a long link.
_FB_LINK_RE = re.compile(
    r"(?<![a-z0-9-])(?:[a-z0-9-]+\.)*(?:facebook\.com|fb\.com|fb\.me|fb\.watch)(?![a-z0-9.-]*[a-z0-9])", re.IGNORECASE)


def has_fb_link(text: str) -> bool:
    return bool(_FB_LINK_RE.search(text or ""))


def is_offtopic_chat(text: str) -> bool:
    """True for a short non-rental message that deserves the fixed off-topic sentence.
    Pure acknowledgements, emoji-only texts and anything with a rental word stay silent."""
    value = " ".join((text or "").strip().lower().split())
    if not value or _RENTAL_WORD_RE.search(value):
        return False
    words = re.findall(r"[^\W\d_]+", value, flags=re.UNICODE)
    if not words:                       # digits / emoji / punctuation only
        return False
    return not all(w in _ACK_WORDS for w in words)


# ------------------------------------------------------------------ model

log = logging.getLogger("wa_bridge2")


@dataclass
class Event:
    sender: str            # channel sender key (phone / zalo_id)
    kind: str              # text | image | video | audio | document |
                           # location | contact | reaction | button |
                           # keyword | retract
    body: str = ""         # text body (kind=text/keyword) or button id
    caption: str = ""      # caption carried by a media event
    photo_id: str = ""     # media id of a media event
    msg_id: str = ""       # platform message id (dedup + retract lookup)
    target_id: str = ""    # kind=retract: msg_id/photo_id being recalled
    meta: dict = field(default_factory=dict)  # e.g. {"lat": .., "lng": ..}


@dataclass
class Batch:
    batch_id: int
    sender: str
    texts: list = field(default_factory=list)      # listing texts
    notes: list = field(default_factory=list)      # broker chat notes
    photos: list = field(default_factory=list)     # image media ids
    others: list = field(default_factory=list)     # (kind, media_id)
    locations: list = field(default_factory=list)  # location meta dicts
    text_ids: dict = field(default_factory=dict)   # msg_id -> listing text
    anchor_msg_id: str = ""  # first event's msg id: the message to quote
    started_at: float = 0.0
    last_at: float = 0.0
    reason: str = ""         # silence|hardcap|split|save_kw
    ev_ms: list = field(default_factory=list)      # BRIDGELOG: ms of each photo/text event (not persisted)
    n_text: int = 0                                # BRIDGELOG: text events that joined this batch
    photo_after_text: int = 0                      # BRIDGELOG: a photo event arrived after a text event

    @property
    def combined_text(self) -> str:
        return "\n".join(self.texts)

    @property
    def parsed(self) -> dict:
        return parse_listing(self.combined_text)

    @property
    def is_multi(self) -> bool:
        """One pasted message holding 2+ listings (2 phones or 2 prices)."""
        t = self.combined_text
        return len(set(PHONE_RE.findall(t))) >= 2 or len(PRICE_RE.findall(t)) >= 2


# ------------------------------------------------------------------ engine

def batch_to_dict(b: "Batch") -> dict:
    return {
        "batch_id": b.batch_id, "sender": b.sender,
        "texts": b.texts, "notes": b.notes, "photos": b.photos,
        "others": [list(o) for o in b.others],
        "locations": b.locations, "text_ids": b.text_ids,
        "anchor_msg_id": b.anchor_msg_id,
        "started_at": b.started_at, "last_at": b.last_at,
        "reason": b.reason,
    }


def batch_from_dict(d: dict) -> "Batch":
    return Batch(batch_id=d["batch_id"], sender=d["sender"],
                 texts=d["texts"], notes=d["notes"], photos=d["photos"],
                 others=[tuple(o) for o in d["others"]],
                 locations=d["locations"], text_ids=d["text_ids"],
                 anchor_msg_id=d.get("anchor_msg_id", ""),
                 started_at=d["started_at"], last_at=d["last_at"],
                 reason=d.get("reason", ""))


class Batcher:
    def __init__(self, now=None, silence: float = 15.0, hard_cap: float = 180.0,
                 supp_window: float = 300.0, quick_close: float = 8.0):
        self._now = now or time.time
        self.silence = silence
        self.quick_close = quick_close
        self.hard_cap = hard_cap
        self.supp_window = supp_window
        self.batches: dict[str, Batch] = {}
        self.recent: dict[str, tuple[int, float]] = {}  # sender -> (batch_id, flushed_at)
        self.pending_supp: dict[str, tuple[int, int]] = {}  # sender -> (batch_id, prev_batch_id)
        self.supp_mode: dict[str, dict] = {}  # sender -> {mode, target, until}
        self._seen: dict[str, dict[str, float]] = {}  # sender -> msg_id -> ts
        self._seq = 0
        self._last_ev: dict[str, int] = {}  # sender -> ms of previous gather event (GAPLOG)

    # ---------------------------------------------------------- internals

    def _open(self, sender: str, now: float) -> Batch:
        self._seq += 1
        b = Batch(batch_id=self._seq, sender=sender, started_at=now, last_at=now)
        self.batches[sender] = b
        return b

    # ------------------------------------------------- persistence (v2)

    def snapshot(self) -> dict:
        """Serialize the full engine state (JSON-safe) for restart survival."""
        return {
            "seq": self._seq,
            "batches": {s: batch_to_dict(b) for s, b in self.batches.items()},
            "recent": {s: list(v) for s, v in self.recent.items()},
            "pending_supp": {s: list(v) for s, v in self.pending_supp.items()},
            "supp_mode": self.supp_mode,
            "seen": self._seen,
        }

    @classmethod
    def restore(cls, snap: dict, **kwargs) -> "Batcher":
        eng = cls(**kwargs)
        if not snap:
            return eng
        eng._seq = snap.get("seq", 0)
        for s, d in (snap.get("batches") or {}).items():
            eng.batches[s] = batch_from_dict(d)
        eng.recent = {s: tuple(v) for s, v in (snap.get("recent") or {}).items()}
        eng.pending_supp = {s: tuple(v) for s, v in
                            (snap.get("pending_supp") or {}).items()}
        eng.supp_mode = snap.get("supp_mode") or {}
        eng._seen = snap.get("seen") or {}
        return eng

    def _is_duplicate(self, sender: str, msg_id: str, now: float) -> bool:
        if not msg_id:
            return False
        seen = self._seen.setdefault(sender, {})
        if msg_id in seen:
            return True
        seen[msg_id] = now
        if len(seen) > SEEN_KEEP:  # prune the oldest half
            for k in sorted(seen, key=seen.get)[: SEEN_KEEP // 2]:
                del seen[k]
        return False

    def _flush(self, sender: str, reason: str, now: float) -> list:
        b = self.batches.pop(sender, None)
        if b is None or (not b.texts and not b.photos and not b.notes
                         and not b.others):
            return []
        b.reason = reason
        log.info("gather end batch=%s reason=%s photos=%d", b.batch_id, reason, len(b.photos))
        try:
            self._log_close(b, reason, now)
        except Exception:  # noqa: BLE001 - logging never changes batching
            pass
        prev = self.recent.get(sender)
        self.recent[sender] = (b.batch_id, now)
        # The broker already answered the supplement question for this burst.
        # Merge mode applies ONLY to batches without their own listing text:
        # a full listing text is always a new listing, never a supplement.
        mode = self.supp_mode.get(sender)
        if mode and now <= mode["until"] and not b.texts:
            if mode["mode"] == "merge":
                return [("merge_into", b, mode["target"])]
            return [("flush", b)]  # mode == "new": always a fresh listing
        # A follow-up batch WITHOUT its own listing text, flushed soon
        # after another batch, is likely extra photos for the previous
        # listing -> ask, don't guess. A batch WITH full listing text is
        # always a new listing (bulk-forwarding brokers must not be
        # pestered with the supplement question).
        if (prev and not b.texts
                and now - prev[1] <= self.supp_window
                and prev[0] != b.batch_id):
            self.pending_supp[sender] = (b.batch_id, prev[0])
            return [("ask_supplement", b, prev[0])]
        return [("flush", b)]

    def resolve_supplement(self, sender: str, merge: bool):
        """Record the broker's answer to a supplement question.

        merge=True  -> broker confirmed the extra photos belong to the
                       previous listing; later batches in this burst
                       auto-merge into it without re-asking.
        merge=False -> they're a separate listing; stop asking for the
                       rest of the burst.
        """
        pend = self.pending_supp.pop(sender, None)
        if pend is None:
            return  # double-tap / late click: keep the existing supp_mode
        target = pend[1]
        self.supp_mode[sender] = {
            "mode": "merge" if merge else "new",
            "target": target,
            "until": self._now() + self.supp_window,
        }

    def _touch_anchor(self, b: Batch, ev: "Event"):
        if not b.anchor_msg_id and ev.msg_id:
            b.anchor_msg_id = ev.msg_id

    def _add_text(self, b: Batch, text: str, now: float, msg_id: str = "", as_listing: bool = False):
        text = (text or "").strip()
        if not text:
            return
        if as_listing or has_listing_markers(text):
            if text not in b.texts:  # broker pasted the same text twice
                b.texts.append(text)
                if msg_id:
                    b.text_ids[msg_id] = text
        else:
            if text not in b.notes:
                b.notes.append(text)
        b.last_at = now

    def _retract(self, sender: str, target_id: str) -> list:
        b = self.batches.get(sender)
        if b is None or not target_id:
            return [("ignore", sender)]
        removed = False
        if target_id in b.photos:
            b.photos.remove(target_id)
            removed = True
        before = len(b.others)
        b.others = [o for o in b.others if o[1] != target_id]
        removed = removed or len(b.others) != before
        t = b.text_ids.pop(target_id, None)
        if t is not None and t in b.texts:
            b.texts.remove(t)
            removed = True
        if not removed:
            return [("ignore", sender)]
        if not b.texts and not b.photos and not b.notes and not b.others:
            self.batches.pop(sender, None)  # everything recalled: batch gone
            return [("cancel", sender)]
        return [("retracted", sender, target_id)]

    # ---------------------------------------------------------- public

    def _log_gather(self, ev: Event, acts: list) -> None:
        """GAPLOG: one INFO line per photo/text event. No message text, no phone number."""
        if ev.kind not in ("image", "text"):
            return
        if any(a[0] in ("duplicate", "immediate") for a in acts):
            return
        sender = ev.sender
        ms = int(self._now() * 1000)
        prev = self._last_ev.get(sender)
        self._last_ev[sender] = ms
        b = self.batches.get(sender)
        if b is None:
            b = next((a[1] for a in acts if len(a) > 1 and isinstance(a[1], Batch)), None)
        if b is not None and self.batches.get(sender) is b:
            b.ev_ms.append(ms)
            if ev.kind == "text":
                b.n_text += 1
            elif ev.kind == "image" and b.n_text > 0:
                b.photo_after_text = 1
        price = 1 if b is not None and parse_listing(b.combined_text).get("price_vnd") else 0
        log.info("gather event batch=%s kind=%s t_ms=%d gap_ms=%d photos_so_far=%d has_price=%d",
                 b.batch_id if b else 0, "photo" if ev.kind == "image" else "text", ms,
                 0 if prev is None else ms - prev, len(b.photos) if b else 0, price)

    def _log_close(self, b: "Batch", reason: str, now: float) -> None:
        """BRIDGELOG: one line when a batch closes. No text, no phone, no chat id (6-hex hash)."""
        evs = b.ev_ms or [int(b.started_at * 1000), int(b.last_at * 1000)]
        gaps = [evs[i] - evs[i - 1] for i in range(1, len(evs))][:20]
        last = evs[-1]
        price = 1 if parse_listing(b.combined_text).get("price_vnd") else 0
        why = {"silence": "silence", "complete": "quick_close", "hardcap": "max"}.get(reason, "other")
        chat = hashlib.sha1(str(b.sender).encode()).hexdigest()[:6]
        log.info("bridge gather channel=whatsapp chat=%s texts=%d photos=%d has_price=%d photo_after_text=%d reason=%s "
                 "first_last_ms=%d last_close_ms=%d gaps_ms=%s",
                 chat, b.n_text, len(b.photos), price, b.photo_after_text, why, last - evs[0],
                 int(now * 1000) - last, ",".join(str(g) for g in gaps) or "-")

    def on_event(self, ev: Event) -> list:
        acts = self._on_event(ev)
        try:
            self._log_gather(ev, acts)
        except Exception:  # noqa: BLE001 - logging never changes batching
            pass
        return acts

    def _on_event(self, ev: Event) -> list:
        now = self._now()
        sender = ev.sender

        if self._is_duplicate(sender, ev.msg_id, now):
            return [("duplicate", ev)]

        if ev.kind == "reaction":
            return [("ignore", ev)]
        if ev.kind == "button":
            return [("immediate", ev)]
        if ev.kind == "retract":
            return self._retract(sender, ev.target_id)

        if ev.kind == "keyword":
            kw = (ev.body or "").strip().upper()
            if kw == "HUY LINK":
                acts = []
                if self.batches.pop(sender, None) is not None:
                    acts.append(("cancel", sender))
                acts.append(("immediate", ev))
                return acts
            if kw == "LUU":
                return self._flush(sender, "save_kw", now)
            if kw == "BO":
                if self.batches.pop(sender, None) is not None:
                    return [("cancel", sender)]
                return [("ignore_chat", ev)]
            return [("immediate", ev)]

        if ev.kind == "text" and is_pairing_code(ev.body):
            return [("immediate", ev)]

        if ev.kind in MEDIA_KINDS:
            b = self.batches.get(sender)
            if b is None:
                b = self._open(sender, now)
            self._touch_anchor(b, ev)
            if ev.kind == "image":
                pid = ev.photo_id or f"photo-{len(b.photos)}"
                if pid not in b.photos:  # same photo forwarded twice
                    b.photos.append(pid)
            else:
                entry = (ev.kind, ev.photo_id or ev.msg_id)
                if entry not in b.others:
                    b.others.append(entry)
                if ev.kind == "location" and ev.meta:
                    b.locations.append(dict(ev.meta))
            b.last_at = now
            if ev.caption:
                # WAFIX5 54c4: a caption is the text of its photo, as on Telegram (photo + caption reaches the bot
                # whole). Demoted to a note when has_listing_markers missed "16.000.000 VND", the photos went on alone.
                self._add_text(b, ev.caption, now, ev.msg_id, as_listing=True)
            return []

        if ev.kind == "text":
            text = (ev.body or "").strip()
            b = self.batches.get(sender)
            if b is not None:
                self._touch_anchor(b, ev)
            if b is not None and b.texts and has_listing_markers(text):
                if text in b.texts:
                    # accidental double-paste of the same listing: dedupe,
                    # don't split. (A genuinely re-forwarded listing arrives
                    # after the previous batch has flushed.)
                    self._add_text(b, text, now, ev.msg_id)
                    return []
                # second, DIFFERENT full listing -> close current, start new
                acts = self._flush(sender, "split", now)
                b = self._open(sender, now)
                self._touch_anchor(b, ev)
                self._add_text(b, text, now, ev.msg_id)
                return acts
            if b is None:
                # WASESSION: a rented / deposited notice (flag set by the bridge) is for the bot.
                if (not has_listing_markers(text) and len(text) <= SHORT_MAX
                        and not (ev.meta or {}).get("status_notice") and not has_fb_link(text)):
                    # Production answers greetings before the batcher; keep direct batch use silent.
                    if is_social_greeting(text):
                        return [("ignore_chat", ev)]
                    if is_offtopic_chat(text):
                        return [("offtopic", ev)]
                    return [("short_chat", ev)]
                b = self._open(sender, now)
                self._touch_anchor(b, ev)
            self._add_text(b, text, now, ev.msg_id)
            return []

        return [("ignore", ev)]  # stickers and other unknown kinds

    def tick(self) -> list:
        now = self._now()
        acts = []
        for sender, b in list(self.batches.items()):
            if now - b.started_at >= self.hard_cap:
                acts += self._flush(sender, "hardcap", now)
            elif (b.photos and b.parsed.get("price_vnd")
                  and now - b.last_at >= self.quick_close):
                acts += self._flush(sender, "complete", now)
            elif now - b.last_at >= self.silence:
                acts += self._flush(sender, "silence", now)
        return acts
