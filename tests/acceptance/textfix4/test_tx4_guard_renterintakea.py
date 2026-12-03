"""RENTERINTAKE A (Khanh duyệt 03/12/2026): the narrow exception added to tx4_guard stays narrow.

Only ask_text (its five old values) and the vi summary_extra may change value in place; every other removed or
changed renter_text.py line is still reported by bad_removed_lines.
"""
import importlib.util
import subprocess
from pathlib import Path

import pytest

_PATH = Path(__file__).resolve().parent / "tx4_guard.py"
_spec = importlib.util.spec_from_file_location("tx4_guard_ria", _PATH)
guard = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(guard)

OLD = '''_VI = {
    "mode_prompt": "[[You]] muốn tạo nhu cầu thuê bằng cách nào?", "ask_text": "[[You]] hãy viết đầy đủ nhu cầu thuê trong một tin nhắn.",
    "summary_extra": "Đã ghi thêm:{extras}.", "summary_lease": "thuê {n} tháng",
    "ask_budget": "Ngân sách tối đa mỗi tháng?",
}
'''
NEW_ASK = '"[[You]] hãy viết đầy đủ nhu cầu thuê trong một tin nhắn. Ví dụ: \\"Căn hộ 2PN\\""'


def _repo(tmp_path, new_text):
    root = tmp_path / "r"
    (root / "renter").mkdir(parents=True)
    f = root / "renter" / "renter_text.py"
    f.write_text(OLD, encoding="utf-8")
    run = lambda *a: subprocess.run(["git", *a], cwd=str(root), check=True, capture_output=True)
    run("init", "-q")
    run("-c", "user.email=t@t", "-c", "user.name=t", "add", "renter/renter_text.py")
    run("-c", "user.email=t@t", "-c", "user.name=t", "commit", "-q", "-m", "base")
    f.write_text(new_text, encoding="utf-8")
    return root


def test_approved_changes_pass(tmp_path):
    new = (OLD.replace('"[[You]] hãy viết đầy đủ nhu cầu thuê trong một tin nhắn."', NEW_ASK)
              .replace('"Đã ghi thêm:{extras}."', '"Đã ghi thêm: {extras}."'))
    assert guard.bad_removed_lines(_repo(tmp_path, new), "HEAD") == []


@pytest.mark.parametrize("old, new", [
    ('"Ngân sách tối đa mỗi tháng?"', '"Ngân sách mỗi tháng?"'),                    # another key reworded
    ('"thuê {n} tháng"', '"{n} tháng thuê"'),                                       # neighbour pair on an allowed line
    ('"[[You]] muốn tạo nhu cầu thuê bằng cách nào?"', '"Tạo nhu cầu?"'),          # neighbour of ask_text
])
def test_other_changes_stay_red(tmp_path, old, new):
    assert guard.bad_removed_lines(_repo(tmp_path, OLD.replace(old, new)), "HEAD") != []


def test_removed_line_stays_red(tmp_path):
    new = OLD.replace('    "ask_budget": "Ngân sách tối đa mỗi tháng?",\n', "")
    assert guard.bad_removed_lines(_repo(tmp_path, new), "HEAD") != []


def test_allowed_key_with_other_old_value_stays_red():
    assert not guard.renterintakea_ok({"ask_text": "Some other old prompt."}, {"ask_text": "New."})
    assert not guard.renterintakea_ok({"summary_extra": "Added:{extras}."}, {"summary_extra": "Added: {extras}."})
    assert not guard.renterintakea_ok({"ask_text": "Write your full rental request in one message."},
                                      {"ask_text": "Write your full rental request in one message."})
