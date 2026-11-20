"""Chạy các kịch bản thử luồng môi giới trên Telegram thật bằng Telethon."""

from __future__ import annotations

import argparse
import asyncio
import sys
import tempfile
import time
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Awaitable, Callable, Sequence, TypeVar

from telethon import TelegramClient, functions
from telethon.errors import FloodWaitError
from telethon.tl.types import DocumentAttributeVideo

import cases_mode
from common import (
    JsonlRecorder,
    SESSION_PATH,
    TRIAL_VIDEO_DURATION_S,
    TRIAL_VIDEO_HEIGHT,
    TRIAL_VIDEO_WIDTH,
    TrialConfigError,
    configure_utf8_stdio,
    extract_saved_identifiers,
    generate_trial_images,
    generate_trial_video,
    grade_expectation,
    latency_bursts,
    read_env,
    safe_bot_username,
    validate_secret_locations,
)


SOURCE_TITLE = "TrueNest trial source"
STEP_TIMEOUT = 60.0
MIN_ACTION_INTERVAL = 1.0
MAX_MESSAGES = 200
LATE_PHOTO_DELAY = 65.0

GUIDEDPHOTO_LABELS = {
    "listings_menu": "Quản lý căn",
    "new_listing": "Nhập căn",
    "guided_mode": "✍️ Nhập từ đầu (em hỏi từng bước)",
    "bedrooms": "2PN",
    "bathrooms": "2",
    "ptype": "Căn hộ dịch vụ",
    "skip": "Bỏ qua",
    "furnishing": "Full",
    "pet": "Có",
    "availability": "✅ Trống sẵn",
    "lease_min": "12 tháng",
    "deposit": "1 tháng",
    "pay_schedule": "Hàng tháng",
    "amenities_done": "✅ Xong",
}


def local_bot_process_fingerprint() -> tuple[tuple[int, float], ...]:
    """PID/thời điểm tạo của tiến trình bot.py trong đúng worktree, nếu thấy."""
    try:
        import psutil
    except ImportError:
        return ()
    root = Path(__file__).resolve().parents[2]
    found: list[tuple[int, float]] = []
    for process in psutil.process_iter(("pid", "create_time", "cmdline")):
        try:
            cmdline = process.info.get("cmdline") or []
            if not any(Path(str(arg)).name.casefold() == "bot.py" for arg in cmdline):
                continue
            if Path(process.cwd()).resolve() != root:
                continue
            found.append((int(process.info["pid"]), float(process.info["create_time"])))
        except (OSError, psutil.Error):
            continue
    return tuple(sorted(found))

POST_A = (
    "Cho thuê căn hộ 2 phòng ngủ đường Võ Nguyên Giáp, phường Mỹ An, quận Ngũ Hành Sơn.\n"
    "Giá 12tr/tháng, đã gồm phí quản lý. Full nội thất, có ban công, thang máy, cho nuôi thú cưng.\n"
    "Trống từ 15/11. Liên hệ: 0900000000"
)
POST_B = "Cho thuê studio gần biển Mỹ Khê, đường Hồ Nghinh, có bếp, máy giặt, ban công. Trống ngay."
POST_B_NO_DATE = "Cho thuê studio gần biển Mỹ Khê, đường Hồ Nghinh, có bếp, máy giặt, ban công."
POST_C = (
    "Cho thuê nhà nguyên căn 3 phòng ngủ đường Nguyễn Văn Thoại, giá 18tr/tháng, "
    "sân đậu ô tô, trống từ 1/12. Liên hệ 0900000000"
)
POST_D = (
    "Cho thuê căn hộ 1 phòng ngủ đường An Thượng 4, giá 9tr/tháng, ban công, "
    "trống từ 20/12. Liên hệ 0900000000"
)
# Bài D2 = cùng căn với D (cùng đường, quận, số PN, giá) nhưng KHÁC chữ mô tả, để không đụng
# luật "repeat" (cùng chữ + cùng ảnh trong 10 phút chỉ trả "đã nhận rồi"). Giữ tên đường
# "An Thượng 4" vì hai bài khác tên đường thì bot không hỏi trùng nữa (d42e8a8).
POST_D2 = (
    "Căn hộ 1 phòng ngủ đường An Thượng 4 cần cho thuê, giá 9tr/tháng, có ban công thoáng, "
    "nhà sạch sẽ, trống từ 20/12. Liên hệ 0900000000"
)
POST_GUIDED = (
    "Cho thuê căn hộ 2 phòng ngủ đường Trần Bạch Đằng, phường Ngũ Hành Sơn, "
    "giá 14tr/tháng, full nội thất, ban công, trống ngay. Liên hệ 0900000000"
)
POST_VIDEO = (
    "Cho thuê căn hộ 1 phòng ngủ đường Lê Quang Đạo, phường Ngũ Hành Sơn, "
    "giá 10tr/tháng, full nội thất, trống ngay. Liên hệ 0900000000"
)

def make_run_tag(now: float | None = None) -> str:
    """Dấu riêng của lần chạy: 5 chữ cái in hoa theo giây chạy (chỉ chữ, không số để
    parser không đọc nhầm thành giá/số phòng/ngày). Lặp lại sau ~137 ngày."""
    value = int(time.time() if now is None else now)
    letters = []
    for _ in range(5):
        value, rest = divmod(value, 26)
        letters.append(chr(ord("A") + rest))
    return "".join(reversed(letters))


def make_posts(tag: str) -> dict[str, str]:
    """Bài mẫu của một lần chạy: thêm đúng một câu 'Ghi chú nội bộ: <tag>' vào cuối.
    Mọi trường kiểm (đường, giá, số phòng, ngày) giữ nguyên. Cùng tag thì cùng chữ,
    nên bài gửi lặp CỐ Ý trong một lần chạy vẫn trùng nhau; khác tag thì không trùng."""
    note = f" Ghi chú nội bộ: {tag}."
    return {
        "A": POST_A + note, "B": POST_B + note, "B_NO_DATE": POST_B_NO_DATE + note,
        "C": POST_C + note, "D": POST_D + note, "D2": POST_D2 + note,
        "GUIDED": POST_GUIDED + note, "VIDEO": POST_VIDEO + note, "RENT": RENT_REQUEST,
    }


