"""Chế độ CASES của TGTRIAL: phát lại các bài thật (cases.jsonl) vào bot môi giới.

Gửi thẳng vào chat bot như môi giới (không kênh nguồn, không forward). Không bấm nút,
không trả lời câu hỏi: chỉ đo phản ứng đầu tiên, rồi /huy để câu hỏi treo không rò
sang ca sau. Độ trễ tính theo giờ Telegram (message.date), không theo đồng hồ script.
"""

from __future__ import annotations

import asyncio
import json
import re
import statistics
import time
from datetime import datetime
from pathlib import Path
from typing import Any, Awaitable, Callable, Sequence

from common import ACK_LIMIT_S, REPLY_LIMIT_S

CAPTION_LIMIT = 1024
MIN_GAP_S = 65.0
DEFAULT_GAP_S = 70.0
MAX_SENT_MESSAGES = 400
MIN_ACTION_INTERVAL = 1.0
STEP_TIMEOUT = 60.0
QUIET_S = 2.0
FINAL_QUIET_S = 3.0   # im sau tin cuối (không phải câu tạm) mới coi ca là xong
CASE_CAP_S = 120.0    # trần chờ mỗi ca; hết trần mà chưa có tin cuối -> timeout_no_final
# Câu tạm của bot (chưa phải kết quả đọc bài). Nguồn trong code bot D:\TrueNest\TrueNestAssistant:
INTERIM_PATTERNS = (
    re.compile(r"em đang đọc tin", re.I),         # feat_intake.py:103 (_ack_photo_batch, PHOTOACK)
    re.compile(r"gửi ảnh ngay sau tin này", re.I),        # feat_intake.py:3022 (bài chữ mới, cửa sổ gom 5 giây)
    re.compile(r"Đang đợi ảnh", re.I),            # bot.py:1076 ("Em nhận text rồi! Đang đợi ảnh...")
    re.compile(r"em đang xử lý", re.I),           # utils.py:668 ("... đợi em 1 xíu nhé, em đang xử lý... ⏳")
)
FINAL_KINDS = ("thẻ đã lưu", "nháp thiếu mục", "câu hỏi", "báo trùng", "khác")


def is_interim(text: str) -> bool:
    return any(p.search(text or "") for p in INTERIM_PATTERNS)


def classify_final(text: str, buttons: Sequence[str] = ()) -> str:
    t = (text or "").casefold()
    if "nháp" in t:
        return "nháp thiếu mục"
    if "trùng" in t:
        return "báo trùng"
    if "đã lưu" in t or "lưu thành công" in t:
        return "thẻ đã lưu"
    if "?" in t or buttons or "gửi giúp em" in t or "kiểm tra lại" in t:
        return "câu hỏi"
    return "khác"
SEND_MODES = ("album_with_caption", "album_then_text", "text_then_album", "text_only")
TROUBLE = "trục trặc"

FALLBACK_CAPTION = "caption_too_long_fallback"
FALLBACK_NO_PHOTOS = "no_photos_fallback"


def clamp_gap(gap: float) -> float:
    return max(MIN_GAP_S, float(gap))


def load_cases(path: Path) -> list[dict[str, Any]]:
    cases: list[dict[str, Any]] = []
    with Path(path).open(encoding="utf-8") as handle:
        for line in handle:
            line = line.strip()
            if line:
                cases.append(json.loads(line))
    return cases


def select_cases(cases: Sequence[dict[str, Any]], *, start_at: str | None = None,
                 limit: int | None = None) -> list[dict[str, Any]]:
    selected = list(cases)
    if start_at:
        ids = [case["id"] for case in selected]
        if start_at not in ids:
            raise ValueError(f"--start-at: không có ca {start_at}")
        selected = selected[ids.index(start_at):]
    if limit is not None:
        selected = selected[:max(0, limit)]
    return selected


def plan_case(case: dict[str, Any]) -> dict[str, Any]:
    """Quyết định thứ tự gửi thật sự và các fallback của một ca."""
    mode = case.get("send_mode", "text_only")
    photos = list(case.get("photos") or [])
    text = case.get("text") or ""
    fallbacks: list[str] = []
    if mode not in SEND_MODES:
        raise ValueError(f"send_mode lạ: {mode}")
    effective = mode
    if mode != "text_only" and not photos:
        effective = "text_only"
        fallbacks.append(FALLBACK_NO_PHOTOS)
    elif mode == "album_with_caption" and len(text) > CAPTION_LIMIT:
        effective = "text_then_album"
        fallbacks.append(FALLBACK_CAPTION)
    return {
        "id": case["id"], "send_mode": mode, "effective_mode": effective,
        "photos": photos, "text": text, "text_len": len(text), "fallbacks": fallbacks,
    }


