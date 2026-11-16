"""Download a part of SHIFT (simulated driving, front camera, daytime) into data/shift/.

SHIFT's official servers are down, so the data comes from an unofficial, partial mirror on Hugging
Face. Nothing is downloaded whole: videos are cut out of a tar archive, depth maps out of a 722 GB
zip, and labels are read from the start of a large JSON file.

Four lists of frames are written, one frame per line as "sequence frame weather":
    B.txt        good weather            } for fine-tuning: image + simulator depth map
    C.txt        half fog, half rain     }
    holdout.txt  good weather, fog and rain; other sequences, to watch the training (image + depth)
    val.txt      SHIFT's own validation split, for measuring distances to vehicles (image + 3D labels)

Run from the repository root; the number is how many sequences B and C get each (a multiple of 4).
holdout and val get the same number, split as half good weather, a quarter fog, a quarter rain.
    .venv/bin/python scripts/fetch_shift.py 8
A bigger number adds sequences and keeps the ones already there.
"""

import csv
import io
import json
import struct
import sys
import tempfile
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import cv2

OUT = Path("data/shift")
MIRROR = "https://huggingface.co/datasets/KevinConnorLee/SHIFT/resolve/main"
DAY = ("noon", "morning/afternoon")
STEP = 20  # Every 20th frame of a 500-frame sequence: one frame every two seconds, 25 per sequence.
resolved = {}  # The mirror redirects every request; remembering the final address makes requests 8x faster.


def read_range(url, start, length):
    """Read a piece of a remote file."""
    if url not in resolved:
        resolved[url] = urllib.request.urlopen(urllib.request.Request(url, headers={"Range": "bytes=0-0"})).url
    request = urllib.request.Request(resolved[url], headers={"Range": f"bytes={start}-{start + length - 1}"})
    return urllib.request.urlopen(request).read()


def weather_group(weather):
    return "fog" if "fog" in weather else "rain" if "rain" in weather else "good"


def daytime_sequences(split):
    """Sequence name -> good, fog or rain, for the daytime sequences of a split."""
    with urllib.request.urlopen(f"{MIRROR}/discrete/videos/{split}/front/seq.csv") as response:
        rows = csv.DictReader(io.StringIO(response.read().decode()))
        return {row["video"]: weather_group(row["start_weather_fine"]) for row in rows if row["start_timeofday_fine"] in DAY}


def video_index(split, enough):
    """Where each sequence's video sits inside img.tar: name -> (offset, size), in the archive's order.

    The archive is walked header by header until enough(names so far) is true; progress is kept on disk.
    """
    cache = OUT / f"{split}_videos.json"
    index = json.loads(cache.read_text()) if cache.exists() else {"next": 0, "videos": {}}
    url = f"{MIRROR}/discrete/videos/{split}/front/img.tar"
    while not enough(list(index["videos"])):
        header = read_range(url, index["next"], 512)
        if header == bytes(512):
            break  # A block of zeros marks the end of the archive.
        name = header[:100].split(b"\0")[0].decode().removeprefix("./").removesuffix(".mp4")
        size = int(header[124:136].strip(b"\0 ") or b"0", 8)
        if size:  # The archive also holds a folder entry of size 0.
            index["videos"][name] = [index["next"] + 512, size]
        index["next"] += 512 + (size + 511) // 512 * 512
        if len(index["videos"]) % 50 == 0:
            cache.write_text(json.dumps(index))
    cache.write_text(json.dumps(index))
    return index["videos"]


def first(names, weather, group, count):
    return [name for name in names if weather.get(name) == group][:count]


def fetch_images(split, videos, sequence, frames):
    """Cut one sequence's video out of the archive and save the chosen frames as JPEG."""
    folder = OUT / "images" / sequence
    if all((folder / f"{frame:08d}.jpg").exists() for frame in frames):
        return
    folder.mkdir(parents=True, exist_ok=True)
    offset, size = videos[sequence]
    with tempfile.NamedTemporaryFile(suffix=".mp4") as handle:
        handle.write(read_range(f"{MIRROR}/discrete/videos/{split}/front/img.tar", offset, size))
        handle.flush()
        capture = cv2.VideoCapture(handle.name)
        for frame in range(max(frames) + 1):  # Read frame by frame: seeking in mp4 can land on the wrong frame.
            ok, image = capture.read()
            if frame in frames:
                cv2.imwrite(str(folder / f"{frame:08d}.jpg"), image, [cv2.IMWRITE_JPEG_QUALITY, 95])