RENT_REQUEST = "Cần thuê căn hộ 2 phòng ngủ khu Mỹ Khê, ngân sách 10tr, dọn vào đầu tháng 12"


SCENARIOS: dict[str, dict[str, object]] = {
    "1": {
        "title": "Dán bài A, AI đọc trường",
        "expect": {
            "must_see": [["căn hộ"], ["2 phòng ngủ", "2 pn", "2pn"], ["15/11"],
                         ["12tr", "12 tr", "12.000.000"], ["Võ Nguyên Giáp"], ["Đã nhận ảnh"], ["Đã lưu ✅", "lưu nháp",
                                                       # Thiếu trường thì bot đúng khi báo thiếu và
                                                       # mở form mini app, không hỏi từng trường.
                                                       "Căn còn thiếu", "Mở form bổ sung"]],
            "must_not_see": [], "min_buttons": 1,
        },
    },
    "2": {
        "title": "Reply thẻ tóm tắt để bổ sung",
        "expect": {
            "must_see": [["Em cập nhật rồi nhé"], ["5,9tr", "5.900.000"], ["Hồ Nghinh"]],
            "must_not_see": [], "min_buttons": 1,
            "manual_checks": [
                "Hai tin reply không được báo quá ngắn/nhận bài mới; tin đối chứng không reply được đi đường cũ."
            ],
        },
    },
    "3": {
        "title": "Forward album rồi forward chữ",
        "expect": {
            "must_see": [["Nguyễn Văn Thoại"], ["3 ảnh", "ảnh"]],
            "must_not_see": ["Ảnh này cho tin", "Nhận 3 ảnh!"], "min_buttons": 1,
        },
    },
    "4": {
        "title": "Forward album khi có căn mới lưu",
        "expect": {
            "must_see": [["An Thượng 4"], ["9tr", "9 tr", "9.000.000"]],
            "must_not_see": ["Ảnh này cho tin"], "min_buttons": 1,
        },
    },
    "5": {
        "title": "Ảnh đơn tới trễ sau album",
        "expect": {
            "must_see": [["ảnh", "đã thêm"]],
            "must_not_see": ["Đã thêm 0 ảnh"], "min_buttons": 0,
        },
    },
    "6": {
        "title": "Hai bài liên tiếp, trùng, cần thuê",
        "expect": {
            # TODO-OWNER: kỳ vọng ["Nguyễn Văn Thoại"] nghi lỗi thời. Bài C là chữ không ảnh,
            # bot giữ chờ ảnh ("Đang chờ ảnh cho tin ...", feat_intake.py:1673) và không nêu
            # tên đường. Đề xuất thay bằng [["Đang chờ ảnh", "chờ ảnh"]]. Chưa nới theo lệnh.
            "must_see": [["Võ Nguyên Giáp"], ["Nguyễn Văn Thoại"],
                         ["có vẻ giống tin"], ["Vẫn tạo tin mới"], ["thêm khách", "nhu cầu"]],
            "must_not_see": [], "min_buttons": 1,
        },
    },
    "7": {
        "title": "Câu ngày trống ngắn",
        "expect": {
            "must_see": [["15/12"], ["1/12", "01/12"]],
            "must_not_see": ["Đã thêm 0 ảnh"], "min_buttons": 1,
        },
    },
    "GUIDEDPHOTO": {
        "title": "Luồng từng bước: ảnh ở bước ảnh đi theo bài dán đầy đủ",
        "expect": {
            "must_see": [
                # utils.py:787 — câu mở đầu thật của thẻ tóm tắt trước khi lưu.
                ["Em tóm tắt lại tin này nhé:"],
                # utils.py:879 — thẻ phải đếm đúng hai ảnh đã gửi ở bước ảnh.
                ["📸 Ảnh: 2 ảnh"],
                # feat_intake.py:5803-5804 — phần trả lời guided dở được giữ riêng.
                ["Em đã giữ phần tin đang nhập thành nháp rồi nhé ✓"],
            ],
            "must_not_see": [
                # feat_intake.py:3425-3426 — nếu ảnh không đi theo bài, bot sẽ hỏi lại câu này.
                "Em nhận bài mới rồi! Anh gửi ảnh ngay sau tin này (trong 5 giây) giúp em nhé 📥",
                # feat_intake.py:3425-3426 — cùng câu thật khi hồ sơ dùng đại từ “chị”.
                "Em nhận bài mới rồi! Chị gửi ảnh ngay sau tin này (trong 5 giây) giúp em nhé 📥",
            ],
            "min_buttons": 1,
        },
    },
    "LONEVIDEO": {
        "title": "Video lẻ có caption rồi video lẻ không caption",
        "expect": {
            "must_see": [
                # feat_intake.py:4259 — ghi chú dùng cho caption video được route như typed post.
                ["🎬 Em lấy chữ kèm video rồi; video em chưa lưu được, chỉ lưu ảnh nhé."],
                # utils.py:787 — caption đã đi hết typed-post path và tạo thẻ tóm tắt.
                ["Em tóm tắt lại tin này nhé:"],
                # bot.py:407 — phản hồi thật cho video lẻ không caption.
                ["🎬 Video em chưa lưu được ạ. Gửi ảnh giúp em nhé, em cần ảnh để lưu tin."],
            ],
            "must_not_see": [
                # bot.py:401-403 — fallback media cũ không được dùng cho hai video lẻ.
                "Em hiểu chữ và ảnh ạ. Gửi chữ hoặc ảnh để em xử lý nhé.",
            ],
            "min_buttons": 1,
        },
    },
    "TEXTFIRST": {
        "title": "Forward chữ rồi album cùng người",
        "expect": {
            "must_see": [["có vẻ giống tin"], ["lưu nháp", "ghép ảnh", "bài nào"]],
            "must_not_see": [], "min_buttons": 2,
        },
    },
    "DUPUPDATE": {
        "title": "Forward lại bài đã lưu kèm album, bấm Cập nhật căn cũ",
        "expect": {
            # Câu thật: feat_intake.py dup_action_cb nhánh update -> "Em đã nhận lựa chọn
            # cập nhật căn cũ ✓", rồi "Em đã cập nhật căn cũ rồi nhé ✓" (hoặc hỏi Đổi/Giữ
            # khi có trường lệch). Cần kịch bản 4 đã lưu bài D trong cùng lần chạy.
            "must_see": [["có vẻ giống tin"], ["Cập nhật căn cũ"],
                         ["Em đã nhận lựa chọn cập nhật căn cũ", "Em đã cập nhật căn cũ",
                          "Đổi hay Giữ"]],
            "must_not_see": [], "min_buttons": 1,
        },
    },
    # OLDPHOTO: bỏ. Cửa sổ LATE_PHOTO_AUTO_WINDOW = 600 s (db/paste_drafts.py) tính theo
    # created_at của nháp; thử không thể rút ngắn mà không đụng code sản phẩm/đồng hồ DB.
}


