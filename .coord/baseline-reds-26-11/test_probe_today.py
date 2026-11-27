"""Do B1: GET /api/today đổi những bảng nào (chỉ đo, không phải test sản phẩm)."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tests"))
import test_api_reads as T


class TestProbe(T.TestReadRoutes):
    def test_probe(self):
        ids = self.world()
        T.db.update_broker(T.A, tier="pro")
        before = T.snapshot(self.path)
        self.req("GET", "/api/today")
        after = T.snapshot(self.path)
        added = sorted(set(after) - set(before))
        changed = sorted(t for t in set(after) & set(before) if after[t] != before[t])
        print("\nPROBE added:", added, "nonempty:", [t for t in added if after[t]])
        print("PROBE changed:", changed)
