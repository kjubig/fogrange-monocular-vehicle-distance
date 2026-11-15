"""How wrong is each method on many KITTI frames?

For every frame: YOLO finds the vehicles, each YOLO box is paired with a labelled vehicle, and the
three methods of three_methods.py estimate the distance. The result is one CSV row per labelled
vehicle and a table of errors per method and distance range.

    AbsRel       mean of |estimate - truth| / truth
    bias         mean of (estimate - truth) / truth: positive means the method says "too far"
    RMSE         root of the mean squared error, in metres
    within 10%   share of vehicles with a relative error below 10%
    d<1.25       share of vehicles where estimate and truth differ by less than a factor of 1.25

Run from the repository root, after scripts/fetch_kitti.py; arguments are the frame list (train or
val), how many of its frames to use, and the depth network of M2 (see depth_networks.py, default A):
    .venv/bin/python scripts/evaluate_kitti.py train 100
    .venv/bin/python scripts/evaluate_kitti.py val 100 depthpro
Tune the methods on `train` only and keep `val` for the final numbers.
"""

import csv
import sys
import time
from pathlib import Path

import numpy as np
from check_kitti import DATA, load
from depth_networks import load_network
from scipy.optimize import linear_sum_assignment
from three_methods import DEVICE, m1_height, m1_road, m2_network, m3_lidar
from ultralytics import YOLO

OUT = Path("results/kitti")
CAMERA_HEIGHT = 1.65  # Metres above the road: Geiger et al., IJRR 2013, Fig. 3.
RANGES = ((0, 20), (20, 40), (40, 1000), (0, 1000))  # Metres; the last one is "all distances".
METHODS = ("m1_road", "m1_height", "m2_network", "m3_lidar")
MAX_TRUNCATION = 0.3  # Share of the vehicle outside the image, from the KITTI label.


def iou_matrix(boxes, label_boxes):
    """Overlap (intersection over union) of every YOLO box (rows) with every labelled box (columns)."""
    a, b = boxes[:, None, :], label_boxes[None, :, :]
    width = np.clip(np.minimum(a[..., 2], b[..., 2]) - np.maximum(a[..., 0], b[..., 0]), 0, None)
    height = np.clip(np.minimum(a[..., 3], b[..., 3]) - np.maximum(a[..., 1], b[..., 1]), 0, None)
    area_a = (a[..., 2] - a[..., 0]) * (a[..., 3] - a[..., 1])
    area_b = (b[..., 2] - b[..., 0]) * (b[..., 3] - b[..., 1])
    return width * height / (area_a + area_b - width * height)


def print_table(title, rows, ranges=RANGES):
    print(f"\n=== {title} ===")
    truth = np.array([row["gt"] for row in rows])
    found = np.array([row["detected"] for row in rows], dtype=bool)
    for low, high in ranges:
        in_range = (truth >= low) & (truth < high)
        name = "all distances" if high - low == 1000 else f"{low}-{high} m" if high < 1000 else f"over {low} m"
        share = f"{100 * found[in_range].mean():.0f}%" if in_range.any() else "-"
        print(f"{name}: {in_range.sum()} labelled vehicles, YOLO found {share}")
        print("  method        vehicles   AbsRel     bias     RMSE   within 10%   d<1.25")
        for method in METHODS:
            estimate = np.array([row[method] for row in rows], dtype=float)
            valid = in_range & found & ~np.isnan(estimate)
            if not valid.any():
                print(f"  {method:12s} {0:9d}")
                continue
            error = estimate[valid] - truth[valid]
            relative = error / truth[valid]
            ratio = np.maximum(estimate[valid] / truth[valid], truth[valid] / estimate[valid])
            print(f"  {method:12s} {valid.sum():9d} {100 * np.abs(relative).mean():7.1f}% {100 * relative.mean():+7.1f}%"
                  f" {np.sqrt((error**2).mean()):6.2f} m {100 * (np.abs(relative) < 0.1).mean():9.0f}% {100 * (ratio < 1.25).mean():7.0f}%")