def all_scenario_names() -> list[str]:
    """Thứ tự --all; hai ca mới chạy sau DUPUPDATE theo brief 07/11."""
    names = [name for name in SCENARIOS
             if name not in ("GUIDEDPHOTO", "LONEVIDEO")]
    return [*names, "GUIDEDPHOTO", "LONEVIDEO"]


@dataclass
class SourceBatch:
    channel: object
    group: object
    group_text: dict[str, object]
    group_album: list[object]
    image_paths: list[Path]
    video_path: Path
    d2_text: object = None
    d2_album: list[object] = field(default_factory=list)


T = TypeVar("T")


def _buttons(message: object) -> list[str]:
    labels: list[str] = []
    for row in getattr(message, "buttons", None) or []:
        for button in row:
            text = getattr(button, "text", "")
            if text:
                labels.append(text)
    return labels


class TrialRunner:
    def __init__(self, client: TelegramClient, bot: object, recorder: JsonlRecorder,
                 run_tag: str | None = None, *,
                 clock: Callable[[], datetime] | None = None,
                 restart_probe: Callable[[], object] | None = None):
        self.run_tag = run_tag or make_run_tag()
        self.posts = make_posts(self.run_tag)
        self.client = client
        self.bot = bot
        self.recorder = recorder
        self.last_action = 0.0
        self.message_count = 0
        self.scenario_texts: list[str] = []
        self.scenario_buttons: list[str] = []
        self.saved_identifiers: list[str] = []
        self.have_recent_listing = False
        self.pending_sent: list[dict[str, object]] = []
        self.scenario_start_ids: list[tuple[str, int]] = []
        self.seen_buttons: dict[int, list[str]] = {}
        self.clock = clock or (lambda: datetime.now(timezone.utc))
        self.restart_probe = restart_probe or local_bot_process_fingerprint
        self._bot_process_fingerprint = self.restart_probe()
        self._restart_outage = False
        self.current_scenario: str | None = None
        self.timing_markers: list[dict[str, object]] = []
        self.restart_markers: list[dict[str, object]] = []
        self.scenario_windows: dict[str, tuple[datetime, datetime]] = {}

    def _poll_restart(self) -> None:
        current = self.restart_probe()
        previous = self._bot_process_fingerprint
        if current == previous:
            return
        self._bot_process_fingerprint = current
        if previous and not current:
            self._restart_outage = True
            self.mark_restart("RESTART (bot dừng/khởi động lại)")
        elif previous and current:
            self.mark_restart("RESTART (PID bot đổi)")
        elif current and self._restart_outage:
            self._restart_outage = False

    def mark_restart(self, label: str = "RESTART") -> None:
        """Gắn restart vào ca đang chạy; dùng cả cho detector và restart chủ động."""
        if not self.current_scenario:
            return
        marker = {"scenario": self.current_scenario,
                  "date": self.clock(), "label": label}
        self.restart_markers.append(marker)
        self.recorder.write({"event": "restart", "scenario": self.current_scenario,
                             "detected_at": marker["date"].isoformat(), "label": label})

    def record_action_time(
        self, scenario: str, kind: str, *, dispatched_at: datetime | None = None
    ) -> None:
        self.timing_markers.append(
            {"scenario": scenario, "date": dispatched_at or self.clock(), "kind": kind})

    def consume_pending_sent(self) -> list[dict[str, object]]:
        pending = self.pending_sent
        self.pending_sent = []
        return pending

    async def _throttle(self) -> None:
        self._poll_restart()
        delay = MIN_ACTION_INTERVAL - (time.monotonic() - self.last_action)
        if delay > 0:
            await asyncio.sleep(delay)

    async def call(
        self, operation: Callable[[], Awaitable[T]], *, cost: int = 1,
        on_dispatch: Callable[[], None] | None = None,
    ) -> T:
        if self.message_count + cost > MAX_MESSAGES:
            raise RuntimeError(f"Chạm giới hạn {MAX_MESSAGES} tin/thao tác trong một lần chạy.")
        await self._throttle()
        while True:
            try:
                if on_dispatch is not None:
                    on_dispatch()
                result = await operation()
                self.last_action = time.monotonic()
                self.message_count += cost
                return result
            except FloodWaitError as exc:
                wait_seconds = max(1, int(exc.seconds))
                self.recorder.write({"event": "flood_wait", "seconds": wait_seconds})
                print(f"Telegram yêu cầu chờ {wait_seconds} giây (FloodWait).")
                await asyncio.sleep(wait_seconds)

    async def latest_id(self) -> int:
        messages = await self.client.get_messages(self.bot, limit=1)
        return int(messages[0].id) if messages else 0

    async def wait_bot(self, after_id: int, sent_at: float) -> list[object]:
        deadline = time.monotonic() + STEP_TIMEOUT
        collected: dict[int, object] = {}
        last_new: float | None = None
        while time.monotonic() < deadline:
            self._poll_restart()
            async for message in self.client.iter_messages(
                self.bot, min_id=after_id, reverse=True, limit=100
            ):
                if not getattr(message, "out", False) and message.id not in collected:
                    collected[message.id] = message
                    last_new = time.monotonic()
            if collected and last_new is not None and time.monotonic() - last_new >= 2.0:
                break
            await asyncio.sleep(0.5)
        messages = [collected[key] for key in sorted(collected)]
        texts = [(getattr(message, "raw_text", None) or "") for message in messages]
        labels = [label for message in messages for label in _buttons(message)]
        for message in messages:
            self.seen_buttons.setdefault(message.id, _buttons(message))
        self.scenario_texts.extend(texts)
        self.scenario_buttons.extend(labels)
        for value in extract_saved_identifiers(texts):
            if value not in self.saved_identifiers:
                self.saved_identifiers.append(value)
        self.recorder.write({
            "event": "exchange",
            "sent": self.consume_pending_sent(),
            "bot_messages": [
                {"id": message.id, "date": message.date.isoformat(), "text": text, "buttons": _buttons(message)}
                for message, text in zip(messages, texts)
            ],
            "timed_out": not bool(messages),
        })
        return messages

    def record_sent(self, scenario: str, kind: str, **shape: object) -> None:
        sent = {"kind": kind, **shape}
        self.pending_sent.append(sent)
        self.recorder.write({
            "event": "sent", "scenario": scenario,
            "sent": sent, "message_count": self.message_count,
        })

    async def send_text(
        self, scenario: str, text: str, *, reply_to: int | None = None, wait: bool = True
    ) -> list[object]:
        before = await self.latest_id()
        started = time.monotonic()
        message = await self.call(
            lambda: self.client.send_message(self.bot, text, reply_to=reply_to)
        )
        self.record_sent(scenario, "text", chars=len(text), reply_to=reply_to, id=message.id)
        return await self.wait_bot(before, started) if wait else []

    async def send_photo(
        self, scenario: str, path: Path, *, wait: bool = True
    ) -> list[object]:
        before = await self.latest_id()
        started = time.monotonic()
        message = await self.call(lambda: self.client.send_file(self.bot, str(path)))
        self.record_sent(scenario, "photo", count=1, id=message.id, dimensions="960x800")
        return await self.wait_bot(before, started) if wait else []

    async def send_video(
        self, scenario: str, path: Path, *, caption: str | None = None
    ) -> list[object]:
        before = await self.latest_id()
        started = time.monotonic()
        video_attribute = DocumentAttributeVideo(
            duration=TRIAL_VIDEO_DURATION_S,
            w=TRIAL_VIDEO_WIDTH,
            h=TRIAL_VIDEO_HEIGHT,
            supports_streaming=True,
        )
        message = await self.call(lambda: self.client.send_file(
            self.bot,
            str(path),
            caption=caption,
            attributes=[video_attribute],
            mime_type="video/mp4",
            supports_streaming=True,
        ))
        self.record_sent(
            scenario, "video", id=message.id, caption_chars=len(caption or ""))
        return await self.wait_bot(before, started)

    async def forward(
        self, scenario: str, messages: Sequence[object], source: object, *, wait: bool = True
    ) -> list[object]:
        before = await self.latest_id()
        started = time.monotonic()
        ids = [int(getattr(message, "id")) for message in messages]
        result = await self.call(
            lambda: self.client.forward_messages(
                self.bot, ids, from_peer=source, as_album=len(ids) > 1
            ),
            cost=len(ids),
        )
        forwarded = list(result) if isinstance(result, (list, tuple)) else [result]
        self.record_sent(
            scenario, "forward_album" if len(ids) > 1 else "forward_text",
            count=len(ids), ids=[message.id for message in forwarded],
        )
        return await self.wait_bot(before, started) if wait else []

    async def click_label(self, scenario: str, labels: Sequence[str]) -> list[object]:
        wanted = [label.casefold() for label in labels]
        # Run 6/11 btn3: the bot was quiet 4 s while the AI read the post, the
        # card was not there yet, and this clicked "Đúng rồi, lưu tin" on a
        # card left from the previous run. Only messages of this scenario
        # count, and wait for the button to appear.
        floor = int(getattr(self, "scenario_floor", 0) or 0)

        def has_wanted(message: object) -> bool:
            return any(
                any(token == label.casefold() or token in label.casefold() for token in wanted)
                for label in _buttons(message))

        find_deadline = time.monotonic() + STEP_TIMEOUT
        while True:
            self._poll_restart()
            messages = [m for m in await self.client.get_messages(self.bot, limit=25)
                        if int(m.id) > floor]
            if any(has_wanted(m) for m in messages) or time.monotonic() >= find_deadline:
                break
            await asyncio.sleep(1.0)
        # btn5 scenario 1: the card came while waiting here, so it was clicked
        # but never graded. Record bot messages not yet seen.
        late = sorted((m for m in messages if not getattr(m, "out", False)
                       and m.id not in self.seen_buttons), key=lambda m: m.id)
        if late:
            late_texts = [(getattr(m, "raw_text", None) or "") for m in late]
            for m in late:
                self.seen_buttons.setdefault(m.id, _buttons(m))
            self.scenario_texts.extend(late_texts)
            self.scenario_buttons.extend(label for m in late for label in _buttons(m))
            for value in extract_saved_identifiers(late_texts):
                if value not in self.saved_identifiers:
                    self.saved_identifiers.append(value)
            self.recorder.write({
                "event": "exchange", "sent": [], "late": True,
                "bot_messages": [{"id": m.id, "text": t, "buttons": _buttons(m)}
                                 for m, t in zip(late, late_texts)],
                "timed_out": False})
        for message in messages:
            for row in getattr(message, "buttons", None) or []:
                for button in row:
                    label = (getattr(button, "text", "") or "").strip()
                    if any(token == label.casefold() or token in label.casefold() for token in wanted):
                        before = await self.latest_id()
                        started = time.monotonic()
                        old_fingerprint = (
                            getattr(message, "raw_text", "") or "", tuple(_buttons(message))
                        )
                        dispatched_at: list[datetime] = []
                        await self.call(
                            lambda b=button: b.click(),
                            on_dispatch=lambda: dispatched_at.append(self.clock()),
                        )
                        self.record_action_time(
                            scenario, "inline_click", dispatched_at=dispatched_at[-1])
                        self.record_sent(scenario, "inline_click", label=label, message_id=message.id)
                        deadline = time.monotonic() + STEP_TIMEOUT
                        while time.monotonic() < deadline:
                            self._poll_restart()
                            watched = await self.client.get_messages(self.bot, ids=message.id)
                            current = watched if not isinstance(watched, list) else watched[0]
                            new_messages = [
                                item async for item in self.client.iter_messages(
                                    self.bot, min_id=before, reverse=True, limit=100
                                ) if not getattr(item, "out", False)
                            ]
                            current_fingerprint = (
                                getattr(current, "raw_text", "") or "", tuple(_buttons(current))
                            ) if current else old_fingerprint
                            if new_messages or current_fingerprint != old_fingerprint:
                                evidence = new_messages or ([current] if current else [])
                                texts = [(getattr(item, "raw_text", None) or "") for item in evidence]
                                button_labels = [item for msg in evidence for item in _buttons(msg)]
                                self.scenario_texts.extend(texts)
                                self.scenario_buttons.extend(button_labels)
                                for value in extract_saved_identifiers(texts):
                                    if value not in self.saved_identifiers:
                                        self.saved_identifiers.append(value)
                                self.recorder.write({
                                    "event": "exchange",
                                    "sent": self.consume_pending_sent(),
                                    "bot_messages": [
                                        {"id": item.id, "text": text, "buttons": _buttons(item)}
                                        for item, text in zip(evidence, texts)
                                    ],
                                    "timed_out": False,
                                    "edited_message": not bool(new_messages),
                                })
                                return evidence
                            await asyncio.sleep(0.5)
                        self.recorder.write({
                            "event": "exchange",
                            "sent": self.consume_pending_sent(),
                            "bot_messages": [], "timed_out": True, "after_inline_click": label,
                        })
                        return []
        self.recorder.write({
            "event": "button_not_found", "scenario": scenario, "wanted_labels": list(labels),
        })
        return []

    async def newest_summary_id(self) -> int | None:
        messages = await self.client.get_messages(self.bot, limit=30)
        for message in messages:
            text = (getattr(message, "raw_text", "") or "").casefold()
            if "tóm tắt" in text or ("giá" in text and getattr(message, "buttons", None)):
                return int(message.id)
        return None

    async def _source_entity(self, *, megagroup: bool) -> object:
        async for dialog in self.client.iter_dialogs():
            entity = dialog.entity
            if dialog.name == SOURCE_TITLE and bool(getattr(entity, "megagroup", False)) == megagroup:
                if megagroup or bool(getattr(entity, "broadcast", False)):
                    return entity
        result = await self.call(lambda: self.client(functions.channels.CreateChannelRequest(
            title=SOURCE_TITLE,
            about="Nguồn riêng tư cho thử TrueNest; chỉ chứa dữ liệu giả.",
            megagroup=megagroup,
        )))
        return result.chats[0]

    async def prepare_source(
        self, image_paths: list[Path], video_path: Path,
        d2_paths: list[Path] | None = None,
    ) -> SourceBatch:
        channel = await self._source_entity(megagroup=False)
        group = await self._source_entity(megagroup=True)
        group_text: dict[str, object] = {}
        group_album: list[object] = []
        for entity, keep in ((channel, False), (group, True)):
            texts: dict[str, object] = {}
            for key in ("A", "B", "C", "D"):
                value = self.posts[key]
                sent = await self.call(lambda e=entity, v=value: self.client.send_message(e, v))
                texts[key] = sent
            album = await self.call(
                lambda e=entity: self.client.send_file(e, [str(path) for path in image_paths]),
                cost=len(image_paths),
            )
            if keep:
                group_text = texts
                group_album = list(album)
        d2_text: object = None
        d2_album: list[object] = []
        if d2_paths:
            # Bài D2 + ảnh khác hẳn (băm khác) chỉ nằm ở nhóm, dùng cho DUPUPDATE.
            d2_text = await self.call(lambda: self.client.send_message(group, self.posts["D2"]))
            d2_album = list(await self.call(
                lambda: self.client.send_file(group, [str(path) for path in d2_paths]),
                cost=len(d2_paths),
            ))
        self.recorder.write({
            "event": "source_ready", "title": SOURCE_TITLE, "run_tag": self.run_tag,
            "channel_id": getattr(channel, "id", None), "group_id": getattr(group, "id", None),
            "album_count": len(group_album),
        })
        return SourceBatch(
            channel, group, group_text, group_album, image_paths, video_path,
            d2_text, d2_album)

    async def save_if_offered(self, scenario: str) -> None:
        result = await self.click_label(scenario, ["Đúng rồi", "Lưu tin", "Lưu"])
        if result:
            self.have_recent_listing = True

    async def establish_forward_listing(self, scenario: str, source: SourceBatch) -> None:
        await self.forward(scenario, source.group_album[:3], source.group, wait=False)
        await asyncio.sleep(2.1)
        await self.forward(scenario, [source.group_text["C"]], source.group)
        await self.save_if_offered(scenario)
        self.have_recent_listing = True

    async def scenario_1(self, source: SourceBatch) -> None:
        await self.send_text("1", self.posts["A"])
        await self.send_photo("1", source.image_paths[0])
        await self.save_if_offered("1")

    async def scenario_2(self, source: SourceBatch) -> None:
        await self.send_text("2", self.posts["B"])
        await self.send_photo("2", source.image_paths[1])
        summary_id = await self.newest_summary_id()
        await self.send_text("2", "Giá 5,9tr", reply_to=summary_id)
        updated_id = await self.newest_summary_id()
        await self.send_text("2", "2 phòng ngủ đường Hồ Nghinh", reply_to=updated_id)
        await self.send_text("2", "Giá 5,9tr")
        await self.save_if_offered("2")

    async def scenario_3(self, source: SourceBatch) -> None:
        await self.establish_forward_listing("3", source)

    async def scenario_4(self, source: SourceBatch) -> None:
        if not self.have_recent_listing:
            await self.establish_forward_listing("4", source)
        await self.forward("4", source.group_album[3:6], source.group, wait=False)
        await asyncio.sleep(2.1)
        await self.forward("4", [source.group_text["D"]], source.group)
        await self.save_if_offered("4")
        self.have_recent_listing = True

    async def scenario_5(self, source: SourceBatch) -> None:
        if not self.have_recent_listing:
            await self.establish_forward_listing("5", source)
        self.recorder.write({"event": "intentional_delay", "scenario": "5",
                             "seconds": LATE_PHOTO_DELAY, "reason": "ảnh trễ 1–2 phút"})
        await asyncio.sleep(LATE_PHOTO_DELAY)
        await self.send_photo("5", source.image_paths[7])

    async def scenario_6(self, source: SourceBatch) -> None:
        await self.send_text("6", self.posts["A"], wait=False)
        await self.send_text("6", self.posts["C"])
        await self.send_text("6", self.posts["A"])
        await self.click_label("6", ["Vẫn tạo tin mới"])
        await self.send_text("6", self.posts["RENT"])

    async def scenario_7(self, source: SourceBatch) -> None:
        await self.send_text("7", self.posts["B_NO_DATE"])
        await self.send_photo("7", source.image_paths[5])
        summary_id = await self.newest_summary_id()
        await self.send_text("7", "khách đang thuê tới 15/12", reply_to=summary_id)
        await self.save_if_offered("7")
        second = self.posts["B_NO_DATE"].replace("Hồ Nghinh", "Hà Bổng")
        await self.send_text("7", second)
        await self.send_photo("7", source.image_paths[6])
        second_summary = await self.newest_summary_id()
        await self.send_text("7", "hết hợp đồng tháng 12", reply_to=second_summary)
        await self.save_if_offered("7")

    async def scenario_textfirst(self, source: SourceBatch) -> None:
        await self.forward("TEXTFIRST", [source.group_text["C"]], source.group, wait=False)
        await self.forward("TEXTFIRST", source.group_album[:3], source.group)
        # Text C repeats a home saved earlier in this run, so the bot asks the
        # duplicate question and joins the album to it (DUPHELDALBUM). Answer
        # it, or the open question leaks into the next scenario (run 6/11).
        await self.click_label("TEXTFIRST", ["Vẫn tạo tin mới"])
        await self.save_if_offered("TEXTFIRST")

    async def scenario_dupupdate(self, source: SourceBatch) -> None:
        # Kịch bản 4 đã lưu bài D + album[3:6] trong CÙNG lần chạy. Gửi lại y hệt sẽ đụng luật
        # "repeat" (cùng chữ + cùng ảnh trong 10 phút). Nên forward bài D2 (chữ khác, cùng
        # đường/quận/PN/giá) kèm ảnh khác để bot đi vào nhánh hỏi trùng theo trường.
        if not source.d2_album or source.d2_text is None:
            raise RuntimeError("Thiếu bài D2/ảnh D2; prepare_source cần d2_paths cho DUPUPDATE.")
        await self.forward("DUPUPDATE", source.d2_album, source.group, wait=False)
        await asyncio.sleep(2.1)
        await self.forward("DUPUPDATE", [source.d2_text], source.group)
        await self.click_label("DUPUPDATE", ["Cập nhật căn cũ"])

    async def _guided_click(self, labels: Sequence[str]) -> None:
        if not await self.click_label("GUIDEDPHOTO", labels):
            raise RuntimeError(
                "Không tìm thấy nút guided bắt buộc: " + " / ".join(labels))

    async def scenario_guidedphoto(self, source: SourceBatch) -> None:
        await self.send_text("GUIDEDPHOTO", "/menu")
        await self._guided_click([GUIDEDPHOTO_LABELS["listings_menu"]])
        await self._guided_click([GUIDEDPHOTO_LABELS["new_listing"]])
        await self._guided_click([GUIDEDPHOTO_LABELS["guided_mode"]])
        await self._guided_click([GUIDEDPHOTO_LABELS["bedrooms"]])
        await self._guided_click([GUIDEDPHOTO_LABELS["bathrooms"]])
        await self._guided_click([GUIDEDPHOTO_LABELS["ptype"]])
        await self.send_text("GUIDEDPHOTO", "14tr")
        await self._guided_click([GUIDEDPHOTO_LABELS["skip"]])  # diện tích
        await self._guided_click([GUIDEDPHOTO_LABELS["skip"]])  # phường/xã
        await self._guided_click([GUIDEDPHOTO_LABELS["skip"]])  # đường
        await self._guided_click([GUIDEDPHOTO_LABELS["skip"]])  # landmark
        await self.send_text(
            "GUIDEDPHOTO", f"Ghi chú nội bộ: {self.run_tag}")  # số nhà/tòa nhà
        await self._guided_click([GUIDEDPHOTO_LABELS["skip"]])  # tầng
        await self._guided_click([GUIDEDPHOTO_LABELS["furnishing"]])
        await self._guided_click([GUIDEDPHOTO_LABELS["pet"]])
        await self._guided_click([GUIDEDPHOTO_LABELS["availability"]])
        await self._guided_click([GUIDEDPHOTO_LABELS["lease_min"]])
        await self._guided_click([GUIDEDPHOTO_LABELS["deposit"]])
        await self._guided_click([GUIDEDPHOTO_LABELS["pay_schedule"]])
        await self._guided_click([GUIDEDPHOTO_LABELS["amenities_done"]])
        await self.send_photo("GUIDEDPHOTO", source.image_paths[0], wait=False)
        await self.send_photo("GUIDEDPHOTO", source.image_paths[1], wait=False)
        await asyncio.sleep(2.1)
        await self.send_text("GUIDEDPHOTO", self.posts["GUIDED"])
        await self.save_if_offered("GUIDEDPHOTO")
        await self.send_text("GUIDEDPHOTO", "/huy")

    async def scenario_lonevideo(self, source: SourceBatch) -> None:
        await self.send_video(
            "LONEVIDEO", source.video_path, caption=self.posts["VIDEO"])
        await self.send_photo("LONEVIDEO", source.image_paths[2])
        await self.save_if_offered("LONEVIDEO")
        await self.send_text("LONEVIDEO", "/huy")
        await self.send_video("LONEVIDEO", source.video_path)

    async def run_scenario(self, name: str, source: SourceBatch) -> None:
        self.scenario_texts = []
        self.scenario_buttons = []
        info = SCENARIOS[name]
        print(f"\n[{name}] {info['title']}")
        self.recorder.write({"event": "scenario_start", "scenario": name, "expected": info["expect"]})
        method_name = f"scenario_{name.lower()}"
        self.scenario_floor = await self.latest_id()
        self.scenario_start_ids.append((name, self.scenario_floor))
        started_at = self.clock()
        self.current_scenario = name
        try:
            await getattr(self, method_name)(source)
        finally:
            finished_at = self.clock()
            self.scenario_windows[name] = (started_at, finished_at)
            self.current_scenario = None
        verdict = grade_expectation(self.scenario_texts, self.scenario_buttons, info["expect"])
        self.recorder.write({
            "event": "scenario_verdict", "scenario": name,
            "expected": info["expect"], "verdict": verdict.as_dict(),
            "evidence": {"bot_text_count": len(self.scenario_texts),
                         "button_labels": self.scenario_buttons},
        })
        print(f"Kết quả tự chấm: {verdict.status}")
        if verdict.missing_groups:
            print("  Chưa thấy: " + "; ".join(" / ".join(group) for group in verdict.missing_groups))

    async def latency_summary(self) -> bool:
        """Bảng độ trễ theo giờ Telegram của từng kịch bản; True khi mọi đợt đạt."""
        if not self.scenario_start_ids:
            return True
        first = self.scenario_start_ids[0][1]
        history = [
            {"id": m.id, "out": bool(m.out), "date": m.date,
             "text": getattr(m, "raw_text", "") or "",
             "buttons": self.seen_buttons.get(m.id) or _buttons(m)}
            async for m in self.client.iter_messages(self.bot, min_id=first, reverse=True)
        ]
        bounds = self.scenario_start_ids + [("", 1 << 62)]
        all_ok = True
        print("\nĐỘ TRỄ (giờ Telegram; chuẩn: trả lời ≤ 5 s, câu ảnh ≤ 2 s)")
        print("kịch bản | tin gửi | trả lời | câu ảnh | thẻ | tổng ca | nhãn | đạt")
        fmt = lambda v: "—" if v is None else f"{v}s"
        for (name, start), (_next, end) in zip(bounds, bounds[1:]):
            started_at, finished_at = self.scenario_windows.get(name, (None, None))
            bursts = latency_bursts(
                [m for m in history if start < m["id"] <= end],
                action_markers=[m for m in self.timing_markers if m["scenario"] == name],
                restart_markers=[m for m in self.restart_markers if m["scenario"] == name],
                scenario_started_at=started_at,
                scenario_finished_at=finished_at,
            )
            self.recorder.write({"event": "latency", "scenario": name, "bursts": bursts})
            for b in bursts:
                all_ok = all_ok and b["ok"]
                print(f"{name} | {b['n_sent']} | {fmt(b['reply_s'])} | {fmt(b['ack_s'])} | "
                      f"{fmt(b['card_s'])} | {fmt(b['scenario_s'])} | "
                      f"{b['restart'] or '—'} | {'ĐẠT' if b['ok'] else 'KHÔNG'}")
        trouble = sum("trục trặc" in m["text"].casefold() for m in history if not m["out"])
        print(f"Tin 'trục trặc' của bot: {trouble}")
        self.recorder.write({"event": "latency_total", "all_ok": all_ok, "trouble": trouble})
        return all_ok and trouble == 0

    async def cleanup(self) -> None:
        print("Đang huỷ trạng thái nhập dở và các bài chờ còn hiện trong lịch sử…")
        await self.send_text("CLEANUP", "/huy")
        clicked = 0
        history = await self.client.get_messages(self.bot, limit=300)
        for value in extract_saved_identifiers(
            (getattr(message, "raw_text", "") or "") for message in history
        ):
            if value not in self.saved_identifiers:
                self.saved_identifiers.append(value)
        for message in history:
            for row in getattr(message, "buttons", None) or []:
                button = next((item for item in row if "huỷ bài này" in
                               (getattr(item, "text", "") or "").casefold() or
                               "hủy bài này" in (getattr(item, "text", "") or "").casefold()), None)
                if button is not None:
                    try:
                        await self.call(lambda b=button: b.click())
                        clicked += 1
                        self.record_sent("CLEANUP", "inline_click",
                                         label=getattr(button, "text", ""), message_id=message.id)
                    except Exception as exc:
                        self.recorder.write({"event": "cleanup_button_error",
                                             "message_id": message.id,
                                             "error_type": type(exc).__name__})
                    break
        self.recorder.write({
            "event": "cleanup", "pending_cancel_buttons_clicked": clicked,
            "saved_identifiers_for_db_cleanup": self.saved_identifiers,
            "note": "Bot không có lệnh xoá trực tiếp căn đã lưu; xoá qua chi tiết cần định danh thủ công.",
        })
        print("Mã/nhãn căn cần điều phối dọn qua DB:")
        if self.saved_identifiers:
            for value in self.saved_identifiers:
                print(f"- {value}")
        else:
            print("- Chưa trích được mã/nhãn từ phản hồi bot; xem các dòng scenario_verdict/exchange trong JSONL.")


