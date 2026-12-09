"""TEXTFIX4 gate 1 (Opus, 11/11/2026): the one exception to the "renter_text.py only gains lines" guards
(renterui2 / renterui3 / renterui4). Owner (Khanh popup 11/11): TEXTFIX4 may OVERWRITE the English value of the keys
in test_textfix4.TABLE["renter_text.py"]. Nothing else.

A removed line is allowed only when an added line in the same hunk has the same text with every "key": "value"
pair blanked (same keys, same order, same punctuation), and every pair whose value differs is a TABLE key inside an
English block (an "en": { ... } dict, or a top-level _..._EN = { ... } dict). Every other removed line stays red.
TABLE keys are read from test_textfix4.py by ast (one source of truth; that module is not imported).
"""
import ast
import re
import subprocess
from pathlib import Path

HERE = Path(__file__).resolve().parent
PAIR = re.compile(r'"(\w+)"\s*:\s*"((?:[^"\\\n]|\\.)*)"')
HUNK = re.compile(r"^@@ -(\d+)(?:,(\d+))? \+\d+(?:,\d+)? @@")
LANG_OPEN = re.compile(r'^\s*"(vi|en|ru|zh|ko)"\s*:\s*\{')
TOP_DICT = re.compile(r"^([A-Z_][A-Z0-9_]*)\s*(?::[^=]*)?=\s*\{")

# LANGMIX2 (16/11, Khanh approved): these four old lines change on purpose (vi Luu / Da luu / So dien thoai, English day Wed, 4 Nov).
LANGMIX2_CHANGED = (
    '        "channel_phone": "SĐT", "channel_zalo": "Zalo", "channel_whatsapp": "WhatsApp", "channel_telegram": "Telegram",',
    '        "offer_undo": "Hoàn tác", "offer_skipped_count": "Đã bỏ qua {n} căn", "offer_shortlist": "Shortlist",',
    '        "offer_shortlisted": "Đã shortlist", "offer_home_booked": "Căn này đã có lịch xem được chốt nên không bỏ qua được.",',
    '        return f"{day.day} {_MONTHS_EN[day.month - 1]}"',
)

# REDFIX S3 (12/11): offer_block_meta's own copy of the Russian plural rule moves into ru_plural.ru_form.
# This exact 7-line block (one hunk) may disappear from renter_text.py; nothing else is allowed by this list.
RU_PLURAL_MOVED = (
    "        mod100, mod10 = count % 100, count % 10",
    "        if mod10 == 1 and mod100 != 11:",
    '            noun = "объект"',
    "        elif mod10 in (2, 3, 4) and mod100 not in (12, 13, 14):",
    '            noun = "объекта"',
    "        else:",
    '            noun = "объектов"',
)


# RENTERINTAKE A (Khanh duyệt 03/12/2026): the ask_text prompt (5 languages) gains the long worded example, and the
# vi summary_extra gains the missing space after the colon. Only these exact (key, OLD value) pairs may change value
# in place (same keys, same line shape); a changed pair with any other key or any other old value stays red.
RENTERINTAKEA_CHANGED = {
    ("ask_text", "Write your full rental request in one message."),
    ("ask_text", "[[You]] hãy viết đầy đủ nhu cầu thuê trong một tin nhắn."),
    ("ask_text", "Опишите весь запрос одним сообщением."),
    ("ask_text", "请用一条消息写下完整租房需求。"),
    ("ask_text", "원하는 임대 조건을 한 메시지에 모두 적어 주세요."),
    ("summary_extra", "Đã ghi thêm:{extras}."),
    # Khanh quyết 03/12 (sửa màn Sửa nhu cầu đúng mẫu ui/mock-v3-renter-request-2026-12-03): en «I have a pet»,
    # vi «Không có». Only these two old values; ru/zh/ko and the other language of each key stay red if changed.
    ("edit_pets_yes", "I have pets"),
    ("edit_pets_no", "Không có thú cưng"),
    # Câu 84 Khanh duyệt 05/12 (PHONEGATE: số điện thoại chỉ chia sẻ sau khi môi giới xác nhận giờ xem): only the vi greeting's old value.
    ("greeting", "Xin chào! Dịch vụ tìm nhà thuê của TrueNest miễn phí. Thông tin liên hệ chỉ gửi cho môi giới [[you]] chọn."),
    # KHOINVITE (Khanh duyệt 09/12): «Danh mục TrueNest» thành «Căn hợp yêu cầu của bạn» (tên màn kho phía khách). Chỉ các giá trị cũ này.
    ('btn_kho', 'Xem căn trong danh mục'),
    ('edit_stock_title', 'Matching homes on TrueNest: {n}'),
    ('edit_stock_title', '{n} căn khớp trong Danh mục'),
    ('hub_row_kho', 'Danh mục TrueNest'),
    ('hub_row_kho', 'More homes on TrueNest'),
    ('hub_row_kho', 'TrueNest 房源库'),
    ('hub_row_kho', 'TrueNest 매물함'),
    ('hub_row_kho', 'Каталог TrueNest'),
    ('hub_today_kho_sub', 'Xem trong danh mục TrueNest'),
    ('kho_empty_body', 'Danh mục TrueNest chưa có căn hợp ngân sách, khu vực và số phòng ngủ của [[you]]. Nới ngân sách hoặc thêm khu vực thường cho nhiều căn hơn.'),
    ('kho_error_title', 'Không tải được danh mục'),
    ('kho_loading', 'Đang tìm trong danh mục TrueNest…'),
    ('kho_page_title', 'Danh mục TrueNest'),
    ('kho_page_title', 'More homes on TrueNest'),
    ('kho_page_title', 'TrueNest 房源库'),
    ('kho_page_title', 'TrueNest 매물함'),
    ('kho_page_title', 'Каталог TrueNest'),
}


