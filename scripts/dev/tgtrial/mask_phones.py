"""Replace real Vietnamese phone numbers in trial cases with fake ones.

Usage: python mask_phones.py [cases.jsonl]
Writes cases_masked.jsonl and mask_report.txt next to the input.
Format is preserved (same separators, same 0 / +84 / 84 prefix); only the
digits change. Fake digits: 900 + case number (3) + running number (3), so
every number in every case is different and still a valid 10-digit mobile.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

DEFAULT = Path(r"D:\TrueNest\TrueNestAssistant\.coord\tgtrial\rid50\cases.jsonl")
SEP = r"[\s.\-–—_~*]*"
# Same shape as normalize.normalize_phone, plus a guard so a digit group of a
# price such as 5.084.000.000 is not read as a phone number.
PHONE_RE = re.compile(
    rf"(?<!\d)(?<!\d[.,])(?P<prefix>\+?84|0)(?P<rest>(?:{SEP}\d){{9,10}})(?!{SEP}\d)"
)


def _valid(digits: str) -> bool:
    if digits.startswith("84"):
        digits = "0" + digits[2:]
    return bool(re.fullmatch(r"0(?:3|5|7|8|9)\d{8}", digits)
                or re.fullmatch(r"02\d{9}", digits))


def _fake_digits(n_rest: int, case_no: int, serial: int, landline: bool) -> str:
    base = f"{case_no % 1000:03d}{serial % 1000:03d}"
    seq = ("2" if landline else "9") + "00" + base
    # 9 digits for mobile; landline has 10 after the leading 0 -> pad zeros
    return (seq + "0" * n_rest)[:n_rest]


def mask_text(text: str, case_no: int) -> tuple[str, list[tuple[str, str]]]:
    """Return (masked text, [(original, fake), ...])."""
    pairs: list[tuple[str, str]] = []
    out, last, serial = [], 0, 0
    for m in PHONE_RE.finditer(text):
        digits = re.sub(r"\D", "", m.group(0))
        if not _valid(digits):
            continue
        serial += 1
        prefix = m.group("prefix")
        rest = m.group("rest")
        n_rest = len(re.findall(r"\d", rest))
        landline = digits.startswith("02") or (digits.startswith("84")
                                               and digits[2] == "2")
        fake = iter(_fake_digits(n_rest, case_no, serial, landline))
        new_rest = re.sub(r"\d", lambda _m: next(fake), rest)
        new = prefix + new_rest
        out.append(text[last:m.start()])
        out.append(new)
        last = m.end()
        pairs.append((m.group(0), new))
    out.append(text[last:])
    return "".join(out), pairs


def mask_for_report(s: str) -> str:
    """Hide the middle 4 digits (digits 4..7) of a matched number."""
    count = 0

    def sub(m):
        nonlocal count
        count += 1
        return "X" if 4 <= count <= 7 else m.group(0)
    return re.sub(r"\d", sub, s)


def leftovers(text: str) -> list[str]:
    """Phone-looking strings that are not our fake numbers."""
    found = []
    for m in re.finditer(r"(?<!\d)\d{9,11}(?!\d)", text):
        found.append(m.group(0))
    for m in PHONE_RE.finditer(text):
        found.append(m.group(0))
    fake = re.compile(r"^(?:(?:\+?84|0)[\s.\-–—_~*]*)?9[\s.\-–—_~*]*0[\s.\-–—_~*]*0")
    return [f for f in found if not fake.match(f)]


def main(argv=None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass
    src = Path(argv[0]) if argv else DEFAULT
    dst = src.with_name("cases_masked.jsonl")
    rep = src.with_name("mask_report.txt")
    lines, report, total = [], [], 0
    print("ca | số đã thay")
    for idx, line in enumerate(src.read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip():
            continue
        case = json.loads(line)
        new_text, pairs = mask_text(case.get("text", ""), idx)
        case["text"] = new_text
        lines.append(json.dumps(case, ensure_ascii=False))
        total += len(pairs)
        print(f"{case.get('id', idx)} | {len(pairs)}")
        for old, new in pairs:
            report.append(f"{case.get('id', idx)}\t{mask_for_report(old)!r}\t-> {new!r}")
    dst.write_text("\n".join(lines) + "\n", encoding="utf-8")
    rep.write_text("\n".join(report) + "\n", encoding="utf-8")
    left = []
    for line in lines:
        case = json.loads(line)
        left += [(case["id"], s) for s in leftovers(case["text"])]
    print(f"TỔNG đã thay: {total}; còn sót: {len(left)}")
    for cid, s in left:
        print("  SÓT", cid, mask_for_report(s))
    print(f"ghi: {dst}\nghi: {rep}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