def _plan(names: Sequence[str], cleanup: bool) -> None:
    print("Kế hoạch TGTRIAL (dry-run, không kết nối và không gửi Telegram):")
    print(f"- Nguồn riêng tư: 1 kênh + 1 nhóm tên “{SOURCE_TITLE}”, mỗi nơi 4 bài giả + album 8 JPEG 960x800.")
    tag = make_run_tag()
    print(f"- Dấu riêng lần chạy này: {tag} (câu “Ghi chú nội bộ: {tag}.” cuối mỗi bài + ảnh đổi màu/vị trí theo dấu); "
          "bài/ảnh đăng lại mỗi lần chạy, bài gửi lặp cố ý trong lần chạy vẫn giống hệt.")
    for name in names:
        info = SCENARIOS[name]
        print(f"- {name}: {info['title']}")
        if name == "GUIDEDPHOTO":
            print("  Bước đầu: /menu → "
                  f"{GUIDEDPHOTO_LABELS['listings_menu']} → "
                  f"{GUIDEDPHOTO_LABELS['new_listing']} → "
                  f"{GUIDEDPHOTO_LABELS['guided_mode']}")
        print(f"  Mong đợi (dữ liệu): {info['expect']}")
    if cleanup:
        print("- Cleanup: /huy, bấm Huỷ bài này còn thấy được, xuất mã/nhãn căn đã lưu.")
    print(f"- Timeout mỗi bước: {int(STEP_TIMEOUT)} giây; khoảng cách thao tác ≥ {MIN_ACTION_INTERVAL:.0f} giây; tối đa {MAX_MESSAGES} tin/thao tác.")


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    selection = parser.add_mutually_exclusive_group()
    selection.add_argument(
        "--all", action="store_true",
        help="Chạy mục 1–7, TEXTFIRST, DUPUPDATE, GUIDEDPHOTO rồi LONEVIDEO.")
    selection.add_argument("--only", choices=list(SCENARIOS), help="Chỉ chạy một kịch bản.")
    parser.add_argument("--dry-run", action="store_true", help="In kế hoạch; không kết nối/gửi gì.")
    parser.add_argument("--cleanup", action="store_true", help="Huỷ phần chờ và báo căn cần dọn DB.")
    parser.add_argument("--log", type=Path, help="Đường dẫn JSONL (mặc định trong tgtrial/logs).")
    parser.add_argument("--cases", type=Path, help="JSONL các bài thật để phát vào bot (chế độ CASES).")
    parser.add_argument("--limit", type=int, help="CASES: chỉ chạy N ca đầu.")
    parser.add_argument("--start-at", help="CASES: bắt đầu từ mã ca này.")
    parser.add_argument("--run-tag", help="CASES: nhãn ghi vào mọi dòng JSONL.")
    parser.add_argument("--gap", type=float, default=cases_mode.DEFAULT_GAP_S,
                        help="CASES: giây nghỉ giữa hai ca (mặc định 70, tối thiểu 65).")
    args = parser.parse_args()
    if not (args.all or args.only or args.cleanup or args.cases):
        parser.error("chọn --all, --only <tên>, --cleanup, hoặc --cases")
    if args.cases and (args.all or args.only or args.cleanup):
        parser.error("--cases không dùng chung với --all/--only/--cleanup")
    if args.gap < cases_mode.MIN_GAP_S:
        parser.error(f"--gap tối thiểu {cases_mode.MIN_GAP_S:g} giây (cửa sổ gom của bot)")
    return args


