"""Stamp normalized SHA-256 hashes for the four current legal documents."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--version", required=True)
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[2] / "docs" / "legal" / "current"
    data = {}
    for kind in ("tos", "privacy"):
        hashes = {}
        for lang in ("vi", "en"):
            text = (root / f"{kind}.{lang}.md").read_text(encoding="utf-8").replace("\r\n", "\n")
            hashes[lang] = hashlib.sha256(text.encode("utf-8")).hexdigest()
        data[kind] = {"version": args.version, "sha256": hashes}
    (root / "VERSIONS.json").write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