def print_plan(cases: Sequence[dict[str, Any]], out: Callable[[str], None] = print) -> list[dict[str, Any]]:
    plans = [plan_case(case) for case in cases]
    for plan in plans:
        out(f"{plan['id']}\tmode={plan['send_mode']}\tphotos={len(plan['photos'])}\t"
            f"text_len={plan['text_len']}\tfallbacks={','.join(plan['fallbacks']) or '-'}")
    by_mode: dict[str, int] = {}
    for plan in plans:
        by_mode[plan["send_mode"]] = by_mode.get(plan["send_mode"], 0) + 1
    fallbacks: dict[str, int] = {}
    for plan in plans:
        for item in plan["fallbacks"]:
            fallbacks[item] = fallbacks.get(item, 0) + 1
    out(f"Tổng {len(plans)} ca; theo kiểu gửi: {by_mode}; fallback: {fallbacks or {}}")
    return plans


def _buttons(message: object) -> list[str]:
    labels: list[str] = []
    for row in getattr(message, "buttons", None) or []:
        for button in row:
            text = getattr(button, "text", "")
            if text:
                labels.append(text)
    return labels


def _as_list(value: object) -> list[object]:
    return list(value) if isinstance(value, (list, tuple)) else [value]


class TaggedRecorder:
    """Thêm run_tag vào mọi dòng JSONL."""

    def __init__(self, recorder: Any, run_tag: str | None):
        self.recorder = recorder
        self.run_tag = run_tag

    def write(self, event: dict[str, Any]) -> None:
        self.recorder.write({**event, "run_tag": self.run_tag})


