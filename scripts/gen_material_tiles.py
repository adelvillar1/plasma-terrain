#!/usr/bin/env python3
"""Generate terrain v0.4.0 material tiles and detail tiles from CC0 scanned sources.

Dev-only script (Pillow + numpy); tests never touch the network and never run
this script — they read the committed PNGs under ``tests/fixtures/materials/``.

Pipeline (per material kind in ``scripts/material_sources.json``):

  1. Download the 1K-JPG maps from Poly Haven (CC0 1.0), verify the pinned
     sha256 and cache them (``--cache``, default ``~/.hermes/cache/materials-src``).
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
  4. Derive ORM:
       - roughness G  = source ``rough`` map resized to 512 (linear 0..1)
       - AO R         = cavity from the height field: periodic box-blur
                        (r = 6 px at 512) minus height, normalised by 0.35,
                        AO = 1 - 0.55 * clamp(cav, 0, 1), clamped to 0.45..1.0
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

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
TILE_N = 512
SRC_N = 1024
DETAIL_N = 1024
GROUND_REPEATS = 8
ROCK_REPEATS = 4

# kind -> (target luma, target mean saturation, normal XY scale)
CALIB = {
    "grass":  (0.430, 0.300, 2.10),
    "dry":    (0.560, 0.330, 2.00),
    "soil":   (0.385, 0.280, 1.70),
    "scree":  (0.430, 0.210, 1.50),
    "rock":   (0.400, 0.200, 0.80),
    "gravel": (0.415, 0.170, 1.20),
    "snow":   (0.880, 0.040, 1.60),
}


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
    with urllib.request.urlopen(req, timeout=60) as r, open(dest, "wb") as f:
        f.write(r.read())
    got = sha256(dest)
    if got != expected_sha:
        os.remove(dest)
        raise RuntimeError(f"sha256 mismatch for {url}: got {got}, want {expected_sha}")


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


def derive_maps(src_dir, entry, kind):
    files = entry["files"]
    diff = load_rgb(os.path.join(src_dir, files["diff"]["url"].split("/")[-1]))
    nor = load_rgb(os.path.join(src_dir, files["nor_gl"]["url"].split("/")[-1]))
    rough = load_gray(os.path.join(src_dir, files["rough"]["url"].split("/")[-1]))
    disp = load_gray(os.path.join(src_dir, files["disp"]["url"].split("/")[-1]))
    target_luma, target_sat, nscale = CALIB[kind]
    alb = calibrate_albedo(diff, target_luma, target_sat)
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

    albedo = np.zeros((TILE_N, TILE_N, 4), dtype=np.uint8)
    albedo[..., :3] = np.clip(alb * 255.0 + 0.5, 0, 255).astype(np.uint8)
    albedo[..., 3] = 255
    normal = np.zeros((TILE_N, TILE_N, 4), dtype=np.uint8)
    normal[..., 0] = np.clip((nx * 0.5 + 0.5) * 255.0 + 0.5, 0, 255).astype(np.uint8)
    normal[..., 1] = np.clip((ny * 0.5 + 0.5) * 255.0 + 0.5, 0, 255).astype(np.uint8)
    normal[..., 2] = np.clip((nz * 0.5 + 0.5) * 255.0 + 0.5, 0, 255).astype(np.uint8)
    normal[..., 3] = np.clip(h * 255.0 + 0.5, 0, 255).astype(np.uint8)
    ao = cavity_ao(h)
    orm = np.zeros((TILE_N, TILE_N, 4), dtype=np.uint8)
    orm[..., 0] = np.clip(ao * 255.0 + 0.5, 0, 255).astype(np.uint8)
    orm[..., 1] = np.clip(rough * 255.0 + 0.5, 0, 255).astype(np.uint8)
    orm[..., 2] = 0
    orm[..., 3] = 255
    return {"albedo": albedo, "normal": normal, "orm": orm, "h": h, "rough": rough, "ao": ao, "repaired": repaired}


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


def save_png(arr, path):
    Image.fromarray(arr).save(path, format="PNG", optimize=True)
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
        # second crop from the 2nd quadrant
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
    lines.append("# Material tile sources — terrain v0.4.0 — CC0\n")
    lines.append("All seven 512² material tiles and both 1024² detail tiles under this directory are")
    lines.append("derived from Poly Haven scanned PBR textures, **CC0 1.0 Universal** (public domain).")
    lines.append("No attribution is required; credit is given here for provenance.\n")
    lines.append("Generated by `scripts/gen_material_tiles.py` from `scripts/material_sources.json`")
    lines.append("(URL + pinned sha256 per map). Downloads are cached; tests never use the network.\n")
    for kind in ["grass", "dry", "soil", "scree", "rock", "gravel", "snow"]:
        entry = kinds[kind]
        src_dir = os.path.join(args.cache, entry["asset"])
        for short, f in entry["files"].items():
            dest = os.path.join(src_dir, f["url"].split("/")[-1])
            fetch(f["url"], dest, f["sha256"])
        d = derive_maps(src_dir, entry, kind)
        derived[kind] = d
        b_a = save_png(d["albedo"], os.path.join(args.out, f"mat_{kind}_albedo.png"))
        b_n = save_png(d["normal"], os.path.join(args.out, f"mat_{kind}_normal.png"))
        b_o = save_png(d["orm"], os.path.join(args.out, f"mat_{kind}_orm.png"))
        st = stats(d["albedo"])
        lines.append(f"\n## {kind} — `{entry['asset']}` (Poly Haven, CC0)\n")
        lines.append(f"- Source page: {entry['page']}  Licence: CC0 1.0")
        for short, f in entry["files"].items():
            lines.append(f"- `{short}`: {f['url']}  sha256 `{f['sha256']}` ({f['bytes']} B)")
        cal = CALIB[kind]
        lines.append(f"- Calibration: target luma {cal[0]:.3f}, target saturation {cal[1]:.3f}, normal XY scale {cal[2]:.2f}")
        lines.append(f"- Normal sanitisation: {d['repaired']} degenerate source-normal pixels replaced by neutral (0,0,1).")
        lines.append(f"- Outputs: `mat_{kind}_albedo.png` ({b_a} B), `mat_{kind}_normal.png` ({b_n} B), "
                     f"`mat_{kind}_orm.png` ({b_o} B); luma mean {st['luma_mean']:.3f}, std {st['luma_std']:.3f}, "
                     f"sat mean {st['sat_mean']:.3f}, seam ratio {st['seam']:.2f}")
        print(kind, entry["asset"], f"albedo={b_a} normal={b_n} orm={b_o}",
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
    lines.append("- Height (normal alpha): source displacement -> 512² wrap-resize, p1..p99 stretched to 0..1, A = round(255·h).")
    lines.append("- Normal RGB: source nor_gl -> 512² wrap-resize; XY scaled by the per-kind factor and renormalised;")
    lines.append("  green inverted (g' = 255 − g) because Poly Haven authors OpenGL (+Y up) maps and the library")
    lines.append("  tile convention is T=+u, B=+v (rows).")
    lines.append("- Roughness G: source rough -> 512² wrap-resize, linear 0..1.")
    lines.append("- AO R: cavity from the height field — periodic box blur r=8 px (at 512) minus height, /0.22,")
    lines.append("  AO = clamp(1 − 0.70·clamp(cav,0,1), 0.35, 1.0). The Poly Haven AO map is not used.")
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