def main():
    split = sys.argv[1] if len(sys.argv) > 1 else "train"
    count = int(sys.argv[2]) if len(sys.argv) > 2 else 20
    network = sys.argv[3] if len(sys.argv) > 3 else "A"
    frames = (DATA / f"{split}.txt").read_text().split()[:count]
    yolo = YOLO("checkpoints/yolo26m.pt")
    depth_net = load_network(network)

    rows, unmatched_boxes = [], 0
    seconds = dict(yolo=[], network=[], lidar=[])  # Time per frame of the three slow steps.
    for frame in frames:
        sample = load(frame)
        image, P, labels = sample["image"], sample["P"], sample["labels"]
        start = time.perf_counter()
        result = yolo.predict(image[..., ::-1].copy(), classes=[2, 5, 7], imgsz=1280, conf=0.25, device=DEVICE, verbose=False)[0]
        boxes = result.boxes.xyxy.cpu().numpy()
        classes = [result.names[int(c)] for c in result.boxes.cls]
        seconds["yolo"].append(time.perf_counter() - start)
        start = time.perf_counter()
        depth = depth_net(image, P)
        seconds["network"].append(time.perf_counter() - start)
        start = time.perf_counter()
        lidar = [m3_lidar(box, sample["points"], P) for box in boxes]  # (distance, number of points) per box
        seconds["lidar"].append(time.perf_counter() - start)

        # Pair YOLO boxes with labels so that the total overlap is largest (Hungarian algorithm);
        # a pair counts only if the two boxes overlap by at least half (IoU >= 0.5).
        box_of_label = {}
        if len(boxes) and labels:
            iou = iou_matrix(boxes, np.array([label["box"] for label in labels]))
            for box_index, label_index in zip(*linear_sum_assignment(-iou)):
                if iou[box_index, label_index] >= 0.5:
                    box_of_label[label_index] = box_index
        unmatched_boxes += len(boxes) - len(box_of_label)

        for label_index, label in enumerate(labels):
            # KITTI's "moderate" level: at least 25 px tall, at most partly occluded, at most 30% cut off.
            moderate = label["box"][3] - label["box"][1] >= 25 and label["occluded"] <= 1 and label["truncated"] <= 0.3
            row = dict(frame=frame, type=label["type"], truncated=label["truncated"], occluded=label["occluded"],
                       moderate=int(moderate), gt=label["distance"], detected=int(label_index in box_of_label),
                       yolo_class="", m1_road=np.nan, m1_height=np.nan, m2_network=np.nan, m3_lidar=np.nan, lidar_points=0)
            if label_index in box_of_label:
                index = box_of_label[label_index]
                box, cls = boxes[index], classes[index]
                row.update(yolo_class=cls, m1_road=m1_road(box, P, CAMERA_HEIGHT), m1_height=m1_height(box, P, cls),
                           m2_network=m2_network(box, depth), m3_lidar=lidar[index][0], lidar_points=lidar[index][1])
            rows.append(row)

    OUT.mkdir(parents=True, exist_ok=True)
    with open(OUT / f"{split}_{network}.csv", "w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    print(f"{len(frames)} frames of KITTI {split}, M2 network {network}: {len(rows)} labelled vehicles, {unmatched_boxes} YOLO boxes without a label")

    # Vehicles cut off by the image edge are left out of the main table: their nearest face is outside
    # the picture, so no method can see it.
    print_table(f"Vehicles at most {100 * MAX_TRUNCATION:.0f}% outside the image (main table)",
                [row for row in rows if row["truncated"] <= MAX_TRUNCATION])
    print_table("All labelled vehicles whose nearest face is in front of the camera", rows, RANGES[-1:])
    print_table("KITTI 'moderate' vehicles", [row for row in rows if row["moderate"]], RANGES[-1:])

    yolo_ms, network_ms, lidar_ms = (1000 * np.median(seconds[step]) for step in ("yolo", "network", "lidar"))
    print(f"\nTime per frame on {DEVICE}: YOLO {yolo_ms:.0f} ms, depth network {network_ms:.0f} ms, lidar {lidar_ms:.0f} ms")
    print(f"Frames per second: M1 {1000 / yolo_ms:.1f}, M2 {1000 / (yolo_ms + network_ms):.1f}, M3 {1000 / (yolo_ms + lidar_ms):.1f}")
    print(f"One row per labelled vehicle saved to {OUT / f'{split}_{network}.csv'}")


if __name__ == "__main__":
    main()
