# fogrange-monocular-vehicle-distance

[![check](https://github.com/kjubig/fogrange-monocular-vehicle-distance/actions/workflows/check.yml/badge.svg)](https://github.com/kjubig/fogrange-monocular-vehicle-distance/actions/workflows/check.yml)

How far away is the car ahead, seen by a single camera, in fog, snow or rain? We compare three ways to measure it.
All of them start from the same box around a car found by YOLO:

| | Method | Distance from |
|---|---|---|
| **M1** | Geometry | the bottom edge of the box on a flat road, or the box height and a typical car height |
| **M2** | Depth network | the median of the Depth Anything V2 Metric depth map in the centre of the box (UniDepth V2 and Depth Pro for comparison) |
| **M3** | Lidar | the median depth of the lidar points falling into the centre of the box |

The ground truth is the distance to the nearest face of the labelled 3D box. The main part of the project is
fine-tuning Depth Anything V2 Metric on simulated fog and rain (SHIFT) and testing it on real bad weather (Seeing Through Fog).
The fine-tuning is done and measured on SHIFT and KITTI (see below) and on 400 frames of Seeing Through Fog; the
results and their limits are in the report [`docs/raport912/Sprawozdanie 2.md`](docs/raport912/Sprawozdanie%202.md) (in Polish).

## Current state

One good-weather frame from each dataset and one bad-weather frame from Seeing Through Fog and SHIFT go through all
three methods (KITTI is good weather only):

| Dataset | Weather | Frame | Image | Lidar | 3D labels |
|---|---|---|---|---|---|
| KITTI | clear | 000007, from a public repository with a few KITTI frames | yes | yes | yes |
| Seeing Through Fog | clear | the authors' example frame (split `train_clear_day`) | yes | yes | no, they need registration |
| Seeing Through Fog | snow | another example frame, `2018-02-12_15-39-23_00100` (split `snow_day`) | yes | no, needs registration | no, needs registration |
| SHIFT | clear | sequence `0094-23d0`, frame 400 (noon), from an unofficial mirror | yes | no | yes, plus the simulator depth map |
| SHIFT | heavy fog | sequence `0804-e4f8`, frame 0 (daytime) | yes | no | yes, plus the simulator depth map |

## First results

Distances in metres. GT exists only for KITTI and SHIFT here: the Seeing Through Fog labels need registration.
SHIFT has no lidar. All numbers are in [`results/one_frame/distances.csv`](results/one_frame/distances.csv).

| Frame | Vehicle | M1 road | M1 height | M2 network | M3 lidar | GT |
|---|---|---|---|---|---|---|
| KITTI, clear | car 1 | 23.2 | 22.9 | 26.2 | 23.5 | 23.4 |
| | car 2 | 39.6 | 47.4 | 49.5 | 45.9 | 45.7 |
| | car 3 | 55.0 | 60.2 | 49.7 | 58.6 | 58.5 |
| SHIFT, clear | car | 24.4 | 27.3 | 46.4 | – | 24.7 |
| | fire engine | 20.6 | 15.1 | 43.3 | – | 19.7 |
| SHIFT, heavy fog | car | 19.4 | 16.9 | 48.0 | – | 19.0 |
| | bus | 29.6 | 26.0 | 57.8 | – | 29.4 |

- On KITTI the lidar is within 0.4 m of GT; the boxes were labelled from the same lidar, so this is expected.
- The depth network roughly doubles every SHIFT distance, in clear weather and in fog alike. It was trained on
  Virtual KITTI 2 and does not know the SHIFT camera. This one-frame script still feeds it the image as it is; the
  later scripts first bring every image to a common form, which removes the doubling (see "SHIFT and fine-tuning").
- The road-plane geometry is accurate on SHIFT because its simulated town is flat.

Each picture shows the image with the YOLO boxes (lidar points in red where available), the network's depth map below,
and for SHIFT the simulator's depth map at the bottom. Near is red, 80 m and beyond is blue.

| | Clear | Bad weather |
|---|---|---|
| KITTI | ![KITTI](results/one_frame/kitti.png) | – |
| SHIFT | ![SHIFT clear](results/one_frame/shift.png) | ![SHIFT fog](results/one_frame/shift_fog.png) |

The two Seeing Through Fog pictures are not in the repository: they show people and number plates, and the
dataset's terms do not let us pass its images on. The script still saves them locally.

## KITTI: error on 100 validation frames

Good weather only. The settings of the methods were chosen on 100 frames of the train list. These 100 frames of the
val list also served once to find a problem with the camera (the common image form, see below), so they are not
entirely unseen; fresh val frames are planned for the final numbers. AbsRel is the mean of |estimate − truth| / truth.

| Distance | Vehicles | Found by YOLO | M1 road | M1 height | M2 network | M3 lidar |
|---|---|---|---|---|---|---|
| 0–20 m | 121 | 92% | 10.3% | 11.7% | 10.8% | 3.6% |
| 20–40 m | 143 | 89% | 21.5% | 8.3% | 11.4% | 3.6% |
| over 40 m | 80 | 85% | 19.6% | 7.6% | 11.7% | 2.3% |
| all | 344 | 89% | 17.0% | 9.4% | 11.2% | 3.3% |

- Lidar is the most accurate at every distance. The 3D labels were made with the same lidar, so this is expected.
- The box height (M1 height) is steady at 8–12%. The road plane (M1 road) is as good up close and twice as bad beyond
  20 m, where one pixel is worth metres and the road is not flat.
- The depth network, not yet fine-tuned, is at 11–12% everywhere. UniDepth V2 (Small, the same size), a ready-made
  network that is given the camera matrix, is at 6.9% on the same frames and 6–8% at every distance: the most
  accurate method without lidar here. Depth Pro is at 12.6%: better up close (7.7%), worse beyond 40 m (17.9%).
  Run them with `scripts/evaluate.py kitti val 100 unidepth` (installed separately, see Run) and
  `scripts/evaluate.py kitti val 100 depthpro`.
- Vehicles more than 30% outside the image are left out: their nearest face is not in the picture.
- Speed on a laptop (Apple M-series GPU): M1 19 frames per second, M2 3, M3 18, including YOLO.

A sample this small is a first look, not a benchmark result. More frames will be added when the numbers need it.

## Fine-tuning on simulated weather: variants A, B and C

The depth network comes in three variants. **A** is the network as published. **B** is fine-tuned on SHIFT frames in
good weather, **C** on SHIFT frames in fog and rain; both on 600 daytime frames for 1000 steps, with the same settings.
B is the control: it shows what the extra training alone gives, without bad weather in the data.

Error of the distance to vehicles (AbsRel, all distances up to 80 m) on 600 SHIFT validation frames and on the 100
KITTI validation frames. M1 height is the geometry method, which needs no training.

| Frames | Vehicles | A | B | C | M1 height |
|---|---|---|---|---|---|
| SHIFT, good weather | 487 | 18.4% | 11.9% | 12.2% | 14.4% |
| SHIFT, rain | 182 | 32.7% | 12.6% | 12.3% | 11.6% |
| SHIFT, fog | 139 | 33.7% | 27.4% | 15.5% | 16.7% |
| KITTI, good weather | 306 | 11.2% | 12.6% | 11.9% | 9.4% |

![Variants A, B and C on SHIFT](results/shift/val_variants.png)

- In fog only the training on bad weather helps: C halves the error of the published network, B stays close to it.
  Resampling whole sequences gives a difference between C and B of 6 to 19 percentage points (95% of the draws).
- In rain and in good weather B and C are equally good, and both much better than A. Here the gain comes from
  getting used to SHIFT images, not from the weather in the training data.
- On real good-weather images (KITTI) fine-tuning does no harm: the three variants are within the spread of the sample.
- Beyond 40 m YOLO finds 18% of the labelled vehicles in fog, against 54% in good weather. The error is measured
  only on the vehicles it finds.
- All of this is simulated weather and a small sample (six fog sequences). In real bad weather (Seeing Through Fog,
  400 daytime frames) C does not beat the published network: 15.1% against 13.0% in dense fog, about the same in
  light fog and in snow or rain (report, section 8.4).

SHIFT does not say whether a vehicle is hidden behind another one, and its 2D box surrounds only the visible part.
We compare that box with the full 3D box drawn into the image and leave out vehicles that are more than 30% hidden.

## Run

```bash
uv venv --python 3.13 .venv
```

```bash
uv pip install --python .venv/bin/python -r requirements.txt
```

UniDepth V2 is needed only for `scripts/evaluate.py ... unidepth`. It is not on PyPI, so it comes from the authors'
repository at a fixed commit, without its `triton` and `xformers` requirements: predicting depth needs neither.
Its code and weights are under CC BY-NC 4.0 (non-commercial use only).

```bash
uv pip install --python .venv/bin/python einops timm wandb
```

```bash
uv pip install --python .venv/bin/python --no-deps "unidepth @ git+https://github.com/lpiccinelli-eth/UniDepth@8d8cfe4c7ee15297099983607febf0d4f32eb3d6"
```

```bash
.venv/bin/python scripts/fetch_samples.py
```

```bash
.venv/bin/python scripts/three_methods.py
```

The second script prints a table per frame and saves `results/one_frame/{kitti,stf,stf_snow,shift,shift_fog}.png`
and `distances.csv`. The YOLO26m weights (44 MB) and Depth Anything V2 Metric Small (99 MB) download on first use.

### More KITTI frames

The KITTI table above needs more frames. Only the frames that are needed are read out of the official archives
(41 GB in total), half from the usual train list and half from the val list:

```bash
.venv/bin/python scripts/fetch_kitti.py 200
```

```bash
.venv/bin/python scripts/check_kitti.py
```

```bash
.venv/bin/python scripts/evaluate.py kitti val 100
```

The first script takes about 15 minutes for 200 frames (0.6 GB). The second one checks that every frame can be read
and that lidar and labels agree, and saves a picture of five random frames to `results/kitti/check.png`. The third one
runs the three methods on 100 frames of the val list (under a minute), pairs YOLO boxes with labels and prints the
error of each method for 0–20 m, 20–40 m and over 40 m. The methods are tuned on `train`; `val` is meant for the final
numbers.

### SHIFT and fine-tuning

The depth network is fine-tuned on simulated frames from SHIFT: variant B on good weather, variant C on fog and
rain. The number after `fetch_shift.py` is how many sequences each variant gets (25 frames per sequence), the number
after `finetune.py` is the number of training steps.

```bash
.venv/bin/python scripts/fetch_shift.py 24
```

```bash
.venv/bin/python scripts/check_shift.py
```

```bash
.venv/bin/python scripts/finetune.py C 1000
```

```bash
.venv/bin/python scripts/evaluate.py shift val 600 C
```

```bash
.venv/bin/python scripts/compare_variants.py shift val
```

The numbers above need `finetune.py` for B and C, and `evaluate.py` for A, B and C on both `shift val 600` and
`kitti val 100`, before `compare_variants.py`. Fetching 24 sequences per list takes 1.4 GB; one variant trains in
about 45 minutes on an Apple M-series laptop. The fine-tuned weights are not in the repository.

Depth Anything is not told the camera, so before it sees an image, the image is resized to a focal length of 1000
pixels and cut to 518 rows with the horizon on a fixed row (`prepare` in `scripts/depth_networks.py`). Without this
the published network doubles every distance on SHIFT, and a network fine-tuned on SHIFT halves them on KITTI.

### Seeing Through Fog

The dataset needs registration, and each of us registers separately. After logging in, save the list of download
links from the dataset page as `database/stf.json`: the links carry a temporary key, so `database/` is kept out of
git. The number after `fetch_stf.py` is how many daytime frames to fetch per weather group (good, light fog, dense fog,
snow or rain), taken from the authors' weather lists; 400 frames take 1.4 GB.

```bash
.venv/bin/python scripts/fetch_stf.py 100
```

```bash
.venv/bin/python scripts/check_stf.py
```

```bash
.venv/bin/python scripts/evaluate.py stf test 400 C
```

```bash
.venv/bin/python scripts/compare_variants.py stf test
```

`evaluate.py` runs once for each of A, B and C before the scripts after it. The first one below gives confidence
intervals for the differences between the variants by resampling whole recordings (also `shift val` and
`kitti val`); the second measures the network on the labelled boxes instead of the YOLO boxes.

```bash
.venv/bin/python scripts/bootstrap.py stf test
```

```bash
.venv/bin/python scripts/label_boxes.py
```

The dataset's terms allow research and teaching use only, forbid passing the data on, and ask for blurred people and
number plates on published pictures.

### Tests

```bash
.venv/bin/python -m pytest
```

The tests need no dataset: they check the formulas of the methods on made-up numbers (for example that a box
bottom 100 pixels below the horizon gives 16 m), the image preparation for the network, the reading of SHIFT depth
maps and STF labels, the resampling behind the confidence intervals, and that every script imports. GitHub runs them, together with the
`ruff` style check, after every push (`.github/workflows/check.yml`, about two minutes). Install `pytest` first with
`uv pip install --python .venv/bin/python pytest`.

## Course materials

The project description, the implementation plan, notes on each stage, the first presentation and the report for
9 December (all in Polish) are in [`docs/`](docs/).

## Licences

Code: AGPL-3.0 (see `LICENSE`), because Ultralytics YOLO is AGPL-3.0. The datasets are not included.
The charts in `results/shift/`, `results/kitti/` and `results/stf/` contain only our numbers.
The pictures in `results/one_frame/` are built from dataset images and keep their terms, for non-commercial use only:
KITTI (Geiger et al., CC BY-NC-SA 3.0), SHIFT (Sun et al., CC BY-NC-SA 4.0) and the example frames published in the
[Seeing Through Fog repository](https://github.com/princeton-computational-imaging/SeeingThroughFog) (Bijelic et al.).
