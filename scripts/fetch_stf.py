"""Download a part of Seeing Through Fog (STF) into data/stf/: real fog, snow and rain, plus good weather.

STF needs registration. After logging in on the dataset page, save its list of download links to
database/stf.json (links expire after 5 days; database/ is kept out of git). The full dataset is about
650 GB; we need only the left camera (as 8-bit PNG, cam_stereo_left_lut), the HDL-64 lidar and the
labels. The camera and lidar archives are zip files split into parts with the table of contents in the
last part, so, as for KITTI, we read the table of contents and then only the frames we want.

Frames come from the authors' weather lists (splits/ of their repository), daytime only:
    good       test_clear_day  (good weather; the authors' test part, not used for training anywhere)
    light_fog  light_fog_day
    dense_fog  dense_fog_day
    snow_rain  snow_day and rain (the authors put snow and rain in one group, and so do we)
The labels of all frames (10 MB) and the authors' calibration in the KITTI format are downloaded whole.

Run from the repository root; the number is how many frames to fetch per weather:
    .venv/bin/python scripts/fetch_stf.py 100
Running it again with a bigger number adds frames and keeps the ones already there.
"""

import html
import io
import json
import random
import struct
import sys
import urllib.request
import zipfile
import zlib
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

OUT = Path("data/stf")
LINKS = Path("database/stf.json")
REPO = "https://raw.githubusercontent.com/princeton-computational-imaging/SeeingThroughFog/master"
CONDITIONS = {"good": ["test_clear_day"], "light_fog": ["light_fog_day"], "dense_fog": ["dense_fog_day"],
              "snow_rain": ["snow_day", "rain"]}
SENSORS = (("cam_stereo_left_lut", "png"), ("lidar_hdl64_strongest", "bin"))  # Folder in the dataset, file type.


def read_range(url, start, length):
    request = urllib.request.Request(url, headers={"Range": f"bytes={start}-{start + length - 1}"})
    with urllib.request.urlopen(request) as response:
        return response.read()


class SplitZip:
    """A zip archive split into parts (name.z01, name.z02, ..., name.zip) on a server, read piece by piece.

    The table of contents at the end of the last part says, for every file, in which part it starts
    and where. Python's zipfile cannot open split archives, so the few fields we need are read here.
    """

    def __init__(self, links, folder):
        keys = sorted(key for key in links if key.startswith(f"SeeingThroughFog/{folder}/{folder}.z"))
        self.parts = [links[key] for key in keys if not key.endswith(".zip")] + [links[f"SeeingThroughFog/{folder}/{folder}.zip"]]
        self.sizes = [self.size(url) for url in self.parts]
        tail = read_range(self.parts[-1], max(0, self.sizes[-1] - 65536), min(65536, self.sizes[-1]))
        end = tail.rfind(b"PK\x05\x06")  # End of the table of contents (it fits in 32 bits here).
        directory_size, directory_offset = struct.unpack_from("<II", tail, end + 12)
        directory = read_range(self.parts[-1], directory_offset, directory_size)
        self.files = {}  # File name -> (compression method, compressed size, part, offset in that part)
        at = 0
        while directory[at : at + 4] == b"PK\x01\x02":
            method, = struct.unpack_from("<H", directory, at + 10)
            size, = struct.unpack_from("<I", directory, at + 20)
            name_length, extra_length, comment_length, part = struct.unpack_from("<HHHH", directory, at + 28)
            offset, = struct.unpack_from("<I", directory, at + 42)
            name = directory[at + 46 : at + 46 + name_length].decode()
            extra = directory[at + 46 + name_length : at + 46 + name_length + extra_length]
            if offset == 0xFFFFFFFF:  # ZIP64: the real offset sits in the extra field (id 1).
                offset = self.zip64_offset(extra)
            self.files[name.strip("/").split("/")[-1]] = (method, size, part, offset)
            at += 46 + name_length + extra_length + comment_length

    @staticmethod
    def size(url):
        request = urllib.request.Request(url, headers={"Range": "bytes=0-0"})
        with urllib.request.urlopen(request) as response:
            return int(response.headers["Content-Range"].split("/")[1])

    @staticmethod
    def zip64_offset(extra):
        at = 0
        while at < len(extra):
            kind, length = struct.unpack_from("<HH", extra, at)
            if kind == 1:  # Only the offset is too large in these archives, so it is the only value here.
                return struct.unpack_from("<Q", extra, at + 4 + length - 8)[0]
            at += 4 + length
        raise ValueError("no ZIP64 offset")

    def read_parts(self, part, offset, length):
        """Bytes from a position in one part, continuing into the next parts if needed."""
        data = b""
        while length > 0 and part < len(self.parts):  # The last file of the archive has less than 1 kB after it.
            chunk = read_range(self.parts[part], offset, min(length, self.sizes[part] - offset))
            data, length, part, offset = data + chunk, length - len(chunk), part + 1, 0
        return data

    def read(self, name):
        method, size, part, offset = self.files[name]
        header = self.read_parts(part, offset, 30 + 1024 + size)  # Local header, its name and extra field, the data.
        start = 30 + sum(struct.unpack_from("<HH", header, 26))
        data = header[start : start + size]
        return zlib.decompress(data, -15) if method == 8 else data  # 8: deflate, 0: stored.


