"""Quick checks that need no dataset: the formulas on made-up numbers, and that every script imports.

Run from the repository root:
    .venv/bin/python -m pytest
"""

import importlib
import json
from pathlib import Path

import types

import cv2
import depth_networks
import numpy as np
import pytest
import torch
import check_stf
from check_shift import load
from depth_networks import HEIGHT, HORIZON_ROW, prepare
from evaluate import iou_matrix
from finetune import read_depth, silog
from three_methods import MAX_RANGE, m1_height, m1_road, m2_network, m3_lidar, nearest_face

# A camera with a focal length of 1000 pixels and the optical axis at (640, 500).
P = np.array([[1000.0, 0, 640, 0], [0, 1000.0, 500, 0], [0, 0, 1, 0]])


@pytest.mark.parametrize("script", sorted(path.stem for path in Path("scripts").glob("*.py")))
def test_every_script_imports(script):
    importlib.import_module(script)


def test_m1_road():
    # Bottom of the box 100 px below the horizon, camera 1.6 m above the road: 1000 * 1.6 / 100 = 16 m.
    assert m1_road(np.array([600, 450, 680, 600]), P, 1.6) == pytest.approx(16.0)
    # Bottom above the horizon: no answer. One pixel below it: cut off at the range limit.
    assert np.isnan(m1_road(np.array([600, 400, 680, 450]), P, 1.6))
    assert m1_road(np.array([600, 450, 680, 501]), P, 1.6) == MAX_RANGE


def test_m1_height():
    # A car 1.52 m tall seen 76 px tall: 1000 * 1.52 / 76 = 20 m.
    assert m1_height(np.array([600, 500, 700, 576]), P, "car") == pytest.approx(20.0)


def test_m2_network():
    depth = np.full((1000, 1280), np.nan)
    depth[400:600, 500:800] = 15.0
    assert m2_network(np.array([500, 400, 800, 600]), depth) == pytest.approx(15.0)
    # Only rows the network did not see: no answer.
    assert np.isnan(m2_network(np.array([500, 700, 800, 900]), depth))


def test_m3_lidar():
    # Five points 20 m straight ahead land in the centre of the image; one point behind the camera is ignored.
    points = np.array([[0, 0, 20.0], [0.1, 0, 20.0], [-0.1, 0, 20.0], [0, 0.1, 20.0], [0, -0.1, 20.0], [0, 0, -5.0]])
    distance, count = m3_lidar(np.array([590, 450, 690, 550]), points, P)
    assert (distance, count) == (pytest.approx(20.0), 5)
    # Fewer than three points: no answer.
    assert np.isnan(m3_lidar(np.array([590, 450, 690, 550]), points[:2], P)[0])


def test_nearest_face():
    # Centre 20 m ahead. Seen from behind (yaw 90 degrees) the nearest face is half the length closer,
    # seen from the side (yaw 0) half the width closer.
    assert nearest_face(20.0, 4.0, 1.8, np.pi / 2) == pytest.approx(18.0)
    assert nearest_face(20.0, 4.0, 1.8, 0.0) == pytest.approx(19.1)


def test_iou_matrix():
    boxes = np.array([[0, 0, 10, 10.0]])
    labels = np.array([[0, 0, 10, 10.0], [20, 20, 30, 30.0], [5, 0, 15, 10.0]])
    assert iou_matrix(boxes, labels)[0] == pytest.approx([1.0, 0.0, 1 / 3])


def test_prepare_puts_the_horizon_on_its_row():
    # SHIFT's camera: 1280x800, focal length 640 px, horizon on row 400. Mark the horizon with a white row.
    image = np.zeros((800, 1280, 3), dtype=np.uint8)
    image[400] = 255
    pixels, top, resized_height = prepare(image, 640.0, 400)
    assert pixels.shape[0] == 3 and pixels.shape[1] == HEIGHT and pixels.shape[2] % 14 == 0
    assert resized_height == 1250  # 800 * 1000 / 640
    assert abs(int(pixels.mean(dim=(0, 2)).argmax()) - HORIZON_ROW) <= 1


def test_prepare_pads_a_short_image():
    pixels, top, _ = prepare(np.zeros((200, 400, 3), dtype=np.uint8), 1000.0, 100)
    assert pixels.shape[1] == HEIGHT and top == 100 - HORIZON_ROW


def test_network_sees_only_the_picture_rows(monkeypatch):
    # An STF frame: grey picture in rows 33-978, black undistortion edges above and below.
    inputs = []

    class Network(torch.nn.Module):  # Stands in for Depth Anything: remembers its input, answers 20 m everywhere.
        def forward(self, pixel_values):
            inputs.append(pixel_values)
            return types.SimpleNamespace(predicted_depth=torch.full((1, *pixel_values.shape[2:]), 20.0))

    monkeypatch.setattr(depth_networks.AutoModelForDepthEstimation, "from_pretrained", lambda name: Network())
    network = depth_networks.load_network("A")
    image = np.zeros((1024, 1920, 3), dtype=np.uint8)
    image[slice(*check_stf.PICTURE_ROWS)] = 128
    camera = np.array([[2355.7, 0, 988.1, 0], [0, 2355.7, 508.1, 0], [0, 0, 1, 0]])

    depth = network(image, camera, check_stf.PICTURE_ROWS)
    assert inputs[-1].min() > -1  # Black would be about -2 after the network's colour scaling.
    assert np.isnan(depth[: check_stf.PICTURE_ROWS[0]]).all() and np.isnan(depth[check_stf.PICTURE_ROWS[1] :]).all()
    assert np.nanmin(depth) == np.nanmax(depth) == pytest.approx(20.0)
    network(image, camera)  # Without the rows, the black edges are repeated into the padding.
    assert inputs[-1].min() < -1


