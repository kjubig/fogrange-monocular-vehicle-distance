"""Is the result on Seeing Through Fog a fault of the detector? The depth network on the labelled boxes.

evaluate.py measures M2 inside the YOLO boxes. Here the same depth map is read inside the labelled 2D
boxes instead, for every vehicle of the main table (at most 30% outside the image), whether YOLO found
it or not. Variants A and C. The table shows the error of A on the vehicles YOLO found and on those it
missed, and of A and C on all vehicles (section 8.6 of the report).

Run from the repository root, after evaluate.py has been run for STF with variant A (for the column
"found by YOLO"):
    .venv/bin/python scripts/label_boxes.py
"""

import csv
from pathlib import Path

import check_stf
import numpy as np
from depth_networks import load_network
from evaluate import MAX_TRUNCATION
from three_methods import MAX_RANGE, m2_network

OUT = Path("results/stf")


def absrel(rows, column):
    """Mean of |estimate - truth| / truth in percent, and how many vehicles it is based on."""
    errors = [abs(row[column] - row["gt"]) / row["gt"] for row in rows if np.isfinite(row[column])]
    return f"{100 * np.mean(errors):.1f}% ({len(errors)})" if errors else "-"


def main():
    with open(OUT / "test_A.csv") as handle:
        found = {(row["frame"], round(float(row["gt"]), 4)): row["detected"] == "1" for row in csv.DictReader(handle)}
    networks = {variant: load_network(variant) for variant in ("A", "C")}
    rows = []
    for name, condition in check_stf.read_list("test"):
        sample = check_stf.load(name, condition)
        depth = {variant: network(sample["image"], sample["P"], sample["rows"]) for variant, network in networks.items()}
        for label in sample["labels"]:
            if not 0 < label["distance"] < MAX_RANGE or label["truncated"] > MAX_TRUNCATION:
                continue
            rows.append(dict(frame=name, condition=condition, gt=label["distance"],
                             found=found[(name, round(label["distance"], 4))],
                             A=m2_network(label["box"], depth["A"]), C=m2_network(label["box"], depth["C"])))

    with open(OUT / "label_boxes.csv", "w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    print("AbsRel of M2 inside the labelled boxes (number of vehicles in brackets)")
    print(f"{'weather':10s} {'A, found by YOLO':>18s} {'A, missed by YOLO':>18s} {'A, all':>14s} {'C, all':>14s}")
    for condition in dict.fromkeys(row["condition"] for row in rows):
        subset = [row for row in rows if row["condition"] == condition]
        print(f"{condition:10s} {absrel([r for r in subset if r['found']], 'A'):>18s} "
              f"{absrel([r for r in subset if not r['found']], 'A'):>18s} {absrel(subset, 'A'):>14s} {absrel(subset, 'C'):>14s}")
    print(f"One row per vehicle saved to {OUT / 'label_boxes.csv'}")


if __name__ == "__main__":
    main()
