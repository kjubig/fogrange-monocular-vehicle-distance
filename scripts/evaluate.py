"""How wrong is each method on many frames of KITTI, SHIFT or Seeing Through Fog (STF)?

For every frame: YOLO finds the vehicles, each YOLO box is paired with a labelled vehicle, and the
three methods of three_methods.py estimate the distance. The result is one CSV row per labelled
vehicle and a table of errors per weather, method and distance range.

    AbsRel       mean of |estimate - truth| / truth
    bias         mean of (estimate - truth) / truth: positive means the method says "too far"
    RMSE         root of the mean squared error, in metres
    within 10%   share of vehicles with a relative error below 10%
    d<1.25       share of vehicles where estimate and truth differ by less than a factor of 1.25

m2_scaled is the depth network after one correction factor for the whole run (the median of
truth / estimate). A network that does not know the camera can be off by a constant factor; this
row shows what is left once that factor is removed.

Run from the repository root; arguments are the dataset, the frame list, how many of its frames to
use, and the depth network of M2 (see depth_networks.py, default A):
    .venv/bin/python scripts/evaluate.py kitti val 100
    .venv/bin/python scripts/evaluate.py kitti val 100 depthpro
    .venv/bin/python scripts/evaluate.py shift val 200 C
    .venv/bin/python scripts/evaluate.py stf test 400 C
On KITTI tune the methods on `train` only and keep `val` for the final numbers. STF is only a test:
nothing is tuned on it.
"""

import csv
import sys
import time
from pathlib import Path

import check_kitti
import check_shift
import check_stf
import numpy as np
from depth_networks import load_network
from finetune import read_frames
from scipy.optimize import linear_sum_assignment
from three_methods import DEVICE, MAX_RANGE, m1_height, m1_road, m2_network, m3_lidar
from ultralytics import YOLO

RANGES = ((0, 20), (20, 40), (40, MAX_RANGE), (0, MAX_RANGE))  # Metres; the last one is "all distances".
METHODS = ("m1_road", "m1_height", "m2_network", "m2_scaled", "m3_lidar")
MAX_TRUNCATION = 0.3  # Share of the vehicle outside the image (on SHIFT: outside the image or hidden), from the label.
KITTI_CAMERA_HEIGHT = 1.65  # Metres above the road: Geiger et al., IJRR 2013, Fig. 3.


def kitti_frames(split, count):
    """Frames of a KITTI list as (name, function that loads the frame)."""
    def load(frame):
        return dict(check_kitti.load(frame), camera_height=KITTI_CAMERA_HEIGHT, condition="good")
    return [(frame, lambda frame=frame: load(frame)) for frame in (check_kitti.DATA / f"{split}.txt").read_text().split()[:count]]


