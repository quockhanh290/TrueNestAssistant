"""So pixel 390px truoc/sau (shoot_real.py --widths 390x844 chay tren origin/main roi tren nhanh). In so cap khac nhau."""
import sys
from pathlib import Path
from PIL import Image, ImageChops
a, b = Path(sys.argv[1]), Path(sys.argv[2])
bad = n = 0
for f in sorted(a.glob("*.png")):
    g = b / f.name
    if not g.exists():
        print("THIEU", f.name); bad += 1; continue
    x, y = Image.open(f).convert("RGB"), Image.open(g).convert("RGB")
    n += 1
    if x.size != y.size:
        print("KHAC KICH THUOC", f.name, x.size, y.size); bad += 1; continue
    box = ImageChops.difference(x, y).getbbox()
    if box:
        print("KHAC", f.name, box); bad += 1
print("so cap:", n, "khac:", bad)
