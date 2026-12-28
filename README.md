# terrain

Use when you need deterministic terrain as data for a 3D app: heightfields
from a **real DEM grid in absolute metres** (`DemGrid` →
`heightfield_from_dem_grid`, with `base_elevation`/`relief_m` and optional
≤1 m micro-detail) or the seeded procedural fallback (fBm/ridged heightfields
with analytic height/slope/normal queries), crack-free polar-ring chunked LOD
meshes (5 rings, 105,376 tris), **material v4** per-chunk baking from 7
tileable CC0 PBR materials (grass / dry grass / soil / scree / rock / gravel /
snow; bake-time splat with slope / altitude / curvature / flow masks,
triplanar cliffs, DEM cavity AO, macro/meso/micro variation and ORM maps),
2 × 1024² **detail normal+height tiles** (gpu3d v0.14 slot 9 normal mode +
parallax alpha, 32 m world tile) plus the legacy 512² luma detail overlay,
draped road ribbons with marking helpers, **kerb / sidewalk ribbons + polyline
offset** for road edges, and placement/density helpers including a
**vegetation `DensityGrid`** (`density_from_cells` max-per-cell rule,
`class_at`, `species_weights_at`, `tree_density_grid`). Pure L1 library; no
GPU, I/O, services or failures.

Status: **v0.4.0** (Blood 0.0.19, macOS arm64; Wave 11 Phase 4b). Pure
library: no `needs`, no failures, no I/O. Dependencies `geom` and `png`
(`Dep { name: "geom" }`, `Dep { name: "png" }`; `png` is only used for
`png.Image` return types — callers call `png.encode`). No app/sky vocabulary,
no `dem` dependency (plain f32 grid input).

## Contract

Everything lives in `namespace terrain` across `src/terrain.blood` (noise +
heightfield + queries), `src/dem_grid.blood` (DEM-grid heightfield path),
`src/mesh.blood` (polar ring LOD meshes + texture budget),
`src/material.blood` (v0.1–v0.3 procedural splat + baked chunk textures + ORM
+ legacy detail overlay), `src/material_v4.blood` (v0.4 material tiles, splat
v4, triplanar/cavity/macro bake, detail normal+height tiles),
`src/roads.blood` (draped roads + markings + road distance + kerb/sidewalk
ribbons + polyline offset) and `src/placement.blood` (point rules, density
maps, building pads, vegetation DensityGrid). World units are metres, +Y up;
X/Z are the ground plane. All outputs are deterministic for the given
params/seed/arguments; fixtures pin the outputs (`tests/fixtures/NOTES.md`).

### Noise and math helpers (`src/terrain.blood`)

- `hash_u64(a: u64, b: u64, c: u64) -> u64` — splitmix-style 64-bit mixer.
- `seed_stream(seed: u64, stream: u64) -> u64` — derive an independent stream
  seed from a base seed and stream id.
- `hash2i(ix: i64, iz: i64, seed: u64) -> f64` — integer-lattice hash in `[0,1)`.
- `noise2(seed: u64, x: f64, z: f64) -> f64` — value noise in `[0,1]`.
- `fbm2(seed: u64, x: f64, z: f64, octaves: u64) -> f64` — 2-octave-doubling
  fractal value noise in `[0,1]` (`octaves` clamped to `>= 1`).
- `ridged2(seed: u64, x: f64, z: f64, octaves: u64) -> f64` — ridged
  multifractal in `[0,1]` (sharp crests, for hills/ridges).
- `clamp_f64(x: f64, lo: f64, hi: f64) -> f64`,
  `smoothstep(edge0: f64, edge1: f64, x: f64) -> f64` — standard helpers
  (`smoothstep` returns 1 when `edge0 >= edge1`).

### Height parameters and heightfield

`pub struct HeightParams` (all fields public, `@derive(Copy)`):

| Field | Default | Meaning |
| --- | --- | --- |
| `seed` | `7` | seeds all noise streams |
| `base_freq` | `0.00080` | base fBm frequency (1/m, wavelength ~1250 m) |
| `octaves` | `5` | fBm / ridged octave count |
| `amplitude_m` | `168.0` | base relief amplitude in metres |
| `ridge_mix` | `0.62` | 0 = rolling fBm, 1 = fully ridged |
| `terrace_steps` | `14` | terrace count (0 disables) |
| `terrace_mix` | `0.22` | terrace blend 0..1 |
| `erosion_passes` | `3` | grid thermal-erosion passes (0 disables) |
| `talus_slope` | `0.56` | thermal talus slope (height drop per metre) |
| `warp_m` | `200.0` | low-frequency domain warp amplitude in metres |
| `detail_m` | `16.0` | high-frequency rolling detail amplitude |

- `HeightParams.default() -> HeightParams` — tuned day preset above.
- `height_raw(params: HeightParams, x: f64, z: f64) -> f64` — analytic
  height before grid sampling/erosion: domain-warped fBm + ridged multifractal
  (`ridge_mix`), high-frequency rolling detail, terrace shaping.
- `pub struct Heightfield { pub params: HeightParams, pub origin_x: f64, pub origin_z: f64, pub half_extent_m: f64, pub grid_n: u64, pub cell_m: f64, pub heights: Vec<f32>, pub min_h: f64, pub max_h: f64 }`
  — row-major f32 grid, Z outer (`heights[iz * grid_n + ix]`), square cover
  `[origin - half, origin + half]`.
- `heightfield_new(params: HeightParams, origin_x: f64, origin_z: f64, half_extent_m: f64, grid_n: u64) -> Heightfield`
  — fills the grid with `height_raw`, then runs `params.erosion_passes`
  Jacobi thermal-erosion passes (material moves between 4-neighbours whose
  drop exceeds `talus_slope * cell_m`). `grid_n` clamps to `>= 2`,
  non-positive `half_extent_m` clamps to 1 m. Same params + arguments give
  identical `heights` bytes.
- `heightfield_from_dem(move heights: Vec<f32>, origin_x: f64, origin_z: f64, half_extent_m: f64, grid_n: u64) -> Option<Heightfield>`
  — builds a heightfield from caller heights (app fixtures / DEM patches);
  returns `.None` when `grid_n < 2`, length ≠ `grid_n²`, or
  `half_extent_m <= 0`. Non-finite heights are ignored for `min_h/max_h`.
  Stored params = default preset with seed 0 (queries read only the grid).
- `heightfield_contains(hf: Heightfield, x: f64, z: f64) -> bool`.
- `height_at(hf: Heightfield, x: f64, z: f64) -> f64` — **bilinear** height;
  exact at grid vertices, continuous across cells, clamped to border outside;
  NaN coordinates map to the minimum corner. Used for mesh vertices, roads,
  placement and sampling.
- `height_smooth(hf: Heightfield, x: f64, z: f64) -> f64` — Catmull-Rom
  bicubic (C1) surface; coincides with `height_at` at grid vertices.
- `gradient_at(hf: Heightfield, x: f64, z: f64) -> (f64, f64)` — analytic
  `(dh/dx, dh/dz)` of `height_smooth`.
- `normal_at(hf: Heightfield, x: f64, z: f64) -> [f64; 3]` — unit normal
  `normalize(-dh/dx, 1, -dh/dz)`.
- `slope_at(hf: Heightfield, x: f64, z: f64) -> f64` — steepness `1 - n.y`
  in `[0,1]` (0 flat, ~0.13 at 30°, ~0.29 at 45°).
- `slope_deg_at(hf: Heightfield, x: f64, z: f64) -> f64` — slope angle in
  degrees (`atan(|grad|)`).

