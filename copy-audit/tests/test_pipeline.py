"""Test của chính pipeline copy-audit, trên một repo git giả lập (không đụng repo thật).

Chạy: python -m pytest copy-audit/tests -q --timeout 120
"""
from __future__ import annotations

import json
import subprocess
import sys
from collections import Counter
from pathlib import Path

import pytest

TOOLS = Path(__file__).resolve().parents[1] / "tools"
sys.path.insert(0, str(TOOLS))

from copyaudit import classify as CL  # noqa: E402
from copyaudit import importer, patch, reconcile  # noqa: E402
from copyaudit import snapshot as S  # noqa: E402
from copyaudit.textutil import placeholder_signature  # noqa: E402

CFG = json.loads((TOOLS.parent / "config" / "sources.json").read_text(encoding="utf-8"))
RULES = json.loads((TOOLS.parent / "config" / "components.json").read_text(encoding="utf-8"))["rules"]

BOT_V1 = '''\
GREETING = "Chào Anh/Chị, em là Daisy."


def start(name, n):
    send(f"Em đã lưu {n} căn cho {name}.")
    send("Anh/Chị muốn xem lịch hôm nay không?")
    if n == 0:
        send("Chưa có căn nào trong danh sách.")
    send("Đây là một câu sẽ bị xoá hoàn toàn khỏi mã.")
    send("Bước một xong. Bước hai đang chờ xác nhận của Anh/Chị.")


def other():
    send("Câu này sẽ được dời sang hàm khác.")
'''

BOT_V2 = '''\
GREETING = "Chào Anh/Chị, em là Daisy."


def start(name, n):
    send(f"Em đã lưu {n} căn cho {name} rồi.")
    send("Anh/Chị muốn xem lịch hôm nay không?")
    if n == 0:
        send("Chưa có căn nào trong danh sách.")
    send("Bước một xong.")
    send("Bước hai đang chờ xác nhận của Anh/Chị.")


def moved_here():
    send("Câu này sẽ được dời sang hàm khác.")


def brand_new():
    send("Câu hoàn toàn mới chưa ai biên tập.")
'''

BOT_V3_PLACEHOLDER = BOT_V2.replace('f"Em đã lưu {n} căn cho {name} rồi."', 'f"Em đã lưu {n} căn rồi."')

JS_V1 = """App.route('/home', function () {
  toast('Đã lưu thay đổi');
  var t = `Xin chào ${UI.address()}, hôm nay có ${n} việc.`;
});
"""


def _git(repo, *a):
    subprocess.run(["git", *a], cwd=repo, check=True, capture_output=True)


def _commit(repo, files, msg):
    for p, s in files.items():
        f = repo / p
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_bytes(s.encode("utf-8"))
    _git(repo, "add", "-A")
    _git(repo, "commit", "-q", "-m", msg)
    return subprocess.run(["git", "rev-parse", "HEAD"], cwd=repo, capture_output=True, text=True, check=True).stdout.strip()


@pytest.fixture()
def env(tmp_path):
    repo = tmp_path / "repo"
    repo.mkdir()
    _git(repo, "init", "-q")
    _git(repo, "config", "user.email", "t@example.invalid")
    _git(repo, "config", "user.name", "t")
    _git(repo, "config", "core.autocrlf", "false")
    root = tmp_path / "audit"
    (root / "config").mkdir(parents=True)
    c1 = _commit(repo, {"bot/handlers.py": BOT_V1, "webapp/static/v3/home.js": JS_V1}, "v1")
    c2 = _commit(repo, {"bot/handlers.py": BOT_V2}, "v2")
    c3 = _commit(repo, {"bot/handlers.py": BOT_V3_PLACEHOLDER}, "v3")

    def snap(commit, sid):
        S.snapshot(repo, root, commit=commit, cfg=CFG, rules=RULES, snapshot_id=sid)
        return S.load(root, sid)[0]
    return {"repo": repo, "root": root, "c": (c1, c2, c3), "snap": snap}


def _by_text(recs):
    return {r["display_text"]: r for r in recs}


