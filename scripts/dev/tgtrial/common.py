"""Tiện ích thuần cho bộ thử Telegram thật.

Module này không kết nối Telegram; các hàm ở đây được unit test offline.
"""

from __future__ import annotations

import json
import re
import shutil
import subprocess
import sys
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterable, Mapping, Sequence


TRIAL_DIR = Path(__file__).resolve().parent
REPO_ROOT = TRIAL_DIR.parents[2]
SECRETS_DIR = REPO_ROOT.parent / "secrets"
ENV_PATH = SECRETS_DIR / "tg_trial.env"
SESSION_PATH = SECRETS_DIR / "tg_trial.session"
REQUIRED_ENV = ("TG_API_ID", "TG_API_HASH", "TG_PHONE", "BOT_USERNAME")
TRIAL_VIDEO_DURATION_S = 1.0
TRIAL_VIDEO_WIDTH = 160
TRIAL_VIDEO_HEIGHT = 120


class TrialConfigError(ValueError):
    """Lỗi cấu hình có thể trình bày an toàn, không kèm bí mật."""


def configure_utf8_stdio() -> None:
    """Giữ tiếng Việt đọc được cả trong PowerShell dùng code page cũ."""
    for stream in (sys.stdout, sys.stderr):
        reconfigure = getattr(stream, "reconfigure", None)
        if reconfigure:
            reconfigure(encoding="utf-8", errors="backslashreplace")


def _inside_git_tree(path: Path) -> bool:
    """Trả về True nếu path nằm dưới một thư mục/worktree Git."""
    current = path.resolve(strict=False)
    if current.suffix or not current.exists() or current.is_file():
        current = current.parent
    for candidate in (current, *current.parents):
        if (candidate / ".git").exists():
            return True
    return False


def validate_secret_locations(
    env_path: Path = ENV_PATH, session_path: Path = SESSION_PATH
) -> None:
    """Từ chối bí mật/phiên nằm trong bất kỳ cây Git nào."""
    unsafe = [p for p in (env_path, session_path) if _inside_git_tree(p)]
    if unsafe:
        names = ", ".join(p.name for p in unsafe)
        raise TrialConfigError(
            f"Từ chối chạy: {names} đang nằm trong một thư mục Git. "
            "Hãy chuyển env và session ra ngoài repo."
        )


def read_env(path: Path = ENV_PATH) -> dict[str, str]:
    """Đọc file KEY=VALUE nhỏ mà không đưa giá trị vào thông báo lỗi."""
    try:
        is_file = path.is_file()
    except OSError as exc:
        raise TrialConfigError(
            f"Thiếu hoặc không đọc được tệp cấu hình: {path}"
        ) from exc
    if not is_file:
        raise TrialConfigError(f"Thiếu tệp cấu hình: {path}")
    values: dict[str, str] = {}
    try:
        lines = path.read_text(encoding="utf-8-sig").splitlines()
    except OSError as exc:
        raise TrialConfigError(
            f"Thiếu hoặc không đọc được tệp cấu hình: {path}"
        ) from exc
    for line_no, raw in enumerate(lines, 1):
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        if "=" not in line:
            raise TrialConfigError(f"Dòng {line_no} trong {path.name} không có dấu '='.")
        key, value = line.split("=", 1)
        key, value = key.strip(), value.strip()
        if value[:1] == value[-1:] and value[:1] in {"'", '"'}:
            value = value[1:-1]
        values[key] = value
    missing = [key for key in REQUIRED_ENV if not values.get(key)]
    if missing:
        raise TrialConfigError("Thiếu biến bắt buộc trong tg_trial.env: " + ", ".join(missing))
    try:
        int(values["TG_API_ID"])
    except ValueError as exc:
        raise TrialConfigError("TG_API_ID phải là số nguyên.") from exc
    return values


