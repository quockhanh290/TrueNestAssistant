"""Reproduce known cases (tests/acceptance/intake2 + known parser bug) before trusting the corpus run."""
import os, sys, tempfile
tree = os.path.abspath(sys.argv[1])
os.environ.update(BOT_DB_PATH=os.path.join(tempfile.mkdtemp(dir="C:/tmp"), "b.db"), LISTING_AI="0", ANTHROPIC_API_KEY="")
sys.path.insert(0, tree); os.chdir(tree); sys.stdout.reconfigure(encoding="utf-8")
import parser as P, listing_ai
from db import paste_drafts as pd
ok = True
def chk(name, got, want):
    global ok
    good = got == want; ok &= good
    print(("[PASS] " if good else "[FAIL] ") + name, got if not good else "")
chk("renter vi -> renter_request", pd.intake_route("Em cần tìm căn hộ 2PN ở Sơn Trà, ngân sách 10-12tr, dọn vào đầu tháng sau. LH 0905111222")[0], "renter_request")
chk("sale apartment -> not_rental", pd.intake_route("Bán căn hộ 2PN Sơn Trà giá 2,9 tỷ, sổ hồng chính chủ. LH 0905111224")[0], "not_rental")
chk("sale short -> not_rental", pd.intake_route("Bán nhà 3 tỷ")[0], "not_rental")
chk("rental 12tr 2PN -> new_post", pd.intake_route("Cho thuê căn hộ 2PN Sơn Trà, đường Võ Nguyên Giáp, giá 12tr/tháng, full nội thất, có hồ bơi. LH 0905111233")[0], "new_post")
f = listing_ai.read_listing("Cho thuê căn hộ 2PN Sơn Trà, đường Võ Nguyên Giáp, giá 12tr/tháng, full nội thất. LH 0905111233")["fields"]
chk("price read 12tr", f.get("price_vnd"), 12000000.0)
chk("bedrooms read 2", f.get("bedrooms"), 2)
# the tool must be able to go RED: known bug (reported by owner), expect it to reproduce
f2 = listing_ai.read_listing("Cho thuê căn hộ 2PN Hải Châu 15,000,000 VND/month, full nội thất. LH 0905111234")["fields"]
print("[INFO] known bug 15,000,000 VND/month ->", f2.get("price_vnd"), "(5e6 means bug reproduces)")
print("SELF-CHECK", "OK" if ok else "FAILED")
sys.exit(0 if ok else 1)