class CasesRunner:
    def __init__(self, client: Any, bot: object, recorder: Any, *, run_tag: str | None = None,
                 gap: float = DEFAULT_GAP_S, clock: Callable[[], float] = time.monotonic,
                 sleep: Callable[[float], Awaitable[None]] = asyncio.sleep,
                 flood_error: type[BaseException] | None = None,
                 out: Callable[[str], None] = print):
        self.client = client
        self.bot = bot
        self.recorder = TaggedRecorder(recorder, run_tag)
        self.gap = clamp_gap(gap)
        self.clock = clock
        self.sleep = sleep
        self.flood_error = flood_error
        self.out = out
        self.sent_count = 0
        self.last_action: float | None = None
        self.gap_sleeps: list[float] = []

    async def _call(self, operation: Callable[[], Awaitable[Any]], *, cost: int = 1) -> Any:
        if self.sent_count + cost > MAX_SENT_MESSAGES:
            raise RuntimeError(f"Chạm giới hạn {MAX_SENT_MESSAGES} tin gửi trong một lần chạy.")
        if self.last_action is not None:
            delay = MIN_ACTION_INTERVAL - (self.clock() - self.last_action)
            if delay > 0:
                await self.sleep(delay)
        while True:
            try:
                result = await operation()
            except BaseException as exc:  # noqa: BLE001 - chỉ bắt FloodWait, còn lại ném lại
                if self.flood_error is not None and isinstance(exc, self.flood_error):
                    seconds = max(1, int(getattr(exc, "seconds", 1)))
                    self.recorder.write({"event": "flood_wait", "seconds": seconds})
                    self.out(f"Telegram yêu cầu chờ {seconds} giây (FloodWait).")
                    await self.sleep(seconds)
                    continue
                raise
            self.last_action = self.clock()
            self.sent_count += cost
            return result

    async def _latest_id(self) -> int:
        messages = await self.client.get_messages(self.bot, limit=1)
        return int(messages[0].id) if messages else 0

    async def _wait_quiet(self, after_id: int) -> list[object]:
        deadline = self.clock() + STEP_TIMEOUT
        collected: dict[int, object] = {}
        last_new: float | None = None
        while self.clock() < deadline:
            async for message in self.client.iter_messages(
                self.bot, min_id=after_id, reverse=True, limit=100
            ):
                if not getattr(message, "out", False) and message.id not in collected:
                    collected[message.id] = message
                    last_new = self.clock()
            if collected and last_new is not None and self.clock() - last_new >= QUIET_S:
                break
            await self.sleep(0.5)
        return [collected[key] for key in sorted(collected)]

    async def _wait_final(self, after_id: int) -> tuple[list[object], bool]:
        """Chờ tới khi có >=1 tin bot không phải câu tạm rồi im FINAL_QUIET_S, hoặc hết CASE_CAP_S."""
        deadline = self.clock() + CASE_CAP_S
        collected: dict[int, object] = {}
        last_new: float | None = None
        have_final = False
        while self.clock() < deadline:
            async for message in self.client.iter_messages(
                self.bot, min_id=after_id, reverse=True, limit=100
            ):
                if not getattr(message, "out", False) and message.id not in collected:
                    collected[message.id] = message
                    last_new = self.clock()
                    if not is_interim(getattr(message, "raw_text", None) or ""):
                        have_final = True
            if have_final and last_new is not None and self.clock() - last_new >= FINAL_QUIET_S:
                break
            await self.sleep(0.5)
        return [collected[key] for key in sorted(collected)], have_final

    async def _send_text(self, text: str, sent: list[dict[str, Any]]) -> None:
        message = await self._call(lambda: self.client.send_message(self.bot, text))
        sent.append({"kind": "text", "id": message.id, "date": message.date, "chars": len(text)})

    async def _send_album(self, photos: Sequence[str], caption: str | None, sent: list[dict[str, Any]]) -> None:
        paths = [str(path) for path in photos]
        kwargs = {"caption": caption} if caption else {}
        result = await self._call(
            lambda: self.client.send_file(self.bot, paths, **kwargs), cost=len(paths)
        )
        for index, message in enumerate(_as_list(result)):
            sent.append({"kind": "photo", "id": message.id, "date": message.date,
                         "with_caption": bool(caption) and index == 0})

    async def _send_plan(self, plan: dict[str, Any]) -> list[dict[str, Any]]:
        sent: list[dict[str, Any]] = []
        mode, text, photos = plan["effective_mode"], plan["text"], plan["photos"]
        if mode == "album_with_caption":
            await self._send_album(photos, text, sent)
        elif mode == "album_then_text":
            await self._send_album(photos, None, sent)
            await self._send_text(text, sent)
        elif mode == "text_then_album":
            await self._send_text(text, sent)
            await self._send_album(photos, None, sent)
        else:
            await self._send_text(text, sent)
        return sent

    @staticmethod
    def _measure(sent: list[dict[str, Any]], replies: Sequence[object]) -> list[dict[str, Any]]:
        """Độ trễ mỗi tin bot = date tin bot - date tin cuối của ta gửi trước nó."""
        rows: list[dict[str, Any]] = []
        for reply in replies:
            before = [item for item in sent if item["id"] < reply.id]
            latency = None
            if before:
                anchor = max(before, key=lambda item: item["id"])
                latency = (reply.date - anchor["date"]).total_seconds()
            text = getattr(reply, "raw_text", None) or ""
            rows.append({"id": reply.id, "latency_s": latency, "text": text, "buttons": _buttons(reply)})
        return rows

    async def run_case(self, case: dict[str, Any]) -> dict[str, Any]:
        plan = plan_case(case)
        before = await self._latest_id()
        sent = await self._send_plan(plan)
        replies, have_final = await self._wait_final(before)
        rows = self._measure(sent, replies)
        first_photo = next((item for item in sent if item["kind"] == "photo"), None)
        ack_s = None
        if first_photo is not None:
            after = [row for row, msg in zip(rows, replies) if msg.id > first_photo["id"]]
            if after and after[0]["latency_s"] is not None:
                first_msg = next(msg for msg in replies if msg.id == after[0]["id"])
                ack_s = (first_msg.date - first_photo["date"]).total_seconds()
        trouble = any(TROUBLE in row["text"].casefold() for row in rows)
        over = [row["id"] for row in rows if row["latency_s"] is not None and row["latency_s"] > REPLY_LIMIT_S]
        latencies = [row["latency_s"] for row in rows if row["latency_s"] is not None]
        final_row = next((r for r in rows if not is_interim(r["text"])), None)
        final_latency = final_text = final_kind = None
        final_buttons: list[str] = []
        if final_row is not None:
            last_sent = max(sent, key=lambda item: item["id"])
            final_msg = next(m for m in replies if m.id == final_row["id"])
            final_latency = (final_msg.date - last_sent["date"]).total_seconds()
            final_text, final_buttons = final_row["text"][:300], final_row["buttons"]
            final_kind = classify_final(final_row["text"], final_buttons)
        result = {
            "id": plan["id"], "send_mode": plan["send_mode"], "effective_mode": plan["effective_mode"],
            "fallbacks": plan["fallbacks"], "bot_replies": len(rows),
            "max_latency_s": max(latencies) if latencies else None,
            "photo_ack_s": ack_s, "trouble": trouble, "over_limit": bool(over),
            "photo_ack_over": ack_s is not None and ack_s > ACK_LIMIT_S,
            "timeout_no_final": not have_final, "final_latency_s": final_latency,
            "final_text": final_text, "final_buttons": final_buttons, "final_kind": final_kind,
        }
        self.recorder.write({
            "event": "case_exchange", **result,
            "sent": [{k: (v.isoformat() if isinstance(v, datetime) else v) for k, v in item.items()}
                     for item in sent],
            "bot_messages": rows, "over_limit_ids": over,
        })
        # /huy để câu hỏi treo không rò sang ca sau; ghi lại phản hồi, không tính vào thống kê.
        mark = await self._latest_id()
        cancel = await self._call(lambda: self.client.send_message(self.bot, "/huy"))
        cancel_replies = await self._wait_quiet(mark)
        self.recorder.write({
            "event": "case_cancel", "id": plan["id"],
            "bot_messages": [
                {"id": row["id"], "text": row["text"], "buttons": row["buttons"], "latency_s":
                 (msg.date - cancel.date).total_seconds()}
                for row, msg in zip(self._measure([{"id": cancel.id, "date": cancel.date}], cancel_replies),
                                    cancel_replies)
            ],
        })
        return result

    async def run(self, cases: Sequence[dict[str, Any]]) -> list[dict[str, Any]]:
        results: list[dict[str, Any]] = []
        for index, case in enumerate(cases):
            if index:
                self.gap_sleeps.append(self.gap)
                await self.sleep(self.gap)
            self.out(f"[{index + 1}/{len(cases)}] {case['id']} ({case.get('send_mode')})")
            results.append(await self.run_case(case))
        summary = summarize(results)
        self.recorder.write({"event": "cases_summary", **summary})
        print_summary(summary, self.out)
        return results