def main():
    count = int(sys.argv[1]) if len(sys.argv) > 1 else 100
    links = {entry["key"]: html.unescape(entry["url"]) for entry in json.loads(LINKS.read_text())["urls"]}
    OUT.mkdir(parents=True, exist_ok=True)

    # 1. Labels of all frames and the calibration of the left camera and the HDL-64 lidar.
    if not (OUT / "labels").exists():
        print("downloading labels")
        with urllib.request.urlopen(links["SeeingThroughFog/gt_labels/cam_left_labels_TMP.zip"]) as response:
            archive = zipfile.ZipFile(io.BytesIO(response.read()))
        (OUT / "labels").mkdir()
        for member in archive.namelist():
            if member.endswith(".txt"):
                (OUT / "labels" / Path(member).name).write_bytes(archive.read(member))
    if not (OUT / "calib.txt").exists():
        urllib.request.urlretrieve(f"{REPO}/tools/ProjectionTools/Sweden2KittiCalib/kitti_stereo_velodynehdl_calib.txt",
                                   OUT / "calib.txt")

    # 2. Which frames: `count` per weather, drawn with a fixed seed from the authors' lists, only frames with labels.
    chosen = []  # (frame name, weather)
    for condition, lists in CONDITIONS.items():
        names = []
        for name in lists:
            with urllib.request.urlopen(f"{REPO}/splits/{name}.txt") as response:
                names += [line.strip().replace(",", "_") for line in response.read().decode().splitlines() if line.strip()]
        names = sorted(name for name in set(names) if (OUT / "labels" / f"{name}.txt").exists())
        random.Random(0).shuffle(names)
        chosen += [(name, condition) for name in names[:count]]
        print(f"{condition}: {len(names)} labelled daytime frames in the lists, taking {min(count, len(names))}")
    (OUT / "test.txt").write_text("".join(f"{name} {condition}\n" for name, condition in chosen))

    # 3. Image and lidar of the chosen frames, read straight out of the remote archives, eight at a time.
    for folder, extension in SENSORS:
        (OUT / folder).mkdir(exist_ok=True)
        missing = [name for name, _ in chosen if not (OUT / folder / f"{name}.{extension}").exists()]
        if not missing:
            continue
        archive = SplitZip(links, folder)

        def fetch(name, archive=archive, folder=folder, extension=extension):
            (OUT / folder / f"{name}.{extension}").write_bytes(archive.read(f"{name}.{extension}"))

        with ThreadPoolExecutor(8) as pool:
            for number, _ in enumerate(pool.map(fetch, missing), start=1):
                if number % 50 == 0 or number == len(missing):
                    print(f"{folder}: {number}/{len(missing)}")
    print(f"Done: {len(chosen)} frames in {OUT}, frame list in {OUT / 'test.txt'}")


if __name__ == "__main__":
    main()