# ---------------- trích xuất ----------------

def test_extract_python_and_js(env):
    recs = env["snap"](env["c"][0], "s1")
    t = _by_text(recs)
    assert "Chào Anh/Chị, em là Daisy." in t
    f = t["Em đã lưu {n} căn cho {name}."]
    assert f["node_kind"] == "fstring"
    assert placeholder_signature(f["display_text"]) == f["placeholder_signature"] and "{n}" in f["placeholder_signature"]
    cond = t["Chưa có căn nào trong danh sách."]["trigger_condition"]
    assert "n == 0" in (cond if isinstance(cond, str) else " ".join(cond or []))
    assert t["Đã lưu thay đổi"]["usage"] == "toast"
    assert any("${UI.address()}" in r["display_text"] for r in recs)
    # copy_id không phụ thuộc chữ: chạy lại cho cùng id
    again = S.build_records(S.GitTree(env["repo"], env["c"][0]), CFG, RULES)[0]
    assert sorted(r["copy_id"] for r in again) == sorted(r["copy_id"] for r in recs)


def test_snapshot_immutable(env):
    env["snap"](env["c"][0], "s1")
    with pytest.raises(SystemExit):
        S.snapshot(env["repo"], env["root"], commit=env["c"][1], cfg=CFG, rules=RULES, snapshot_id="s1")
    # cùng nội dung: dùng lại, không lỗi
    _, _, reused = S.snapshot(env["repo"], env["root"], commit=env["c"][0], cfg=CFG, rules=RULES, snapshot_id="s1")
    assert reused


# ---------------- diff ----------------

def _changes(env, a, b):
    env["snap"](env["c"][a], "v%d" % a)
    env["snap"](env["c"][b], "v%d" % b)
    _, summ = reconcile.run(env["root"], "v%d" % a, "v%d" % b, carry=False)
    rows = [json.loads(l) for l in (env["root"] / "diffs" / ("v%d__v%d.jsonl" % (a, b))).read_text(encoding="utf-8").splitlines()]
    return rows, summ


def _find(rows, change, text):
    return [r for r in rows if r["change"] == change and text in ((r["head_text"] or "") + "|" + (r["base_text"] or ""))]


def test_diff_classes(env):
    rows, summ = _changes(env, 0, 1)
    assert _find(rows, "UNCHANGED", "Chào Anh/Chị, em là Daisy.")
    assert _find(rows, "UNCHANGED", "Chưa có căn nào trong danh sách.")
    assert _find(rows, "MODIFIED_TEXT", "rồi.")
    assert _find(rows, "MOVED", "Câu này sẽ được dời sang hàm khác.")
    assert _find(rows, "DELETED", "Đây là một câu sẽ bị xoá hoàn toàn khỏi mã.")
    assert _find(rows, "ADDED", "Câu hoàn toàn mới chưa ai biên tập.")
    assert _find(rows, "SPLIT", "Bước một xong.")
    # mọi bản ghi được đếm đúng một lần ở mỗi phía
    base = [r["base_copy_id"] for r in rows if r["base_copy_id"]]
    assert len(base) == len(set(base)) or any(r["change"] == "SPLIT" for r in rows)
    assert all(r["reasons"] for r in rows if r["change"] != "UNCHANGED")


def test_diff_placeholder_change(env):
    rows, _ = _changes(env, 1, 2)
    hit = _find(rows, "MODIFIED_PLACEHOLDER", "Em đã lưu {n} căn rồi.")
    assert hit, Counter(r["change"] for r in rows)