def safe_bot_username(value: str) -> str:
    username = value.strip().lstrip("@")
    if not re.fullmatch(r"[A-Za-z][A-Za-z0-9_]{3,31}", username):
        raise TrialConfigError("BOT_USERNAME không đúng dạng username Telegram.")
    return username


def generate_trial_images(directory: Path, count: int = 8, seed: str = "") -> list[Path]:
    """Sinh các JPEG phân biệt, 960x800, không dùng ảnh hay dữ liệu thật.

    seed rỗng: ảnh y như cũ. seed khác rỗng (dấu riêng của lần chạy): đổi màu nền và
    vị trí hình để băm ảnh khác hẳn lần chạy trước, bot không coi là ảnh trùng cũ.
    """
    from PIL import Image, ImageDraw

    if count < 1:
        raise ValueError("count phải lớn hơn 0")
    directory.mkdir(parents=True, exist_ok=True)
    palette = [
        (31, 91, 133), (202, 91, 62), (69, 132, 93), (119, 78, 151),
        (204, 148, 47), (43, 137, 145), (172, 68, 100), (82, 98, 167),
    ]
    paths: list[Path] = []
    salt = sum((i + 1) * ord(ch) for i, ch in enumerate(seed)) if seed else 0
    shift = (salt * 7) % 61 if seed else 0
    for index in range(count):
        base = palette[(index + salt) % len(palette)]
        if seed:
            base = tuple((channel + (salt * (k + 3)) % 90) % 256 for k, channel in enumerate(base))
        image = Image.new("RGB", (960, 800), base)
        draw = ImageDraw.Draw(image)
        inset = 55 + index * 4
        accent = tuple(255 - channel for channel in base)
        draw.rounded_rectangle(
            (inset, inset, 960 - inset, 800 - inset), radius=36,
            outline=accent, width=12,
        )
        draw.rectangle((110 + index * 9 + shift, 180 + shift, 850, 580 - shift // 2),
                       fill=(245, 239, 224))
        draw.ellipse((145 + index * 11 + shift * 3, 235 + shift, 345 + index * 11 + shift * 3,
                      435 + shift), fill=accent)
        draw.text((390, 315), f"TrueNest trial {index + 1} {seed}".strip(), fill=(25, 25, 25))
        path = directory / f"trial-{index + 1:02d}.jpg"
        image.save(path, "JPEG", quality=91, optimize=True)
        paths.append(path)
    return paths


def generate_trial_video(directory: Path, seed: str = "") -> Path:
    """Sinh video MP4 1 giây, 160x120, có audio im lặng khi dùng ffmpeg."""
    directory.mkdir(parents=True, exist_ok=True)
    suffix = re.sub(r"[^A-Za-z0-9_-]", "", seed) or "sample"
    path = directory / f"trial-video-{suffix}.mp4"
    ffmpeg = shutil.which("ffmpeg")
    errors: list[str] = []
    if ffmpeg:
        for codec in ("libx264", "mpeg4"):
            try:
                result = subprocess.run(
                    [
                        ffmpeg, "-hide_banner", "-loglevel", "error", "-y",
                        "-f", "lavfi", "-i",
                        "color=c=0x1f5b85:s=160x120:r=5:d=1",
                        "-f", "lavfi", "-i",
                        "anullsrc=channel_layout=mono:sample_rate=48000",
                        "-t", str(TRIAL_VIDEO_DURATION_S),
                        "-c:v", codec, "-pix_fmt", "yuv420p",
                        "-c:a", "aac", "-shortest",
                        "-movflags", "+faststart", str(path),
                    ],
                    capture_output=True, text=True, timeout=30, check=False,
                )
            except (OSError, subprocess.TimeoutExpired) as exc:
                errors.append(f"ffmpeg/{codec}: {type(exc).__name__}")
                path.unlink(missing_ok=True)
                continue
            if result.returncode == 0 and path.is_file() and path.stat().st_size > 128:
                return path
            errors.append(f"ffmpeg/{codec}: mã lỗi {result.returncode}")
            path.unlink(missing_ok=True)

    try:
        import cv2
        import numpy as np

        writer = cv2.VideoWriter(
            str(path), cv2.VideoWriter_fourcc(*"mp4v"), 5.0, (160, 120))
        if writer.isOpened():
            salt = sum(ord(ch) for ch in seed)
            for index in range(5):
                frame = np.zeros((120, 160, 3), dtype=np.uint8)
                frame[:, :] = ((31 + salt) % 256, (91 + index * 19) % 256, 133)
                cv2.rectangle(frame, (20 + index * 2, 20), (140, 100), (245, 239, 224), 3)
                writer.write(frame)
            writer.release()
            if path.is_file() and path.stat().st_size > 128:
                return path
        else:
            writer.release()
        errors.append("OpenCV: không mở được bộ ghi MP4")
    except Exception as exc:
        errors.append(f"OpenCV: {type(exc).__name__}")
        path.unlink(missing_ok=True)

    path.unlink(missing_ok=True)
    detail = "; ".join(errors) if errors else "không tìm thấy ffmpeg hoặc OpenCV"
    raise RuntimeError(
        "Không tạo được video MP4 thử nghiệm; cần ffmpeg hoặc OpenCV có bộ mã hoá "
        f"MP4 hoạt động ({detail}).")


@dataclass(frozen=True)
class Verdict:
    status: str
    matched_groups: tuple[tuple[str, ...], ...]
    missing_groups: tuple[tuple[str, ...], ...]
    forbidden_hits: tuple[str, ...]
    button_count: int
    required_buttons: int

    def as_dict(self) -> dict[str, object]:
        return {
            "status": self.status,
            "matched_groups": [list(group) for group in self.matched_groups],
            "missing_groups": [list(group) for group in self.missing_groups],
            "forbidden_hits": list(self.forbidden_hits),
            "button_count": self.button_count,
            "required_buttons": self.required_buttons,
        }


def grade_expectation(
    bot_texts: Sequence[str], button_labels: Sequence[str], expectation: Mapping[str, object]
) -> Verdict:
    """Chấm bảo thủ: thiếu phản hồi là KHÔNG RÕ, có bằng chứng trái là SAI."""
    # Nút cũng là bằng chứng (vd. "Vẫn tạo tin mới" chỉ có trên nút).
    combined = "\n".join([*bot_texts, *button_labels]).casefold()
    groups = tuple(
        tuple(str(item) for item in group)
        for group in expectation.get("must_see", ())  # type: ignore[arg-type]
    )
    forbidden = tuple(str(item) for item in expectation.get("must_not_see", ()))
    required_buttons = int(expectation.get("min_buttons", 0))
    matched = tuple(group for group in groups if any(item.casefold() in combined for item in group))
    missing = tuple(group for group in groups if group not in matched)
    forbidden_hits = tuple(item for item in forbidden if item.casefold() in combined)
    enough_buttons = len(button_labels) >= required_buttons
    if not bot_texts and not button_labels:
        status = "KHÔNG RÕ"
    elif not missing and not forbidden_hits and enough_buttons:
        status = "ĐẠT"
    else:
        status = "SAI"
    return Verdict(status, matched, missing, forbidden_hits, len(button_labels), required_buttons)


class JsonlRecorder:
    """Ghi bằng chứng JSONL; caller chỉ truyền tóm tắt tin gửi, không truyền bí mật."""

    def __init__(self, path: Path):
        self.path = path
        path.parent.mkdir(parents=True, exist_ok=True)

    def write(self, event: Mapping[str, object]) -> None:
        row = {"time": datetime.now(timezone.utc).isoformat(), **event}
        with self.path.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(row, ensure_ascii=False, separators=(",", ":")) + "\n")


