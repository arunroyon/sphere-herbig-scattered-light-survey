#!/usr/bin/env python3
"""Remove morphology classifier PNG folders not referenced by the current manifest.

This only touches derived assets under morphology_classifier/data by default.
It never touches FITS reductions, atlas PDFs, or files outside the classifier
asset folder.
"""

from __future__ import annotations

import argparse
import json
import shutil
from pathlib import Path


SCRIPT_DIR = Path(__file__).resolve().parent
APP_ROOT = SCRIPT_DIR.parent
DEFAULT_DATA_DIR = APP_ROOT / "data"
DEFAULT_MANIFEST = DEFAULT_DATA_DIR / "manifest.json"


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-dir", type=Path, default=DEFAULT_DATA_DIR)
    parser.add_argument("--manifest", type=Path, default=DEFAULT_MANIFEST)
    parser.add_argument("--apply", action="store_true", help="Actually delete unused derived asset folders.")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    manifest = json.loads(args.manifest.read_text(encoding="utf-8"))
    referenced = set()
    for record in manifest.get("records", []):
        for group in ("morphology", "full"):
            for path in record.get("images", {}).get(group, {}).values():
                parts = Path(path).parts
                # Expected: data/<source>/<visit_id>/<morphology|full>/<file>.png
                if len(parts) >= 4 and parts[0] == args.data_dir.name:
                    referenced.add((parts[1], parts[2]))

    removed = []
    kept = []
    for source_dir in sorted(p for p in args.data_dir.iterdir() if p.is_dir()):
        for visit_dir in sorted(p for p in source_dir.iterdir() if p.is_dir()):
            key = (source_dir.name, visit_dir.name)
            if key in referenced:
                kept.append(visit_dir)
                continue
            removed.append(visit_dir)
            if args.apply:
                shutil.rmtree(visit_dir)
        if args.apply and source_dir.exists() and not any(source_dir.iterdir()):
            source_dir.rmdir()

    print(f"Referenced visit folders: {len(kept)}")
    print(f"Unused visit folders: {len(removed)}")
    if not args.apply:
        print("Dry run only. Add --apply to remove unused derived PNG folders.")
    else:
        print("Removed unused derived PNG folders.")
    for path in removed[:25]:
        print(path)
    if len(removed) > 25:
        print(f"... and {len(removed) - 25} more")


if __name__ == "__main__":
    main()