def test_diff_ambiguous_duplicates():
    def rec(cid, path, line, text, sym):
        return {"copy_id": cid, "file_path": path, "line_start": line, "display_text": text, "content_hash": "h:" + text,
                "context_hash": "c" + sym, "identity_key": path + "::" + sym + "::display::0", "component": "daisy", "audience_effective": "broker", "anchor": path + "::" + sym,
                "parent_symbol": sym, "placeholder_signature": "", "symbol_name": sym, "usage": "display"}
    base = [rec("A1", "a.py", 1, "Câu trùng lặp ở hai nơi khác nhau.", "f1"), rec("A2", "b.py", 1, "Câu trùng lặp ở hai nơi khác nhau.", "f2")]
    head = [rec("B1", "c.py", 5, "Câu trùng lặp ở hai nơi khác nhau.", "g1"), rec("B2", "d.py", 9, "Câu trùng lặp ở hai nơi khác nhau.", "g2")]
    out = reconcile.diff(base, head)
    assert {o["change"] for o in out} == {"AMBIGUOUS"}, out


# ---------------- mang phê duyệt ----------------

def test_approval_carry(env):
    rows, _ = _changes(env, 0, 1)
    v0 = {r["display_text"]: r for r in S.load(env["root"], "v0")[0]}
    v1 = {r["copy_id"]: r for r in S.load(env["root"], "v1")[0]}

    def bind(lid, text, cat, ref=None, draft=None):
        return {"legacy_id": lid, "copy_id": v0[text]["copy_id"], "category": cat, "reference_copy": ref, "draft_after": draft}
    binds = {b["legacy_id"]: b for b in [
        bind("S1", "Chào Anh/Chị, em là Daisy.", "approved_direct", "Chào Anh/Chị, em là Daisy."),
        bind("S2", "Em đã lưu {n} căn cho {name}.", "approved_direct", "Em đã lưu {n} căn cho {name}."),
        bind("S3", "Đây là một câu sẽ bị xoá hoàn toàn khỏi mã.", "draft_abc", None, "Câu dự thảo"),
        bind("S4", "Câu này sẽ được dời sang hàm khác.", "unaudited"),
    ]}
    st, stats, hist = reconcile.carry_approvals_through(rows, binds, v1)
    by_lid = {e["legacy_id"]: e for ents in st.values() for e in ents}
    assert by_lid["S1"]["carry"] == "approved_text_matches_code"
    assert by_lid["S2"]["carry"] == "invalidated_text_changed"      # câu duyệt mà chữ đổi: không giữ duyệt
    assert by_lid["S4"]["carry"] == "approval_kept"                 # dời chỗ cùng người nhận
    assert [h["legacy_id"] for h in hist] == ["S3"] and hist[0]["carry"] == "historic_deleted"
    # dự thảo không bao giờ thành duyệt khi phân loại
    approvals = {"by_copy_id": st}
    cls = {c["copy_id"]: c for c in CL.classify_records(list(v1.values()), approvals, [], [])}
    s2 = [cid for cid, ents in st.items() if ents[0]["legacy_id"] == "S2"][0]
    assert cls[s2]["group"] != "DONE"


# ---------------- nhập kết quả biên tập ----------------

def _setup_import(env):
    env["snap"](env["c"][1], "h")
    _git(env["repo"], "checkout", "-q", env["c"][1])      # repo giả: working tree khớp snapshot h
    recs = S.load(env["root"], "h")[0]
    cls = {c["copy_id"]: c for c in CL.classify_records(recs, {}, [], [])}
    return recs, cls


def _row(r, act, prop, **kw):
    d = dict(copy_id=r["copy_id"], source_content_hash=r["content_hash"], source_context_hash=r["context_hash"],
             original_text=r["display_text"], proposed_text=prop, editorial_action=act, applied_standard="G01",
             reason="t", technical_notes=None, product_question=None, confidence=0.9)
    d.update(kw)
    return d


