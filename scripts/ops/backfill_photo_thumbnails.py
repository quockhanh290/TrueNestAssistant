"""Backfill local photo thumbnails.

Dry-run is the default.  Pass ``--apply`` to create missing ``.thumb.jpg``
files.  The command only touches the configured local photo directory and
does not inspect or modify the database.
"""
import os as _lo, sys as _ls  # reorg: topic dirs on sys.path (see _layout.py)
_ls.path.insert(0, _lo.path.abspath(_lo.path.join(_lo.path.dirname(__file__), "..", "..")))
import _layout  # noqa: E402,F401
import argparse
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

import photos  # noqa: E402


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("--photo-dir", default=None)
    parser.add_argument("--apply", action="store_true")
    args = parser.parse_args(argv)
    folder = os.path.abspath(args.photo_dir or photos.get_photo_dir())
    if not os.path.isdir(folder):
        print(f"photo_dir={folder} missing; nothing to do")
        return 0
    originals = []
    for name in sorted(os.listdir(folder)):
        if not photos.is_safe_local_photo_name(name):
            continue
        source = os.path.join(folder, name)
        target = source + ".thumb.jpg"
        if os.path.isfile(source) and not os.path.isfile(target):
            originals.append((source, target))
    print(f"photo_dir={folder}")
    print(f"missing_thumbnails={len(originals)} apply={args.apply}")
    if not args.apply:
        for source, _ in originals:
            print(f"would_create={os.path.basename(source)}.thumb.jpg")
        return 0
    created = 0
    for source, target in originals:
        photos.make_thumb(source, target)
        if os.path.isfile(target):
            created += 1
    print(f"created={created}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