async def _async_main(args: argparse.Namespace, env: dict[str, str], names: list[str]) -> int:
    log_path = args.log or Path(__file__).with_name("logs") / (
        "tgtrial-" + datetime.now().strftime("%Y%m%d-%H%M%S") + ".jsonl"
    )
    recorder = JsonlRecorder(log_path)
    client = TelegramClient(str(SESSION_PATH), int(env["TG_API_ID"]), env["TG_API_HASH"])
    await client.connect()
    try:
        if not await client.is_user_authorized():
            print("Phiên chưa hợp lệ. Chủ dự án hãy chạy login.py trước.", file=sys.stderr)
            return 3
        bot = await client.get_entity(safe_bot_username(env["BOT_USERNAME"]))
        runner = TrialRunner(client, bot, recorder)
        recorder.write({"event": "run_tag", "run_tag": runner.run_tag})
        with tempfile.TemporaryDirectory(prefix="truenest-tgtrial-") as temp:
            image_paths = generate_trial_images(Path(temp), 8, seed=runner.run_tag)
            video_path = generate_trial_video(Path(temp), seed=runner.run_tag)
            d2_paths = generate_trial_images(
                Path(temp) / "d2", 3, seed=runner.run_tag + "DUPD") if "DUPUPDATE" in names else None
            source = await runner.prepare_source(
                image_paths, video_path, d2_paths) if names else None
            for name in names:
                if source is None:
                    raise RuntimeError("Chưa chuẩn bị nguồn Telegram cho kịch bản.")
                await runner.run_scenario(name, source)
            await runner.latency_summary()
            if args.cleanup:
                await runner.cleanup()
        recorder.write({"event": "run_end", "message_count": runner.message_count,
                        "saved_identifiers": runner.saved_identifiers})
        print(f"\nBản ghi JSONL: {log_path}")
        print("Claude cần đọc các dòng exchange + scenario_verdict để chấm kết quả cuối.")
        return 0
    except Exception as exc:
        import traceback
        recorder.write({"event": "run_error", "error_type": type(exc).__name__,
                        "error": str(exc)[:200],
                        "where": traceback.format_exc().splitlines()[-6:]})
        raise
    finally:
        await client.disconnect()


