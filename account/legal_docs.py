"""Parse versioned legal Markdown into structured data; never produces HTML."""
from __future__ import annotations

import re
from pathlib import Path

from db import broker_terms
from db.consent import PRIVACY_VERSION, TOS_VERSION

ROOT = Path(__file__).resolve().parents[1] / "docs" / "legal" / "current"
# TERMS8 lượt 4 (Khanh 09/12): notes for the team live in the source files («[CẦN LUẬT SƯ: …]», «[CHỜ CODE: …]»,
# «[Khanh quyết …]», «[LUẬT SƯ chốt …]», «(Đo code …)») and are never shown to a user. One pattern finds them for both
# jobs: open_markers() lists them (the prod blocker) and strip_internal_notes() removes them from what is drawn.
_NOTE = re.compile(r"\[(?:CẦN|CHỜ|NEEDS|WAITING|LUẬT SƯ|LAWYER|Khanh)[^\]]*\]|\((?:Đo code|Code check)[^)]*\)", re.S)
_MARKER = _NOTE


def strip_internal_notes(text):
    """The text as a user may read it: every internal note removed together with the white space before it (so a note
    on its own line, in the middle of a sentence, at the end of one, or inside a table cell leaves no gap and no lone
    full stop). The source files keep the notes; their hash (VERSIONS.json) is taken over the source, not over this."""
    return re.sub(r"\s*(?:%s)" % _NOTE.pattern, "", text)


def _t(text):
    """Plain text for the UI: bold marks are dropped (the page escapes everything and draws no inline markup)."""
    return text.replace("**", "").strip()


def _cont(line):
    """A wrapped line of a list item: indented, not itself a new item."""
    return line.startswith("  ") and line.strip() and not line.startswith("  - ") and not re.match(r"^\s*\d+\. ", line)


def _flush_paragraph(lines, blocks):
    if lines:
        blocks.append({"p": _t(" ".join(x.strip() for x in lines))})
        lines.clear()


def _blocks(lines, lang, path=None, nums=None):
    out, para = [], []
    i = 0
    while i < len(lines):
        line = lines[i]
        if line == "{{fee_articles}}":
            _flush_paragraph(para, out)
            out.append({"fee": broker_terms.articles(path=path, lang=lang, nums=nums)})
            i += 1
        elif line.startswith("### "):
            _flush_paragraph(para, out)
            out.append({"h3": _t(line[4:])})
            i += 1
        elif re.match(r"^- ", line):
            _flush_paragraph(para, out)
            items = []
            while i < len(lines) and (lines[i].startswith("- ") or lines[i].startswith("  - ") or (items and _cont(lines[i]))):
                if lines[i].startswith("  - ") and items:
                    items[-1]["sub"].append(_t(lines[i][4:]))
                elif lines[i].startswith("- "):
                    items.append({"text": _t(lines[i][2:]), "sub": []})
                elif items[-1]["sub"]:
                    items[-1]["sub"][-1] = items[-1]["sub"][-1] + " " + _t(lines[i])
                else:
                    items[-1]["text"] = items[-1]["text"] + " " + _t(lines[i])
                i += 1
            out.append({"ul": items})
        elif re.match(r"^\d+\. ", line):
            _flush_paragraph(para, out)
            items = []
            while i < len(lines) and (re.match(r"^\d+\. ", lines[i]) or (items and _cont(lines[i]))):
                if re.match(r"^\d+\. ", lines[i]):
                    items.append(_t(re.sub(r"^\d+\.\s+", "", lines[i])))
                else:
                    items[-1] = items[-1] + " " + _t(lines[i])
                i += 1
            out.append({"ol": items})
        elif line.startswith("|"):
            _flush_paragraph(para, out)
            rows = []
            while i < len(lines) and lines[i].startswith("|"):
                cells = [_t(c) for c in lines[i].strip("|").split("|")]
                if not all(re.fullmatch(r":?-+:?", c) for c in cells):
                    rows.append(cells)
                i += 1
            out.append({"table": rows})
        elif not line.strip():
            _flush_paragraph(para, out)
            i += 1
        else:
            para.append(line)
            i += 1
    _flush_paragraph(para, out)
    return out


