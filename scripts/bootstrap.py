"""How sure are the differences between the variants? A paired bootstrap over whole recordings.

Vehicles from one recording (STF) or one sequence (SHIFT) look alike, so they are not independent.
We therefore draw whole recordings with replacement, 2000 times, and each time compute the difference
of the mean AbsRel of M2 between two variants on the same vehicles. The interval holds 95% of the draws.
A minus means that the first variant is wrong less often. All distances up to 80 m, main table only
(at most 30% outside the image, found by YOLO).

The comparisons: C - A, C - B, B - A, and A - M1 height (the geometry method, which needs no training).
KITTI has no recordings in the CSV, so there every frame is drawn on its own.

Run from the repository root, after evaluate.py has been run with A, B and C:
    .venv/bin/python scripts/bootstrap.py stf test
    .venv/bin/python scripts/bootstrap.py shift val
    .venv/bin/python scripts/bootstrap.py kitti val
"""

import csv
import sys
from pathlib import Path

import numpy as np
from evaluate import MAX_TRUNCATION

DRAWS = 2000
COMPARISONS = (("C", "A"), ("C", "B"), ("B", "A"), ("A", "M1 height"))


def cluster_of(dataset, frame):
    """The recording a frame belongs to: STF '2018-02-12_15-39-23_00100' -> '2018-02-12_15-39-23',
    SHIFT '0116-4859/00000000' -> '0116-4859', KITTI: the frame itself."""
    if dataset == "stf":
        return frame.rsplit("_", 1)[0]
    if dataset == "shift":
        return frame.split("/")[0]
    return frame


def paired_bootstrap(first, second, clusters, draws=DRAWS, seed=0):
    """Mean of first - second, and the 2.5 and 97.5 percentiles when whole clusters are drawn with replacement.

    first, second: one error per vehicle, the same vehicles in the same order; clusters: one label per vehicle.
    """
    difference = np.asarray(first) - np.asarray(second)
    names, index = np.unique(clusters, return_inverse=True)
    sums = np.bincount(index, weights=difference)
    counts = np.bincount(index)
    rng = np.random.default_rng(seed)
    picks = rng.integers(0, len(names), size=(draws, len(names)))
    means = sums[picks].sum(axis=1) / counts[picks].sum(axis=1)
    low, high = np.percentile(means, [2.5, 97.5])
    return difference.mean(), low, high


def main():
    dataset, split = sys.argv[1], sys.argv[2]
    folder = Path("results") / dataset
    rows = {}
    for variant in ("A", "B", "C"):
        with open(folder / f"{split}_{variant}.csv") as handle:
            rows[variant] = list(csv.DictReader(handle))
    for variant in ("B", "C"):  # The comparison is paired: the same vehicles and the same YOLO boxes in every file.
        assert [(r["frame"], r["gt"], r["detected"]) for r in rows[variant]] == [(r["frame"], r["gt"], r["detected"]) for r in rows["A"]], \
            f"{split}_{variant}.csv does not hold the same vehicles as {split}_A.csv"

    keep = [i for i, row in enumerate(rows["A"]) if float(row["truncated"]) <= MAX_TRUNCATION and row["detected"] == "1"
            and all(rows[v][i]["m2_network"] not in ("", "nan") for v in "ABC") and row["m1_height"] not in ("", "nan")]

    def errors(variant, method, indices):
        return np.array([abs(float(rows[variant][i][method]) - float(rows[variant][i]["gt"])) / float(rows[variant][i]["gt"])
                         for i in indices])

    unit = {"stf": "recordings", "shift": "sequences"}.get(dataset, "frames")
    print(f"{dataset} {split}: difference of AbsRel in percentage points, 0-80 m; 95% of {DRAWS} draws of whole {unit}")
    for condition in dict.fromkeys(rows["A"][i]["condition"] for i in keep):
        indices = [i for i in keep if rows["A"][i]["condition"] == condition]
        clusters = [cluster_of(dataset, rows["A"][i]["frame"]) for i in indices]
        error = {v: errors(v, "m2_network", indices) for v in "ABC"} | {"M1 height": errors("A", "m1_height", indices)}
        cells = []
        for first, second in COMPARISONS:
            mean, low, high = paired_bootstrap(error[first], error[second], clusters)
            cells.append(f"{first} - {second}: {100 * mean:+5.1f} ({100 * low:+5.1f} to {100 * high:+5.1f})")
        print(f"{condition:10s} {len(set(clusters)):3d} {unit}, {len(indices):4d} vehicles | " + " | ".join(cells))


if __name__ == "__main__":
    main()
