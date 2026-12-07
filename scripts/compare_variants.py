"""Compare the depth network before and after fine-tuning: variants A, B and C.

Reads the CSV files that evaluate.py wrote for the three variants on the same frames and prints the
error of M2 (AbsRel, with the bias in brackets) per weather and distance range. The geometry method
M1 height is shown next to it as a reference that needs no training, and on datasets with a lidar
also M3. A bar chart of the same numbers is saved next to the CSV files.

Run from the repository root, after evaluate.py has been run with A, B and C:
    .venv/bin/python scripts/compare_variants.py shift val
    .venv/bin/python scripts/compare_variants.py kitti val
    .venv/bin/python scripts/compare_variants.py stf test
"""

import csv
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")  # Draw to a file; no window needed.
import matplotlib.pyplot as plt
import numpy as np
from evaluate import MAX_TRUNCATION, RANGES

VARIANTS = ("A", "B", "C")
CONDITIONS = ("good", "light_fog", "dense_fog", "snow_rain", "rain", "fog")  # SHIFT: good, rain, fog; STF: the first four.
LABELS = {"A": "A: as published", "B": "B: fine-tuned, good weather", "C": "C: fine-tuned, fog and rain"}


def relative_errors(rows, method, condition, low, high):
    """(estimate - truth) / truth for the matched vehicles of one weather and distance range."""
    errors = [(float(row[method]) - float(row["gt"])) / float(row["gt"]) for row in rows
              if row["condition"] == condition and low <= float(row["gt"]) < high and row[method] not in ("", "nan")]
    return np.array(errors)


def main():
    dataset, split = sys.argv[1], sys.argv[2]
    folder = Path("results") / dataset
    rows = {}
    for variant in VARIANTS:
        with open(folder / f"{split}_{variant}.csv") as handle:
            rows[variant] = [row for row in csv.DictReader(handle) if float(row["truncated"]) <= MAX_TRUNCATION and row["detected"] == "1"]
    conditions = [c for c in CONDITIONS if any(row["condition"] == c for row in rows["A"])]
    references = ["m1_height"] + (["m3_lidar"] if any(row["m3_lidar"] not in ("", "nan") for row in rows["A"]) else [])
    names = {"m1_height": "M1 height", "m3_lidar": "M3 lidar"}

    print(f"M2 on {dataset} {split}: AbsRel (bias) of the depth network; {' and '.join(names[r] for r in references)} for reference")
    print(f"{'weather':9s} {'range':8s} {'vehicles':>8s}   {'A':>15s} {'B':>15s} {'C':>15s}  "
          + "".join(f" {names[r]:>9s}" for r in references))
    chart = {name: [] for name in (*VARIANTS, *(names[r] for r in references))}
    for condition in conditions:
        for low, high in RANGES:
            line = f"{condition:9s} {f'{low:.0f}-{high:.0f} m':8s} {len(relative_errors(rows['A'], 'm2_network', condition, low, high)):8d}  "
            for variant in VARIANTS:
                errors = relative_errors(rows[variant], "m2_network", condition, low, high)
                line += f" {100 * np.abs(errors).mean():7.1f}% ({100 * errors.mean():+4.0f})" if len(errors) else f"{'-':>16s}"
                if (low, high) == RANGES[-1]:
                    chart[variant].append(100 * np.abs(errors).mean())
            line += "  "
            for method in references:
                reference = relative_errors(rows["A"], method, condition, low, high)
                line += f" {100 * np.abs(reference).mean():8.1f}%" if len(reference) else f"{'-':>10s}"
                if (low, high) == RANGES[-1]:
                    chart[names[method]].append(100 * np.abs(reference).mean() if len(reference) else 0)
            print(line)

    # The chart: one group of bars per weather, all distances together.
    figure, axis = plt.subplots(figsize=(7 + len(conditions), 4))
    positions = np.arange(len(conditions))
    colours = {"A": "#888888", "B": "#4c78a8", "C": "#e45756", "M1 height": "#cccccc", "M3 lidar": "#54a24b"}
    kinds = {"M1 height": " (geometry)", "M3 lidar": " (reference)"}
    width = 0.8 / len(chart)
    for index, (name, values) in enumerate(chart.items()):
        bars = axis.bar(positions + (index - (len(chart) - 1) / 2) * width, values, width,
                        label=LABELS.get(name, name + kinds.get(name, "")), color=colours[name])
        axis.bar_label(bars, fmt="%.0f", fontsize=8)
    axis.set_xticks(positions, conditions)
    axis.set_ylabel("AbsRel of the distance to vehicles, %")
    axis.set_title(f"Depth network before and after fine-tuning: {dataset} {split}, 0-{RANGES[-1][1]:.0f} m")
    axis.legend(fontsize=8)
    figure.tight_layout()
    figure.savefig(folder / f"{split}_variants.png", dpi=150)
    print(f"Chart saved to {folder / f'{split}_variants.png'}")


if __name__ == "__main__":
    main()