def test_read_depth(tmp_path, monkeypatch):
    # SHIFT stores depth in 24 bits of a PNG spanning 1000 m: 10 m is 167772 = 2 * 65536 + 143 * 256 + 92.
    monkeypatch.setattr("finetune.DATA", tmp_path)
    (tmp_path / "depth" / "seq").mkdir(parents=True)
    cv2.imwrite(str(tmp_path / "depth" / "seq" / "00000000.png"), np.full((4, 4, 3), (2, 143, 92), dtype=np.uint8))  # B, G, R
    assert read_depth("seq", 0) == pytest.approx(np.full((4, 4), 10.0), abs=1e-3)


def test_silog():
    target = torch.tensor([[5.0, 10.0, 200.0]])
    # A perfect prediction costs nothing; pixels beyond the network's range are ignored.
    assert silog(torch.tensor([[5.0, 10.0, 1.0]]), target).item() == pytest.approx(0.0, abs=1e-3)
    assert silog(torch.tensor([[10.0, 10.0, 200.0]]), target).item() > 0.1


def test_shift_hidden_vehicle(tmp_path, monkeypatch):
    # A car 20 m ahead seen from behind: 4.5 m long, so its nearest face is 17.75 m away. Drawn into
    # the image, its full 3D box covers about x 608-672, y 401-456.
    monkeypatch.setattr("check_shift.DATA", tmp_path)
    for folder in ("images", "labels"):
        (tmp_path / folder / "seq").mkdir(parents=True)
    cv2.imwrite(str(tmp_path / "images" / "seq" / "00000000.jpg"), np.zeros((800, 1280, 3), dtype=np.uint8))

    def car(box):
        return dict(category="car", box2d=dict(zip(("x1", "y1", "x2", "y2"), box)),
                    box3d=dict(location=[0, 0.8, 20.0], dimension=[1.5, 1.8, 4.5], orientation=[0, -np.pi / 2, 0]))

    labels = [car([608, 401, 672, 456]), car([608, 401, 672, 412])]  # Fully visible; only the roof visible.
    data = dict(intrinsics=dict(focal=[640.0, 640.0], center=[640.0, 400.0]), labels=labels)
    (tmp_path / "labels" / "seq" / "00000000.json").write_text(json.dumps(data))
    visible, hidden = load("seq", 0, "good")["labels"]
    assert visible["distance"] == pytest.approx(17.75)
    assert visible["truncated"] < 0.05
    assert hidden["truncated"] > 0.3


def test_stf_labels(tmp_path, monkeypatch):
    # Two lines in the STF format (KITTI columns, then extra ones): a car 20 m ahead seen from behind,
    # 4.5 m long, so its nearest face is 17.75 m away; and a car with only a 2D box, which is skipped.
    monkeypatch.setattr("check_stf.DATA", tmp_path)
    for folder in ("labels", "cam_stereo_left_lut", "lidar_hdl64_strongest"):
        (tmp_path / folder).mkdir()
    (tmp_path / "calib.txt").write_text("P2: 1000 0 960 0 0 1000 512 0 0 0 1 0\nR0_rect: 1 0 0 0 1 0 0 0 1\n"
                                        "Tr_velo_to_cam: 0 -1 0 0 0 0 -1 0 1 0 0 0\n")
    extra = " 0 0 0 1.00 0 0 0 1 True True True False"
    (tmp_path / "labels" / "frame.txt").write_text(
        "PassengerCar 0.00 0 -1 900 480 1020 560 1.5 1.8 4.5 0 1.24 20.0 -1.5708" + extra + "\n"
        "PassengerCar 0.00 0 -1 100 480 140 510 -1 -1 -1 -1000 -1000 -1000 -1" + extra + "\n")
    cv2.imwrite(str(tmp_path / "cam_stereo_left_lut" / "frame.png"), np.zeros((1024, 1920, 3), dtype=np.uint8))
    np.array([[22.0, 0.0, 0.0, 1, 1]], dtype=np.float32).tofile(tmp_path / "lidar_hdl64_strongest" / "frame.bin")
    sample = check_stf.load("frame", "dense_fog")
    (car,) = sample["labels"]
    assert car["distance"] == pytest.approx(17.75)
    assert sample["only_2d"] == 1
    assert sample["points"][0] == pytest.approx([0.0, 0.0, 22.0])  # Lidar x forward becomes camera z.
