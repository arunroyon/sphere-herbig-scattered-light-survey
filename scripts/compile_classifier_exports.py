#!/usr/bin/env python3
"""Compile exported classifier CSV files into merged tables and vote summaries.

Expected workflow:

1. Ask each classifier to export CSV from the web app.
2. Put those CSV files in morphology_classifier/results/incoming/.
3. Run this script from the morphology_classifier folder or project root.

Outputs are written under morphology_classifier/results/compiled/ by default.
The results folder is git-ignored so private classifier responses are not
accidentally published.
"""

from __future__ import annotations

import argparse
import csv
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterable


SCRIPT_DIR = Path(__file__).resolve().parent
APP_ROOT = SCRIPT_DIR.parent
DEFAULT_INPUT_DIR = APP_ROOT / "results" / "incoming"
DEFAULT_OUTPUT_DIR = APP_ROOT / "results" / "compiled"

CANONICAL_COLUMNS = [
    "reviewer_id",
    "reviewer_name",
    "reviewer_type",
    "id",
    "source",
    "source_title",
    "date",
    "filter",
    "visit_id",
    "observation_id",
    "member_observation_ids",
    "centering_method",
    "primary_morphology",
    "best_display_channel",
    "companion_visible",
    "morphology_notes",
    "companion_notes",
    "updated_at",
    "source_file",
]


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "csv_files",
        nargs="*",
        type=Path,
        help="Optional exported CSV files. If omitted, reads *.csv from results/incoming/.",
    )
    parser.add_argument("--input-dir", type=Path, default=DEFAULT_INPUT_DIR)
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT_DIR)
    return parser.parse_args()


def read_rows(paths: Iterable[Path]) -> list[dict[str, str]]:
    rows: list[dict[str, str]] = []
    for path in paths:
        with path.open(newline="", encoding="utf-8-sig") as handle:
            reader = csv.DictReader(handle)
            for row in reader:
                clean = {column: (row.get(column, "") or "").strip() for column in CANONICAL_COLUMNS}
                clean["source_file"] = path.name
                rows.append(clean)
    return rows


def parse_time(value: str) -> datetime:
    if not value:
        return datetime.min.replace(tzinfo=timezone.utc)
    try:
        normalized = value.replace("Z", "+00:00")
        parsed = datetime.fromisoformat(normalized)
        if parsed.tzinfo is None:
            parsed = parsed.replace(tzinfo=timezone.utc)
        return parsed
    except ValueError:
        return datetime.min.replace(tzinfo=timezone.utc)


def deduplicate(rows: list[dict[str, str]]) -> list[dict[str, str]]:
    """Keep the latest row for each reviewer/source-visit classification."""
    best: dict[tuple[str, str], dict[str, str]] = {}
    for row in rows:
        reviewer = row.get("reviewer_id") or row.get("reviewer_name") or row.get("source_file")
        key = (reviewer, row.get("id", ""))
        if key not in best or parse_time(row.get("updated_at", "")) >= parse_time(best[key].get("updated_at", "")):
            best[key] = row
    return sorted(best.values(), key=lambda r: (r.get("source", ""), r.get("date", ""), r.get("reviewer_name", "")))


def write_csv(path: Path, rows: list[dict[str, str]], columns: list[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=columns)
        writer.writeheader()
        for row in rows:
            writer.writerow({column: row.get(column, "") for column in columns})


def vote_summary(rows: list[dict[str, str]], vote_column: str) -> list[dict[str, str]]:
    grouped: dict[str, list[dict[str, str]]] = defaultdict(list)
    for row in rows:
        grouped[row["id"]].append(row)

    out: list[dict[str, str]] = []
    for source_id, group in grouped.items():
        counts = Counter(row.get(vote_column, "") or "blank" for row in group)
        winner, winner_count = counts.most_common(1)[0]
        template = group[0]
        out.append(
            {
                "id": source_id,
                "source": template.get("source", ""),
                "source_title": template.get("source_title", ""),
                "date": template.get("date", ""),
                "filter": template.get("filter", ""),
                "visit_id": template.get("visit_id", ""),
                "vote_column": vote_column,
                "n_votes": str(sum(counts.values())),
                "winner": winner,
                "winner_count": str(winner_count),
                "vote_counts": "; ".join(f"{key}={value}" for key, value in sorted(counts.items())),
            }
        )
    return sorted(out, key=lambda r: (r["source"], r["date"], r["vote_column"]))


def reviewer_summary(rows: list[dict[str, str]]) -> list[dict[str, str]]:
    grouped: dict[str, list[dict[str, str]]] = defaultdict(list)
    for row in rows:
        reviewer = row.get("reviewer_id") or row.get("reviewer_name") or "unknown"
        grouped[reviewer].append(row)

    out = []
    for reviewer_id, group in grouped.items():
        first = group[0]
        out.append(
            {
                "reviewer_id": reviewer_id,
                "reviewer_name": first.get("reviewer_name", ""),
                "reviewer_type": first.get("reviewer_type", ""),
                "n_classifications": str(len(group)),
                "n_unique_sources": str(len({row.get("source", "") for row in group})),
            }
        )
    return sorted(out, key=lambda r: r["reviewer_name"])


def main() -> None:
    args = parse_args()
    paths = args.csv_files or sorted(args.input_dir.glob("*.csv"))
    if not paths:
        raise SystemExit(f"No CSV files found. Put exports in {args.input_dir} or pass files explicitly.")

    raw_rows = read_rows(paths)
    rows = deduplicate(raw_rows)
    args.output_dir.mkdir(parents=True, exist_ok=True)

    write_csv(args.output_dir / "compiled_responses.csv", rows, CANONICAL_COLUMNS)
    write_csv(
        args.output_dir / "morphology_vote_summary.csv",
        vote_summary(rows, "primary_morphology"),
        [
            "id",
            "source",
            "source_title",
            "date",
            "filter",
            "visit_id",
            "vote_column",
            "n_votes",
            "winner",
            "winner_count",
            "vote_counts",
        ],
    )
    write_csv(
        args.output_dir / "display_channel_vote_summary.csv",
        vote_summary(rows, "best_display_channel"),
        [
            "id",
            "source",
            "source_title",
            "date",
            "filter",
            "visit_id",
            "vote_column",
            "n_votes",
            "winner",
            "winner_count",
            "vote_counts",
        ],
    )
    write_csv(
        args.output_dir / "companion_vote_summary.csv",
        vote_summary(rows, "companion_visible"),
        [
            "id",
            "source",
            "source_title",
            "date",
            "filter",
            "visit_id",
            "vote_column",
            "n_votes",
            "winner",
            "winner_count",
            "vote_counts",
        ],
    )
    write_csv(
        args.output_dir / "reviewer_summary.csv",
        reviewer_summary(rows),
        ["reviewer_id", "reviewer_name", "reviewer_type", "n_classifications", "n_unique_sources"],
    )

    print(f"Read {len(raw_rows)} row(s) from {len(paths)} file(s).")
    print(f"Wrote {len(rows)} deduplicated row(s) to {args.output_dir / 'compiled_responses.csv'}")


if __name__ == "__main__":
    main()