def _fill_numbers(text, lang, path=None, nums=None):
    """TERMSYNC 08/12: the Terms file holds {{premium_price}} and {{fee_rate}} (its hash is taken over this template);
    the numbers in force are written in when the page is drawn."""
    if "{{premium_price}}" not in text and "{{fee_rate}}" not in text and "{{source_cap}}" not in text:
        return text
    n = nums or broker_terms.numbers(path)
    price = n["premium_text"].replace(".", ",") if lang == "en" else n["premium_text"]
    rate = n["rate_text"].replace(",", ".") if lang == "en" else n["rate_text"]
    cap = str(n["source_daily_cap"]) if n.get("source_daily_cap") is not None else str(broker_terms._source_cap(path))
    if n.get("on_rent"):                  # FEERENT 5 (A2/A13): the file (and its hash) stay as approved; the basis words follow the switch
        text = text.replace("{{fee_rate}} hoa hồng", "{{fee_rate}} một tháng tiền nhà").replace(
            "{{fee_rate}} of commission", "{{fee_rate}} of one month's rent")
    if broker_terms.pilot_on(n, path):     # PILOTFREE 11/12: the file and its hash stay as approved; the sentence follows PILOT_MODE
        if lang == "en":
            text = text.replace("applies to every plan, including Premium.",
                                "applies to every plan, including Premium. " + broker_terms.PILOT_FREE_EN, 1)
        else:
            text = text.replace("áp dụng cho mọi gói, kể cả Premium.", "áp dụng cho mọi gói, kể cả Premium. "
                                + broker_terms.PILOT_FREE_VI.replace("<<pn>>", "môi giới"), 1)   # the Terms speak of «môi giới»
    return text.replace("{{premium_price}}", price).replace("{{fee_rate}}", rate).replace("{{source_cap}}", cap)


def _fill_version(text, version):
    """LEGAL13 (Khanh 09/12): the head line of the policy reads its date and version from the code (db/consent.py), never
    typed by hand. A version is a date (yyyy-mm-dd); it is also the day the text takes effect, drawn as dd/mm/yyyy."""
    if "{{effective_date}}" not in text and "{{version}}" not in text:
        return text
    y, m, d = version.split("-")
    return text.replace("{{effective_date}}", f"{d}/{m}/{y}").replace("{{version}}", version)


def doc(kind, lang="vi", path=None, nums=None):
    if kind not in {"tos", "privacy"}:
        raise ValueError("unknown legal document")
    lang = lang if lang in {"vi", "en"} else "vi"
    text = (ROOT / f"{kind}.{lang}.md").read_text(encoding="utf-8").replace("\r\n", "\n")
    text = strip_internal_notes(text)         # TERMS8 lượt 4: never show an internal note to a user
    text = _fill_numbers(text, lang, path, nums)
    version = TOS_VERSION if kind == "tos" else PRIVACY_VERSION
    text = _fill_version(text, version)
    lines = text.splitlines()
    title = lines[0][2:].strip()
    first = next((i for i, x in enumerate(lines) if x.startswith("## ")), len(lines))
    head = " ".join(x.strip() for x in lines[1:first] if x.strip())        # LEGAL13: «Cập nhật … · Phiên bản …» under the title
    sections = []
    current = None
    for line in lines[1:]:
        if line.startswith("## "):
            if current is not None:
                sections.append({"h": current[0], "blocks": _blocks(current[1], lang, path, nums)})
            current = [line[3:].strip(), []]
        elif current is not None:
            current[1].append(line)
    if current is not None:
        sections.append({"h": current[0], "blocks": _blocks(current[1], lang, path, nums)})
    return {"kind": kind, "version": TOS_VERSION if kind == "tos" else PRIVACY_VERSION,
            "title": title, "head": head, "sections": sections}


def open_markers():
    found = []
    for path in sorted(ROOT.glob("*.md")):
        for marker in _MARKER.findall(path.read_text(encoding="utf-8")):
            found.append({"file": path.name, "text": marker})
    return found