def extract_saved_identifiers(texts: Iterable[str]) -> list[str]:
    """Lấy nhãn trong `Đã lưu ✅ (...)` để phục vụ điều phối dọn DB."""
    found: list[str] = []
    for text in texts:
        for value in re.findall(r"Đã lưu\s*✅\s*\(([^)]+)\)", text, flags=re.IGNORECASE):
            value = value.strip()
            if value and value not in found:
                found.append(value)
    return found


ACK_PREFIX = "đã nhận ảnh"
CARD_BUTTON_HINTS = ("lưu", "đúng rồi")
REPLY_LIMIT_S = 5.0
ACK_LIMIT_S = 2.0


def latency_bursts(
    messages: Sequence[Mapping[str, object]], *,
    action_markers: Sequence[Mapping[str, object]] = (),
    restart_markers: Sequence[Mapping[str, object]] = (),
    scenario_started_at: datetime | None = None,
    scenario_finished_at: datetime | None = None,
) -> list[dict[str, object]]:
    """Đo độ trễ theo giờ Telegram (message.date), không theo đồng hồ của script.

    Mỗi phần tử: id, out (tin người thử), date (datetime), text, buttons.
    Một đợt = các tin người thử liền nhau; trả lời của đợt = tin bot tới trước
    tin người thử kế tiếp. reply_s tính từ tin cuối của đợt.
    """
    ordered = sorted(messages, key=lambda item: int(item["id"]))
    actions = sorted(action_markers, key=lambda item: item["date"])
    restarts = sorted(restart_markers, key=lambda item: item["date"])
    if ordered:
        scenario_started_at = scenario_started_at or ordered[0]["date"]
        scenario_finished_at = scenario_finished_at or ordered[-1]["date"]
    scenario_s = (
        round((scenario_finished_at - scenario_started_at).total_seconds(), 1)
        if scenario_started_at is not None and scenario_finished_at is not None
        else None
    )
    bursts: list[dict[str, object]] = []
    current: dict[str, object] | None = None
    for item in ordered:
        if item["out"]:
            if current is None or current["replies"]:
                current = {"sent": [], "replies": []}
                bursts.append(current)
            current["sent"].append(item)
        elif current is not None:
            current["replies"].append(item)
    result = []
    for burst_index, burst in enumerate(bursts):
        sent, replies = burst["sent"], burst["replies"]
        last_sent = sent[-1]["date"]

        def gap(message, anchor=last_sent):
            return round(max(0.0, (message["date"] - anchor).total_seconds()), 1)

        ack = next((m for m in replies
                    if str(m.get("text") or "").casefold().startswith(ACK_PREFIX)), None)
        card = next((m for m in replies
                     if any(hint in str(label).casefold()
                            for label in m.get("buttons") or ()
                            for hint in CARD_BUTTON_HINTS)), None)
        reply_s = gap(replies[0]) if replies else None
        ack_s = gap(ack) if ack else None
        card_anchor = last_sent
        if card:
            eligible_actions = [
                marker for marker in actions
                if last_sent <= marker["date"] <= card["date"]
            ]
            if eligible_actions:
                card_anchor = eligible_actions[-1]["date"]
        next_burst_at = (
            bursts[burst_index + 1]["sent"][0]["date"]
            if burst_index + 1 < len(bursts) else scenario_finished_at
        )
        burst_end = next_burst_at or max(
            [last_sent, *(reply["date"] for reply in replies)],
        )
        restart_labels = [
            str(marker.get("label") or "RESTART")
            for marker in restarts
            if sent[0]["date"] <= marker["date"] < burst_end
        ]
        result.append({
            "first_id": sent[0]["id"], "last_id": sent[-1]["id"], "n_sent": len(sent),
            "reply_s": reply_s, "ack_s": ack_s,
            "card_s": gap(card, card_anchor) if card else None,
            "scenario_s": scenario_s,
            "restart": ", ".join(dict.fromkeys(restart_labels)) or None,
            "ok": reply_s is not None and reply_s <= REPLY_LIMIT_S
                  and (ack_s is None or ack_s <= ACK_LIMIT_S),
        })
    return result