async def _async_cases(args: argparse.Namespace, env: dict[str, str]) -> int:
    cases = cases_mode.select_cases(
        cases_mode.load_cases(args.cases), start_at=args.start_at, limit=args.limit
    )
    log_path = args.log or Path(__file__).with_name("logs") / (
        "tgtrial-cases-" + datetime.now().strftime("%Y%m%d-%H%M%S") + ".jsonl"
    )
    recorder = JsonlRecorder(log_path)
    client = TelegramClient(str(SESSION_PATH), int(env["TG_API_ID"]), env["TG_API_HASH"])
    await client.connect()
    try:
        if not await client.is_user_authorized():
            print("Phiên chưa hợp lệ. Chủ dự án hãy chạy login.py trước.", file=sys.stderr)
            return 3
        bot = await client.get_entity(safe_bot_username(env["BOT_USERNAME"]))
        runner = cases_mode.CasesRunner(
            client, bot, recorder, run_tag=args.run_tag, gap=args.gap, flood_error=FloodWaitError
        )
        await runner.run(cases)
        print(f"\nBản ghi JSONL: {log_path}")
        return 0
    except Exception as exc:
        recorder.write({"event": "run_error", "error_type": type(exc).__name__, "run_tag": args.run_tag, "sqlite_msg": str(exc)[:60] if type(exc).__name__ == "OperationalError" else None})
        raise
    finally:
        await client.disconnect()


def main() -> int:
    configure_utf8_stdio()
    args = _parse_args()
    if args.cases and args.dry_run:
        cases_mode.print_plan(cases_mode.select_cases(
            cases_mode.load_cases(args.cases), start_at=args.start_at, limit=args.limit))
        return 0
    names = all_scenario_names() if args.all else ([args.only] if args.only else [])
    if args.dry_run:
        _plan(names, args.cleanup)
        return 0
    try:
        validate_secret_locations()
        env = read_env()
        safe_bot_username(env["BOT_USERNAME"])
    except TrialConfigError as exc:
        print(f"Lỗi cấu hình: {exc}", file=sys.stderr)
        return 2
    try:
        if args.cases:
            return asyncio.run(_async_cases(args, env))
        return asyncio.run(_async_main(args, env, names))
    except KeyboardInterrupt:
        print("Đã dừng theo yêu cầu.", file=sys.stderr)
        return 130
    except Exception as exc:
        print(f"TGTRIAL dừng vì lỗi {type(exc).__name__}; chi tiết không được in để tránh lộ dữ liệu.",
              file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
