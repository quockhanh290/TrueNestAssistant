"""Build the anonymous MKT30 market-cell store from two read-only sources."""
import os as _lo, sys as _ls  # reorg: topic dirs on sys.path (see _layout.py)
_ls.path.insert(0, _lo.path.abspath(_lo.path.join(_lo.path.dirname(__file__), "..")))
import _layout  # noqa: E402,F401
import argparse
import json
import shutil
import sys
import tempfile
from pathlib import Path


sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from market_cells import build_cells  # noqa: E402


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("--rid", required=True)
    parser.add_argument("--nhatot", required=True)
    parser.add_argument("--out", required=True)
    args = parser.parse_args(argv)
    with tempfile.TemporaryDirectory(prefix="mkt30_sources_") as temp_dir:
        copied_rid = Path(temp_dir) / "rid.db"
        copied_nhatot = Path(temp_dir) / "nhatot.db"
        shutil.copyfile(args.rid, copied_rid)
        shutil.copyfile(args.nhatot, copied_nhatot)
        basis = build_cells(copied_rid, copied_nhatot, args.out)
    basis["facebook"]["source_path"] = args.rid
    basis["nhatot"]["source_path"] = args.nhatot
    print(json.dumps(basis, ensure_ascii=False, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
