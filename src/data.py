"""Download original Fashion-MNIST IDX images from the Keras public mirror."""
import gzip
import hashlib
import json
from pathlib import Path
import struct
import urllib.request

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
FILES = {
    "train-images-idx3-ubyte.gz": (60000, "8d4fb7e6c68d591d4c3dfef9ec88bf0d"),
    "t10k-images-idx3-ubyte.gz": (10000, "bef4ecab320f06d8554ea6380940ec79"),
}
BASE_URL = "https://storage.googleapis.com/tensorflow/tf-keras-datasets/"


def load_data():
    DATA.mkdir(exist_ok=True)
    arrays, manifest = [], []
    for name, (count, md5) in FILES.items():
        path = DATA / name
        if not path.exists():
            print("Downloading", BASE_URL + name, flush=True)
            with urllib.request.urlopen(BASE_URL + name, timeout=90) as response:
                blob = response.read()
            if hashlib.md5(blob).hexdigest() != md5:
                raise ValueError("download checksum failed: " + name)
            path.write_bytes(blob)
        blob = path.read_bytes()
        if hashlib.md5(blob).hexdigest() != md5:
            raise ValueError("data checksum failed: " + name)
        raw = gzip.decompress(blob)
        header = struct.unpack(">IIII", raw[:16])
        if header != (2051, count, 28, 28) or len(raw) != 16 + count * 784:
            raise ValueError("invalid IDX structure: " + name)
        arrays.append(np.frombuffer(raw, dtype=np.uint8, offset=16).reshape(count, 784))
        manifest.append({"file": name, "source": BASE_URL + name, "images": count,
                         "bytes": len(blob), "md5": md5,
                         "sha256": hashlib.sha256(blob).hexdigest()})
    (DATA / "manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    return arrays


if __name__ == "__main__":
    x, q = load_data()
    print("DATA PASS", x.shape, q.shape)
