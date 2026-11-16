"""Check the SHIFT frames fetched by scripts/fetch_shift.py before training or measuring on them.

1. Every frame of every list: the image opens and has the right size; its depth map (B, C, holdout)
   or its labels (val) can be read.
2. Numbers that should look sensible: how much of each depth map lies within the network's 80 m range,
   and how many labelled vehicles the val frames have.
3. A picture to look at: four training frames next to their depth maps (near red, far blue) and two
   val frames with the labelled boxes and distances.

Run from the repository root:
    .venv/bin/python scripts/check_shift.py
"""

import json
import random
from pathlib import Path

import cv2
import numpy as np
from finetune import read_depth, read_frames
from three_methods import MAX_RANGE, colour, nearest_face, read_rgb

DATA = Path("data/shift")
OUT = Path("results/shift")
CAMERA_HEIGHT = 1.6  # Metres. The front camera of SHIFT's car; in its flat towns the labels give 1.57-1.59.


def load(sequence, frame, weather):
    """One val frame: image, projection matrix P, labelled vehicles; the same form as check_kitti.load."""
    image = read_rgb(DATA / "images" / sequence / f"{frame:08d}.jpg")
    data = json.loads((DATA / "labels" / sequence / f"{frame:08d}.json").read_text())
    (fx, fy), (cx, cy) = data["intrinsics"]["focal"], data["intrinsics"]["center"]
    labels = []
    for label in data["labels"]:
        if label["category"] in ("car", "truck", "bus"):
            box = np.array([label["box2d"][key] for key in ("x1", "y1", "x2", "y2")])
            box_height, box_width, box_length = label["box3d"]["dimension"]
            (x, y, z), yaw = label["box3d"]["location"], label["box3d"]["orientation"][1]
            distance = nearest_face(z, box_length, box_width, yaw)
            # SHIFT does not say how much of a vehicle is cut off or hidden, but its 2D box surrounds only
            # the visible part. So we draw the whole 3D box into the image and compare width and height.
            corners = np.array([[a * box_length / 2, b * box_height / 2, c * box_width / 2] for a in (-1, 1) for b in (-1, 1) for c in (-1, 1)])
            depth = np.maximum(-np.sin(yaw) * corners[:, 0] + np.cos(yaw) * corners[:, 2] + z, 0.1)
            u = fx * (np.cos(yaw) * corners[:, 0] + np.sin(yaw) * corners[:, 2] + x) / depth + cx
            v = fy * (corners[:, 1] + y) / depth + cy
            visible = min((box[2] - box[0]) / (u.max() - u.min()), (box[3] - box[1]) / (v.max() - v.min()))
            labels.append(dict(type=label["category"], box=box, distance=distance, truncated=float(np.clip(1 - visible, 0, 1)), occluded=0))
    P = np.array([[fx, 0, cx, 0], [0, fy, cy, 0], [0, 0, 1, 0]], dtype=float)
    return dict(image=image, P=P, points=None, labels=labels, camera_height=CAMERA_HEIGHT, condition=weather)


def main():
    broken = []
    for name in ("B", "C", "holdout"):
        in_range = []
        for sequence, frame, _ in read_frames(name):
            try:
                assert read_rgb(DATA / "images" / sequence / f"{frame:08d}.jpg").shape == (800, 1280, 3)
                depth = read_depth(sequence, frame)
                in_range.append(np.mean(depth <= MAX_RANGE))
            except Exception as error:
                broken.append((name, sequence, frame, error))
        print(f"{name}: {len(in_range)} frames read, {100 * np.mean(in_range):.0f}% of the depth pixels within {MAX_RANGE:.0f} m")
    vehicles = []
    for sequence, frame, weather in read_frames("val"):
        try:
            vehicles.append(sum(label["distance"] <= MAX_RANGE for label in load(sequence, frame, weather)["labels"]))
        except Exception as error:
            broken.append(("val", sequence, frame, error))
    print(f"val: {len(vehicles)} frames read, {sum(vehicles)} labelled vehicles within {MAX_RANGE:.0f} m")
    print(f"{len(broken)} frames could not be read")
    for item in broken[:10]:
        print("  ", *item)

    # The picture: image and depth map side by side, then val frames with their labels.
    rng, rows = random.Random(0), []
    for name in ("B", "B", "C", "C"):
        sequence, frame, weather = rng.choice(read_frames(name))
        image = read_rgb(DATA / "images" / sequence / f"{frame:08d}.jpg")
        cv2.putText(image, f"{name}: {sequence} {frame} ({weather})", (10, 35), cv2.FONT_HERSHEY_SIMPLEX, 1.0, (255, 255, 0), 2)
        rows.append(np.hstack([image, colour(read_depth(sequence, frame))]))
    pair = []
    for sequence, frame, weather in rng.sample(read_frames("val"), 2):
        sample = load(sequence, frame, weather)
        canvas = sample["image"].copy()
        for label in sample["labels"]:
            if label["distance"] <= MAX_RANGE:
                x1, y1, x2, y2 = label["box"].astype(int)
                cv2.rectangle(canvas, (x1, y1), (x2, y2), (255, 255, 255), 2)
                cv2.putText(canvas, f"{label['distance']:.1f} m", (x1, y1 - 5), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)
        cv2.putText(canvas, f"val: {sequence} {frame} ({weather})", (10, 35), cv2.FONT_HERSHEY_SIMPLEX, 1.0, (255, 255, 0), 2)
        pair.append(canvas)
    rows.append(np.hstack(pair))
    OUT.mkdir(parents=True, exist_ok=True)
    picture = cv2.resize(np.vstack(rows), None, fx=0.5, fy=0.5, interpolation=cv2.INTER_AREA)
    cv2.imwrite(str(OUT / "check.png"), cv2.cvtColor(picture, cv2.COLOR_RGB2BGR))
    print(f"Picture saved to {OUT / 'check.png'}")


if __name__ == "__main__":
    main()
