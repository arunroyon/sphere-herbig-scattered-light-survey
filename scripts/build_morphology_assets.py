#!/usr/bin/env python3
"""Build static web assets for visual morphology classification.

This script reads the atlas CSV produced by the SPHERE Herbig pipeline and
creates browser-friendly PNG products under morphology_classifier/data/.

For every atlas row it writes:
  data/<source>/<visit_id>/morphology/{itot,qphi,pi}.png   central crop
  data/<source>/<visit_id>/full/{itot,qphi,pi}.png         full frame

It also writes:
  data/manifest.json
  data/manifest.csv

The original FITS products are only read. They are never modified.
"""

from __future__ import annotations

import argparse
import csv
import json
import math
import os
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
from astropy.io import fits
from PIL import Image


SCRIPT_DIR = Path(__file__).resolve().parent
APP_ROOT = SCRIPT_DIR.parent
PROJECT_ROOT = APP_ROOT.parent
DEFAULT_ATLAS_CSV = PROJECT_ROOT / "output/pdf/Herbig_Qphi_PI_atlas_no-star.csv"
DEFAULT_OUTPUT_DIR = APP_ROOT / "data"


@dataclass
class RenderSettings:
    crop_fraction: float = 0.58
    morphology_size: int = 900
    full_size: int = 1100
    pmin: float = 0.5
    pmax: float = 99.7
    stretch: float = 6.0


FILTER_PRIORITY = {
    "B_H,P0-90": 0,
    "B_KS,P0-90": 1,
    "B_H": 2,
    "B_KS": 3,
    "B_J,P0-90": 4,
    "B_J": 5,
    "B_Y,P0-90": 6,
    "B_Y": 7,
    "N_CNTH": 8,
}


def slugify(value: str) -> str:
    value = str(value).strip()
    value = re.sub(r"[^A-Za-z0-9_.-]+", "_", value)
    value = re.sub(r"_+", "_", value)
    return value.strip("_") or "unknown"


def relative_to_app(path: Path) -> str:
    return path.resolve().relative_to(APP_ROOT.resolve()).as_posix()


def relative_to_project_or_string(path: Path) -> str:
    try:
        return path.resolve().relative_to(PROJECT_ROOT.resolve()).as_posix()
    except ValueError:
        return str(path)


def first_2d_fits_data(path: str | Path) -> np.ndarray:
    with fits.open(path, memmap=False) as hdul:
        for hdu in hdul:
            if hdu.data is None:
                continue
            arr = np.asarray(hdu.data, dtype=np.float32)
            arr = np.squeeze(arr)
            while arr.ndim > 2:
                arr = arr[0]
                arr = np.squeeze(arr)
            if arr.ndim == 2:
                return arr
    raise ValueError(f"No 2D image data found in {path}")