def renterintakea_ok(old_pairs, new_pairs):
    """True when every pair whose value differs is one of RENTERINTAKEA_CHANGED (and at least one differs)."""
    changed = [(k, v) for k, v in old_pairs.items() if v != new_pairs.get(k)]
    return bool(changed) and all(pair in RENTERINTAKEA_CHANGED for pair in changed)


def table_keys():
    tree = ast.parse((HERE / "test_textfix4.py").read_text(encoding="utf-8"))
    for node in tree.body:
        if isinstance(node, ast.Assign) and any(getattr(t, "id", "") == "TABLE" for t in node.targets):
            table = node.value
            for k, v in zip(table.keys, table.values):
                if isinstance(k, ast.Constant) and k.value == "renter/renter_text.py":
                    return {e.value for e in v.keys if isinstance(e, ast.Constant)}
    raise AssertionError("TABLE['renter_text.py'] not found in test_textfix4.py")


def _skeleton(line):
    return PAIR.sub(lambda m: '"%s": §' % m.group(1), line), dict(PAIR.findall(line))


def _lang_at(old_lines, lineno):
    """Language of the dict holding 1-based line `lineno` of the old file: walk back to the nearest opener."""
    for i in range(lineno - 1, -1, -1):
        text = old_lines[i]
        m = LANG_OPEN.match(text)
        if m:
            return m.group(1)
        m = TOP_DICT.match(text)
        if m:
            return "en" if m.group(1).endswith("_EN") else None
    return None


def bad_removed_lines(root, ref, rel="renter/renter_text.py"):
    """Removed lines of `git diff -U0 ref -- rel` (ref vs working tree) that the TEXTFIX4 exception does not cover."""
    # Commits before the package move (13/11) hold the file at the repo root (renter_text.py), not renter/.
    old_rel = rel
    if subprocess.run(["git", "cat-file", "-e", "%s:%s" % (ref, rel)], cwd=str(root), capture_output=True).returncode != 0:
        old_rel = rel.partition("/")[2] or rel
    old_bytes = subprocess.run(["git", "show", "%s:%s" % (ref, old_rel)], cwd=str(root), capture_output=True, check=True
                               ).stdout
    if old_rel == rel:
        diff = subprocess.run(["git", "diff", "-U0", ref, "--", rel], cwd=str(root), capture_output=True, check=True
                              ).stdout.decode("utf-8")
    else:   # same hunks as a diff against the old path: compare the old blob with the working file
        import os, tempfile
        with tempfile.TemporaryDirectory() as tmp:
            old_file = os.path.join(tmp, "old.py")
            Path(old_file).write_bytes(old_bytes)
            diff = subprocess.run(["git", "diff", "--no-index", "-U0", old_file, str(Path(root) / rel)], cwd=str(root),
                                  capture_output=True).stdout.decode("utf-8")   # exit 1 = differences, not an error
    old_lines = old_bytes.decode("utf-8").splitlines()
    keys = table_keys()
    bad, hunks = [], []
    for line in diff.splitlines():
        m = HUNK.match(line)
        if m:
            hunks.append([int(m.group(1)), [], []])
        elif hunks and line.startswith("-") and not line.startswith("---"):
            hunks[-1][1].append(line[1:])
        elif hunks and line.startswith("+") and not line.startswith("+++"):
            hunks[-1][2].append(line[1:])
    for start, removed, added in hunks:
        if tuple(removed) == RU_PLURAL_MOVED:   # the whole 7-line block, as one hunk, nothing else
            continue
        free = list(added)
        for offset, old in enumerate(removed):
            skel, old_pairs = _skeleton(old)
            lang = _lang_at(old_lines, start + offset)
            match = None
            for cand in free:
                cskel, new_pairs = _skeleton(cand)
                if cskel != skel:
                    continue
                changed = [k for k in old_pairs if old_pairs[k] != new_pairs.get(k)]
                if changed and lang == "en" and all(k in keys for k in changed):
                    match = cand
                    break
                if renterintakea_ok(old_pairs, new_pairs):
                    match = cand
                    break
            if match is None:
                # MOCKB 15/11: a pure insertion (new key added inside an existing physical line) loses no text: every
                # word of the old line is still, in order, in one added line of the same hunk.
                for cand in free:
                    it = iter(cand.split())
                    if all(w in it for w in old.split()):
                        match = cand
                        break
            if match is None and old in LANGMIX2_CHANGED:
                continue
            if match is None:
                bad.append(old)
            else:
                free.remove(match)
    return bad
