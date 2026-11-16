"""The depth networks behind method M2. Each one turns an RGB image into a depth map in metres.

    A          Depth Anything V2 Metric Outdoor (Small) as published: variant A of the project
    B, C       the same network fine-tuned on SHIFT in good weather (B) and in fog and rain (C)
    depthpro   Depth Pro, a second ready-made network used as a reference

Depth Anything is not told anything about the camera. It learns how large things look at each distance,
and how far down the picture the road is, for the images it was trained on: KITTI-like frames resized
to a height of 518 pixels. On another camera all distances come out wrong. To take the camera out of
the picture, every image is first brought to that same form: resized so that its focal length becomes
FOCAL pixels, then cut (or padded) to HEIGHT rows with the horizon on row HORIZON_ROW.
"""

import cv2
import numpy as np
import torch
from PIL import Image
from three_methods import DEPTH_MODEL, DEVICE
from transformers import AutoModelForDepthEstimation, DepthProForDepthEstimation, DepthProImageProcessor

NETWORKS = {"A": DEPTH_MODEL, "B": "checkpoints/variant_B", "C": "checkpoints/variant_C", "depthpro": "apple/DepthPro-hf"}
FOCAL = 1000.0  # Pixels. Every image is resized to this focal length before Depth Anything sees it,
HEIGHT = 518  # then cut to a band of this many rows
HORIZON_ROW = 239  # with the horizon on this row: the layout of KITTI frames at a height of 518 pixels.
MEAN, STD = np.array([0.485, 0.456, 0.406]), np.array([0.229, 0.224, 0.225])  # Colour scaling the network expects.


def prepare(image, focal, horizon):
    """Bring an RGB image to the form the network knows; `horizon` is the image row of the optical axis.

    Returns the network input (3, HEIGHT, w), the first row of the band counted in the resized image
    (negative if the band starts above the image) and the height of the resized image.
    """
    scale = FOCAL / focal
    height, width = image.shape[:2]
    size = (round(width * scale / 14) * 14, round(height * scale))  # The network needs a width in multiples of 14.
    resized = cv2.resize(image, size, interpolation=cv2.INTER_CUBIC if scale > 1 else cv2.INTER_AREA)
    top = round(horizon * scale) - HORIZON_ROW
    above, below = max(0, -top), max(0, top + HEIGHT - size[1])  # Rows missing above and below are repeated edge rows.
    band = cv2.copyMakeBorder(resized[max(0, top) : top + HEIGHT], above, below, 0, 0, cv2.BORDER_REPLICATE)
    return torch.tensor(((band / 255.0 - MEAN) / STD).transpose(2, 0, 1), dtype=torch.float32), top, size[1]


def load_network(name):
    """Return a function (RGB image, projection matrix P) -> depth map in metres with the size of the image.

    Rows that the network did not see (far above or below the horizon) are NaN.
    """
    if name == "depthpro":
        processor = DepthProImageProcessor.from_pretrained(NETWORKS[name])
        model = DepthProForDepthEstimation.from_pretrained(NETWORKS[name]).to(DEVICE).eval()

        def depth_pro(image, P):
            height, width = image.shape[:2]
            inputs = processor(images=Image.fromarray(image), return_tensors="pt").to(DEVICE)
            with torch.no_grad():
                output = model(**inputs).predicted_depth[0]  # Inverse depth for a camera whose focal length = image width.
            # Depth Pro can guess the focal length itself. We know it from the calibration, so we use the true one.
            inverse = output * width / float(P[0, 0])
            inverse = torch.nn.functional.interpolate(inverse[None, None], size=(height, width), mode="bilinear")[0, 0]
            return (1 / inverse.clamp(1e-4, 1e4)).cpu().numpy()

        return depth_pro

    model = AutoModelForDepthEstimation.from_pretrained(NETWORKS[name]).to(DEVICE).eval()

    def depth_anything(image, P):
        height, width = image.shape[:2]
        pixels, top, resized_height = prepare(image, float(P[0, 0]), float(P[1, 2]))
        with torch.no_grad():
            output = model(pixel_values=pixels[None].to(DEVICE)).predicted_depth[0]
        # Put the band back into the image: rows first..last of the resized image, scaled to the original size.
        first, last = max(0, top), min(resized_height, top + HEIGHT)
        rows = slice(round(first * height / resized_height), round(last * height / resized_height))
        seen = output[first - top : last - top][None, None]
        depth = np.full((height, width), np.nan, dtype=np.float32)
        depth[rows] = torch.nn.functional.interpolate(seen, size=(rows.stop - rows.start, width), mode="bilinear")[0, 0].cpu().numpy()
        return depth

    return depth_anything
