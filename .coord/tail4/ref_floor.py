"""TAIL4 bug 1: reference reading of the per-floor breakdown rule (measurement only, not product code).
usage (from the tree root): python .coord/tail4/ref_floor.py [--build]
--build rewrites tests/acceptance/tail4/data/floor_breakdown.json from tests/acceptance/readfix4/data/floor_posts.json."""
import json, os, re, sys, tempfile, collections
os.environ["LISTING_AI"] = "0"; os.environ["BOT_DB_PATH"] = os.path.join(tempfile.mkdtemp(), "f.db")
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT); os.chdir(ROOT)
import parser as P  # noqa: E402

# spec 1.2: a house-function word right after "tầng N:" means the line describes that floor of a whole house
FUNC = (r"(?:phòng khách|phong khach|p\.?\s*khách|pk\b|bếp|bep|sân|san\b|wc|toilet|vệ sinh|ve sinh|gara|garage|"
        r"mặt bằng|mat bang|phòng thờ|phong tho|kho\b|để xe|de xe|hồ bơi|ban công|giặt|phơi)")
# spec 1.1: a breakdown header = floor word + number/trệt/lửng/hầm/thượng + colon
BRK = re.compile(r"(?<![\w])(?:tầng|lầu|tang|lau)\s*(?:\d{1,2}(?:\s*[,–\-&]\s*\d{1,2})*|trệt|tret|lửng|lung|thượng|thuong|hầm|ham)"
                 r"\s*(?:[:：]|gồm\b|gom\b)")
RANGE = re.compile(r"\s*(?:đến|tới|den|toi)\s*(?:tầng|lầu|tang|lau)?\s*\d")


def ref_floor(text):
    t = P._norm(text)
    if len(BRK.findall(t)) >= 2:
        return None                                   # 1.1
    for m in P._FLOOR_WORD.finditer(t):
        word = m.group(1)
        if m.start() > 0 and re.match(r"\w", t[m.start() - 1]):
            continue
        if P._FLOOR_COUNT_BEFORE.search(t[max(0, m.start() - 8):m.start()]):
            continue
        rest = t[m.end():m.end() + 12]
        if word != "tầng" and P._FLOOR_LIST_AFTER.match(rest):
            continue
        if word == "tang" and P._FLOOR_MONEY_AFTER.match(rest):
            continue
        if word == "lau" and P._FLOOR_TIME_AFTER.match(rest):
            continue
        after = t[m.end():m.end() + 40]
        mc = re.match(r"\s*[:：]\s*(?:[-•*]\s*)?(?:\d+\s*)?", after)
        if mc and re.match(FUNC, after[mc.end():]):
            continue                                  # 1.2
        if RANGE.match(after) or re.search(r"(?:từ|tu|đến|den|tới|toi)\s*$", t[max(0, m.start() - 6):m.start()]):
            continue                                  # 1.3
        return int(m.group(2))
    return None


if __name__ == "__main__":
    rows = json.load(open("tests/acceptance/readfix4/data/floor_posts.json", encoding="utf-8"))["posts"]
    changed = []
    for i, r in enumerate(rows):
        main = P._floor_number(P._norm(r["text"]))
        new = ref_floor(r["text"])
        if new != main:
            changed.append({"idx": i, "floor_readfix4": r["floor_expected"], "floor_tail4": new, "text": r["text"]})
    print(len(rows), "rows;", len(changed), "change:",
          collections.Counter((c["floor_readfix4"], c["floor_tail4"]) for c in changed))
    if "--build" in sys.argv:
        out = {"_note": "TAIL4 bug 1: real posts from tests/acceptance/readfix4/data/floor_posts.json (idx = row there) "
                        "whose floor changes under spec 1; floor_tail4 = expected floor_number.",
               "rows": changed}
        json.dump(out, open("tests/acceptance/tail4/data/floor_breakdown.json", "w", encoding="utf-8"),
                  ensure_ascii=False, indent=1)