def test_import_rules(env):
    recs, cls = _setup_import(env)
    t = _by_text(recs)
    by_id = {r["copy_id"]: r for r in recs}
    f = t["Em đã lưu {n} căn cho {name} rồi."]
    plain = t["Anh/Chị muốn xem lịch hôm nay không?"]
    new = t["Câu hoàn toàn mới chưa ai biên tập."]
    gone = t["Chưa có căn nào trong danh sách."]
    dup = t["Bước một xong."]
    rows = [
        _row(f, "REWRITE", "Em đã lưu {n} căn cho {name}."),                       # hợp lệ
        _row(plain, "REWRITE", "Anh/Chị muốn xem lịch {extra} hôm nay không?"),    # thêm biến -> lỗi
        _row(new, "KEEP", None, source_content_hash="cu"),                           # lỗi thời
        _row(gone, "REWRITE", "Danh sách chưa có căn."),                             # xung đột
        _row(gone, "REWRITE", "Chưa có căn."),
        _row(dup, "NEEDS_PRODUCT_DECISION", None),                                   # thiếu câu hỏi
        _row(t["Bước hai đang chờ xác nhận của Anh/Chị."], "WHATEVER", None),         # hành động sai
    ]
    acc, rej = importer.validate_rows(rows, by_id, cls, set())
    assert [a["row"] for a in acc] == [0]
    errs = {r["row"]: " ".join(r["errors"]) for r in rej}
    assert "biến động" in errs[1]
    assert "LỖI THỜI" in errs[2]
    assert "XUNG ĐỘT" in errs[3] and "XUNG ĐỘT" in errs[4]
    assert "product_question" in errs[5]
    assert "editorial_action" in errs[6]


def test_import_never_overwrites_approved(env):
    recs, _ = _setup_import(env)
    r = _by_text(recs)["Chào Anh/Chị, em là Daisy."]
    ent = {"legacy_id": "S1", "legacy_category": "approved_direct", "reference_copy": r["display_text"],
           "carry": "approved_text_matches_code", "change": "UNCHANGED", "evidence": []}
    cls = {c["copy_id"]: c for c in CL.classify_records(recs, {"by_copy_id": {r["copy_id"]: [ent]}}, [], [])}
    assert cls[r["copy_id"]]["group"] == "DONE"
    acc, rej = importer.validate_rows([_row(r, "REWRITE", "Xin chào, em là Daisy.")], {x["copy_id"]: x for x in recs}, cls, set())
    assert not acc and "DONE" in " ".join(rej[0]["errors"])


# ---------------- bản vá dry-run ----------------

def test_patch_dry_run_never_writes_source(env, tmp_path):
    recs, cls = _setup_import(env)
    root, repo = env["root"], env["repo"]
    (root / "state").mkdir(exist_ok=True)
    with open(root / "state" / "classification-h.jsonl", "w", encoding="utf-8") as fo:
        for c in cls.values():
            fo.write(json.dumps(c, ensure_ascii=False) + "\n")
    t = _by_text(recs)
    f = t["Em đã lưu {n} căn cho {name} rồi."]
    s = t["Anh/Chị muốn xem lịch hôm nay không?"]
    acc_file = tmp_path / "accepted.jsonl"
    acc_file.write_text("\n".join(json.dumps(x, ensure_ascii=False) for x in [
        _row(f, "REWRITE", "Em đã lưu xong {n} căn cho {name}."),
        _row(s, "REWRITE", "Anh/Chị có muốn xem lịch hôm nay?"),
    ]) + "\n", encoding="utf-8")
    before = (repo / "bot/handlers.py").read_bytes()
    res = patch.run(root, repo, "h", acc_file, "b1")
    assert (repo / "bot/handlers.py").read_bytes() == before, "dry-run không được sửa mã nguồn"
    assert res["ok"] == 2, (root / "patches" / "b1" / "PATCH_REPORT.md").read_text(encoding="utf-8")
    p = root / "patches" / "b1" / "copy.patch"
    txt = p.read_text(encoding="utf-8")
    assert 'f"Em đã lưu xong {n} căn cho {name}."' in txt   # giữ tiền tố f và biểu thức
    assert '"Anh/Chị có muốn xem lịch hôm nay?"' in txt
    subprocess.run(["git", "apply", "--check", str(p)], cwd=repo, check=True)
    # áp thử trên repo giả rồi lùi: quay lại đúng byte gốc
    subprocess.run(["git", "apply", str(p)], cwd=repo, check=True)
    subprocess.run(["git", "apply", str(root / "patches" / "b1" / "rollback.patch")], cwd=repo, check=True)
    assert (repo / "bot/handlers.py").read_bytes() == before


