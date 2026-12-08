"""The depth networks behind method M2. Each one turns an RGB image into a depth map in metres.

    A          Depth Anything V2 Metric Outdoor (Small) as published: variant A of the project
    B, C       the same network fine-tuned on SHIFT in good weather (B) and in fog and rain (C)
    unidepth   UniDepth V2 (Small), the ready-made reference network of the plan; it is given the camera matrix.
               Optional: it is not on PyPI, so it is installed apart from requirements.txt (see README).
    depthpro   Depth Pro, a further ready-made network for comparison

Depth Anything is not told anything about the camera. It learns how large things look at each distance,
and how far down the picture the road is, for the images it was trained on: KITTI-like frames resized
to a height of 518 pixels. On another camera all distances come out wrong. To take the camera out of
the picture, every image is first brought to that same form: resized so that its focal length becomes
FOCAL pixels, then cut (or padded) to HEIGHT rows with the horizon on row HORIZON_ROW.

Padding repeats the top and bottom rows of the picture. Some cameras leave black edges after their lens
distortion is removed (Seeing Through Fog: the first 33 and the last 45 rows), and repeating those would show
the network black bands it has never seen. The dataset loader then names the rows that hold the picture,
and only those go to the network.
"""

import cv2
import numpy as np
import torch
from PIL import Image
from three_methods import DEPTH_MODEL, DEVICE
from transformers import AutoModelForDepthEstimation, DepthProForDepthEstimation, DepthProImageProcessor

NETWORKS = {"A": DEPTH_MODEL, "B": "checkpoints/variant_B", "C": "checkpoints/variant_C",
            "unidepth": "lpiccinelli/unidepth-v2-vits14", "depthpro": "apple/DepthPro-hf"}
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
    """Return a function (RGB image, projection matrix P, rows) -> depth map in metres with the size of the image.

    rows: (first, end) of the image rows that hold the picture, or None for all of them.
    Rows that the network did not see (far above or below the horizon, or outside `rows`) are NaN.
    """
    if name == "unidepth":
        from unidepth.models import UniDepthV2  # Imported here: only this network needs the package.

        model = UniDepthV2.from_pretrained(NETWORKS[name]).to(DEVICE).eval()
        model.resolution_level = 9  # The most pixels the network takes (600 000); its default gives the same for our images.

        def unidepth(image, P, rows=None):  # Like Depth Pro: the whole image as it is; `rows` is not needed.
            rgb = torch.from_numpy(np.ascontiguousarray(image)).permute(2, 0, 1)  # The network scales the colours itself.
            camera = torch.tensor(P[:3, :3], dtype=torch.float32)  # The true camera matrix from the calibration.
            return model.infer(rgb, camera)["depth"][0, 0].cpu().numpy()  # Depth along the optical axis, image size.

        return unidepth

    if name == "depthpro":
        processor = DepthProImageProcessor.from_pretrained(NETWORKS[name])
        model = DepthProForDepthEstimation.from_pretrained(NETWORKS[name]).to(DEVICE).eval()

        def depth_pro(image, P, rows=None):  # Depth Pro sees the whole image as it is; `rows` is not needed.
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

    def depth_anything(image, P, rows=None):
        start, end = rows or (0, image.shape[0])
        width, height = image.shape[1], end - start  # The height of the picture part only.
        pixels, top, resized_height = prepare(image[start:end], float(P[0, 0]), float(P[1, 2]) - start)
        with torch.no_grad():
            output = model(pixel_values=pixels[None].to(DEVICE)).predicted_depth[0]
        # Put the band back into the image: rows first..last of the resized picture, scaled to the original size.
        first, last = max(0, top), min(resized_height, top + HEIGHT)
        seen_rows = slice(start + round(first * height / resized_height), start + round(last * height / resized_height))
        seen = output[first - top : last - top][None, None]
        depth = np.full(image.shape[:2], np.nan, dtype=np.float32)
        depth[seen_rows] = torch.nn.functional.interpolate(seen, size=(seen_rows.stop - seen_rows.start, width),
                                                           mode="bilinear")[0, 0].cpu().numpy()
        return depth

    return depth_anything
