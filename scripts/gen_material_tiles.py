#!/usr/bin/env python3
"""Generate terrain material tiles and detail tiles from CC0 sources.

Dev-only script (Pillow + numpy); tests never touch the network and never run
this script — they read the committed PNGs under ``tests/fixtures/materials/``.

Pipeline (per material kind in ``scripts/material_sources.json``):

  1. Download the CC0 sources and verify every pinned sha256, caching them
     under ``--cache`` (default ``~/.hermes/cache/materials-src``):
       - Poly Haven 1K JPG maps (CC0 1.0) for dry / soil / scree / rock /
         gravel / snow;
       - ambientCG Grass004 1K-JPG zip (CC0 1.0) for the lawn grass tile
         (members extracted from the verified archive).
  2. Rasterise to 512 x 512 tileable PNGs (2x2 tiled source -> Lanczos ->
     centre crop so the filter wraps across the seam):
       - ``mat_<kind>_albedo.png``  RGBA, sRGB diffuse, A = 255
       - ``mat_<kind>_normal.png``  RGBA, tangent-space normal RGB + height A
       - ``mat_<kind>_orm.png``     RGBA, R = cavity AO, G = roughness, B = 0, A = 255
  3. Tone calibration (documented, per kind):
       - chroma scale so the mean saturation hits the target (clamped 0.15..3.0)
       - exposure gain so the mean sRGB luma hits the target
       - normal XY scale factor (tames over-baked or boosts weak source normals),
         renormalised; green inverted (g' = 255 - g) because Poly Haven authors
         OpenGL (+Y up) maps while the library tile convention is T=+u, B=+v
         (rows), matching the procedural tiles' (-dh/du, -dh/dv, 1) normals.
       - grass (ambientCG Grass004, v0.6.0 lawn art): after tone calibration,
         green balance mean R = 0.86*G and B = 0.62*G (luma re-normalised to
         0.40), normal XY x2.2, periodic clover (420) + weed (160) specks in
         albedo / height / normal, and source roughness remapped to >= 0.75
         (0.75 + 0.25*r) so the lawn stays matte.
  4. Derive ORM:
       - roughness G  = source ``rough`` map resized to 512 (linear 0..1;
                        grass remapped >= 0.75 as above)
       - AO R         = cavity from the height field: periodic box-blur
                        (r = 8 px at 512) minus height, normalised by 0.22,
                        AO = 1 - 0.70 * clamp(cav, 0, 1), clamped to 0.35..1.0
                        (the source AO map is not used; derivation is uniform)
       - metal B = 0 (dielectric ground), A = 255
  5. Height (normal alpha) = source ``disp`` map resized to 512 and stretched
     p1..p99 to 0..1; A = round(255 * h) (0.5 = mid relief; metres =
     (A/255 - 0.5) * 2 * mat_height_amp_m(kind) in material_v4.blood).
  6. Detail tiles (1024 x 1024 normal + height alpha, world tile 32 m):
       - ``detail_ground.png``: 8 x 8 repeats (4 m per repeat) of a grass/soil
         blend — grass and soil 512 tiles resampled to 128 px cells, blended
         by a periodic 4-cell 3-octave value-noise mask (normals averaged and
         renormalised, heights averaged).
       - ``detail_rock.png``: 4 x 4 repeats (8 m per repeat) of the rock tile
         resampled to 256 px cells.
  7. Write ``SOURCES.md`` and ``NOTES.md`` (URLs, sha256, licence, derivation,
     output hashes/bytes/stats).

Usage:
  python3 scripts/gen_material_tiles.py                 # regenerate fixtures
  python3 scripts/gen_material_tiles.py --sheet out.png # + preview sheets
"""
import argparse
import hashlib
import json
import os
import urllib.request
import zipfile

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
TILE_N = 512
SRC_N = 1024
DETAIL_N = 1024
GROUND_REPEATS = 8
ROCK_REPEATS = 4

KINDS = ["grass", "dry", "soil", "scree", "rock", "gravel", "snow",
         "asphalt", "concrete", "dry_ground"]

# kind -> (target luma, target mean saturation, normal XY scale)
# v0.7.0: rock refreshed from rock_face_03 with the 0M calibration; new
# asphalt / concrete / dry_ground scanned sets (dry_ground's albedo is the
# 70/30 mix below, so its tuple is the base rocky_trail_02 calibration).
CALIB = {
    "grass":  (0.400, 0.420, 2.20),
    "dry":    (0.560, 0.330, 2.00),
    "soil":   (0.385, 0.280, 1.70),
    "scree":  (0.430, 0.210, 1.50),
    "rock":   (0.380, 0.160, 1.10),
    "gravel": (0.415, 0.170, 1.20),
    "snow":   (0.880, 0.040, 1.60),
    "asphalt":     (0.190, 0.100, 1.30),
    "concrete":    (0.560, 0.100, 1.40),
    "dry_ground":  (0.500, 0.200, 1.60),
}

# Tile edge length per kind (v0.7.0: asphalt 1024^2 = 1.28 px/cm at 8 m; every
# other kind stays 512^2).
TILE_N_BY_KIND = {"asphalt": 1024}