def test_patch_blocks_stale_file(env, tmp_path):
    recs, cls = _setup_import(env)
    root, repo = env["root"], env["repo"]
    (root / "state").mkdir(exist_ok=True)
    with open(root / "state" / "classification-h.jsonl", "w", encoding="utf-8") as fo:
        for c in cls.values():
            fo.write(json.dumps(c, ensure_ascii=False) + "\n")
    s = _by_text(recs)["Anh/Chị muốn xem lịch hôm nay không?"]
    acc_file = tmp_path / "a.jsonl"
    acc_file.write_text(json.dumps(_row(s, "REWRITE", "Câu khác hẳn."), ensure_ascii=False) + "\n", encoding="utf-8")
    (repo / "bot/handlers.py").write_text(BOT_V1, encoding="utf-8")   # tệp đã đổi sau snapshot
    res = patch.run(root, repo, "h", acc_file, "b2")
    assert res["ok"] == 0 and res["blocked"] == 1


# ---------------- phạm vi biên tập (sửa 15/12) ----------------

def test_force_include_beats_exclude():
    paths = ["docs/legal/current/privacy.vi.md", "docs/notes.md", "bot/a.py"]
    sel = S.select_sources(paths, CFG)
    assert "docs/legal/current/privacy.vi.md" in sel and "docs/notes.md" not in sel


def _rec(**kw):
    r = {"copy_id": "Cx", "display_text": "", "usage": "display", "language": "vi", "copy_type": "message",
         "technical_risk": [], "audience": "public", "audience_effective": "public", "component": "public",
         "file_path": "landing/src/strings.json", "locale_key": "idx.001.vi", "placeholder_signature": "",
         "component_basis": "landing", "protected": "approved_marketing", "symbol_name": None, "parent_symbol": None,
         "line_start": 1}
    r.update(kw)
    return r


def test_landing_split():
    from copyaudit import landing_approved as LA
    pieces = LA.load(TOOLS.parent)
    recs = [_rec(copy_id="A", display_text="Bạn tập trung chốt khách. Vận hành để Daisy lo."),    # A01 đã duyệt
            _rec(copy_id="D", file_path="webapp/static/landing/demo.js", display_text="Xong! Đã nhập 1 căn"),
            _rec(copy_id="K", locale_key="dk.010.vi", display_text="Điều khoản sử dụng dịch vụ"),
            _rec(copy_id="N", display_text="Một câu landing chưa ai duyệt cả")]
    g = {c["copy_id"]: c for c in CL.classify_records(recs, {}, [], [], pieces)}
    assert g["A"]["group"] == "P" and "A01" in g["A"]["reasons"][0]
    assert g["D"]["group"] == "P" and "demo" in g["D"]["reasons"][0]
    assert g["K"]["group"] == "P" and "Điều khoản" in g["K"]["reasons"][0]
    assert g["N"]["group"] == "B"


def test_vietnamese_without_diacritics_stays_in_scope():
    recs = [_rec(copy_id="G", language="en", usage="button", display_text="Ghi deal", file_path="bot/x.py", protected=None,
                 audience="broker", audience_effective="broker", component="daisy"),
            _rec(copy_id="E", language="en", usage="button", display_text="Open dashboard", file_path="bot/x.py", protected=None,
                 audience="broker", audience_effective="broker", component="daisy")]
    g = {c["copy_id"]: c["group"] for c in CL.classify_records(recs, {}, [], [])}
    assert g["G"] == "B" and g["E"] == "X_en"


def test_handoff_email_scan_skips_json_escape():
    import re
    from copyaudit import handoff as H
    pat = [v for v in vars(H).values() if isinstance(v, dict) and "email" in v][0]["email"]
    bs = chr(92)
    assert re.findall(pat, "a" + bs + "nhotro@truenest.vn") == ["hotro@truenest.vn"]
    assert re.findall(pat, "gui lan@gmail.com") == ["lan@gmail.com"]