def center_crop(arr: np.ndarray, fraction: float) -> np.ndarray:
    if fraction >= 0.999:
        return arr
    h, w = arr.shape
    side = max(16, int(min(h, w) * fraction))
    y0 = max(0, (h - side) // 2)
    x0 = max(0, (w - side) // 2)
    return arr[y0 : y0 + side, x0 : x0 + side]


def finite_percentiles(arr: np.ndarray, pmin: float, pmax: float) -> tuple[float, float]:
    finite = arr[np.isfinite(arr)]
    if finite.size == 0:
        return 0.0, 1.0
    lo, hi = np.nanpercentile(finite, [pmin, pmax])
    if not np.isfinite(lo) or not np.isfinite(hi) or hi <= lo:
        lo = float(np.nanmin(finite))
        hi = float(np.nanmax(finite))
    if not np.isfinite(lo) or not np.isfinite(hi) or hi <= lo:
        return 0.0, 1.0
    return float(lo), float(hi)


def scale_to_uint8(arr: np.ndarray, settings: RenderSettings) -> np.ndarray:
    arr = np.asarray(arr, dtype=np.float32)
    lo, hi = finite_percentiles(arr, settings.pmin, settings.pmax)
    scaled = (arr - lo) / (hi - lo)
    scaled = np.nan_to_num(scaled, nan=0.0, posinf=1.0, neginf=0.0)
    scaled = np.clip(scaled, 0.0, 1.0)
    if settings.stretch > 0:
        scaled = np.arcsinh(settings.stretch * scaled) / math.asinh(settings.stretch)
    return np.round(np.clip(scaled, 0.0, 1.0) * 255).astype(np.uint8)


def apply_colormap(gray: np.ndarray, cmap_name: str) -> Image.Image:
    # Keep this import lazy because matplotlib import is slow on macOS external disks.
    import matplotlib

    matplotlib.use("Agg", force=True)
    import matplotlib.pyplot as plt

    cmap = plt.get_cmap(cmap_name)
    rgba = cmap(gray / 255.0, bytes=True)
    rgb = rgba[:, :, :3]
    return Image.fromarray(rgb)


def render_image(arr: np.ndarray, output: Path, size: int, settings: RenderSettings, cmap: str) -> dict[str, Any]:
    output.parent.mkdir(parents=True, exist_ok=True)
    gray = scale_to_uint8(arr, settings)
    image = apply_colormap(gray, cmap)
    image = image.resize((size, size), Image.Resampling.LANCZOS)
    image.save(output, optimize=True)
    return {
        "path": relative_to_app(output),
        "width": size,
        "height": size,
    }


def make_pi(q_path: str, u_path: str) -> np.ndarray:
    q = first_2d_fits_data(q_path)
    u = first_2d_fits_data(u_path)
    return np.sqrt(np.square(q, dtype=np.float32) + np.square(u, dtype=np.float32))


def row_to_record(row: pd.Series, image_paths: dict[str, Any], include_local_fits_paths: bool = False) -> dict[str, Any]:
    record = {
        "id": f"{row['source']}::{row['visit_id']}",
        "source": str(row["source"]),
        "source_title": str(row.get("source_title", row["source"])),
        "date": str(row["date"]),
        "filter": str(row["filter"]),
        "visit_id": str(row["visit_id"]),
        "observation_id": str(row.get("observation_id", "")),
        "member_observation_ids": str(row.get("member_observation_ids", "")),
        "member_count": int(row.get("member_count", 1) or 1),
        "product_level": str(row.get("product_level", "")),
        "centering_method": str(row.get("centering_method", "")),
        "run": str(row.get("run", "")),
        "pi_definition": str(row.get("pi_definition", "sqrt(Q^2 + U^2)")),
        "note": str(row.get("note", "")),
        "images": image_paths,
    }
    if include_local_fits_paths:
        record["fits_products"] = {
            "itot": str(row.get("itot_path", "")),
            "qphi": str(row.get("qphi_path", "")),
            "q": str(row.get("q_path", "")),
            "u": str(row.get("u_path", "")),
        }
    return record


def existing_outputs_complete(visit_dir: Path) -> bool:
    required = [
        visit_dir / "morphology/itot.png",
        visit_dir / "morphology/qphi.png",
        visit_dir / "morphology/pi.png",
        visit_dir / "full/itot.png",
        visit_dir / "full/qphi.png",
        visit_dir / "full/pi.png",
    ]
    return all(p.exists() and p.stat().st_size > 0 for p in required)


def build_assets(
    atlas_csv: Path,
    output_dir: Path,
    settings: RenderSettings,
    limit: int | None = None,
    source_filter: str | None = None,
    one_per_source: bool = False,
    representative_strategy: str = "latest",
    include_local_fits_paths: bool = False,
    overwrite: bool = False,
) -> list[dict[str, Any]]:
    df = pd.read_csv(atlas_csv)
    df = df[df["itot_path"].notna() & df["qphi_path"].notna() & df["q_path"].notna() & df["u_path"].notna()].copy()
    if source_filter:
        wanted = slugify(source_filter).lower()
        df = df[df["source"].map(lambda s: slugify(str(s)).lower()) == wanted]

    if one_per_source:
        df = select_one_epoch_per_source(df, representative_strategy)

    df = df.sort_values(["source", "date", "filter", "visit_id"]).reset_index(drop=True)
    if limit is not None:
        df = df.head(limit)

    records: list[dict[str, Any]] = []
    failures: list[dict[str, str]] = []

    for idx, row in df.iterrows():
        source = slugify(row["source"])
        visit = slugify(row["visit_id"])
        visit_dir = output_dir / source / visit
        rel = lambda *parts: relative_to_app(visit_dir.joinpath(*parts))

        if existing_outputs_complete(visit_dir) and not overwrite:
            image_paths = {
                "morphology": {
                    "itot": rel("morphology", "itot.png"),
                    "qphi": rel("morphology", "qphi.png"),
                    "pi": rel("morphology", "pi.png"),
                },
                "full": {
                    "itot": rel("full", "itot.png"),
                    "qphi": rel("full", "qphi.png"),
                    "pi": rel("full", "pi.png"),
                },
            }
            records.append(row_to_record(row, image_paths, include_local_fits_paths))
            continue

        try:
            itot = first_2d_fits_data(row["itot_path"])
            qphi = first_2d_fits_data(row["qphi_path"])
            pi = make_pi(row["q_path"], row["u_path"])

            image_paths = {
                "morphology": {
                    "itot": render_image(
                        center_crop(itot, settings.crop_fraction),
                        visit_dir / "morphology/itot.png",
                        settings.morphology_size,
                        settings,
                        "magma",
                    )["path"],
                    "qphi": render_image(
                        center_crop(qphi, settings.crop_fraction),
                        visit_dir / "morphology/qphi.png",
                        settings.morphology_size,
                        settings,
                        "inferno",
                    )["path"],
                    "pi": render_image(
                        center_crop(pi, settings.crop_fraction),
                        visit_dir / "morphology/pi.png",
                        settings.morphology_size,
                        settings,
                        "magma",
                    )["path"],
                },
                "full": {
                    "itot": render_image(
                        itot,
                        visit_dir / "full/itot.png",
                        settings.full_size,
                        settings,
                        "magma",
                    )["path"],
                    "qphi": render_image(
                        qphi,
                        visit_dir / "full/qphi.png",
                        settings.full_size,
                        settings,
                        "inferno",
                    )["path"],
                    "pi": render_image(
                        pi,
                        visit_dir / "full/pi.png",
                        settings.full_size,
                        settings,
                        "magma",
                    )["path"],
                },
            }
            records.append(row_to_record(row, image_paths, include_local_fits_paths))
            print(f"[{idx + 1}/{len(df)}] {source} {row['date']} {row['filter']} ok")
        except Exception as exc:  # noqa: BLE001 - record failures and continue survey build.
            failure = {
                "source": str(row.get("source", "")),
                "visit_id": str(row.get("visit_id", "")),
                "error": f"{type(exc).__name__}: {exc}",
            }
            failures.append(failure)
            print(f"[{idx + 1}/{len(df)}] {failure['source']} {failure['visit_id']} FAILED: {failure['error']}")

    output_dir.mkdir(parents=True, exist_ok=True)
    manifest = {
        "generated_from": relative_to_project_or_string(atlas_csv),
        "n_records": len(records),
        "n_failures": len(failures),
        "selection": {
            "one_per_source": one_per_source,
            "representative_strategy": representative_strategy if one_per_source else "all_atlas_rows",
        },
        "settings": {
            "crop_fraction": settings.crop_fraction,
            "morphology_size": settings.morphology_size,
            "full_size": settings.full_size,
            "pmin": settings.pmin,
            "pmax": settings.pmax,
            "stretch": settings.stretch,
        },
        "records": records,
        "failures": failures,
    }
    (output_dir / "manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")

    csv_path = output_dir / "manifest.csv"
    with csv_path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(
            handle,
            fieldnames=[
                "id",
                "source",
                "source_title",
                "date",
                "filter",
                "visit_id",
                "observation_id",
                "member_observation_ids",
                "member_count",
                "product_level",
                "centering_method",
                "morphology_itot",
                "morphology_qphi",
                "morphology_pi",
                "full_itot",
                "full_qphi",
                "full_pi",
            ],
        )
        writer.writeheader()
        for rec in records:
            writer.writerow(
                {
                    "id": rec["id"],
                    "source": rec["source"],
                    "source_title": rec["source_title"],
                    "date": rec["date"],
                    "filter": rec["filter"],
                    "visit_id": rec["visit_id"],
                    "observation_id": rec["observation_id"],
                    "member_observation_ids": rec["member_observation_ids"],
                    "member_count": rec["member_count"],
                    "product_level": rec["product_level"],
                    "centering_method": rec["centering_method"],
                    "morphology_itot": rec["images"]["morphology"]["itot"],
                    "morphology_qphi": rec["images"]["morphology"]["qphi"],
                    "morphology_pi": rec["images"]["morphology"]["pi"],
                    "full_itot": rec["images"]["full"]["itot"],
                    "full_qphi": rec["images"]["full"]["qphi"],
                    "full_pi": rec["images"]["full"]["pi"],
                }
            )

    if failures:
        (output_dir / "manifest_failures.json").write_text(json.dumps(failures, indent=2), encoding="utf-8")
    return records


def select_one_epoch_per_source(df: pd.DataFrame, strategy: str) -> pd.DataFrame:
    """Return one representative row per source.

    Strategies:
      latest: latest observing date, tie-broken by filter priority.
      earliest: earliest observing date, tie-broken by filter priority.
      preferred_filter: filter priority first, then latest date.
    """
    work = df.copy()
    work["_date_sort"] = pd.to_datetime(work["date"], errors="coerce")
    work["_filter_priority"] = work["filter"].map(lambda value: FILTER_PRIORITY.get(str(value), 99))
    work["_visit_sort"] = work["visit_id"].astype(str)

    chosen_rows = []
    for _, group in work.groupby("source", sort=True):
        if strategy == "earliest":
            ordered = group.sort_values(["_date_sort", "_filter_priority", "_visit_sort"], ascending=[True, True, True])
        elif strategy == "preferred_filter":
            ordered = group.sort_values(["_filter_priority", "_date_sort", "_visit_sort"], ascending=[True, False, True])
        elif strategy == "latest":
            ordered = group.sort_values(["_date_sort", "_filter_priority", "_visit_sort"], ascending=[False, True, True])
        else:
            raise ValueError(f"Unknown representative strategy: {strategy}")
        chosen_rows.append(ordered.iloc[0])

    selected = pd.DataFrame(chosen_rows).drop(columns=["_date_sort", "_filter_priority", "_visit_sort"])
    return selected.reset_index(drop=True)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--atlas-csv", type=Path, default=DEFAULT_ATLAS_CSV)
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT_DIR)
    parser.add_argument("--limit", type=int, default=None, help="Build only the first N rows for testing.")
    parser.add_argument("--source", default=None, help="Build one source only, matching atlas source name.")
    parser.add_argument(
        "--one-per-source",
        action="store_true",
        help="Select one representative atlas row per source instead of every epoch.",
    )
    parser.add_argument(
        "--representative-strategy",
        choices=["latest", "earliest", "preferred_filter"],
        default="latest",
        help="How to pick the one source-level representative epoch.",
    )
    parser.add_argument(
        "--include-local-fits-paths",
        action="store_true",
        help="Include absolute local FITS paths in manifest.json. Off by default for public web deployment.",
    )
    parser.add_argument("--overwrite", action="store_true", help="Regenerate PNGs even if they already exist.")
    parser.add_argument("--crop-fraction", type=float, default=0.58)
    parser.add_argument("--morphology-size", type=int, default=900)
    parser.add_argument("--full-size", type=int, default=1100)
    parser.add_argument("--pmin", type=float, default=0.5)
    parser.add_argument("--pmax", type=float, default=99.7)
    parser.add_argument("--stretch", type=float, default=6.0)
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    os.environ.setdefault("MPLCONFIGDIR", str(APP_ROOT / ".matplotlib-cache"))
    settings = RenderSettings(
        crop_fraction=args.crop_fraction,
        morphology_size=args.morphology_size,
        full_size=args.full_size,
        pmin=args.pmin,
        pmax=args.pmax,
        stretch=args.stretch,
    )
    records = build_assets(
        atlas_csv=args.atlas_csv,
        output_dir=args.output_dir,
        settings=settings,
        limit=args.limit,
        source_filter=args.source,
        one_per_source=args.one_per_source,
        representative_strategy=args.representative_strategy,
        include_local_fits_paths=args.include_local_fits_paths,
        overwrite=args.overwrite,
    )
    print(f"Wrote {len(records)} visit record(s) to {args.output_dir / 'manifest.json'}")


if __name__ == "__main__":
    main()