Measured default heightfield: 1024² over ±2500 m (cell 4.888 m), release
build **~85–100 ms**, heights **-108.48..202.61 m** (relief 311.09 m), slope
mean 0.081 (`1 - n.y`), max 0.42. Small 65² ±600 m eroded signature is pinned
in `tests/fixtures/terrain_measured.json` (`min -18.88158`, `max 175.0533`,
`slope_mean 0.081118`).

### DEM-grid heightfield path (`src/dem_grid.blood`, primary — Decision 16)

Real elevation comes from the consumer's decoded terrarium/DEM tiles packed
into a plain f32 grid — no decoder, georeferencing or `dem` dependency lives
in this library.

- `pub const DEM_TARGET_GRID_N: u64 = 1024`, `DEM_TARGET_HALF_EXTENT_M = 2500.0`,
  `DEM_MICRO_WAVELENGTH_M = 110.0`.
- `pub struct DemGrid { w, h, origin_x, origin_z, cell_m, heights: Vec<f32> }`
  — absolute metres, row-major Z outer (`heights[iz * w + ix]`); node
  `(ix, iz)` sits at `(origin_x + ix * cell_m, origin_z + iz * cell_m)`
  (origin = first/north-west node).
- `dem_grid_valid(grid) -> bool` — `w, h >= 2`, finite positive `cell_m`,
  finite origins, `heights.len() == w * h`, all heights finite.
