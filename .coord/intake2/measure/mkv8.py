"""Build cand_v8_frozen.py from v7. Only EITHER changes: a price or the word gap between the two offers, and vua ban vua thue."""
import hashlib, os
HERE = os.path.dirname(os.path.abspath(__file__))
s = open(os.path.join(HERE, "cand_v7_frozen.py"), encoding="utf-8", newline="").read()
old = r'''EITHER = re.compile(r"(?:ban|nhuong)\s*(?:hoac|va|/|&|\+)\s*cho\s+thue|'''
new = r'''EITHER = re.compile(r"vua\s+ban\s+vua\s+(?:cho\s+)?thue|(?<![a-z])ban\s+(?:gia\s+)?\d[\d.,]*\s*(?:ty|ti)(?:\s*\d{1,3})?[\s,;.-]{0,3}(?:&|\+|/|va|hoac)\s*(?:cho\s+)?thue(?!\s+lai)|(?:ban|nhuong)(?:\s+gap)?\s*(?:hoac|va|/|&|\+)\s*(?:cho\s+)?thue(?!\s+lai)|'''
assert s.count(old) == 1
p = os.path.join(HERE, "cand_v8_frozen.py")
open(p, "w", encoding="utf-8", newline="").write(s.replace(old, new))
print("v8 sha", hashlib.sha256(open(p, "rb").read()).hexdigest()[:12])
