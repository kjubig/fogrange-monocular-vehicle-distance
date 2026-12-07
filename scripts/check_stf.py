"""Check the Seeing Through Fog frames fetched by scripts/fetch_stf.py before any method runs on them.

1. Every frame: the image opens, the lidar file is whole, the labels can be read.
2. Do image, lidar, calibration and labels belong together? For every fully visible labelled vehicle,
   the lidar points that fall into the centre of its 2D box should lie at the distance of its 3D box.
   The camera is 1920 pixels wide, so a far car gets only a few lidar points: at least 3, as for M3.
   In fog the lidar sees less far, so this is reported per weather, together with the vehicles that
   have only a 2D box: they get no distance and stay out of every table.
3. A picture of 5 random frames to look at: lidar points coloured by depth (near red, far blue) and
   the labelled boxes with their distances. It stays in results/stf/, out of git: the terms of STF
   allow published pictures only with people and number plates blurred.

The labels follow the KITTI format with extra columns (the authors' tools/DatasetViewer/lib/read.py):
type, truncated, occluded, alpha, 2D box (4), h w l, x y z (centre of the bottom of the 3D box in the
camera frame), rotation_y, then rotations, a score, a quaternion and visibility flags we do not use.

Run from the repository root:
    .venv/bin/python scripts/check_stf.py
"""

import random
from collections import defaultdict
from pathlib import Path

import cv2
import numpy as np
from three_methods import draw, m3_lidar, nearest_face, read_kitti_calib, read_lidar, read_rgb

DATA = Path("data/stf")
OUT = Path("results/stf")
VEHICLES = ("PassengerCar", "LargeVehicle", "Vehicle")
# Metres above the road: the dataset's sensor tree (0.35 m + 0.89 m); the labelled cars stand at y = 1.24-1.26.
CAMERA_HEIGHT = 1.24
# The images are undistorted, which leaves black, curved edges: rows 0-32 and 979-1023 are partly black
# in every frame. The depth network gets only the rows in between (see depth_networks.py).
PICTURE_ROWS = (33, 979)


def read_list(name="test"):
    """Lines of a frame list as (frame name, weather)."""
    return [tuple(line.split()) for line in (DATA / f"{name}.txt").read_text().splitlines()]


def load(frame, condition=""):
    """One frame of data/stf in the same form as check_kitti.load."""
    P, lidar_to_camera = read_kitti_calib(DATA / "calib.txt")
    labels, only_2d = [], 0
    for line in open(DATA / "labels" / f"{frame}.txt"):
        f = line.split()
        if f and f[0] in VEHICLES and float(f[8]) <= 0:  # A 2D box without a 3D box: no distance to compare with.
            only_2d += 1
        elif f and f[0] in VEHICLES:
            width, length, z, yaw = float(f[9]), float(f[10]), float(f[13]), float(f[14])
            labels.append(dict(type=f[0], box=np.array(f[4:8], dtype=float), distance=nearest_face(z, length, width, yaw),
                               truncated=float(f[1]), occluded=int(f[2])))  # occluded: 0 fully visible ... 3 unknown
    points = read_lidar(DATA / "lidar_hdl64_strongest" / f"{frame}.bin", 5, lidar_to_camera)  # x, y, z, intensity, ring
    image = read_rgb(DATA / "cam_stereo_left_lut" / f"{frame}.png")
    return dict(image=image, P=P, points=points, labels=labels, camera_height=CAMERA_HEIGHT, condition=condition,
                only_2d=only_2d, rows=PICTURE_ROWS)


def main():
    frames = read_list()

    # 1 and 2. Read every frame and compare the lidar with the labels.
    broken, differences = [], defaultdict(list)  # differences: weather -> [(lidar - label distance, frame)]
    vehicles, only_2d = defaultdict(int), defaultdict(int)
    for frame, condition in frames:
        try:
            sample = load(frame, condition)
            assert sample["image"].shape == (1024, 1920, 3)
        except Exception as error:
            broken.append((frame, error))
            continue
        only_2d[condition] += sample["only_2d"]
        for label in sample["labels"]:
            vehicles[condition] += 1
            lidar, count = m3_lidar(label["box"], sample["points"], sample["P"])
            if label["truncated"] == 0 and label["occluded"] == 0 and count >= 3:
                differences[condition].append((lidar - label["distance"], frame))
    print(f"{len(frames)} frames, {len(broken)} could not be read")
    for frame, error in broken:
        print("  ", frame, error)
    for condition in dict.fromkeys(condition for _, condition in frames):
        gaps = np.abs([difference for difference, _ in differences[condition]])
        print(f"{condition}: {vehicles[condition]} vehicles with a 3D box, {only_2d[condition]} with only a 2D box;"
              f" {len(gaps)} fully visible with at least 3 lidar points in the centre of the box:")
        if len(gaps):
            print(f"   lidar and label differ by {np.median(gaps):.2f} m (median), {100 * np.mean(gaps < 1):.0f}% within 1 m")
    every = [item for items in differences.values() for item in items]
    print("largest differences:", ", ".join(f"{d:+.1f} m in {frame}" for d, frame in sorted(every, key=lambda x: -abs(x[0]))[:5]))

    # 3. Five random frames to look at.
    rows = []
    for frame, condition in random.Random(0).sample(frames, min(5, len(frames))):
        sample = load(frame, condition)
        canvas = draw(sample["image"], [], sample["points"], sample["P"])
        for label in sample["labels"]:
            x1, y1, x2, y2 = label["box"].astype(int)
            cv2.rectangle(canvas, (x1, y1), (x2, y2), (255, 255, 255), 3)
            cv2.putText(canvas, f"{label['distance']:.1f} m", (x1, y1 - 8), cv2.FONT_HERSHEY_SIMPLEX, 1.2, (255, 255, 255), 3)
        cv2.putText(canvas, f"{frame} {condition}", (20, 50), cv2.FONT_HERSHEY_SIMPLEX, 1.5, (255, 255, 0), 3)
        rows.append(cv2.resize(canvas, (960, 512)))
    OUT.mkdir(parents=True, exist_ok=True)
    cv2.imwrite(str(OUT / "check.png"), cv2.cvtColor(np.vstack(rows), cv2.COLOR_RGB2BGR))
    print(f"Picture of 5 random frames saved to {OUT / 'check.png'}")


if __name__ == "__main__":
    main()