# Albedo high-pass micro-contrast gain applied after initial tone calibration
# (then re-calibrated): scanned aggregate needs the boost to survive mips.
HP_GAIN = {"rock": 0.40, "asphalt": 1.80, "concrete": 0.60}

# dry_ground mix: 70 % rocky_trail_02 (calibrated warm) + 30 % brown_mud_dry
# high-pass, then the warm push (R x1.10, B x0.92) to tile R-G ~ +20.4 DN.
DRY_GROUND_MIX = {"base_share": 0.70, "grain_share": 0.30, "grain_hp": 1.2,
                  "warm_r": 1.10, "warm_b": 0.92}

# Lawn tone v7 (0M calibration): tile mean R/G 1.00, B/G 0.62 before chroma,
# chroma scale x0.22 about luma, luma re-normalised to the input tile mean.
LAWN_V7_R_RATIO = 1.00
LAWN_V7_B_RATIO = 0.62
LAWN_V7_CHROMA = 0.22

# Lawn art constants (v0.6.0, Wave 12 spike 0T — ambientCG Grass004).
GRASS_TARGET_LUMA = 0.400
GRASS_TARGET_SAT = 0.420
GRASS_NORMAL_SCALE = 2.20
GRASS_R_RATIO = 0.86   # mean R = 0.86 * mean G
GRASS_B_RATIO = 0.62   # mean B = 0.62 * mean G
GRASS_SPECKS_SEED = 1206
GRASS_CLOVER_SPECKS = 420
GRASS_WEED_SPECKS = 160
GRASS_ROUGH_FLOOR = 0.75


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 16), b""):
            h.update(chunk)
    return h.hexdigest()


def fetch(url, dest, expected_sha):
    if os.path.exists(dest):
        if sha256(dest) == expected_sha:
            return
        os.remove(dest)
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    req = urllib.request.Request(url, headers={"User-Agent": "terrain-material-gen/1.0"})
    with urllib.request.urlopen(req, timeout=120) as r, open(dest, "wb") as f:
        f.write(r.read())
    got = sha256(dest)
    if got != expected_sha:
        os.remove(dest)
        raise RuntimeError(f"sha256 mismatch for {url}: got {got}, want {expected_sha}")


def prepare_source(entry, cache_root):
    """Fetch + verify a source into ``cache_root/<asset>/``; returns the dir."""
    asset = entry["asset"]
    src_dir = os.path.join(cache_root, asset)
    os.makedirs(src_dir, exist_ok=True)
    if entry.get("source") == "ambientcg":
        z = entry["zip"]
        zip_name = z["url"].split("/")[-1].split("=")[-1]
        zip_path = os.path.join(src_dir, zip_name)
        fetch(z["url"], zip_path, z["sha256"])
        with zipfile.ZipFile(zip_path) as zf:
            for short, f in entry["files"].items():
                dest = os.path.join(src_dir, f["member"])
                if not os.path.exists(dest) or sha256(dest) != f["sha256"]:
                    with zf.open(f["member"]) as r, open(dest, "wb") as w:
                        w.write(r.read())
                got = sha256(dest)
                if got != f["sha256"]:
                    raise RuntimeError(f"sha256 mismatch for {f['member']}: got {got}, want {f['sha256']}")
    else:
        for short, f in entry["files"].items():
            dest = os.path.join(src_dir, f["url"].split("/")[-1])
            fetch(f["url"], dest, f["sha256"])
    # composite entries (dry_ground) carry a second source under "grain"
    grain = entry.get("grain")
    if grain is not None:
        prepare_source(grain, cache_root)
    return src_dir


def source_file(entry, short):
    f = entry["files"][short]
    return f["member"] if "member" in f else f["url"].split("/")[-1]


def grain_dir(entry, cache_root):
    g = entry["grain"]
    return os.path.join(cache_root, g["asset"])