class DepthArchive:
    """The depth maps: one uncompressed PNG per frame inside a zip cut into six parts on the mirror."""

    def __init__(self):
        self.parts = [f"{MIRROR}/depth.part.a{letter}" for letter in "abcdef"]
        self.sizes = [int(urllib.request.urlopen(urllib.request.Request(part, method="HEAD")).headers["Content-Length"]) for part in self.parts]
        cache = OUT / "depth_directory.bin"  # The zip's table of contents (138 MB), downloaded once.
        if not cache.exists():
            print("downloading the table of contents of the depth archive (138 MB)")
            tail = self.read(sum(self.sizes) - 65536, 65536)
            record = tail[tail.rfind(b"PK\x06\x06") :]  # ZIP64 end-of-directory record.
            directory_size, directory_offset = struct.unpack_from("<QQ", record, 40)
            cache.write_bytes(self.read(directory_offset, directory_size))
        self.directory = cache.read_bytes()

    def read(self, start, length):
        data = b""
        for part, size in zip(self.parts, self.sizes):
            if start < size and length > 0:
                chunk = read_range(part, start, min(length, size - start))
                data, length, start = data + chunk, length - len(chunk), 0
            else:
                start -= size
        return data

    def locate(self, wanted):
        """(sequence, frame) -> (offset, size) inside the archive, for the wanted frames."""
        found, at, directory = {}, 0, self.directory
        while directory[at : at + 4] == b"PK\x01\x02":
            size, offset = struct.unpack_from("<I", directory, at + 20)[0], struct.unpack_from("<I", directory, at + 42)[0]
            name_length, extra_length, comment_length = struct.unpack_from("<HHH", directory, at + 28)
            name = directory[at + 46 : at + 46 + name_length].decode()
            if name.endswith("_depth_front.png"):
                key = (name[:9], int(name[10:18]))
                if key in wanted:
                    if offset == 0xFFFFFFFF:  # Beyond 4 GB the real offset is in the ZIP64 extra field.
                        offset = struct.unpack_from("<Q", directory, at + 46 + name_length + 4)[0]
                    found[key] = (offset, size)
            at += 46 + name_length + extra_length + comment_length
        return found

    def fetch(self, key, place):
        path = OUT / "depth" / key[0] / f"{key[1]:08d}.png"
        if path.exists():
            return
        path.parent.mkdir(parents=True, exist_ok=True)
        offset, size = place
        data = self.read(offset, 30 + 512 + size)  # Local header (30 bytes + name + extra), then the PNG.
        start = 30 + sum(struct.unpack_from("<HH", data, 26))
        path.write_bytes(data[start : start + size])


def fetch_labels(sequences, frames):
    """Stream the validation labels (a 1 GB list sorted by sequence) until the wanted sequences have passed."""
    missing = [s for s in sequences if not all((OUT / "labels" / s / f"{f:08d}.json").exists() for f in frames)]
    if not missing:
        return
    decoder, position = json.JSONDecoder(), 0
    with urllib.request.urlopen(f"{MIRROR}/discrete/videos/val/front/det_3d.json") as response:
        buffer = response.read(1 << 20).decode()
        position = buffer.index("[") + 1
        while True:
            position = len(buffer) - len(buffer[position:].lstrip(", \n"))
            try:
                frame, position = decoder.raw_decode(buffer, position)
            except json.JSONDecodeError:
                buffer = buffer[position:] + response.read(1 << 20).decode()
                position = 0
                continue
            if frame["videoName"] in missing and frame["frameIndex"] in frames:
                path = OUT / "labels" / frame["videoName"] / f"{frame['frameIndex']:08d}.json"
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(json.dumps(frame))
            elif frame["videoName"] > max(missing):
                return


def main():
    count = int(sys.argv[1]) if len(sys.argv) > 1 else 8
    half, quarter = count // 2, count // 4
    frames = list(range(0, 500, STEP))
    OUT.mkdir(parents=True, exist_ok=True)

    # 1. Training split: choose sequences in the order of the video archive, so only its start is walked.
    #    In each weather group every third sequence goes to holdout, the others to B or C.
    weather = daytime_sequences("train")

    def choose(names):
        lists = {"B": [], "C": [], "holdout": []}
        for group, target, wanted, wanted_holdout in (("good", "B", count, half), ("fog", "C", half, quarter), ("rain", "C", half, quarter)):
            in_group = [name for name in names if weather.get(name) == group]
            lists[target] += [name for i, name in enumerate(in_group) if i % 3 != 2][:wanted]
            lists["holdout"] += [name for i, name in enumerate(in_group) if i % 3 == 2][:wanted_holdout]
        return lists

    train_videos = video_index("train", lambda names: [len(v) for v in choose(names).values()] == [count, count, count])
    lists = choose(list(train_videos))

    # 2. Validation split: the first daytime sequences in alphabetical order, so only the start of the
    #    label file has to be read.
    val_weather = daytime_sequences("val")
    names = sorted(val_weather)
    lists["val"] = first(names, val_weather, "good", half) + first(names, val_weather, "fog", quarter) + first(names, val_weather, "rain", quarter)
    val_videos = video_index("val", lambda found: all(name in found for name in lists["val"]))
    weather.update(val_weather)
    for name, sequences in lists.items():
        (OUT / f"{name}.txt").write_text("".join(f"{s} {f} {weather[s]}\n" for s in sequences for f in frames))
        print(f"{name}: {len(sequences)} sequences, {len(sequences) * len(frames)} frames")

    # 3. Images for every list, depth maps for B, C and holdout, labels for val.
    with ThreadPoolExecutor(4) as pool:
        jobs = [pool.submit(fetch_images, "train", train_videos, s, frames) for s in lists["B"] + lists["C"] + lists["holdout"]]
        jobs += [pool.submit(fetch_images, "val", val_videos, s, frames) for s in lists["val"]]
        for number, job in enumerate(jobs, start=1):
            job.result()
            print(f"videos: {number}/{len(jobs)}", end="\r")
    archive = DepthArchive()
    places = archive.locate({(s, f) for s in lists["B"] + lists["C"] + lists["holdout"] for f in frames})
    with ThreadPoolExecutor(8) as pool:
        for number, _ in enumerate(pool.map(lambda item: archive.fetch(*item), places.items()), start=1):
            print(f"depth maps: {number}/{len(places)}", end="\r")
    fetch_labels(lists["val"], frames)
    print(f"\nDone: frame lists and data in {OUT}")


if __name__ == "__main__":
    main()
