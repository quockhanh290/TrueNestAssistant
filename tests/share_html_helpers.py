"""Meaning-level readers for the public page /s/<token>.

The page markup/CSS changes with each redesign; tests read it through these
helpers (view frames by id, visible text, CSS bundle from disk) instead of
class names, tag shapes or JS function names.  Hooks relied on: id="v-list",
id="v-can-N", id="v-so-sanh", <a href="#can-N" data-go="can-N">,
data-rented="1", data-go="so-sanh", <h1>, tel:/zalo.me hrefs.
"""
import html as _html
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
V2 = os.path.join(ROOT, "webapp", "static", "v2")

# a hex colour in a CSS-like position (not an href="#anchor" / url(#id))
HEX = re.compile(r"(?<=[:\s,(])(?<!url\()#[0-9a-fA-F]{3,8}\b(?![-\w])")


def text_of(fragment):
    """Visible text: drop script/style, tags become spaces, whitespace folded."""
    s = re.sub(r"<(script|style)\b.*?</\1>", " ", fragment, flags=re.S | re.I)
    s = re.sub(r"<[^>]+>", " ", s)
    return re.sub(r"\s+", " ", _html.unescape(s)).strip()


def frames(page):
    """{'v-list': html, 'v-can-1': html, ...}: each view id up to the next one."""
    marks = [(m.start(), m.group(1)) for m in
             re.finditer(r'<[^>]*\bid="(v-[a-z0-9-]+)"', page)]
    out = {}
    for n, (pos, vid) in enumerate(marks):
        end = marks[n + 1][0] if n + 1 < len(marks) else len(page)
        out[vid] = page[pos:end]
    return out


def frame(page, vid):
    return frames(page)[vid]


def frame_text(page, vid):
    return text_of(frame(page, vid))


def has_frame(page, vid):
    return vid in frames(page)


def card_numbers(page):
    """Distinct can-N targets of the cards inside the list view."""
    if not has_frame(page, "v-list"):
        return []
    return sorted(set(int(n) for n in
                      re.findall(r'href="#can-(\d+)"', frame(page, "v-list"))))


def card_tags(page):
    """The <a ... href="#can-N" ...> opening tags in the list view, by N."""
    out = {}
    for m in re.finditer(r"<a\b[^>]*>", frame(page, "v-list")):
        h = re.search(r'href="#can-(\d+)"', m.group(0))
        if h:
            out[int(h.group(1))] = m.group(0)
    return out


def heading_cells(page):
    """Compare table: header cells that link to a listing (one per listing)."""
    table = re.search(r"<table\b.*?</table>", frame(page, "v-so-sanh"), re.S).group(0)
    head = re.search(r"<thead\b.*?</thead>", table, re.S).group(0)
    return [c for c in re.findall(r"<th\b.*?</th>", head, re.S)
            if re.search(r'href="#can-\d+"', c)]


def table_row_cells(page, label):
    """Visible text of every non-label cell on the compare-table row `label`."""
    table = re.search(r"<table\b.*?</table>", frame(page, "v-so-sanh"), re.S).group(0)
    for tr in re.findall(r"<tr\b.*?</tr>", table, re.S):
        cells = re.findall(r"<t[hd]\b.*?</t[hd]>", tr, re.S)
        if cells and text_of(cells[0]) == label:
            return [text_of(c) for c in cells[1:]]
    return None


def shows(fragment_or_text, *parts):
    """True when the visible text contains the parts in this order."""
    t = text_of(fragment_or_text)
    pos = 0
    for p in parts:
        i = t.find(p, pos)
        if i < 0:
            return False
        pos = i + len(p)
    return True


def css_bundle(page):
    """Inline <style> plus every linked /static/v2/*.css read from disk."""
    css = "\n".join(re.findall(r"<style\b[^>]*>(.*?)</style>", page, re.S))
    for href in re.findall(
            r'<link\b[^>]*rel="stylesheet"[^>]*href="(/static/v2/[^"?#]+\.css)', page):
        with open(os.path.join(V2, href[len("/static/v2/"):]), encoding="utf-8") as fh:
            css += "\n" + fh.read()
    for href in re.findall(
            r'<link\b[^>]*href="(/static/v2/[^"?#]+\.css)[^>]*rel="stylesheet"', page):
        with open(os.path.join(V2, href[len("/static/v2/"):]), encoding="utf-8") as fh:
            css += "\n" + fh.read()
    return css


def font_faces(css):
    """[(family, [urls])] for every @font-face in the css."""
    out = []
    for blk in re.findall(r"@font-face\s*\{([^}]*)\}", css):
        fam = re.search(r"font-family:\s*[\"']?([^;\"']+)", blk).group(1).strip()
        out.append((fam, re.findall(r"url\(\s*[\"']?([^)\"']+)", blk)))
    return out


def font_urls(css):
    return [u for _, urls in font_faces(css) for u in urls]


def h1_texts(fragment):
    return [text_of(x) for x in re.findall(r"<h1\b[^>]*>(.*?)</h1>", fragment, re.S)]


def icon_before(fragment, label):
    """Icon id (href="#ID") of the last <use> placed before `label` text."""
    pos = fragment.find(label)
    if pos < 0:
        return None
    uses = re.findall(r'<use\b[^>]*href="#([^"]+)"', fragment[:pos])
    return uses[-1] if uses else None


def section_text(fragment, title, titles):
    """Visible text from `title` up to the next title of `titles` (or the end)."""
    t = text_of(fragment)
    a = t.find(title)
    if a < 0:
        return None
    a += len(title)
    ends = [t.find(o, a) for o in titles if o != title]
    ends = [e for e in ends if e >= 0]
    return t[a:min(ends)] if ends else t[a:]


def card_texts(page):
    """Visible text of each card (<a href="#can-N">) of the list view, in order."""
    return [text_of(m.group(0)) for m in re.finditer(
        r'<article\b[^>]*data-feature[^>]*>.*?</article>|<a\b[^>]*href="#can-\d+"[^>]*>.*?</a>',
        frame(page, "v-list"), re.S)]   # MOCKB 15/11: the first home is the featured <article>, the rest are rows