def _load_wrapped(img, n):
    """Resize a seamless 1024 source to n x n with wrap-around filtering."""
    im2 = Image.new(img.mode, (SRC_N * 2, SRC_N * 2))
    for ty in range(2):
        for tx in range(2):
            im2.paste(img, (tx * SRC_N, ty * SRC_N))
    big = im2.resize((2 * n, 2 * n), Image.LANCZOS)
    return big.crop((n // 2, n // 2, n // 2 + n, n // 2 + n))


def load_rgb(src_path, n=TILE_N):
    img = _load_wrapped(Image.open(src_path).convert("RGB"), n)
    return np.asarray(img, dtype=np.float32) / 255.0


def load_gray(src_path, n=TILE_N):
    img = _load_wrapped(Image.open(src_path).convert("L"), n)
    return np.asarray(img, dtype=np.float32) / 255.0


def box_blur_wrap(a, r):
    out = np.zeros_like(a, dtype=np.float32)
    for d in range(-r, r + 1):
        out += np.roll(a, d, axis=0)
    out /= (2 * r + 1)
    out2 = np.zeros_like(a, dtype=np.float32)
    for d in range(-r, r + 1):
        out2 += np.roll(out, d, axis=1)
    return out2 / (2 * r + 1)


def normalise_height(d):
    lo = float(np.percentile(d, 1.0))
    hi = float(np.percentile(d, 99.0))
    if hi - lo < 1e-6:
        hi = lo + 1e-6
    return np.clip((d - lo) / (hi - lo), 0.0, 1.0).astype(np.float32)


def cavity_ao(h):
    blur = box_blur_wrap(h, 8)
    cav = np.clip((blur - h) / 0.22, 0.0, 1.0)
    return np.clip(1.0 - 0.70 * cav, 0.35, 1.0).astype(np.float32)


def wrap_resize(arr, n):
    """Wrap-aware Lanczos resize of an n0 x n0 x C uint8 tile to n x n."""
    n0 = arr.shape[0]
    chans = []
    for c in range(arr.shape[2]):
        img = Image.fromarray(arr[..., c])
        tiled = Image.new(img.mode, (n0 * 3, n0 * 3))
        for ty in range(3):
            for tx in range(3):
                tiled.paste(img, (tx * n0, ty * n0))
        big = tiled.resize((3 * n, 3 * n), Image.LANCZOS)
        crop = big.crop((n, n, 2 * n, 2 * n))
        chans.append(np.asarray(crop))
    return np.stack(chans, axis=-1)


def luma_sat(rgb):
    luma = 0.299 * rgb[..., 0] + 0.587 * rgb[..., 1] + 0.114 * rgb[..., 2]
    mx = rgb.max(axis=2)
    mn = rgb.min(axis=2)
    sat = np.where(mx > 1e-6, (mx - mn) / np.maximum(mx, 1e-6), 0.0)
    return luma, sat


def calibrate_albedo(rgb, target_luma, target_sat):
    luma, sat = luma_sat(rgb)
    s0 = float(sat.mean())
    k = target_sat / max(s0, 1e-4)
    k = float(np.clip(k, 0.15, 3.0))
    rgb = luma[..., None] + (rgb - luma[..., None]) * k
    rgb = np.clip(rgb, 0.0, 1.0)
    luma, _ = luma_sat(rgb)
    gain = target_luma / max(float(luma.mean()), 1e-4)
    rgb = np.clip(rgb * gain, 0.0, 1.0)
    return rgb.astype(np.float32)


def green_balance(rgb):
    """Scale R and B so the spatial-mean channel ratios hit the lawn target."""
    m = rgb.mean((0, 1))
    g = max(float(m[1]), 1e-4)
    r = rgb[..., 0] * (GRASS_R_RATIO * g / max(float(m[0]), 1e-4))
    b = rgb[..., 2] * (GRASS_B_RATIO * g / max(float(m[2]), 1e-4))
    out = np.stack([r, rgb[..., 1], b], axis=-1)
    out = np.clip(out, 0.0, 1.0)
    lum, _ = luma_sat(out)
    gain = GRASS_TARGET_LUMA / max(float(lum.mean()), 1e-4)
    out = np.clip(out * gain, 0.0, 1.0)
    return out.astype(np.float32)


def add_specks(alb, h, nx, ny, seed):
    """Periodic clover (dark cool green) + weed (straw) specks on the 512 tile.

    Returns updated ``(alb, h, nx, ny, clover_count, weed_count)``. Specks are
    wrapped discs: clover adds a small height bump, weeds are nearly flat.
    """
    n = alb.shape[0]
    rng = np.random.RandomState(seed)
    mask_clover = np.zeros((n, n), dtype=np.float32)
    mask_weed = np.zeros((n, n), dtype=np.float32)
    yy, xx = np.mgrid[0:n, 0:n]
    for family, count, rmin, rmax, acc in [
            ("clover", GRASS_CLOVER_SPECKS, 1.2, 2.6, mask_clover),
            ("weed", GRASS_WEED_SPECKS, 1.2, 3.0, mask_weed)]:
        for _ in range(count):
            cx = rng.uniform(0, n)
            cy = rng.uniform(0, n)
            r = rng.uniform(rmin, rmax)
            dx = np.minimum(np.abs(xx - cx), n - np.abs(xx - cx))
            dy = np.minimum(np.abs(yy - cy), n - np.abs(yy - cy))
            d = np.sqrt(dx * dx + dy * dy)
            m = np.clip((r - d) / max(0.6 * r, 0.5), 0.0, 1.0)
            acc[:] = np.maximum(acc, m)
    clover_tint = np.array([0.70, 0.94, 0.70], dtype=np.float32)
    weed_tint = np.array([1.28, 1.20, 0.62], dtype=np.float32)
    alb = alb * (1 - 0.85 * mask_clover[..., None]) + \
        (alb * clover_tint[None, None, :]) * (0.85 * mask_clover[..., None])
    alb = alb * (1 - 0.60 * mask_weed[..., None]) + \
        (alb * weed_tint[None, None, :]) * (0.60 * mask_weed[..., None])
    alb = np.clip(alb, 0.0, 1.0)
    bump = 0.06 * mask_clover + 0.025 * mask_weed
    h = np.clip(h + bump, 0.0, 1.0)
    dhx = np.roll(bump, -1, axis=1) - np.roll(bump, 1, axis=1)
    dhy = np.roll(bump, -1, axis=0) - np.roll(bump, 1, axis=0)
    nx = nx - dhx * 4.0
    ny = ny - dhy * 4.0
    ln = np.sqrt(nx * nx + ny * ny + 1.0)
    nx = nx / ln
    ny = ny / ln
    return alb, h, nx, ny, int(GRASS_CLOVER_SPECKS), int(GRASS_WEED_SPECKS)


def high_pass(rgb, gain):
    """Unsharp high-pass around a 2 px Gaussian luma blur (spike 0M)."""
    from PIL import ImageFilter
    luma = 0.299 * rgb[..., 0] + 0.587 * rgb[..., 1] + 0.114 * rgb[..., 2]
    blur = np.asarray(
        Image.fromarray(np.clip(luma * 255.0, 0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(2)),
        dtype=np.float32) / 255.0
    return np.clip(rgb + (rgb - blur[..., None]) * gain, 0.0, 1.0).astype(np.float32)


def calibrate_warm(rgb, target_luma, target_sat):
    """Chroma/saturation calibration + dry-biome warm balance R > G > B."""
    luma, sat = luma_sat(rgb)
    k = float(np.clip(target_sat / max(float(sat.mean()), 1e-4), 0.15, 3.0))
    rgb = np.clip(luma[..., None] + (rgb - luma[..., None]) * k, 0.0, 1.0)
    m = rgb.mean((0, 1))
    gain = np.array([1.0, m[0] / max(float(m[1]), 1e-4) * 0.98, m[0] / max(float(m[2]), 1e-4) * 0.86], dtype=np.float32)
    rgb = np.clip(rgb * gain, 0.0, 1.0)
    lum, _ = luma_sat(rgb)
    rgb = np.clip(rgb * (target_luma / max(float(lum.mean()), 1e-4)), 0.0, 1.0)
    return rgb.astype(np.float32)


def lawn_tone_v7_tile(albedo_u8):
    """Apply the v0.7.0 lawn tone to a quantised 512² RGB tile (spike 0M).

    Green balance mean R = 1.00·G and B = 0.62·G, then chroma x0.22 about
    luma, luma re-normalised to the input tile's mean luma. Mirrors the
    library's pure `lawn_tone_v7` constants; matches the 0M sweep byte-exactly.
    """
    rgb = albedo_u8.astype(np.float32)
    m = rgb.mean((0, 1))
    luma = 0.299 * rgb[..., 0] + 0.587 * rgb[..., 1] + 0.114 * rgb[..., 2]
    out = rgb.copy()
    g = max(float(m[1]), 1e-4)
    out[..., 0] *= (g * LAWN_V7_R_RATIO) / max(float(m[0]), 1e-4)
    out[..., 2] *= (g * LAWN_V7_B_RATIO) / max(float(m[2]), 1e-4)
    l2 = 0.299 * out[..., 0] + 0.587 * out[..., 1] + 0.114 * out[..., 2]
    out = l2[..., None] + (out - l2[..., None]) * LAWN_V7_CHROMA
    l3 = 0.299 * out[..., 0] + 0.587 * out[..., 1] + 0.114 * out[..., 2]
    out *= float(luma.mean()) / max(float(l3.mean()), 1e-4)
    return np.clip(out, 0.0, 255.0).astype(np.uint8)


def derive_maps(src_dir, entry, kind, cache_root=None):
    files = entry["files"]
    n = TILE_N_BY_KIND.get(kind, TILE_N)
    target_luma, target_sat, nscale = CALIB[kind]
    if kind == "dry_ground":
        base = load_rgb(os.path.join(src_dir, source_file(entry, "diff")), n)
        grain_entry = entry["grain"]
        gdir = os.path.join(cache_root, grain_entry["asset"]) if cache_root is not None else src_dir
        grain = load_rgb(os.path.join(gdir, source_file(grain_entry, "diff")), n)
        share = DRY_GROUND_MIX
        alb = calibrate_warm(base, target_luma, target_sat)
        grain = high_pass(grain, share["grain_hp"])
        alb = np.clip(share["base_share"] * alb + share["grain_share"] * grain, 0.0, 1.0)
        m = alb.mean((0, 1))
        alb[..., 0] *= (m[1] + 8.0 / 255.0) / max(float(m[0]), 1e-4)
        alb[..., 2] *= 0.94
        alb = np.clip(alb, 0.0, 1.0)
        alb[..., 0] *= share["warm_r"]
        alb[..., 2] *= share["warm_b"]
        alb = np.clip(alb, 0.0, 1.0).astype(np.float32)
        nor = load_rgb(os.path.join(src_dir, source_file(entry, "nor_gl")), n)
        rough = load_gray(os.path.join(src_dir, source_file(entry, "rough")), n)
        disp = load_gray(os.path.join(src_dir, source_file(entry, "disp")), n)
        h = normalise_height(disp)
    else:
        diff = load_rgb(os.path.join(src_dir, source_file(entry, "diff")), n)
        nor = load_rgb(os.path.join(src_dir, source_file(entry, "nor_gl")), n)
        rough = load_gray(os.path.join(src_dir, source_file(entry, "rough")), n)
        disp = load_gray(os.path.join(src_dir, source_file(entry, "disp")), n)
        alb = calibrate_albedo(diff, target_luma, target_sat)
        if kind == "grass":
            alb = green_balance(alb)
        hp_gain = HP_GAIN.get(kind, 0.0)
        if hp_gain > 0.0:
            alb = calibrate_albedo(high_pass(alb, hp_gain), target_luma, target_sat)
        h = normalise_height(disp)

    # normal: decode, scale XY, renormalise, GL +Y -> library v-down (negate y)
    nx = nor[..., 0] * 2.0 - 1.0
    ny = -(nor[..., 1] * 2.0 - 1.0)
    nz = nor[..., 2] * 2.0 - 1.0
    nx = nx * nscale
    ny = ny * nscale
    nz = np.maximum(nz, 0.05)
    ln = np.sqrt(nx * nx + ny * ny + nz * nz) + 1e-8
    nx /= ln
    ny /= ln
    nz /= ln
    # repair degenerate source normals (near-black pixels in the source map)
    bad = (nor[..., 2] < 0.16) | ((nor[..., 0] * 2.0 - 1.0) ** 2 + (nor[..., 1] * 2.0 - 1.0) ** 2 + (nor[..., 2] * 2.0 - 1.0) ** 2 < 0.04)
    if bad.any():
        nx = np.where(bad, 0.0, nx)
        ny = np.where(bad, 0.0, ny)
        nz = np.where(bad, 1.0, nz)
    repaired = int(bad.sum())

    rough_g = rough
    speck_stats = None
    if kind == "grass":
        alb, h, nx, ny, nc, nw = add_specks(alb, h, nx, ny, GRASS_SPECKS_SEED)
        rough_g = np.clip(GRASS_ROUGH_FLOOR + (1.0 - GRASS_ROUGH_FLOOR) * rough, 0.0, 1.0)
        speck_stats = (nc, nw)

    albedo = np.zeros((n, n, 4), dtype=np.uint8)
    if kind == "grass":
        # v0.6.0 quantisation first, then lawn tone v7 on the quantised tile
        # (the 0M sweep acted on the shipped 8-bit tile).
        pre = np.clip(alb * 255.0 + 0.5, 0, 255).astype(np.uint8)
        albedo[..., :3] = lawn_tone_v7_tile(pre)
    else:
        albedo[..., :3] = np.clip(alb * 255.0 + 0.5, 0, 255).astype(np.uint8)
    albedo[..., 3] = 255
    normal = np.zeros((n, n, 4), dtype=np.uint8)
    normal[..., 0] = np.clip((nx * 0.5 + 0.5) * 255.0 + 0.5, 0, 255).astype(np.uint8)
    normal[..., 1] = np.clip((ny * 0.5 + 0.5) * 255.0 + 0.5, 0, 255).astype(np.uint8)
    normal[..., 2] = np.clip((nz * 0.5 + 0.5) * 255.0 + 0.5, 0, 255).astype(np.uint8)
    normal[..., 3] = np.clip(h * 255.0 + 0.5, 0, 255).astype(np.uint8)
    ao = cavity_ao(h)
    orm = np.zeros((n, n, 4), dtype=np.uint8)
    orm[..., 0] = np.clip(ao * 255.0 + 0.5, 0, 255).astype(np.uint8)
    orm[..., 1] = np.clip(rough_g * 255.0 + 0.5, 0, 255).astype(np.uint8)
    orm[..., 2] = 0
    orm[..., 3] = 255
    return {"albedo": albedo, "normal": normal, "orm": orm, "h": h, "rough": rough_g,
            "ao": ao, "repaired": repaired, "specks": speck_stats, "n": n}


def periodic_value_noise(seed, n, cells, octaves):
    rng = np.random.RandomState(seed)
    total = np.zeros((n, n), dtype=np.float32)
    amp = 1.0
    norm = 0.0
    c = cells
    for _ in range(octaves):
        lattice = rng.rand(c + 1, c + 1).astype(np.float32)
        lattice[-1, :] = lattice[0, :]
        lattice[:, -1] = lattice[:, 0]
        ys = np.linspace(0, c, n, endpoint=False, dtype=np.float32)
        xs = np.linspace(0, c, n, endpoint=False, dtype=np.float32)
        yi = np.floor(ys).astype(int)
        xi = np.floor(xs).astype(int)
        ty = ys - yi
        tx = xs - xi
        ty = ty * ty * ty * (ty * (ty * 6 - 15) + 10)
        tx = tx * tx * tx * (tx * (tx * 6 - 15) + 10)
        a = lattice[np.ix_(yi, xi)]
        b = lattice[np.ix_(yi, xi + 1)]
        c2 = lattice[np.ix_(yi + 1, xi)]
        d = lattice[np.ix_(yi + 1, xi + 1)]
        top = a + (b - a) * tx[None, :]
        bot = c2 + (d - c2) * tx[None, :]
        total += (top + (bot - top) * ty[:, None]) * amp
        norm += amp
        amp *= 0.5
        c *= 2
    return total / norm


def tile_cells(normal_u8, h, repeats):
    """Resample a 512 tile to a DETAIL_N grid of repeats x repeats cells.
    Returns float [DETAIL_N, DETAIL_N, 4] with RGB normal 0..1 and A height 0..1.
    Normal RGB and the height alpha are resized separately (resizing an RGBA
    image premultiplies by the height alpha, which would corrupt normals in
    low-height pixels) and wrap-continuously (3x3 tile -> Lanczos -> centre)."""
    cell = DETAIL_N // repeats
    assert cell * repeats == DETAIL_N
    rgb = wrap_resize(normal_u8[..., :3], cell).astype(np.float32) / 255.0
    hh = wrap_resize(np.clip(h * 255.0 + 0.5, 0, 255).astype(np.uint8)[..., None], cell).astype(np.float32)[..., 0] / 255.0
    out = np.zeros((cell, cell, 4), dtype=np.float32)
    out[..., :3] = rgb
    out[..., 3] = hh
    return np.tile(out, (repeats, repeats, 1))


def build_detail_tiles(derived):
    out = {}
    mg = tile_cells(derived["grass"]["normal"], derived["grass"]["h"], GROUND_REPEATS)
    ms = tile_cells(derived["soil"]["normal"], derived["soil"]["h"], GROUND_REPEATS)
    mask = periodic_value_noise(1401, DETAIL_N, 4, 3)
    mask = np.clip((mask - 0.42) / 0.16, 0.0, 1.0)
    mask = mask * mask * (3.0 - 2.0 * mask)
    ng = mg[..., :3] * 2.0 - 1.0
    ns = ms[..., :3] * 2.0 - 1.0
    nb = ng * (1.0 - mask[..., None]) + ns * mask[..., None]
    nb[..., 2] = np.maximum(nb[..., 2], 0.05)
    nb /= np.linalg.norm(nb, axis=2, keepdims=True) + 1e-8
    hb = mg[..., 3] * (1.0 - mask) + ms[..., 3] * mask
    ground = np.zeros((DETAIL_N, DETAIL_N, 4), dtype=np.uint8)
    ground[..., :3] = np.clip((nb * 0.5 + 0.5) * 255.0 + 0.5, 0, 255).astype(np.uint8)
    ground[..., 3] = np.clip(hb * 255.0 + 0.5, 0, 255).astype(np.uint8)
    out["detail_ground"] = ground

    mr = tile_cells(derived["rock"]["normal"], derived["rock"]["h"], ROCK_REPEATS)
    rock = np.zeros((DETAIL_N, DETAIL_N, 4), dtype=np.uint8)
    rock[..., :3] = np.clip(mr[..., :3] * 255.0 + 0.5, 0, 255).astype(np.uint8)
    rock[..., 3] = np.clip(mr[..., 3] * 255.0 + 0.5, 0, 255).astype(np.uint8)
    out["detail_rock"] = rock
    return out


def save_png(arr, path, optimize=True):
    if optimize:
        Image.fromarray(arr).save(path, format="PNG", optimize=True)
    else:
        Image.fromarray(arr).save(path)
    return os.path.getsize(path)


def stats(arr):
    rgb = arr[..., :3].astype(np.float32) / 255.0
    luma, sat = luma_sat(rgb)

    def seam(a):
        sh = np.abs(a[:, 0] - a[:, -1]).mean()
        ih = np.abs(a[:, 1] - a[:, 0]).mean()
        sv = np.abs(a[0, :] - a[-1, :]).mean()
        iv = np.abs(a[1, :] - a[0, :]).mean()
        return float(max(sh / max(ih, 1e-6), sv / max(iv, 1e-6)))

    return {
        "luma_mean": float(luma.mean()), "luma_std": float(luma.std()),
        "sat_mean": float(sat.mean()), "seam": seam(luma),
    }


def write_sheet(derived, detail_tiles, path):
    order = ["grass", "dry", "soil", "scree", "rock", "gravel", "snow"]
    cell = 256
    sheet = Image.new("RGB", (len(order) * cell, 3 * cell), (16, 16, 16))
    for i, kind in enumerate(order):
        d = derived[kind]
        alb = np.tile(d["albedo"][..., :3], (2, 2, 1))[:TILE_N, :TILE_N]
        nrm = np.tile(d["normal"][..., :3], (2, 2, 1))[:TILE_N, :TILE_N]
        orm = np.tile(d["orm"], (2, 2, 1))[:TILE_N, :TILE_N, :3]
        sheet.paste(Image.fromarray(alb).resize((cell, cell), Image.LANCZOS), (i * cell, 0))
        sheet.paste(Image.fromarray(nrm).resize((cell, cell), Image.LANCZOS), (i * cell, cell))
        sheet.paste(Image.fromarray(orm).resize((cell, cell), Image.LANCZOS), (i * cell, 2 * cell))
    sheet.save(path)
    # detail sheet: 1:1 crops (512 of 1024) of normal RGB and height alpha, 2 rows
    dsheet = Image.new("RGB", (4 * 512, 2 * 512), (16, 16, 16))
    for j, name in enumerate(["detail_ground", "detail_rock"]):
        arr = detail_tiles[name][:512, :512]
        n = Image.fromarray(arr[..., :3])
        hgt = Image.fromarray(arr[..., 3]).convert("RGB")
        dsheet.paste(n, (0, j * 512))
        dsheet.paste(hgt, (512, j * 512))
        arr2 = detail_tiles[name][512:1024, 512:1024]
        dsheet.paste(Image.fromarray(arr2[..., :3]), (1024, j * 512))
        dsheet.paste(Image.fromarray(arr2[..., 3]).convert("RGB"), (1536, j * 512))
    dsheet.save(path.replace(".png", "_detail.png"))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cache", default=os.path.expanduser("~/.hermes/cache/materials-src"))
    ap.add_argument("--out", default=os.path.join(REPO, "tests", "fixtures", "materials"))
    ap.add_argument("--sheet", default=None)
    args = ap.parse_args()

    manifest = json.load(open(os.path.join(HERE, "material_sources.json")))
    kinds = manifest["kinds"]
    os.makedirs(args.out, exist_ok=True)
    derived = {}
    lines = []
    lines.append("# Material tile sources — terrain v0.7.0 — CC0\n")
    lines.append("All ten material tiles (asphalt 1024²; the other nine 512²) and both 1024² detail tiles under this")
    lines.append("directory are derived from CC0 sources: Poly Haven scanned PBR sets + ambientCG `Grass004`")
    lines.append("(procedural PBR lawn tile) — **CC0 1.0 Universal** (public domain).")
    lines.append("No attribution is required; credit is given here for provenance.\n")
    lines.append("Generated by `scripts/gen_material_tiles.py` from `scripts/material_sources.json`")
    lines.append("(URL + pinned sha256 per map). Downloads are cached; tests never use the network.\n")
    for kind in KINDS:
        entry = kinds[kind]
        src_dir = prepare_source(entry, args.cache)
        d = derive_maps(src_dir, entry, kind, args.cache)
        derived[kind] = d
        # Grass tiles are written with Pillow's default encoder so the
        # committed bytes match the pinned Wave 12 spike 0T tile sha256
        # (`1d3a39075e16f26a…` albedo, `51a09d4c8660c1c7…` normal); pixels are
        # identical to an optimize=True save.
        opt = not (kind == "grass" or kind == "asphalt")
        b_a = save_png(d["albedo"], os.path.join(args.out, f"mat_{kind}_albedo.png"), opt)
        b_n = save_png(d["normal"], os.path.join(args.out, f"mat_{kind}_normal.png"), opt)
        b_o = save_png(d["orm"], os.path.join(args.out, f"mat_{kind}_orm.png"), opt)
        st = stats(d["albedo"])
        if entry.get("source") == "ambientcg":
            lines.append(f"\n## {kind} — `{entry['asset']}` (ambientCG, CC0)\n")
            lines.append(f"- Source page: {entry['page']}  Licence: CC0 1.0 (ambientCG licence https://docs.ambientcg.com/license/)")
            lines.append(f"- Archive: {entry['zip']['url']}  sha256 `{entry['zip']['sha256']}` ({entry['zip']['bytes']} B)")
            for short, f in entry["files"].items():
                lines.append(f"- `{short}` (`{f['member']}`): sha256 `{f['sha256']}` ({f['bytes']} B)")
        else:
            lines.append(f"\n## {kind} — `{entry['asset']}` (Poly Haven, CC0)\n")
            lines.append(f"- Source page: {entry['page']}  Licence: CC0 1.0")
            for short, f in entry["files"].items():
                lines.append(f"- `{short}`: {f['url']}  sha256 `{f['sha256']}` ({f['bytes']} B)")
            grain = entry.get("grain")
            if grain is not None:
                lines.append(f"- Grain source: `{grain['asset']}` ({grain['source']}, {grain['licence']}) — {grain['page']}")
                for short, f in grain["files"].items():
                    lines.append(f"  - `{short}`: {f['url']}  sha256 `{f['sha256']}` ({f['bytes']} B)")
                lines.append(f"- Mix: {DRY_GROUND_MIX['base_share']:.2f} base + {DRY_GROUND_MIX['grain_share']:.2f} grain high-pass x{DRY_GROUND_MIX['grain_hp']},"
                             f" warm R x{DRY_GROUND_MIX['warm_r']:.2f} / B x{DRY_GROUND_MIX['warm_b']:.2f}; tile R-G target +20.4 DN")
        cal = CALIB[kind]
        lines.append(f"- Calibration: target luma {cal[0]:.3f}, target saturation {cal[1]:.3f}, normal XY scale {cal[2]:.2f},"
                     f" albedo high-pass gain {HP_GAIN.get(kind, 0.0):.2f}, tile {d['n']}²")
        if kind == "grass":
            lines.append(f"- Lawn calibration: green balance mean R = {GRASS_R_RATIO:.2f}·G, B = {GRASS_B_RATIO:.2f}·G"
                         f" (luma re-normalised {GRASS_TARGET_LUMA:.2f}), {GRASS_CLOVER_SPECKS} clover + {GRASS_WEED_SPECKS} weed"
                         f" periodic specks (seed {GRASS_SPECKS_SEED}), roughness remapped >= {GRASS_ROUGH_FLOOR:.2f}"
                         f" ({GRASS_ROUGH_FLOOR:.2f} + {1.0 - GRASS_ROUGH_FLOOR:.2f}·rough).")
            lines.append(f"- Lawn tone v7: mean R/G {LAWN_V7_R_RATIO:.2f}, B/G {LAWN_V7_B_RATIO:.2f} before chroma,"
                         f" chroma x{LAWN_V7_CHROMA:.2f} about luma, luma re-normalised (0M calibration).")
        lines.append(f"- Normal sanitisation: {d['repaired']} degenerate source-normal pixels replaced by neutral (0,0,1).")
        lines.append(f"- Outputs: `mat_{kind}_albedo.png` ({b_a} B), `mat_{kind}_normal.png` ({b_n} B), "
                     f"`mat_{kind}_orm.png` ({b_o} B); luma mean {st['luma_mean']:.3f}, std {st['luma_std']:.3f}, "
                     f"sat mean {st['sat_mean']:.3f}, seam ratio {st['seam']:.2f}")
        print(kind, entry["asset"], f"n={d['n']}", f"albedo={b_a} normal={b_n} orm={b_o}",
              f"luma={st['luma_mean']:.3f} std={st['luma_std']:.3f} sat={st['sat_mean']:.3f} seam={st['seam']:.2f}")

    detail = build_detail_tiles(derived)
    lines.append("\n## Detail tiles (1024², normal RGB + height alpha, world tile 32 m)\n")
    for name, arr in detail.items():
        p = os.path.join(args.out, name + ".png")
        b = save_png(arr, p)
        h = sha256(p)
        hh = arr[..., 3].astype(np.float32) / 255.0
        lines.append(f"- `{name}.png` ({b} B, sha256 `{h}`): height alpha mean {hh.mean():.3f}, std {hh.std():.3f}")
        print(name, f"bytes={b}", f"sha256={h}")
    lines.append("\n## Derivation\n")
    lines.append("- Albedo: source diffuse (1024², 2×2 tiled wrap-resize to 512² Lanczos), RGBA (A=255).")
    lines.append("- Tone calibration: chroma scaled about luma to the target mean saturation (clamped 0.15..3.0),")
    lines.append("  then exposure gain to the target mean sRGB luma (targets in the per-kind table above).")
    lines.append("- Grass (ambientCG Grass004): after tone calibration, mean R/B are scaled to 0.86·G / 0.62·G with luma")
    lines.append("  re-normalised to 0.40; 420 clover (dark cool green, +0.06 height bump) and 160 weed (straw, +0.025 bump)")
    lines.append("  periodic disc specks (seed 1206) are stamped into albedo / height / normal; ORM G = 0.75 + 0.25·rough.")
    lines.append("- Height (normal alpha): source displacement -> 512² wrap-resize, p1..p99 stretched to 0..1, A = round(255·h).")
    lines.append("- Normal RGB: source nor_gl -> 512² wrap-resize; XY scaled by the per-kind factor and renormalised;")
    lines.append("  green inverted (g' = 255 − g) because the source maps are OpenGL (+Y up) and the library")
    lines.append("  tile convention is T=+u, B=+v (rows).")
    lines.append("- Roughness G: source rough -> 512² wrap-resize, linear 0..1 (grass remapped >= 0.75).")
    lines.append("- AO R: cavity from the height field — periodic box blur r=8 px (at 512) minus height, /0.22,")
    lines.append("  AO = clamp(1 − 0.70·clamp(cav,0,1), 0.35, 1.0). The source AO map is not used.")
    lines.append("- Metal B = 0, alpha 255.")
    lines.append("- `detail_ground.png`: 8×8 repeats (4 m/repeat) of grass + soil 512 tiles resampled to 128 px cells,")
    lines.append("  blended by a periodic 4-cell 3-octave value-noise mask (seed 1401), normals averaged + renormalised.")
    lines.append("- `detail_rock.png`: 4×4 repeats (8 m/repeat) of the rock 512 tile resampled to 256 px cells.")
    open(os.path.join(args.out, "SOURCES.md"), "w").write("\n".join(lines) + "\n")
    open(os.path.join(args.out, "NOTES.md"), "w").write("\n".join(lines) + "\n")
    if args.sheet:
        write_sheet(derived, detail, args.sheet)
        print("sheet", args.sheet)


if __name__ == "__main__":
    main()
