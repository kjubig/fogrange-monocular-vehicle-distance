"""Fine-tune Depth Anything V2 Metric on SHIFT frames: the project's main contribution.

    variant B  starts from the published network and trains on good-weather frames (data/shift/B.txt)
    variant C  starts from the same network and trains on fog and rain frames    (data/shift/C.txt)
Everything else is identical, so the difference between B and C comes from the weather in the data.

Training follows the recipe of the network's authors: random 518x518 crops and mirror flips, the
SiLog loss on pixels with a valid depth, AdamW with a small learning rate for the backbone and ten
times more for the rest, falling to zero over the run. As everywhere in this project, images are
first brought to the common form (see depth_networks.py): the focal length and the row of the
horizon the network already knows. During training the error on the holdout frames is measured per
weather and written to a log.

Run from the repository root, after scripts/fetch_shift.py; arguments are the variant and the number
of training steps (4 images per step):
    .venv/bin/python scripts/finetune.py C 300
The network is saved to checkpoints/variant_C, the log to results/shift/finetune_C.csv.
"""

import csv
import random
import sys
from pathlib import Path

import cv2
import numpy as np
import torch
from depth_networks import HEIGHT, prepare
from three_methods import DEPTH_MODEL, DEVICE, MAX_RANGE
from transformers import AutoImageProcessor, AutoModelForDepthEstimation

DATA = Path("data/shift")
OUT = Path("results/shift")
BATCH = 4
SHIFT_FOCAL, SHIFT_HORIZON = 640.0, 400  # SHIFT's front camera: focal length and horizon row, in pixels (1280x800).
HOLDOUT_FRAMES = 100  # At most this many holdout frames per measurement, evenly spread.


def read_frames(name):
    """Lines of a frame list as (sequence, frame number, weather)."""
    return [(s, int(f), w) for s, f, w in (line.split() for line in (DATA / f"{name}.txt").read_text().splitlines())]


def read_depth(sequence, frame):
    """SHIFT stores depth in the three colour channels of a PNG: 24 bits spanning 1000 m."""
    bgr = cv2.imread(str(DATA / "depth" / sequence / f"{frame:08d}.png")).astype(np.float32)
    return (bgr[..., 2] + 256 * bgr[..., 1] + 65536 * bgr[..., 0]) / (256**3 - 1) * 1000


def read_pair(sequence, frame):
    """A frame in the common form: network input (3, HEIGHT, w) and depth in metres (HEIGHT, w)."""
    image = cv2.cvtColor(cv2.imread(str(DATA / "images" / sequence / f"{frame:08d}.jpg")), cv2.COLOR_BGR2RGB)
    pixels, top, resized_height = prepare(image, SHIFT_FOCAL, SHIFT_HORIZON)
    depth = cv2.resize(read_depth(sequence, frame), (pixels.shape[2], resized_height), interpolation=cv2.INTER_NEAREST)
    return pixels, torch.tensor(depth[top : top + HEIGHT])


def training_batch(frames):
    """BATCH random frames, each cut to a random HEIGHT x HEIGHT square and mirrored half of the time."""
    images, depths = [], []
    for sequence, frame, _ in random.sample(frames, BATCH):
        pixels, depth = read_pair(sequence, frame)
        left = random.randint(0, pixels.shape[2] - HEIGHT)
        pixels, depth = pixels[:, :, left : left + HEIGHT], depth[:, left : left + HEIGHT]
        if random.random() < 0.5:
            pixels, depth = pixels.flip(-1), depth.flip(-1)
        images.append(pixels)
        depths.append(depth)
    return torch.stack(images).to(DEVICE), torch.stack(depths).to(DEVICE)


def silog(prediction, target):
    """Scale-invariant log loss over the pixels that have a depth within the network's range."""
    valid = (target > 0.001) & (target <= MAX_RANGE)
    difference = torch.log(target[valid]) - torch.log(prediction[valid])
    return torch.sqrt((difference**2).mean() - 0.5 * difference.mean() ** 2)


def holdout_error(model, frames):
    """Mean relative depth error (AbsRel over the pixels within range) on holdout frames, per weather."""
    model.eval()
    errors = {"good": [], "fog": [], "rain": []}
    with torch.no_grad():
        for sequence, frame, weather in frames:
            pixels, depth = read_pair(sequence, frame)
            prediction = model(pixel_values=pixels[None].to(DEVICE)).predicted_depth[0].cpu()
            valid = (depth > 0.001) & (depth <= MAX_RANGE)
            errors[weather].append(((prediction[valid] - depth[valid]).abs() / depth[valid]).mean().item())
    model.train()
    return {weather: float(np.mean(values)) for weather, values in errors.items()}


def main():
    variant, steps = sys.argv[1], int(sys.argv[2])
    random.seed(0)
    torch.manual_seed(0)
    frames = read_frames(variant)
    holdout = read_frames("holdout")
    holdout = holdout[:: max(1, len(holdout) // HOLDOUT_FRAMES)]
    model = AutoModelForDepthEstimation.from_pretrained(DEPTH_MODEL).to(DEVICE).train()
    backbone = [p for name, p in model.named_parameters() if name.startswith("backbone")]
    rest = [p for name, p in model.named_parameters() if not name.startswith("backbone")]
    optimizer = torch.optim.AdamW([{"params": backbone, "lr": 5e-6}, {"params": rest, "lr": 5e-5}], weight_decay=0.01)
    schedule = torch.optim.lr_scheduler.LambdaLR(optimizer, lambda step: (1 - step / steps) ** 0.9)

    OUT.mkdir(parents=True, exist_ok=True)
    log = open(OUT / f"finetune_{variant}.csv", "w", newline="")
    writer = csv.writer(log)
    writer.writerow(["step", "train_loss", "holdout_good", "holdout_fog", "holdout_rain"])
    print(f"variant {variant}: {len(frames)} training frames, {steps} steps of {BATCH} images, on {DEVICE}")
    losses = []
    for step in range(steps + 1):
        if step % max(1, steps // 5) == 0:  # Six measurements: before training, four during, one at the end.
            error = holdout_error(model, holdout)
            loss_text = f"{np.mean(losses):.3f}" if losses else ""
            writer.writerow([step, loss_text, *(f"{error[w]:.4f}" for w in ("good", "fog", "rain"))])
            log.flush()
            print(f"step {step:5d}  train loss {loss_text or '  -  '}  holdout AbsRel: good {100 * error['good']:.1f}%"
                  f"  fog {100 * error['fog']:.1f}%  rain {100 * error['rain']:.1f}%")
            losses = []
        if step == steps:
            break
        images, depths = training_batch(frames)
        loss = silog(model(pixel_values=images).predicted_depth, depths)
        optimizer.zero_grad()
        loss.backward()
        optimizer.step()
        schedule.step()
        losses.append(loss.item())

    model.save_pretrained(f"checkpoints/variant_{variant}")
    AutoImageProcessor.from_pretrained(DEPTH_MODEL).save_pretrained(f"checkpoints/variant_{variant}")
    print(f"Saved checkpoints/variant_{variant} and {OUT / f'finetune_{variant}.csv'}")


if __name__ == "__main__":
    main()
