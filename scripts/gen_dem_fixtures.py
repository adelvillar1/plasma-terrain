#!/usr/bin/env python3
"""Generate the compact 512^2 DEM fixture grids for terrain v0.3.0.

Source: the Wave 10 spike 0f 1024^2 absolute-metre grids (decoded Mapzen
terrarium z14 tiles over ±2500 m, cell 4.8876 m):
    ~/.hermes/cache/scratch/wave10-spike-0f/out/dem_<name>_z14_1024.f32

Downsample: 512 points per side at linspace(-2500, 2500, 512) in x and z,
bilinear-sampled from the 1024 grid (cell 5000/511 = 9.784736 m), written as
little-endian f32 row-major Z-outer absolute metres (1 MiB each).

Usage: python3 scripts/gen_dem_fixtures.py [SPIKE_OUT_DIR] [DEST_DIR]
"""
import hashlib
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
SPIKE_OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.expanduser(
    "~/.hermes/cache/scratch/wave10-spike-0f/out")
DEST = sys.argv[2] if len(sys.argv) > 2 else os.path.join(REPO, "tests", "fixtures", "dem")
SRC_N = 1024
SRC_HALF = 2500.0
SRC_CELL = 2.0 * SRC_HALF / (SRC_N - 1)
OUT_N = 512
OUT_CELL = 2.0 * SRC_HALF / (OUT_N - 1)


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def sample_bilinear(src, x, z, n=SRC_N, half=SRC_HALF):
    cell = 2.0 * half / (n - 1)
    fx = (x + half) / cell
    fz = (z + half) / cell
    fx = min(max(fx, 0.0), n - 1.0)
    fz = min(max(fz, 0.0), n - 1.0)
    ix = min(int(np.floor(fx)), n - 2)
    iz = min(int(np.floor(fz)), n - 2)
    tx = fx - ix
    tz = fz - iz
    h00 = src[iz, ix]
    h10 = src[iz, ix + 1]
    h01 = src[iz + 1, ix]
    h11 = src[iz + 1, ix + 1]
    return (h00 * (1 - tx) + h10 * tx) * (1 - tz) + (h01 * (1 - tx) + h11 * tx) * tz


def main():
    os.makedirs(DEST, exist_ok=True)
    manifest = {}
    for name in ("chicago", "golden"):
        src_path = os.path.join(SPIKE_OUT, f"dem_{name}_z14_1024.f32")
        src = np.fromfile(src_path, dtype="<f4").reshape(SRC_N, SRC_N).astype(np.float64)
        # downsample: grid of 512 world samples over [-2500, 2500], Z outer
        coords = np.linspace(-SRC_HALF, SRC_HALF, OUT_N)
        out = np.empty((OUT_N, OUT_N), dtype=np.float64)
        for iz, z in enumerate(coords):
            for ix, x in enumerate(coords):
                out[iz, ix] = sample_bilinear(src, x, z)
        dst_path = os.path.join(DEST, f"{name}_z14_512.f32")
        out.astype("<f4").tofile(dst_path)
        manifest[name] = {
            "file": f"{name}_z14_512.f32",
            "w": OUT_N,
            "h": OUT_N,
            "origin_x_m": -SRC_HALF,
            "origin_z_m": -SRC_HALF,
            "cell_m": OUT_CELL,
            "format": "f32le row-major Z outer, absolute metres",
            "bytes": int(out.size * 4),
            "sha256": sha256(dst_path),
            "source_file": os.path.basename(src_path),
            "source_sha256": sha256(src_path),
            "source_min_m": float(src.min()),
            "source_max_m": float(src.max()),
            "source_relief_m": float(src.max() - src.min()),
            "min_m": float(out.min()),
            "max_m": float(out.max()),
            "relief_m": float(out.max() - out.min()),
            "base_m": float(sample_bilinear(out, 0.0, 0.0, OUT_N, SRC_HALF)),
        }
        print(name, json.dumps(manifest[name], indent=2))
    with open(os.path.join(DEST, "dem_fixtures.json"), "w") as f:
        json.dump(manifest, f, indent=2)
        f.write("\n")
    print("wrote", os.path.join(DEST, "dem_fixtures.json"))


if __name__ == "__main__":
    main()
