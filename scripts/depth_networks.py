"""The depth networks behind method M2. Each one turns an RGB image into a depth map in metres.

    A          Depth Anything V2 Metric Outdoor (Small) as published: variant A of the project
    B, C       the same network fine-tuned on SHIFT in good weather (B) and in fog and rain (C)
    depthpro   Depth Pro, a second ready-made network used as a reference
"""

import torch
from PIL import Image
from three_methods import DEPTH_MODEL, DEVICE
from transformers import DepthProForDepthEstimation, DepthProImageProcessor, pipeline

NETWORKS = {"A": DEPTH_MODEL, "B": "checkpoints/variant_B", "C": "checkpoints/variant_C", "depthpro": "apple/DepthPro-hf"}


def load_network(name):
    """Return a function (RGB image, projection matrix P) -> depth map in metres with the size of the image."""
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

    network = pipeline("depth-estimation", model=NETWORKS[name], device=DEVICE)
    return lambda image, P: network(Image.fromarray(image))["predicted_depth"].squeeze().cpu().numpy()
