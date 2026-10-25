"""Fixed mutation list for ERR1-CLEAN (gate round 0, rules G1 and G9).

ACCEPTANCE FILE (rule R21): written by the gate. Codex must not edit, rename,
skip or xfail anything in this folder.

Two kinds of mutation, both applied to a COPY of the tree, never to the
working files:

1. Site mutations, generated from the current source: every call that turns an
   error into the sentence the broker reads (UI.errorText(x) in the six page
   files, errorText(x) inside ui2.js) is replaced, one at a time, by
   (x).message. That is the regression ERR1 fixed: for a server body without a
   usable error_vi the message is the raw code ("no_slot"), see api2.js:16 and
   api2.js:79. Generating the list from the source means a call site added by
   another lane (SENDLINK, R2WEB) is included automatically.
   On main f01dfb2 there are 51 sites: ui2.js 6, forms.js 17, pages-forms.js 3,
   pages-listings.js 5, pages-lists.js 7, pages-more.js 9, pages-tools.js 4
   (measured by site_mutations() below; forms.js includes reasonText at
   forms.js:86, which has no caller and which this lane deletes).

2. Named semantic mutations (NAMED): rules inside the shared renderer that a
   site mutation does not reach (reason before code, the propose_cooldown
   sentence, the stray double period, the field fallback).
"""
import re

FILES = ["ui2.js", "forms.js", "pages-forms.js", "pages-listings.js",
         "pages-lists.js", "pages-more.js", "pages-tools.js"]


class AnchorMissing(Exception):
    pass


def _nl(src, text):
    """Anchors are written with \\n; a Windows checkout has \\r\\n."""
    return text.replace("\n", "\r\n") if "\r\n" in src else text


class Mutation:
    def __init__(self, name, file, guards, apply):
        self.name = name
        self.file = file
        self.guards = guards
        self._apply = apply

    def apply(self, src):
        return self._apply(src)

    def __repr__(self):
        return f"Mutation({self.name})"


# Balanced call argument, one level of nested parentheses (enough for every
# site on main, for example UI.errorText({ code: (it && it.reason) || 'x' })).
_ARG = r"((?:[^()]|\((?:[^()]|\([^()]*\))*\))*)"
_PAGE_CALL = re.compile(r"UI\.errorText\(" + _ARG + r"\)")
_UI2_CALL = re.compile(r"(?<![\w.])errorText\(" + _ARG + r"\)")


def _calls(file, src):
    pat = _UI2_CALL if file == "ui2.js" else _PAGE_CALL
    out = []
    for m in pat.finditer(src):
        if file == "ui2.js" and src[max(0, m.start() - 9):m.start()] == "function ":
            continue
        out.append(m)
    return out


def site_mutations(sources):
    """sources: {file name: text}. One mutation per error-text call site."""
    muts = []
    for file in FILES:
        src = sources[file]
        for k, m in enumerate(_calls(file, src)):
            line = src.count("\n", 0, m.start()) + 1
            text = src[src.rfind("\n", 0, m.start()) + 1:src.find("\n", m.end())].strip()

            def apply(s, file=file, k=k, expect=m.group(0)):
                calls = _calls(file, s)
                if k >= len(calls) or calls[k].group(0) != expect:
                    raise AnchorMissing(f"{file} site {k} moved: {expect!r}")
                c = calls[k]
                return s[:c.start()] + "(" + c.group(1) + ").message" + s[c.end():]
            muts.append(Mutation(f"site:{file}:{line}", file, text[:160], apply))
    return muts


def _replace(old, new):
    def apply(s):
        o, n = _nl(s, old), _nl(s, new)
        if s.count(o) != 1:
            raise AnchorMissing(f"anchor found {s.count(o)} times: {old!r}")
        return s.replace(o, n, 1)
    return apply


NAMED = [
    Mutation("named:ui2_reason_before_code", "ui2.js",
             "ui2.js:274-275 a bad_field error with a reason and no error_vi reads the reason sentence "
             "(e.g. not_epoch_seconds -> 'Thời gian chưa đúng...'), not the generic bad_field sentence",
             # PRONOUN-2 (G2): anchors follow the addressText wrapper and the __ADDRESS__ templates
             _replace("return addressText(ERROR_TEXT[reason] || ERROR_TEXT[e.code || d.error || d.kind] || UNKNOWN_ERROR);",
                      "return addressText(ERROR_TEXT[e.code || d.error || d.kind] || UNKNOWN_ERROR);")),
    Mutation("named:ui2_propose_cooldown_wording", "ui2.js",
             "ui2.js:176 propose_cooldown reads as restricted; webapp/api.py sends it only for a banned broker",
             _replace("propose_cooldown: `__ADDRESS__ đang bị hạn chế gửi đề xuất, __ADDRESS__ thử lại sau nhé.`",
                      "propose_cooldown: `__ADDRESS__ vừa gửi đề xuất, chờ thêm một chút nhé.`")),
    Mutation("named:forms_stray_double_period", "forms.js",
             "forms.js:251 field errors with no matching input are joined into one banner ending in one '.'",
             _replace(".replace(/[.]$/, '')", "")),
    Mutation("named:forms_serverText_raw_reason", "forms.js",
             "forms.js:93 a field error without a usable error_vi shows the reason sentence, not the raw reason",
             _replace("return UI.errorText({ code: (it && it.reason) || (top && top.reason) || 'bad_field' });",
                      "return (it && it.reason) || (top && top.reason) || 'bad_field';")),
]


# Rewrites that change no behaviour. A test that renders the page stays green;
# a test that greps the JS source for the call text turns red (rule R7).
def equivalent_rewrite(file, src):
    if file == "ui2.js":
        return src
    return "/* control: e.message er.message err.message x.message */" + _nl(src, "\n") + \
        src.replace("UI.errorText(", "UI['errorText'](")
