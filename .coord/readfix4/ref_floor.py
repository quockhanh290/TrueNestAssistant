"""READFIX4: reference floor rule used ONLY to build the expected values of data/floor_posts.json
(not product code; Sonnet writes its own in parser.parse_floor_unit). Spec 2 + 2.5.
usage: python ref_floor.py <tree> <floor_posts.json>   -> prints the before/after table"""
import json, os, re, sys, collections

WORD = re.compile(r"(tầng|lầu|tang|lau)\s*(\d+)")
# count of a building: a bare 1-2 digit number right before the word ("nhà 2 tầng", "1 trệt 2 lầu",
# "- 3 tầng", "x 4 tầng"); "50m2 tầng 8", "302 tầng 3", "p201 tầng 2" are not counts.
COUNT_BEFORE = re.compile(r"(?<![\w.,/])\d{1,2}(?:[.,]5)?\s*$")   # "nhà 3,5 tầng" too
MONEY_AFTER = re.compile(r"\s*(?:%|tr\b|trieu|triệu|k\b|lan\b|lần|nghin|ngàn|ngan)")
TIME_AFTER = re.compile(r"\s*(?:nam|năm|thang|tháng|ngay|ngày|tuan|tuần)\b")
LIST_AFTER = re.compile(r"\s*[+&]\s*\d")


def ref_floor(norm_text):
    for m in WORD.finditer(norm_text):
        word, num = m.group(1), m.group(2)
        if m.start() > 0 and re.match(r"\w", norm_text[m.start() - 1]):
            continue
        if COUNT_BEFORE.search(norm_text[max(0, m.start() - 8):m.start()]):
            continue
        rest = norm_text[m.end():m.end() + 12]
        if word != "tầng" and LIST_AFTER.match(rest):   # "Lầu 1+2" lists a house's floors; "tầng 3 & 4" stays 3 (main)
            continue
        if word == "tang" and MONEY_AFTER.match(rest):
            continue
        if word == "lau" and TIME_AFTER.match(rest):
            continue
        return int(num)
    return None


if __name__ == "__main__":
    sys.path.insert(0, sys.argv[1]); os.chdir(sys.argv[1])
    os.environ["LISTING_AI"] = "0"
    import parser as P
    posts = json.load(open(sys.argv[2], encoding="utf-8"))["posts"]
    t = collections.Counter(); samples = collections.defaultdict(list)
    for r in posts:
        n = P._norm(r["text"]); old = r["floor_main"]; new = ref_floor(n)
        m = re.search(r"tầng\s*(\d+)", n)
        was_count = bool(m and re.search(r"\d\s*$", n[max(0, m.start() - 6):m.start()]))
        k = ("count575" if was_count else "other") + ":" + ("same" if old == new else ("->None" if new is None else ("None->v" if old is None else "v->v2")))
        t[k] += 1; samples[k].append((old, new, (n[max(0, (m.start() if m else 0) - 25):(m.end() if m else 0) + 25]).replace("\n", "/")))
    for k, v in sorted(t.items()):
        print(v, k)
        for s in samples[k][:4]:
            print("    ", s)
