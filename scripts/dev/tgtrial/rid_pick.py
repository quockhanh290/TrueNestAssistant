"""Chọn một corpus RID thật, có thể lặp lại, cho lượt thử Telegram.

Mỗi dòng JSONL có schema ``id``, ``text``, ``photos``, ``send_mode`` và
``labels``.  ``id`` là RID băm từ URL nguồn; URL nguồn và URL ảnh không bao
giờ được ghi ra JSONL hay stdout.  Bốn send_mode là ``album_then_text``,
``text_then_album``, ``text_only`` và ``album_with_caption``.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import random
import re
import sqlite3
import sys
import unicodedata
import urllib.parse
import urllib.request
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from pathlib import Path
from typing import Iterable

from common import configure_utf8_stdio


ROOT = Path(__file__).resolve().parents[3]
DEFAULT_DB = Path("D:/RentInDanang/rental-leads/rental.db")
DEFAULT_OUT = Path("D:/TrueNest/TrueNestAssistant/.coord/tgtrial/rid50/cases.jsonl")
DEFAULT_WARDS = ROOT / "data" / "danang_ward_map.json"
CASE_COUNT = 50
MAX_PHOTOS = 6
QUOTAS = {
    "multi_price": 6,
    "studio": 5,
    "usd": 4,
    "old_ward": 5,
    "daily": 4,
    "non_rental": 4,
}
MODE_QUOTAS = {
    "album_then_text": 8,
    "text_then_album": 6,
    "text_only": 4,
}
PHONE_RE = re.compile(r"(?<!\d)(?:\+?84|0)[\s.()-]*\d(?:[\s.()-]*\d){7,10}(?!\d)")
PRICE_RE = re.compile(
    r"(?<!\w)(?:\$\s*)?\d+(?:[.,]\d+)?\s*(?:triệu|tr\b|tỷ|ty\b|usd\b|\$|k\b)",
    re.IGNORECASE,
)


@dataclass
class Candidate:
    key: str
    post_url: str
    text: str
    image_urls: list[str]
    labels: set[str] = field(default_factory=set)
    duplicate_pair: str | None = None

    @property
    def rid(self) -> str:
        return "RID-" + hashlib.sha256(self.post_url.encode("utf-8")).hexdigest()[:10]


def _fold(value: str) -> str:
    value = unicodedata.normalize("NFD", value.casefold())
    value = "".join(char for char in value if unicodedata.category(char) != "Mn")
    value = value.replace("đ", "d")
    return re.sub(r"\s+", " ", value).strip()


def _db_uri(path: Path) -> str:
    return path.resolve().as_uri() + "?mode=ro"


def _parse_urls(raw: object) -> list[str]:
    if not raw:
        return []
    try:
        value = json.loads(str(raw))
    except (TypeError, ValueError):
        return []
    if isinstance(value, dict):
        value = value.get("urls") or value.get("images") or []
    if not isinstance(value, list):
        return []
    result: list[str] = []
    for item in value:
        url = item.get("url") if isinstance(item, dict) else item
        if isinstance(url, str) and url.startswith(("https://", "http://")):
            result.append(url)
    return result


def _load_old_wards(path: Path) -> set[str]:
    data = json.loads(path.read_text(encoding="utf-8"))
    names: set[str] = set()
    for unit in data:
        new_name = _fold(str(unit.get("new_unit", "")))
        for old in unit.get("old_units", []):
            name = _fold(str(old.get("name", "")))
            if old.get("kind") == "phường" and name and name != new_name:
                names.add(name)
    return names


def _classify(text: str, old_wards: set[str]) -> set[str]:
    folded = _fold(text)
    labels: set[str] = set()
    prices = {_fold(match.group(0)) for match in PRICE_RE.finditer(text)}
    if len(prices) >= 2:
        labels.add("multi_price")
    if re.search(r"\bstudio\b|can ho 0\s*pn|can ho 0\s*phong ngu", folded):
        labels.add("studio")
    if re.search(r"\busd\b|\$\s*\d|\d\s*\$", folded):
        labels.add("usd")
    if any(re.search(rf"\bphuong\s+{re.escape(name)}\b", folded) for name in old_wards):
        labels.add("old_ward")
    if re.search(r"/(?:ngay|dem)\b|\btheo (?:ngay|dem)\b|\b(?:ngay|dem)\s*gia\b", folded):
        labels.add("daily")
    if re.search(r"\bban\s+(?:nha|dat|can ho|chung cu|biet thu)|\bcan\s+thue\b|\btim\s+thue\b", folded):
        labels.add("non_rental")
    return labels


def load_candidates(db_path: Path, ward_path: Path) -> tuple[list[Candidate], dict[str, list[str]]]:
    """Đọc dữ liệu qua SQLite URI chỉ đọc và trả về bài cùng pHash theo post id."""
    old_wards = _load_old_wards(ward_path)
    connection = sqlite3.connect(_db_uri(db_path), uri=True)
    try:
        rows = connection.execute(
            "SELECT id, source_post_id, post_url, full_text, excerpt, title, images, image_urls "
            "FROM listings WHERE post_url IS NOT NULL"
        ).fetchall()
        phashes: dict[str, list[str]] = defaultdict(list)
        for post_id, phash in connection.execute(
            "SELECT post_id, phash FROM image_phashes WHERE phash IS NOT NULL ORDER BY img_index"
        ):
            phashes[str(post_id)].append(str(phash))
    finally:
        connection.close()

    candidates: list[Candidate] = []
    for row in rows:
        db_id, source_post_id, post_url, full_text, excerpt, title, images, image_urls = row
        text = str(full_text or excerpt or title or "").strip()
        if not text:
            continue
        urls = _parse_urls(images) or _parse_urls(image_urls)
        candidate = Candidate(str(source_post_id or db_id), str(post_url), text, urls)
        candidate.labels = _classify(text, old_wards)
        candidates.append(candidate)
        if str(db_id) != candidate.key and str(db_id) in phashes and candidate.key not in phashes:
            phashes[candidate.key] = phashes[str(db_id)]
    return candidates, phashes


def _text_signature(text: str) -> str:
    folded = re.sub(r"\b\d{8,12}\b", "", _fold(text))
    words = re.findall(r"[a-z0-9]+", folded)
    return " ".join(words[:28])


def find_duplicate_pairs(
    candidates: Iterable[Candidate], phashes: dict[str, list[str]], seed: int, limit: int = 4
) -> list[tuple[Candidate, Candidate]]:
    """Ưu tiên pHash giống hệt; nếu thiếu thì dùng chữ chuẩn hóa gần như trùng."""
    pool = list(candidates)
    by_key = {candidate.key: candidate for candidate in pool}
    options: set[tuple[str, str]] = set()
    by_hash: dict[str, list[str]] = defaultdict(list)
    for key, values in phashes.items():
        if key in by_key:
            for value in set(values):
                by_hash[value].append(key)
    for keys in by_hash.values():
        keys = sorted(set(keys))
        for index, left in enumerate(keys):
            for right in keys[index + 1 :]:
                options.add((left, right))

    if len(options) < limit:
        by_signature: dict[str, list[str]] = defaultdict(list)
        for candidate in pool:
            signature = _text_signature(candidate.text)
            if len(signature) >= 60:
                by_signature[signature].append(candidate.key)
        for keys in by_signature.values():
            keys = sorted(set(keys))
            for index, left in enumerate(keys):
                for right in keys[index + 1 :]:
                    options.add((left, right))

    shuffled = sorted(options)
    random.Random(seed).shuffle(shuffled)
    shuffled.sort(
        key=lambda pair: bool(by_key[pair[0]].image_urls) + bool(by_key[pair[1]].image_urls),
        reverse=True,
    )
    chosen: list[tuple[Candidate, Candidate]] = []
    used: set[str] = set()
    for left, right in shuffled:
        if left in used or right in used:
            continue
        chosen.append((by_key[left], by_key[right]))
        used.update((left, right))
        if len(chosen) == limit:
            break
    return chosen


def select_cases(
    candidates: list[Candidate], phashes: dict[str, list[str]], seed: int, count: int = CASE_COUNT
) -> tuple[list[Candidate], dict[str, int]]:
    rng = random.Random(seed)
    ordered = sorted(candidates, key=lambda item: (item.rid, item.key))
    rng.shuffle(ordered)
    selected: list[Candidate] = []
    selected_keys: set[str] = set()

    pairs = find_duplicate_pairs(ordered, phashes, seed)
    for pair_number, pair in enumerate(pairs, 1):
        for candidate in pair:
            candidate.labels.add("duplicate")
            candidate.duplicate_pair = f"pair-{pair_number}"
            if candidate.key not in selected_keys:
                selected.append(candidate)
                selected_keys.add(candidate.key)

    for label, quota in QUOTAS.items():
        have = sum(label in item.labels for item in selected)
        preferred = sorted(ordered, key=lambda item: not bool(item.image_urls))
        for candidate in preferred:
            if have >= quota:
                break
            if candidate.key not in selected_keys and label in candidate.labels:
                selected.append(candidate)
                selected_keys.add(candidate.key)
                have += 1

    for candidate in sorted(ordered, key=lambda item: not bool(item.image_urls)):
        if len(selected) >= count:
            break
        if candidate.key not in selected_keys:
            selected.append(candidate)
            selected_keys.add(candidate.key)

    selected = selected[:count]
    actual = Counter(label for item in selected for label in item.labels)
    missing = {label: max(0, quota - actual[label]) for label, quota in QUOTAS.items()}
    missing["duplicate_pairs"] = max(0, 4 - len(pairs))
    missing["total"] = max(0, count - len(selected))
    return selected, missing


def assign_modes(cases: list[Candidate], seed: int) -> dict[str, str]:
    rng = random.Random(seed ^ 0x5EED)
    with_images = [case for case in cases if case.image_urls]
    normal = [case for case in with_images if not case.labels]
    rng.shuffle(normal)
    rng.shuffle(with_images)
    modes: dict[str, str] = {}

    def take(mode: str, amount: int, pool: list[Candidate]) -> None:
        for candidate in pool:
            if amount <= 0:
                break
            if candidate.key not in modes:
                modes[candidate.key] = mode
                amount -= 1

    take("album_then_text", MODE_QUOTAS["album_then_text"], normal + with_images)
    take("text_then_album", MODE_QUOTAS["text_then_album"], with_images)
    remaining = cases[:]
    rng.shuffle(remaining)
    remaining.sort(key=lambda item: bool(item.image_urls))
    take("text_only", MODE_QUOTAS["text_only"], remaining)
    for candidate in cases:
        modes.setdefault(candidate.key, "album_with_caption" if candidate.image_urls else "text_only")
    return modes


def _safe_r2_url(url: str) -> bool:
    parsed = urllib.parse.urlparse(url)
    host = (parsed.hostname or "").casefold()
    return parsed.scheme == "https" and host.startswith("pub-") and host.endswith(".r2.dev")


def _image_extension(data: bytes) -> str | None:
    if len(data) >= 4 and data[:3] == b"\xff\xd8\xff" and data[-2:] == b"\xff\xd9":
        return ".jpg"
    if len(data) >= 24 and data[:8] == b"\x89PNG\r\n\x1a\n" and data[12:16] == b"IHDR":
        return ".png"
    return None


def download_photos(candidate: Candidate, photo_root: Path, timeout: float = 20.0) -> tuple[list[Path], int]:
    paths: list[Path] = []
    failed = 0
    for index, url in enumerate(candidate.image_urls[:MAX_PHOTOS], 1):
        if not _safe_r2_url(url):
            failed += 1
            continue
        try:
            request = urllib.request.Request(url, headers={"User-Agent": "TrueNest-TGTrial/1"})
            with urllib.request.urlopen(request, timeout=timeout) as response:
                data = response.read(20 * 1024 * 1024 + 1)
            extension = _image_extension(data) if len(data) <= 20 * 1024 * 1024 else None
            if extension is None:
                failed += 1
                continue
            directory = photo_root / candidate.rid
            directory.mkdir(parents=True, exist_ok=True)
            path = directory / f"{index:02d}{extension}"
            path.write_bytes(data)
            paths.append(path.resolve())
        except (OSError, ValueError):
            failed += 1
    return paths, failed


def build(args: argparse.Namespace) -> dict[str, object]:
    candidates, phashes = load_candidates(args.db, args.wards)
    cases, missing = select_cases(candidates, phashes, args.seed, args.count)
    modes = assign_modes(cases, args.seed)
    photo_root = args.output.parent / "photos"
    records: list[dict[str, object]] = []
    downloaded = failed = 0
    for candidate in cases:
        paths: list[Path] = []
        mode = modes[candidate.key]
        if not args.dry_run and mode != "text_only":
            paths, item_failed = download_photos(candidate, photo_root, args.timeout)
            downloaded += len(paths)
            failed += item_failed
        labels = sorted(candidate.labels)
        if candidate.duplicate_pair:
            labels.append(candidate.duplicate_pair)
        records.append({
            "id": candidate.rid,
            "text": candidate.text,
            "photos": [str(path) for path in paths],
            "send_mode": mode,
            "labels": labels,
        })
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("w", encoding="utf-8", newline="\n") as handle:
        for record in records:
            handle.write(json.dumps(record, ensure_ascii=False, sort_keys=True) + "\n")
    mode_counts = Counter(record["send_mode"] for record in records)
    label_counts = Counter(label for record in records for label in record["labels"] if not label.startswith("pair-"))
    for mode, quota in MODE_QUOTAS.items():
        missing[mode] = max(0, quota - mode_counts[mode])
    return {
        "cases": len(records), "downloaded": downloaded, "failed": failed,
        "mode_counts": mode_counts, "label_counts": label_counts, "missing": missing,
    }


def _parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seed", type=int, default=1)
    parser.add_argument("--count", type=int, default=CASE_COUNT)
    parser.add_argument("--db", type=Path, default=DEFAULT_DB)
    parser.add_argument("--wards", type=Path, default=DEFAULT_WARDS)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUT)
    parser.add_argument("--timeout", type=float, default=20.0)
    parser.add_argument("--dry-run", action="store_true", help="Không tải ảnh; vẫn ghi JSONL với photos rỗng.")
    return parser.parse_args(argv)


def _print_summary(summary: dict[str, object], dry_run: bool) -> None:
    print(f"Số ca: {summary['cases']}")
    for mode in ("album_then_text", "text_then_album", "text_only", "album_with_caption"):
        print(f"Kiểu {mode}: {summary['mode_counts'][mode]}")
    for label in (*QUOTAS, "duplicate"):
        print(f"Nhãn {label}: {summary['label_counts'][label]}")
    print(f"Ảnh tải được: {summary['downloaded']}; lỗi/bỏ qua: {summary['failed']}")
    missing = {key: value for key, value in summary["missing"].items() if value}
    print("Thiếu: " + (", ".join(f"{key}={value}" for key, value in missing.items()) or "không"))
    if dry_run:
        print("Dry-run: không tải ảnh; trường photos để rỗng.")


def main(argv: list[str] | None = None) -> int:
    configure_utf8_stdio()
    args = _parse_args(argv)
    try:
        summary = build(args)
    except (OSError, sqlite3.Error, ValueError, json.JSONDecodeError) as exc:
        # Chỉ loại lỗi, tuyệt đối không in dữ liệu DB/URL/số điện thoại.
        print(f"Lỗi rid_pick: {type(exc).__name__}", file=sys.stderr)
        return 2
    _print_summary(summary, args.dry_run)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