- `heightfield_from_dem_grid(grid) -> Heightfield` — bilinearly resamples the
  grid onto the canonical **1024² ±2500 m** terrain grid (cell 4.8876 m,
  target centre = the DEM grid's geometric centre), heights stored in
  **absolute metres**. Deterministic; invalid grids return a flat 2×2 zero
  heightfield (never invents relief). Consumer seats world
  `y = ground_y + height_at(hf, x, z) - base_elevation(hf)`.
- `base_elevation(hf) -> f64` — height at the grid centre (`origin_x, origin_z`),
  the observer's real elevation.
- `relief_m(hf) -> (f64, f64)` — `(min_h, max_h)` in metres.
- `dem_micro_detail_at(seed, x, z, amplitude_m) -> f64` — zero-mean 3-octave
  value fBm at ~110 m wavelength, `±amplitude_m`, amp clamped `0..=1 m`.
- `dem_micro_detail(hf, amp_m, seed) -> Heightfield` — returns a copy with
  micro-detail added at every grid node (`amp_m` clamped `0..=1`, `0` = off
  and byte-identical heights); bounded by `±amp_m` everywhere, deterministic
  in `(seed, world node position)`.

Fixtures (`tests/fixtures/dem/{chicago,golden}_z14_512.f32`, 1 MiB each,
512² downsample of the real Mapzen z14 terrarium grids; provenance in
`tests/fixtures/dem/NOTES.md`): Chicago (flat lakefront) relief **12.05 m**,
base **181.303 m**, steep (`> 10°`) fraction 0.26 %; Golden CO (hills) relief
**546.30 m**, base **1729.548 m**, steep fraction 44.8 %, max slope > 45°.
Resampled `height_at` vs 250 fixture sample points: max error **0.015 m**
Chicago / **0.130 m** Golden (tolerance `cell + 2 m` = 6.89 m output / 11.78 m
fixture cell). Resample cost **~5.7 ms** per fixture (release). Micro-detail
amp 1.0: mean abs 0.245 m / max 0.798 m. The procedural `heightfield_new`
above remains the documented fallback when no DEM is available (and
`heightfield_from_dem` the raw-array legacy constructor).

### Chunked LOD ring meshes (`src/mesh.blood`)

`@derive(Copy, Eq) pub struct RingSpec { ring_id, r0, r1, radial_exp, segments, rows, skirt_m, tex_w, tex_h }`
— radial spacing `r = r0 + (r1 - r0) * v^radial_exp` (`ring_radius`), angular
`segments` around, `rows` radial quads, skirt apron drop `skirt_m`, baked
texture dims `tex_w x tex_h`.

- `ring_specs_default() -> Vec<RingSpec>` — five contiguous polar rings:

| Ring | Name | r range (m) | exp | segs | rows | skirt (m) | tex | tris | verts |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 0 | micro | 0.5–16 | 2.0 | 160 | 12 | 3 | 1024×1024 | 4,320 | 2,255 |
| 1 | detail | 16–60 | 1.4 | 192 | 18 | 8 | 1024×1024 | 7,680 | 4,053 |
| 2 | near | 60–400 | 1.5 | 176 | 56 | 14 | 1024×512 | 20,416 | 10,443 |
| 3 | mid | 400–900 | 1.0 | 320 | 32 | 22 | 1024×256 | 21,760 | 11,235 |
| 4 | far | 900–2500 | 1.0 | 512 | 48 | 36 | 1024×256 | 51,200 | 26,163 |
| — | **total** | — | — | — | — | — | — | **105,376** | **54,149** |

  Grid triangles: 100,096; centre-cap fan (ring 0): 160; skirts: 5,120
  (ring 0 outer only + rings 1–4 inner and outer). Mesh build ~2.9 ms. v0.3.0
  raises the far ring to **512 segments × 48 rows** with a 1024×256 texture
  (~11 m arc at the inner rim, ~34 m radial rows) and the mid ring to
  320×32; shadow/rim silhouette probe: far-ring max rim chord height error
  drops **15.52 → 10.36 m (−33 %)** on the default heightfield and **9.09 →
  6.47 m (−29 %)** on the 65² test heightfield; seam chord gaps stay below
  skirt depths (0.054 / 0.296 / 2.90 / 3.71 m).
- `ring_radius(spec: RingSpec, v: f64) -> f64`,
  `ring_world_xz(spec: RingSpec, center_x: f64, center_z: f64, u: f64, v: f64) -> (f64, f64)`
  — the polar mapping shared by mesh and material baking
  (`x = cx + sin(2πu)·r`, `z = cz − cos(2πu)·r`).
- `pub struct Bounds { min_x, min_y, min_z, max_x, max_y, max_z }` —
  `Bounds.empty() -> Bounds` (inverted initial bounds for accumulation),
  `Bounds.size(b: Bounds) -> [f64; 3]`.
- `pub struct ChunkMesh { ring_id, positions, normals, uvs, indices, bounds, tris, verts, center_x, center_z, r0, r1, radial_exp, segments, rows, skirt_m, tex_w, tex_h, center_cap, cap_vertex, inner_skirt_first, outer_skirt_first }`
  — world-space `positions`/`normals` (f32 xyz), world-anchored polar `uvs`
  (u = angle/2π, v = radial param), `u32` indices, world `bounds`.
- `chunk_mesh_ring(hf: Heightfield, spec: RingSpec, center_x: f64, center_z: f64) -> ChunkMesh`
  — builds one ring: vertex heights `height_at`, vertex normals `normal_at`
  (smooth shading), CCW-up main grid, outer skirt apron dropped `skirt_m`
  with inward normals, inner skirt apron on rings without a centre cap, and a
  centre-cap fan on `ring_id == 0` sealing the centre disc with no polar pinch
  or central hole.
- `chunk_meshes(hf: Heightfield, center_x: f64, center_z: f64) -> Vec<ChunkMesh>`
  — builds all default rings around the observer.
- `chunks_tris(chunks: Vec<ChunkMesh>) -> u64`,
  `chunks_verts(chunks: Vec<ChunkMesh>) -> u64`.

**Crack-free seams (documented mechanism):** adjacent ring boundaries share
the same radius `r1 == next r0` but different angular segmentation, so chord
heights differ from the true surface by up to `max_chord_gap_m` (measured
0.05 / 0.30 / 2.90 / 3.71 m at radius 16 / 60 / 400 / 900 m). Every ring
drops a skirt apron (`skirt_m`: 3 / 8 / 14 / 22 / 36 m) clamped at the same
boundary vertices, facing inward; every gap is covered by the *smaller* of the
two skirt depths (always `gap < skirt` with 3.4× margin at radius 900 m and
tighter near the centre). The tests assert chord gap < min(skirt depths) on
all four joints plus exact skirt vertex placement. Ring 0 uses a centre-cap
fan (not a degenerate ring) to avoid polar pinching.

### Material baking (`src/material.blood`)

`@derive(Copy) pub struct MaterialParams { seed, snow_enabled, snow_alt_m, snow_soft_m, rock_slope, rock_soft, dry_bias, path_amount, normal_strength, wet_bias, detail_m }`
— defaults: `seed 11`, snow on, `snow_alt_m 112`, `snow_soft_m 6`,
`rock_slope 0.17`, `rock_soft 0.022`, `dry_bias 0`, `path_amount 0.45`,
`normal_strength 1`, `wet_bias 0`, `detail_m 1`.
`MaterialParams.default() -> MaterialParams`.

- `@derive(Copy) pub struct SplatWeights { grass, dry, soil, rock, gravel, snow }`
  — normalized weights (sum 1) at one point.
- `splat_at(hf: Heightfield, params: MaterialParams, x: f64, z: f64) -> SplatWeights`
  — same classification the baker uses per texel: rock by `slope_at` (noise-
  broken contour around `rock_slope`) plus near-snowline noisy outcrops;
  snow by altitude minus slope with noise breakup; dry grass by low-frequency
  regional noise (crisp thresholded edge, `dry_bias`); soil breaks; thin
  flat-ground sinuous gravel/path bands; grass as the remainder.
- `pub struct ChunkTex { w, h, albedo_rgba, normal_rgba, roughness_rgba, orm_rgba, mean_roughness }`
  — `w*h*4` bytes each: albedo sRGB RGBA (alpha 255); normal linear RGBA
  tangent-space micro-detail normal (`n*0.5+0.5`, +X=+u, +Y=+v, +Z out) with
  **roughness packed in alpha**; `roughness_rgba` repeats roughness in RGB
  with alpha 255 for engines preferring a separate map; **`orm_rgba` (v0.3.0)**
  is the gpu3d v0.13 ORM map at the same dimensions: R = AO in `0.6..1.0`
  (slope agent + rock crack/seam crevices + soil hollows; flat open ground
  ~1.0, steep rock ~0.80), G = roughness (identical to the normal/roughness
  maps), B = metal `0`, A = 255.
- `bake_chunk_material(hf: Heightfield, chunk: ChunkMesh, params: MaterialParams) -> ChunkTex`
  — samples texel `(px,py)` at polar `u=(px+0.5)/w`, `v=(py+0.5)/h` via
  `ring_world_xz`. Albedo: lightened, desaturated natural palette (grass
  `#566a45`-range luma 0.42–0.48, saturation ≤ ~0.30, dry straw, soil, rock
  strata bands + scree + crack network, gravel, snow) with dry-yellow/soil
  breakup patches and stronger multi-scale micro breakup
  (micro/tuft/grain/speck). Normal: finite-difference
  gradient of detail height (`eps 0.015 m`) projected into the ring tangent
  frame, multi-scale; macro normals come from mesh vertex normals. Roughness:
  grass ~0.91, dry ~0.93, soil ~0.95, rock ~0.81, gravel ~0.87, snow ~0.60,
  wet spots subtract up to 0.34. World-space noise + polar mapping means
  chunks differ naturally (anti-tiling); same chunk re-bakes byte-identically.
- `chunk_albedo_png(tex: ChunkTex) -> png.Image`,
  `chunk_normal_png(tex: ChunkTex) -> png.Image`,
  `chunk_rough_png(tex: ChunkTex) -> png.Image`,
  `chunk_orm_png(tex: ChunkTex) -> png.Image` (v0.3.0) — PNG-ready images for
  `png.encode`.
- `chunk_mean_roughness(tex: ChunkTex) -> f32` — mean baked roughness, handy
  as gpu3d's scalar `MeshOpts.roughness`.
- `chunk_tex_bytes(tex) -> u64` (`w*h*4*4`: albedo, normal, roughness, ORM),
  `chunk_tex_upload_bytes(tex) -> u64` (`w*h*4*3`: albedo + normal + ORM),
  `chunk_tex_mip_bytes(tex) -> u64` (upload + 33 %).

Measured default bake (release, macOS arm64): **~1,160 ms total** for the five
rings with ORM (micro 1024² ~444 ms, detail 1024² ~370 ms, near 1024×512
~166 ms, mid 1024×256 ~83 ms, far 1024×256 ~85 ms). v0.4.0 material v4 bake:
Golden 916 ms / Chicago 1,064 ms with the CC0 512² tile set (see above). Albedo stats: luma
mean 0.37–0.48, std 0.06–0.18; saturation mean **0.210–0.226**, max
≤ 1.0 on isolated dark-speckle texels (muted mean, not saturated green); roughness mean 0.85–0.89,
range 0.545–0.965. ORM class means (dominant-class texels, 40×28 probe chunk):
grass n=1059 rough **0.9104** / AO **0.9999**; rock n=1120 rough **0.805** /
AO **0.799**; snow n=1120 rough **0.5973** / AO **1.0**; metal always 0.
Fixture chunk (64×40 on the fixture DEM): luma mean 0.4116, sat mean 0.2681,
sat max 0.50, rough mean 0.909, AO mean 0.989 (min 0.886, max 1.0); the old
albedo/normal/rough PNG fixtures keep **identical SHA-256** hashes, plus new
`chunk_orm.png` (3,527 B, sha `b7d489ac…`).

Texture budget (`lod_texture_budget(specs) -> TexBudget`): 3,145,728 texels
per map (far ring raised to 1024×256): `albedo_bytes` 12,582,912 (**12.0 MiB**),
`normal_bytes` 12.0 MiB, `orm_bytes` 12.0 MiB, `roughness_extra_bytes`
12.0 MiB, `raw_all_bytes` 50,331,648 (48.0 MiB), `upload_bytes` (albedo +
normal + ORM) 37,748,736 (**36.0 MiB**), `upload_mip_bytes` 50,331,648
(**48.0 MiB**, +33 % mips), `detail_overlay_bytes` 1,048,576 (**1.0 MiB**),
`upload_with_detail_bytes` 38,797,312 (37.0 MiB), `upload_with_detail_mip_bytes`
51,729,749 (~49.3 MiB). Terrain v0.3 total base-level texture bytes = 36 MiB
chunk maps + 1 MiB detail overlay (+ separate roughness map if used).

**v0.4.0 budget (`TexBudget` new fields):** `detail_normal_bytes` 8,388,608
(**8.0 MiB**, 2 × 1024² normal+height tiles), `upload_with_detail_normal_bytes`
46,137,344 (**44.0 MiB** runtime base level = 36 MiB chunk maps + 8 MiB detail
normal tiles), `upload_with_detail_normal_mip_bytes` 61,516,458 (~58.7 MiB with
+33 % mips). The 21.0 MiB material tile set is **build-time only** (never
uploaded). Wave 11 Decision 11 terrain row: **44.0 MiB** (was 37.0 MiB).

### Material v4 (`src/material_v4.blood`, v0.4.0)

Seven tileable PBR materials (`MAT_GRASS 0`, `MAT_DRY 1`, `MAT_SOIL 2`,
`MAT_SCREE 3`, `MAT_ROCK 4`, `MAT_GRAVEL 5`, `MAT_SNOW 6`; `MAT_COUNT 7`) with
three maps each:

- `albedo` RGBA8 sRGB, A = 255
- `normal_height` RGBA8: RGB = tangent-space micro normal (`n*0.5+0.5`, +X =
  +u, +Y = +v rows, +Z out), A = micro height 0.5-centred (`metres =
  (A/255 − 0.5)·2·mat_height_amp_m(kind)`)
- `orm` RGBA8: R = AO, G = roughness, B = 0 (metal, dielectric), A = 255

World tile size `mat_tile_m(kind)`: grass/dry 4 m, soil 3 m, scree 5 m, rock
8 m, gravel 2.5 m, snow 6 m; `mat_height_amp_m`: 0.050 / 0.045 / 0.040 /
0.075 / 0.130 / 0.022 / 0.070 m; `mat_normal_scale`: 0.55 / 0.50 / 0.65 /
0.75 / 0.80 / 0.80 / 0.60; `mat_name(kind)` returns the kind string.

**Sources (CC0).** The shipped tile art is 7 Poly Haven photogrammetry sets,
CC0 1.0, rasterised to 512² by `scripts/gen_material_tiles.py` (dev-only;
Pillow + numpy; network at generation only; URLs + pinned sha256 in
`scripts/material_sources.json`; outputs + derivation in
`tests/fixtures/materials/SOURCES.md`): `leafy_grass` (grass), `grass_ground`
(dry), `farm_soil` (soil), `rocks_ground_03` (scree), `rock_face_03` (rock),
`rock_ground` (gravel), `snow_02` (snow). Per tile: albedo = source diffuse
(wrap-resized), tone-calibrated (chroma → target saturation, gain → target
luma); normal = source `nor_gl` wrap-resized, XY scaled per kind and
renormalised, green inverted (GL +Y up → library v-down); height (normal A) =
source displacement p1..p99 stretch; ORM R = height-cavity AO (periodic box
blur r=8 px / 0.22 · 0.70, clamp 0.35..1), G = source roughness, B = 0. The
procedural stamp generator (`mat_tile_new`, `mat_set_new`) stays as the pure
fallback (~1.7/5 art, KI-19). Tile bytes: 7 × 3 × 512² × 4 = **22,020,096 B
(21.0 MiB)** raw, build-time only (never uploaded; PNG fixtures 15 MB).

- `pub struct MatTile { kind, w, h, albedo, normal_height, orm }`.
- `mat_tile_new(kind: u64, seed: u64, n: u64) -> MatTile` — procedural
  fallback tile (n clamped `>= 16`; deterministic).
- `mat_tile_albedo_png(t)`, `mat_tile_normal_png(t)`, `mat_tile_orm_png(t) ->
  png.Image`.
- `pub struct TileLevel { n, albedo, normal_height, orm }`,
  `pub struct MatTileMips { kind, levels }`; `mat_tile_mips(t: MatTile) ->
  MatTileMips` — box-filtered mip chain down to 1×1.
- `tile_sample_rgba(buf: [u8], n: u64, u: f64, v: f64) -> [f64; 4]` — periodic
  bilinear sample; `tile_mip_level(mips: view MatTileMips, kind: u64,
  foot_m: f64) -> u64`.
- `pub struct MatSet { mips: Vec<MatTileMips> }`; `mat_set_new(seed, n) ->
  MatSet` (procedural); **`mat_set_from_tiles(tiles: Vec<MatTile>) -> MatSet`**
  (loads decoded PNG tiles by `kind`, builds mips, 16² procedural fallback for
  missing kinds); `mat_set_bytes(m: view MatSet) -> u64` (base bytes).
- `pub struct SurfaceMaps { w, h, origin_x, origin_z, cell_m, curvature: Vec<f32>,
  flow: Vec<f32>, cavity: Vec<f32>, macro: Vec<f32>, macro2: Vec<f32> }` —
  `surface_maps(hf: Heightfield) -> SurfaceMaps`: 3×3 curvature (m, + =
  concave), D8 flow accumulation (log-normalised 0..1, cap 2500), cavity AO
  `1 − 0.55·clamp(curv/1.10)` (0.40..1.0), two 96² periodic macro fields
  (~900 m / ~420 m). Built once per terrain; **never writes heights**.
  Measured on the DEM fixtures (release): Golden 40.7 ms, curvature −3.66..+5.92
  m, cavity mean 0.9803; Chicago 40.8 ms, cavity mean 0.9981.
- `@derive(Copy) pub struct MaterialParamsV4 { seed, snow_enabled, snow_alt_m,
  snow_soft_m, rock_slope, rock_soft, dry_bias, path_amount, normal_strength,
  cliff_slope, triplanar, macro_strength, meso_strength, micro_strength,
  cavity_strength, flow_strength }` — presets `.default()` (Chicago-like,
  snow off, rock 0.16, cliff 0.16), **`.golden()`** (snow ≥ 2120 m ±14 m,
  rock 0.080, cliff 0.080, dry_bias 0.02), **`.chicago()`** (snow off, rock
  0.16, cliff 0.17).
- `@derive(Copy) pub struct SplatW { grass, dry, soil, scree, rock, gravel, snow }`
  — `splat_v4_at(hf, params: MaterialParamsV4, sm: view SurfaceMaps, x, z) ->
  SplatW`: rock by slope (`rock_slope`/`rock_soft` + noise + high-altitude
  outcrops), scree belt below the cliff line, snow by altitude (slope-
  suppressed), dry grass by regional noise (+`dry_bias`), soil in concave
  hollows (`curvature`) and flow lines, gravel on sinuous path bands **and**
  D8 flow lines, grass remainder; sums to 1.
- `bake_chunk_material_v4(hf: Heightfield, chunk: ChunkMesh, params:
  MaterialParamsV4, m: view MatSet, sm: view SurfaceMaps) -> ChunkTex` — per
  texel: tile samples at footprint-matched mips, triplanar rock/scree on steep
  texels (`w_cliff = smoothstep(cliff_slope, cliff_slope+0.10, slope+noise)`,
  (x,h)/(z,h) planes blended by |n.x|,|n.z|), tile-normal slopes projected onto
  the ring tangent frame (`-slope·normal_strength`), macro 900/420 m + meso
  60/18/6 m + band-limited micro bands (10/3.4/1.2/0.5 m faded by
  `smoothstep(2·foot, 4·foot, λ)`), ORM R = tile AO × DEM cavity AO ×
  (1 − 0.12·steep) clamped 0.35..1, G = blended tile roughness, B = 0.
  Returns the same `ChunkTex` as v3 (`chunk_*_png`, `chunk_mean_roughness`,
  `chunk_tex_*_bytes` helpers apply unchanged).
- Heights are **byte-identical**: baking never mutates `hf.heights` (FNV
  `12492395923984373128` Golden / `17359076287340344659` Chicago identical
  before/after, 0/64 `height_at` mismatches; KI-14). Measured 5-ring release
  bake with 512² tiles: **Golden 916 ms** (target ≤ 1,500), **Chicago 1,064 ms**
  (target ≤ 2,200); spike 0e measured 1,467 / 2,148 ms on a loaded host.
  Speckle probe (spike 0e): ring-1 flat luma residual after 3×3 blur 0.0586
  (v3) → 0.0016 (v4) = −97 %; cliff/flat high-frequency ratio 0.62–0.68
  (≤ 1.5); grazing stretch 1.00–1.04 (KI-20: triplanar is neutral on Golden's
  ring 3–4 cliffs, mechanism verified on a synthetic 35° plane). The v3
  `bake_chunk_material` is kept unchanged (its fixture bytes/tests still pass).

### Detail normal+height tiles (`src/material_v4.blood`, gpu3d v0.14 slot 9)

- `DETAIL_NORMAL_SIZE = 1024`, `DETAIL_NORMAL_TILE_M = 32.0`,
  `DETAIL_GROUND_REPEATS = 8` (4 m grass/soil repeat), `DETAIL_ROCK_REPEATS = 4`
  (8 m rock repeat).
- `detail_normal_tile(seed: u64, n: u64, kind: u64) -> TexRgba` — procedural
  fallback 1024² RGB normal + A height (`kind` 0 ground, 1 rock).
- `detail_tile_from_materials(m: view MatSet, kind: u64, n: u64) -> TexRgba` —
  pure rebuild from a `MatSet` (grass+soil blended by a periodic 4-cell fBm
  mask; rock direct; samples the mip matching the 3.1 cm output texel).
  Deterministic; not byte-identical to the Python-made fixtures.
- `detail_normal_png(tex: TexRgba) -> png.Image` — PNG-ready view.
- Committed fixtures (CC0-derived, `tests/fixtures/materials/`):
  `detail_ground.png` (1024², 2,093,213 B, sha `de9b8d5e…`, height mean
  0.4869 std 0.1688) and `detail_rock.png` (1024², 683,956 B, sha
  `b8309b48…`, height mean 0.5551 std 0.2135). 2 × 4 MiB = **8.0 MiB** runtime
  (10.67 MiB with mips), replacing the 1 MiB luma overlay → **+7 MiB**;
  terrain runtime base level **44.0 MiB** (36 chunk + 8 detail). The legacy
  `detail_overlay_texture`/`detail_png` luma API stays for v0.3 consumers.
- Vision (1:1 crops, honest): rock normal 3/5 / height 2/5, ground normal
  2/5 / height 1/5 (KI-25); material tiles 3–4/5 (KI-19).

### Detail overlay texture (`src/material.blood`, gpu3d v0.13 slot 9 luma mode)

- `DETAIL_OVERLAY_SIZE = 512`, `DETAIL_OVERLAY_TILE_M = 32.0` — one repeat
  covers 32 m of world XZ (gpu3d world-UV sampling, luma multiply).
- `pub struct TexRgba { w, h, rgba }`.
- `detail_overlay_texture(seed: u64) -> TexRgba` — **512² RGBA8** (1,048,576 B
  = 1.0 MiB, +33 % with mips ≈ 1.33 MiB): periodic (tileable in both axes)
  4-octave macro fBm (8-cell base) + micro grain (128- and 256-cell periodic
  noise), grayscale luma in R=G=B (alpha 255), centred on 0.5 and clamped to
  **0.25..0.75** (±0.25 around the neutral multiply). Deterministic in seed.
  Seed 42 stats: mean 0.5048, std 0.0854, min 0.251, max 0.749; seam steps
  match interior neighbour steps. Seed 7 fixture `detail_overlay.png`
  (263,495 B, sha `55e59ad4…`, mean 0.5108, std 0.0823, min 0.251, max 0.749).
- `detail_png(tex: TexRgba) -> png.Image` — PNG-ready view.

### Roads (`src/roads.blood`)

`pub struct RoadOpts { shoulder_m, step_m, crown_m, lift_m, shoulder_drop_m, uv_tile_m, smooth }`
— defaults `shoulder_m 1.2`, `step_m 2.0`, `crown_m 0.0`, `lift_m 0.0`,
`shoulder_drop_m 0.02`, `uv_tile_m 8.0`, `smooth true`.
`RoadOpts.default() -> RoadOpts`.

- `pub struct RoadMesh { positions, normals, uvs, indices, tris, verts, length_m, width_m, bounds }`
  — 5-column ribbon: outer shoulder, carriageway edge, centre, edge, outer
  shoulder.
- `drape_road(hf: Heightfield, polyline_xz: [f64], width_m: f64, opts: RoadOpts) -> RoadMesh`
  — flat `[x0,z0,x1,z1,...]`; with `opts.smooth` densifies the control polyline
  with a Catmull-Rom spline (rounded corners, smoothed central-difference
  tangents), resamples every `step_m`, and places every vertex at
  `height_at(hf, wx, wz)` (inner columns add `lift_m + crown_m*(1-(o/hw)²)`,
  outer shoulders `lift_m - shoulder_drop_m`). Default opts → vertices flush
  with the terrain (`flush error 1.5e-5 m` on the measured road) with a 1.2 m
  dirt shoulder apron sunk 2 cm. `u` 0..1 across the full ribbon, `v = d /
  uv_tile_m` along; CCW-up winding, normals from `normal_at`. Degenerate
  input (`< 2` points or zero length) returns an empty mesh.
- `road_distance_to(x: f64, z: f64, polyline_xz: [f64]) -> f64`,
  `road_distance_segments(x: f64, z: f64, segments_xz: [f64]) -> f64` —
  minimum distance in metres to a polyline / flat segment list
  (`[ax,az,bx,bz,...]`); `1e30` when empty (`segments_add_polyline` builds
  segment lists; `polyline_to_segments` converts).
- `segments_add_polyline(mut segments_xz: Vec<f64>, polyline_xz: [f64])` —
  appends the polyline's segments to an existing segment list.
- `road_carriageway_u(width_m: f64, shoulder_m: f64) -> [f32; 2]`,
  `road_center_u() -> f32` (always 0.5) — where the carriageway sits inside
  the ribbon's `u` range.
- `road_stripe_mask(dist_along_m: f64, dash_m: f64, gap_m: f64) -> f64` —
  1 on dash, 0 in gap, period `dash + gap`, start at distance 0.
- `road_marking_uv(opts: RoadOpts, across_u: f64, dist_along_m: f64) -> [f32; 2]`
  — `(across_u, dist / uv_tile_m)` helper for a lane stripe / dash mesh.

Measured road on the default heightfield (9 control points, width 6.5,
default opts): length 793.1 m, ribbon width 8.9 m, 3,176 tris, 1,990 verts,
build 0.23 ms, flush max error 1.5e-5 m.

### Kerb + sidewalk ribbons (`src/roads.blood`, v0.3.0)

`pub struct RibbonMesh { positions, normals, uvs, indices, tris, verts, length_m, width_m, bounds }`
— cross-section strip mesh for street furniture helpers (same field shape as
`RoadMesh`). `KERB_UV_TILE_M = 8.0` (along-length UV tile).

- `offset_polyline(polyline_xz: [f64], dist_m: f64) -> Vec<f64>` — miter-join
  sideways offset of a flat polyline; every segment stays exactly `|dist_m|`
  from the source (miter factor clamped at `1/0.35`; 90° corner offset point
  `(105, -5)` for a 5 m offset of `[0,0 → 100,0 → 100,100]`). Positive distance
  is the ribbon-side direction `side = (tz, -tx)` shared with `drape_road`
  (heading +z offsets toward +x). Zero/NaN distance returns a copy; < 2 points
  returns empty; offset(+d) then offset(-d) round-trips the corner polyline
  exactly.
- `kerb_ribbon_mesh(hf, polyline_xz, width_m, height_m, lift_m) -> RibbonMesh`
  — raised **L-prism** kerb strip: 6 profile vertices / 3 quads per step
  (inner vertical face toward the road, top, outer vertical face), crisp
  face normals (`-side` / `normal_at` / `+side`), 6 tris per 2 m step →
  **300 tris / 306 verts per 100 m**. `width_m` clamps to `0.15..=0.30 m`,
  `height_m` to `0.02..=0.50 m`; every vertex height is
  `height_at(hf, wx, wz) + lift_m` (+ `height_m` on top faces, −0.02 m on the
  buried bottoms). **`u = distance_along / KERB_UV_TILE_M` runs along the
  length** (u along length; v = profile slot 0..1). Uses the shared guarded
  Catmull-Rom smoothing (same densifier as `drape_road`, with the KI-6
  overshoot guard on) and outward/upward winding.
- `sidewalk_ribbon_mesh(hf, polyline_xz, width_m, lift_m, crown_m) -> RibbonMesh`
  — draped flat sidewalk strip: 3 columns per step (curb edge at the polyline,
  crown at mid-width, outer edge), 2 quads / 4 tris per 2 m step → **200 tris
  / 153 verts per 100 m**. `width_m` clamps to `1.7..=2.2 m`; edges are
  `height_at + lift_m`, the centre adds `crown_m` (clamped `>= 0`). With
  `lift_m == kerb height_m` and a kerb built on the same polyline, the curb
  edge joins the kerb top flush (both at `ground + lift`). `u` across 0..1,
  `v = along / 8 m`; normals from `normal_at`.

Both ribbons step at 2 m (shared `RoadOpts.default().step_m`), use the same
guarded densifier (`catmull_densify`; `drape_road` keeps its legacy unguarded
path byte-identical), return an empty `RibbonMesh` (`tris == 0`) for
degenerate polylines, are deterministic and keep all vertices on
`height_at` within float rounding. Sparse 90° corner with the guard:
length 200.0 m (no Catmull-Rom overshoot, unlike unguarded `drape_road`'s
204.1 m); the guard clamps densified points to each control segment's AABB,
so feed dense polylines for rounded bends. `junction_fillet` is **not
implemented** (documented skip, KI-18): at junctions overlap the two straight
ribbons or pre-fillet the polyline; kerb/sidewalk corner fans are app-side.

### Placement (`src/placement.blood`)

`@derive(Copy) pub struct BuildingPad { x, z, half_w, half_d, rotation_rad }`.

`pub struct PlacementRules { max_slope, min_alt_m, max_alt_m, road_buffer_m, building_buffer_m, grove_threshold, grove_freq, seed, require_in_bounds, roads_xz, pads }`
— defaults: `max_slope 0.18`, alt unlimited, `road_buffer_m 8`, 
`building_buffer_m 4`, `grove_threshold -1` (off; `< 0` disables),
`grove_freq 0.015`, `seed 1`, `require_in_bounds true`.
`PlacementRules.default() -> PlacementRules`;
`rules_add_polyline(mut rules: PlacementRules, polyline_xz: [f64])`;
`rules_add_pad(mut rules: PlacementRules, pad: BuildingPad)`.

- `placement_ok(hf: Heightfield, x: f64, z: f64, rules: PlacementRules) -> bool`
  — true when in bounds (if required), `slope_at <= max_slope`, altitude in
  range, at least `road_buffer_m` from every road segment, at least
  `building_buffer_m` from every pad rectangle, and (if `grove_threshold >=
  0`) the 3-octave grove fBm ≥ threshold.
- `pads_distance(x: f64, z: f64, pads: Vec<BuildingPad>) -> f64` — min distance
  to any pad rectangle (0 inside; `1e30` when none).
- `pub struct DensityParams { max_slope, min_alt_m, max_alt_m, alt_soft_m, grove_freq, grove_threshold, grove_soft, road_buffer_m, road_soft_m, pad_buffer_m, pad_soft_m, seed, roads_xz, pads, grid: Option<DensityGrid> }`
  — defaults `max_slope 0.20`, alt unlimited (`alt_soft_m 10`), grove
  `freq 0.011` / `threshold 0.48` / `soft 0.10`, road buffer 6 (+ soft 14),
  pad buffer 3 (+ soft 8), `seed 1`, `grid: .None` (v0.4.0 field).
  `DensityParams.default() -> DensityParams`;
  `density_add_polyline(mut params: DensityParams, polyline_xz: [f64])`;
  `density_add_pad(mut params: DensityParams, pad: BuildingPad)`;
  `density_set_grid(mut params: DensityParams, move grid: DensityGrid)`;
  `density_clear_grid(mut params: DensityParams)`.
- `tree_density(hf: Heightfield, params: DensityParams, x: f64, z: f64) -> f32`
  — `[0,1]` product of slope fade (1 below `0.7*max_slope`, 0 at `max_slope`),
  altitude band fade, grove clump mask (`smoothstep` on 3-octave fBm), and
  road/pad exclusion ramps; 0 outside bounds. Scatter with `rand < density`.
- `grass_density(hf: Heightfield, params: DensityParams, x: f64, z: f64) -> f32`
  — `[0,1]` ground cover: gentler slope fade (zero at `1.15*max_slope`),
  altitude band, patchy noise, road buffer at `0.6×road_buffer_m` (+ soft) and
  pad buffer; no grove gate; 0 outside bounds.
- `@derive(Copy) pub struct PadFit { ok, center_h, min_h, max_h, pad_h, cut_m, fill_m, max_slope }`
  — `pad_fit(hf, x, z, half_w, half_d, rotation_rad, slope_limit) -> PadFit`
  samples a 3×3 footprint grid, returns height min/max/centre, steepest slope,
  cut-only pad elevation `pad_h = max_h`, `cut_m = max_h - center_h`,
  `fill_m = pad_h - min_h`, and `ok` = in bounds && `max_slope <= slope_limit`.

Measured `tree_density` over a 32×32 grid of the default heightfield: mean
0.3546, max 1.0.

#### Vegetation DensityGrid (`src/placement.blood`, v0.4.0)

Per-cell vegetation density + cover class raster driven by location data
(OSM/WorldCover polygons); pure, deterministic.

- Cover classes: `CLASS_NONE 0`, `CLASS_GRASS 1`, `CLASS_SCRUB 2`,
  `CLASS_TREE 3`, `CLASS_BUILT 4`, `CLASS_WATER 5`; `class_name(class) -> str`;
  `class_factor(class) -> f64` = tree 1.0, scrub 0.6, grass 0.2, built/water/
  none 0.0.
- `pub struct DensityCellSample { ring_xz: Vec<f64>, base_trees_per_ha: f64, class: u8 }`
  — one cover polygon (closed ring in world XZ, implicit closing edge), its
  full-coverage tree density and class.
- `pub struct DensityGrid { w, h, origin_x, origin_z, cell_m, cells: Vec<f32>,
  classes: Vec<u8>, ref_trees_per_ha }` — `cells` = normalised density
  `clamp(trees_per_ha / ref_trees_per_ha, 0, 1)` per cell (row-major, Z
  outer); `classes` = `CLASS_*` per cell; cell `(ix, iy)` covers
  `[origin + ix*cell_m, origin + (ix+1)*cell_m]`.
- `density_from_cells(w, h, origin_x, origin_z, cell_m, ref_trees_per_ha,
  samples: Vec<DensityCellSample>) -> DensityGrid` — **max-per-cell rule**:
  per cell and sample, coverage = 5×5 sub-cell point-in-polygon samples,
  candidate = `coverage · base_trees_per_ha · class_factor(class)`; the cell
  takes the **maximum** candidate across samples (never the sum — nested
  polygons such as a park polygon inside a woodland polygon do not double
  count). Class = winning sample's class, or the largest-coverage sample's
  class when all candidates are 0 (water/built). Ties keep the earlier sample.
- `density_grid_valid(grid: view DensityGrid) -> bool`.
- `density_at(grid: view DensityGrid, x, z) -> f32` — bilinear between cell
  centres; 0 outside the grid rectangle. `density_trees_per_ha_at(...)` =
  `density_at · ref_trees_per_ha`. `class_at(grid, x, z) -> u8` — nearest cell
  (no interpolation), `CLASS_NONE` outside.
- `tree_density_grid(hf, params: DensityParams, x, z) -> f32` — equals
  `tree_density` byte-identically when `params.grid` is `.None`; otherwise
  `clamp(tree_density · density_at(grid, x, z), 0, 1)` (0 outside the grid
  rectangle; the grove gate still applies).
- `@derive(Copy) pub struct SpeciesWeights { broadleaf, conifer, shrub, grass }`
  — `class_species_weights(class)` / `species_weights_at(grid, x, z)`: tree
  0.62 / 0.26 / 0.10 / 0.02, scrub 0.10 / 0.05 / 0.65 / 0.20, grass 0.0 / 0.0 /
  0.10 / 0.90, built/water/none all 0 (shared mapping with flora v0.7.0
  `species_mix_for(class, cell)`).
- Limits (KI-24): one density + one class per cell; 5×5 coverage estimate;
  no fractional class mix / `veg_fraction` / `mean_crown_m` fields; static.

## Example: gpu3d v0.13 material-v3 recipe (DEM path)

```blood
// 1. Real DEM terrain (pure; bake/cache these in the app).
//    grid = consumer's decoded Mapzen terrarium grid in absolute metres
//    (e.g. 512² over ±2500 m, cell 9.78 m from scripts/gen_dem_fixtures.py).
let hf = terrain.heightfield_from_dem_grid(grid)
let base_y = terrain.base_elevation(hf)            // real observer elevation
//    optional sub-DEM detail (keep 0.0 default; ≤ 1.0 m):
// let hf = terrain.dem_micro_detail(hf, 0.5, 17u64)
let chunks = terrain.chunk_meshes(hf, 0.0, 0.0)    // 105,376 tris, 5 rings
// 2. Per chunk: upload mesh + bake material textures (albedo/normal+rough/ORM).
let tex = terrain.bake_chunk_material(hf, chunks[k], terrain.MaterialParams.default())
let albedo = ctx.texture_mip(tex.albedo_rgba.view_of(), tex.w, tex.h, true, false)?    // sRGB
let normal = ctx.texture_mip(tex.normal_rgba.view_of(), tex.w, tex.h, false, false)?  // linear, roughness in A
let orm = ctx.texture_mip(tex.orm_rgba.view_of(), tex.w, tex.h, false, false)?         // linear R AO / G rough / B metal
// 3. Detail overlay: upload once (512², world-UV slot 9 luma multiply, 32 m tile).
let det = terrain.detail_overlay_texture(7u64)
let detail = ctx.texture_mip(det.rgba.view_of(), det.w, det.h, false, true)?
// 4. Draw with material v3 (gpu3d v0.13): ORM + tangent-TBN normal, detail
//    overlay with world UV, GGX + env reflection, aerial fog, shadows.
let o = gpu3d.MeshOpts.default()
o.albedo = .Some(albedo)
o.normal_texture = .Some(normal)
o.orm_texture = .Some(orm)
o.detail_texture = .Some(detail)
o.detail_world_uv = true
o.detail_scale = 32.0                              // metres per overlay tile (terrain uses XZ)
o.detail_strength = 0.25                           // luma multiply mode
o.normal_strength = 1.0
o.roughness = terrain.chunk_mean_roughness(tex)
o.specular = 0.04
o.env_reflect = 0.03
o.hemi = .Some(gpu3d.Hemi.new([0.18, 0.25, 0.38], [0.06, 0.055, 0.045]))
o.fog = fog                                        // aerial Fog
rt.draw_mesh(chunk_gpu_mesh, cam, o)?
// 5. Roads + streetscape edges: drape the carriageway, then offset the road
//    edge polyline and build kerb/sidewalk strips (or pass road polylines
//    directly). Vertex heights stay flush on height_at.
let road = terrain.drape_road(hf, polyline, 6.5, terrain.RoadOpts.default())
let edge_r = terrain.offset_polyline(polyline, 3.25 + 1.2)   // right edge + shoulder
let kerb = terrain.kerb_ribbon_mesh(hf, edge_r.view_of(), 0.20, 0.12, 0.0)
let walk = terrain.sidewalk_ribbon_mesh(hf, edge_r.view_of(), 1.8, 0.12, 0.03)
// 6. Trees/rocks: seat instances at height_at(hf, x, z); use pad_fit(...) for
//    plinths on real slopes (Golden 20×15 block fill p90 6.36 m).
```

The build runs pure and offline: BOTH the v0.2 procedural fixture path and the
v0.3 DEM fixtures (`tests/fixtures/dem/`) are pinned by tests. The v0.1 render
sheet (`~/.hermes/cache/scratch/wave9-terrain-render/out/`) used the
procedural heightfield with gpu3d v0.12 and flora v0.4.0; no v0.3 scratch
render was produced (visual verification moves to app Phase 5/6).

## Example: gpu3d v0.14 material-v4 recipe (DEM path)

```blood
// 1. Real DEM terrain (pure; bake/cache these in the app).
let hf = terrain.heightfield_from_dem_grid(grid)     // 1024² ±2500 m absolute m
let base_y = terrain.base_elevation(hf)
let chunks = terrain.chunk_meshes(hf, 0.0, 0.0)      // 105,376 tris, 5 rings
// 2. Offline bake (build-time, cached as PNG assets): load the 7 CC0 512² tiles
//    (decoded PNG RGBA8: albedo / normal+height / ORM) into a MatSet, build
//    SurfaceMaps once, bake each chunk with the site preset.
let mset = terrain.mat_set_from_tiles(tiles)         // 21 MiB raw, build-time only
let sm = terrain.surface_maps(hf)                    // ~41 ms, heights untouched
let tex = terrain.bake_chunk_material_v4(hf, chunks[k], terrain.MaterialParamsV4.golden(), mset, sm)
let albedo = ctx.texture_mip(tex.albedo_rgba.view_of(), tex.w, tex.h, true, false)?
let normal = ctx.texture_mip(tex.normal_rgba.view_of(), tex.w, tex.h, false, false)?
let orm = ctx.texture_mip(tex.orm_rgba.view_of(), tex.w, tex.h, false, false)?
// 3. Detail normal+height tiles (1024², 8.0 MiB, upload once with mips + aniso):
//    fixtures/materials/detail_ground.png (grass-soil) and detail_rock.png,
//    RGB = tangent normal, A = height; slot 9 normal mode (gpu3d v0.14).
let dg = decode_png("detail_ground.png")
let detail_ground = ctx.texture_mip(dg.rgba.view_of(), dg.w, dg.h, false, true)?
let o = gpu3d.MeshOpts.default()
o.albedo = .Some(albedo)
o.normal_texture = .Some(normal)
o.orm_texture = .Some(orm)
o.detail_texture = .Some(detail_ground)     // slot 9
o.detail_normal = true                      // gpu3d v0.14 normal-perturbation mode
o.detail_world_uv = true                    // terrain uses world XZ frame
o.detail_scale = 32.0                       // DETAIL_NORMAL_TILE_M (32 m)
o.detail_strength = 0.6                     // 0.5–0.7 recommended
//    (parallax `detail_parallax` only runs on mesh-UV surfaces, not world-UV
//     terrain — KI-25; rock chunks can bind detail_rock the same way.)
o.normal_strength = 1.0
o.roughness = terrain.chunk_mean_roughness(tex)
o.specular = 0.04
o.env_reflect = 0.03
o.hemi = .Some(gpu3d.Hemi.new([0.18, 0.25, 0.38], [0.06, 0.055, 0.045]))
o.fog = fog
rt.draw_mesh(chunk_gpu_mesh, cam, o)?

// 4. Vegetation density from location data (vegetation polygons per cell):
let grid = terrain.density_from_cells(w, h, ox, oz, cell_m, ref_trees_per_ha, samples)
let dp = terrain.DensityParams { grove_threshold: -1.0, ..terrain.DensityParams.default() }
terrain.density_set_grid(mut dp, move grid)
// scatter: accept when rand < terrain.tree_density_grid(hf, dp, x, z)
// species: terrain.species_weights_at(grid, x, z) (class_k / weights) —
// grid term is 0 outside the grid rectangle.
```

## Non-goals (v0.4.0)

- No GPU/web/IO/app concerns: upload, batching, shadows, noise/ambient
  occlusion are the renderer's job; no sky or app vocabulary.
- No DEM decoder, terrarium tile fetch, projection or georeferencing in this
  library: `DemGrid` is a plain f32 grid in absolute metres over a square
  flat-earth window; decoding Mapzen tiles belongs to `dem` / `geodesy`.
  No no-data sentinel, non-square or tiled/streaming grids.
- No hydraulic erosion, sediment transport, river networks, water or
  simulation: DEM heights are never reshaped (micro-detail is ≤ 1 m and off
  by default); the procedural path keeps fBm + ridged + warp + terraces +
  Jacobi thermal erosion only.
- **No z16 near-inset DEM** (v0.4.0): the terrarium source returns 404 at z16
  and z15 adds only +2–3 % relief — dropped, see KI-23.
- No interior spanning or cut-and-fill for roads/kerbs/sidewalks; ribbons
  follow `height_at` (lifted by `lift_m`), and `junction_fillet` is skipped
  (KI-18).
- **Triplanar only at bake time on steep texels** (rock/scree); no vertex-space
  triplanar, no multi-ring tiling atlas, no per-biome material tiles or detail
  tiles; detail normal+height tiles are world-UV normal perturbation (no
  parallax on world-UV terrain — KI-25).
- No runtime texture upload of the 21 MiB material tile set (bake-time only);
  no network access in the library or tests.
- No vegetation scatter model / spacing / instance transforms: `DensityGrid`
  gives density + one cover class + fixed species weights; no fractional class
  mix, crown size or veg fraction (KI-24).
- No collision, physics, navigation or LOD switching policy beyond the ring
  ladder and skirt seams.
- No foliage/rock/grass meshes (use `flora` for trees); placement helpers only.

## Named second consumers

- **map app / top-down map tiles** — heightfield + `normal_at`/`slope_at`
  for hillshade, splat bake for map colours, `road_distance_to` for
  placement/cut masks.
- **trail planner** — `height_at`/`slope_at` profiles along routes,
  `road_distance_segments` buffers, `pad_fit` for camp/shelter footprints.
- **landscape 3D scenes** — `chunk_meshes` + `bake_chunk_material` +
  `drape_road` + `tree_density`/`grass_density` generic ground layer (not
  tied to any sky app; usable by any gpu3d/Three.js viewer).

## Testing

- `tests/terrain_tests.blood` — **48 pure tests** (27 carried from v0.2.0 +
  9 from v0.3.0 + 12 new in v0.4.0): determinism, bilinear/bicubic math,
  finite-difference gradient vs `normal_at`, DEM validation, ring/ladder and
  tri budgets, mesh validity/finite/winding/area, vertex heights and normals,
  skirt vertex geometry, centre-cap/no-polar-pinch, seam chord gaps vs skirt
  depths, splat classes (flat grass / steep rock / high snow / snow-off / dry
  bias / gravel bands + normalized weights), bake ranges, normal-map unit
  length + roughness packed alpha, per-material roughness ordering + wet bias,
  detail non-uniformity + anti-tiling (chunk A ≠ chunk B, same chunk
  identical), PNG encoders + fixture byte equality (albedo/normal/rough/ORM),
  texture memory budget, road flush/width/uv/winding/crown, curved smoothing
  no folds, road distance/marking helpers, placement rules, density
  gates/pads/exclusions, `pad_fit`, Bounds helpers, plus v0.3.0: **DEM-grid
  fixtures** (Chicago/Golden resample to 1024² absolute metres, base/relief/max
  error ≤ cell + 2 m, determinism, Golden steep fraction), invalid-grid
  fallback + micro-detail bounds/clamping/determinism, ORM ranges/metal 0/
  per-class roughness + AO slope agent, detail-overlay 512² tileable luma
  stats/seams/determinism/PNG fixture, far-ring 512×48 silhouette chord
  reduction, `offset_polyline` miter/round-trip, kerb L-prism
  heights/width/clamps/300 tris per 100 m, sidewalk crown/curb join/200 tris
  per 100 m; plus **v0.4.0**: procedural fallback tile determinism/validity,
  CC0 fixture tiles decode + seam metric + normal/ORM validity + 21 MiB set
  bytes + 1024² detail fixture hashes, `surface_maps` determinism + heights
  untouched, `splat_v4_at` normalized sums + slope/snow/dry-bias response, v4
  bake determinism + heights byte-identical + ranges, triplanar cliff switch
  (synthetic 35° differs; flat identical), detail tile rebuild from materials,
  DEM fixture FNV height hashes pinned, DensityGrid set/query/validity,
  max-per-cell rule with nested polygons, `tree_density_grid`
  identity/multiplication, class mapping + species weights.
- Fixtures: `tests/fixtures/terrain_measured.json`, `chunk_albedo.png`,
  `chunk_normal.png`, `chunk_rough.png`, `chunk_orm.png` (v0.4: baked with
  `bake_chunk_material_v4` from the CC0 tiles), `detail_overlay.png` (v0.3
  legacy luma, seed 7), `materials/mat_<kind>_{albedo,normal,orm}.png` (21
  tiles, 512²), `materials/detail_ground.png` + `detail_rock.png` (1024²),
  `materials/SOURCES.md` + `NOTES.md`, and
  `tests/fixtures/dem/{chicago,golden}_z14_512.f32` (+ `dem_fixtures.json`,
  `NOTES.md`). Generated by `scripts/gen_material_tiles.py` (CC0 tiles),
  `blood run --release terrain.main` (chunk PNGs + measurement JSON) and
  `scripts/gen_dem_fixtures.py` (DEM grids); provenance and numbers in
  `tests/fixtures/NOTES.md`, `materials/SOURCES.md` and `dem/NOTES.md`.
- Fresh workspace copy verification: `blood check .` ok;
  `BLOOD_NO_VERDICT_CACHE=1 blood test .` → **48/48 passed**.

## Known issues

See `docs/known-issues.md` (KI-1..KI-26): analytic erosion approximation,
texture memory/bake cost, polar-ring pinch handling, uniform Catmull-Rom road
overshoot, simple markings, visual residuals from the v0.1 sheet review,
DEM-grid cell/fixture limits, no DEM erosion, ORM/detail limits, ribbon
limits and the skipped junction fillet; v0.4.0 adds KI-19 (CC0 tile
calibration/provenance + honest vision ratings), KI-20 (triplanar neutral on
Golden), KI-21 (DEM curvature/flow approximations), KI-22 (fixed
macro/meso/micro rules), KI-23 (z16 dead, no inset), KI-24 (DensityGrid
resolution/laws + `grid` field API note), KI-25 (detail tile world scale,
no world-UV parallax, art rating) and KI-26 (material tiles build-time only,
21 MiB, dev script deps).