def summarize(results: Sequence[dict[str, Any]]) -> dict[str, Any]:
    finals = [r["final_latency_s"] for r in results if r.get("final_latency_s") is not None]
    kinds = {k: 0 for k in FINAL_KINDS}
    for r in results:
        if r.get("final_kind"):
            kinds[r["final_kind"]] += 1
    return {
        "cases": list(results),
        "final": {
            "timeout_no_final": sum(1 for r in results if r.get("timeout_no_final")),
            "latency_median_s": statistics.median(finals) if finals else None,
            "latency_max_s": max(finals) if finals else None,
            "kinds": kinds,
        },
        "totals": {
            "cases": len(results),
            "cases_over_limit": sum(1 for r in results if r["over_limit"]),
            "photo_acks_over_limit": sum(1 for r in results if r["photo_ack_over"]),
            "trouble_count": sum(1 for r in results if r["trouble"]),
            "cases_no_reply": sum(1 for r in results if r["bot_replies"] == 0),
        },
    }


def print_summary(summary: dict[str, Any], out: Callable[[str], None] = print) -> None:
    out("Tóm tắt CASES:")
    for r in summary["cases"]:
        out(f"- {r['id']} mode={r['send_mode']} fallbacks={','.join(r['fallbacks']) or '-'} "
            f"replies={r['bot_replies']} max={r['max_latency_s']} ack={r['photo_ack_s']} "
            f"final={r.get('final_latency_s')}s/{r.get('final_kind')} timeout={'có' if r.get('timeout_no_final') else 'không'} "
            f"trục_trặc={'có' if r['trouble'] else 'không'} quá_hạn={'có' if r['over_limit'] else 'không'}")
    t = summary["totals"]
    out(f"Tổng: {t['cases']} ca; quá {REPLY_LIMIT_S:g}s: {t['cases_over_limit']}; "
        f"ack ảnh quá {ACK_LIMIT_S:g}s: {t['photo_acks_over_limit']}; "
        f"“trục trặc”: {t['trouble_count']}; ca không có trả lời: {t['cases_no_reply']}")
    f = summary["final"]
    out(f"Tin cuối: timeout_no_final={f['timeout_no_final']}; trễ trung vị={f['latency_median_s']}s; "
        f"lớn nhất={f['latency_max_s']}s; loại: " + ", ".join(f"{k}={v}" for k, v in f["kinds"].items()))