def shift_frames(split, count):
    frames = read_frames(split)
    frames = frames[:: max(1, len(frames) // count)][:count]  # Spread over all sequences of the list.
    return [(f"{s}/{f:08d}", lambda s=s, f=f, w=w: check_shift.load(s, f, w)) for s, f, w in frames]


def stf_frames(split, count):
    frames = check_stf.read_list(split)
    frames = frames[:: max(1, len(frames) // count)][:count]  # Spread evenly over the weathers of the list.
    return [(name, lambda name=name, condition=condition: check_stf.load(name, condition)) for name, condition in frames]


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
        share = f"{100 * found[in_range].mean():.0f}%" if in_range.any() else "-"
        print(f"{low:.0f}-{high:.0f} m: {in_range.sum()} labelled vehicles, YOLO found {share}")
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
    dataset, split, count = sys.argv[1], sys.argv[2], int(sys.argv[3])
    network = sys.argv[4] if len(sys.argv) > 4 else "A"
    frames = {"kitti": kitti_frames, "shift": shift_frames, "stf": stf_frames}[dataset](split, count)
    yolo = YOLO("checkpoints/yolo26m.pt")
    depth_net = load_network(network)

    rows, unmatched_boxes = [], 0
    seconds = dict(yolo=[], network=[], lidar=[])  # Time per frame of the three slow steps.
    for name, load in frames:
        sample = load()
        image, P, labels = sample["image"], sample["P"], sample["labels"]
        labels = [label for label in labels if 0 < label["distance"] < MAX_RANGE]  # In front of us, within range.
        start = time.perf_counter()
        result = yolo.predict(image[..., ::-1].copy(), classes=[2, 5, 7], imgsz=1280, conf=0.25, device=DEVICE, verbose=False)[0]
        boxes = result.boxes.xyxy.cpu().numpy()
        classes = [result.names[int(c)] for c in result.boxes.cls]
        seconds["yolo"].append(time.perf_counter() - start)
        start = time.perf_counter()
        depth = depth_net(image, P, sample.get("rows"))  # rows: the part of the image that holds the picture.
        seconds["network"].append(time.perf_counter() - start)
        start = time.perf_counter()
        has_lidar = sample["points"] is not None
        lidar = [m3_lidar(box, sample["points"], P) if has_lidar else (np.nan, 0) for box in boxes]  # (distance, points)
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
            row = dict(frame=name, condition=sample["condition"], type=label["type"], truncated=label["truncated"],
                       occluded=label["occluded"], moderate=int(moderate), gt=label["distance"],
                       detected=int(label_index in box_of_label), yolo_class="", m1_road=np.nan, m1_height=np.nan,
                       m2_network=np.nan, m2_scaled=np.nan, m3_lidar=np.nan, lidar_points=0)
            if label_index in box_of_label:
                index = box_of_label[label_index]
                box, cls = boxes[index], classes[index]
                row.update(yolo_class=cls, m1_road=m1_road(box, P, sample["camera_height"]), m1_height=m1_height(box, P, cls),
                           m2_network=m2_network(box, depth), m3_lidar=lidar[index][0], lidar_points=lidar[index][1])
            rows.append(row)

    # Vehicles cut off by the image edge are left out of the main tables: their nearest face is outside
    # the picture, so no method can see it.
    main_rows = [row for row in rows if row["truncated"] <= MAX_TRUNCATION]
    scale = np.nanmedian([row["gt"] / row["m2_network"] for row in main_rows])
    for row in rows:
        row["m2_scaled"] = row["m2_network"] * scale

    out = Path("results") / dataset
    out.mkdir(parents=True, exist_ok=True)
    with open(out / f"{split}_{network}.csv", "w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    print(f"{len(frames)} frames of {dataset} {split}, M2 network {network}: {len(rows)} labelled vehicles within"
          f" {MAX_RANGE:.0f} m, {unmatched_boxes} YOLO boxes without a label")
    print(f"m2_scaled = m2_network x {scale:.3f}")

    for condition in dict.fromkeys(row["condition"] for row in rows):  # In the order of the frame list.
        print_table(f"Weather: {condition}. Vehicles at most {100 * MAX_TRUNCATION:.0f}% outside the image (main table)",
                    [row for row in main_rows if row["condition"] == condition])
    print_table("All weather, all labelled vehicles", rows, RANGES[-1:])
    print_table("All weather, 'moderate' vehicles as in KITTI", [row for row in rows if row["moderate"]], RANGES[-1:])

    yolo_ms, network_ms, lidar_ms = (1000 * np.median(seconds[step]) for step in ("yolo", "network", "lidar"))
    print(f"\nTime per frame on {DEVICE}: YOLO {yolo_ms:.0f} ms, depth network {network_ms:.0f} ms, lidar {lidar_ms:.0f} ms")
    print(f"Frames per second: M1 {1000 / yolo_ms:.1f}, M2 {1000 / (yolo_ms + network_ms):.1f}, M3 {1000 / (yolo_ms + lidar_ms):.1f}")
    print(f"One row per labelled vehicle saved to {out / f'{split}_{network}.csv'}")


if __name__ == "__main__":
    main()
