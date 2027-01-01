# terrain

Use when you need deterministic terrain as data for a 3D app: heightfields
from a **real DEM grid in absolute metres** (`DemGrid` →
`heightfield_from_dem_grid`, with `base_elevation`/`relief_m` and optional
≤1 m micro-detail) or the seeded procedural fallback (fBm/ridged heightfields
with analytic height/slope/normal queries), crack-free polar-ring chunked LOD
meshes (5 rings, 105,376 tris, optional far-ring 2048×512 preset), **material
v4** per-chunk baking from 10 tileable CC0 PBR materials (grass v7 lawn tile /
dry grass / soil / scree / rock / gravel / snow + v0.7.0 scanned **asphalt
1024²**, **concrete pavers**, **dry-biome ground mix**; bake-time splat with
slope / altitude / curvature / flow masks, biome palette, triplanar cliffs,
DEM cavity AO, macro/meso/micro variation, 34 m + 9 m lawn macro and ORM maps),
pure **road-wear rules** (wheel-track polish, kerb grime, gutter streaks +
RGBA mask bake), 2 × 1024² **detail normal+height tiles** (gpu3d v0.14 slot 9 normal mode +
parallax alpha, 32 m world tile) plus the legacy 512² luma detail overlay,
draped road ribbons with marking helpers, **kerb / sidewalk ribbons + polyline
offset** for road edges, **road-network helpers** (junction graph from
polylines, per-class widths, junction polygons with corner fillet arcs,
`junction_polygons_clustered` trim-clamped/fork-capped/loop-aware merged
junction rings with exact strip clipping, watertight strips, kerb/sidewalk
loops that stop at junctions and follow the arcs, trimmed markings + stop bars
+ zebra, ear-clipped junction surfaces) and
placement/density helpers including a **vegetation `DensityGrid`**
(`density_from_cells` max-per-cell rule, `class_at`, `species_weights_at`,
`tree_density_grid`). Pure L1 library; no GPU, I/O, services or failures.

Status: **v0.10.0 — `building_base.blood`: `edge_profile` (footprint edge sampled at terrain grid-line crossings, exact bilinear extremes), `building_base_profile(hf, ring_xz) -> (datum_m, foot_m)`, `building_seat -> (base_m, fill_m)`; v0.9.2 — `trimmed_kerb_sidewalk` guards degenerate junction rings (`mut_to < high_index` skips the corner gap; was an integer underflow trap on real OpenMapTiles road networks). v0.9.1** (Blood 0.0.19, macOS arm64; Wave 16 Phase 0 KL-t). Pure
library: no `needs`, no failures, no I/O. Dependencies `geom` and `png`
(`Dep { name: "geom" }`, `Dep { name: "png" }`; `png` is only used for
`png.Image` return types — callers call `png.encode`). No app/sky vocabulary,
no `dem` dependency (plain f32 grid input). **v0.9.1 content fixes:**
- **Kerbstone joint contrast**: an 18 mm joint band with an 8.1 mm dark core
  (`ROAD_KERB_JOINT_BAND_M`, `ROAD_KERB_JOINT_DARKEN` 0.38) on the kerb lane;
  `road_lane_kerb_joint_dn` measures **43.4 DN** against the stone face at the
  `kerb_straight` view texel (128 columns/m, 7.8 mm) — gate
  `ROAD_KERB_JOINT_CONTRAST` 12 DN, pinned as `joint_dn` in the manifest.
- **Tactile pads per crossing**: `TACTILE_PADS_PER_CROSSING` 1 — one straight
  0.6 m-deep pad per crossing approach (`TACTILE_PAD_DEPTH_M`), width = the
  crossing width, tangent-aligned at the zone station; corner return arcs get
  no tactile ribbon (`KerbSidewalkMesh.tactile_pads`).
- **Corner-fan UV**: `RoadFanUv.{ArcLength, Radial}` + `sidewalk_fan_uv`;
  `ArcLength` (default) maps `u = column_arc / 2.4 m`, `v = radial / 2.4 m`, so
  the paver texel stretch is **1.000** across the fan (`sidewalk_fan_stretch`,
  gate 1.25); the legacy `Radial` mapping measures 1.200 on the same mesh.
- **Markings sharpness**: `road_lane_paint` bakes at **2× texel density**
  (`ROAD_PAINT_TEXEL_SCALE`, 512 → 1024²); `road_lane_edge_gradient` pins the
  hard paint edge at **169.3 DN/px** (`edge_dn`, gate 120).
- **Junction paint retired (KI-W15-1)**: `MarkingRole` is only `StripDecal`;
  `road_markings_trimmed` emits stop bars / zebra crossings **inside** the
  junction polygon (`decal = true`, `lift = 0`, `junction_decals`), and
  `junction_surface_mesh` always uses the clean apron lane (the legacy `paint`
  flag no longer switches UVs; `junction_paint_uvs` is kept for v0.9.x
  callers, removal in v1.0).
v0.9.0 added **kerb arc-length UVs** (`KerbUv.{ArcLength, Legacy}`,
`ROAD_KERB_JOINT_M` 1.0 m), the **gutter pan** lane
(`ROAD_UV_ROLE_GUTTER`), the **dropped-kerb redesign** (flush 0.0 m lip,
1.75 m ramp) and the road-tile atlas (asphalt / apron / gutter / kerb
stone-joint / tactile / paint lanes, PNG twins + manifest).
- **Wear normal** (`road_wear_apply_normal`): wheel polish flattens the normal,
  kerb grime / gutter streaks roughen it (ORM roughness already existed).
- **Nested `DemPatch`** contract (`DemPatch`, `dem_patch_sample`,
  `dem_grid_sample_nested`, `dem_grid_sample_at`): a 1 m near patch over the
  10 m base grid, highest priority wins; 3DEP Golden is Wave 16 data.
v0.8.0 added the road-ground detail set (spike 0T): an 8-column kerb profile
(0.30 m concrete gutter pan 5 mm above the asphalt + 0.15 m kerbstone) and
planar per-apron UVs
 (`apron_uv_mode` / `apron_frame` / `apron_strip_uvs`, widest approach frame,
u squeezed 0.15–0.85 so no kerb-edge grime or gutter streak lands on a
junction), **shipped road-wear gains** (`ROAD_WEAR_WHEEL_GAIN` 0.45 in the
0.42–0.48 window, 0.60 m wheel band, kerb/gutter 0.30, 0.60 m edge ramp;
`road_wear_albedo_mult` / `road_wear_apply_albedo_v8` /
`road_wear_apply_roughness_v8`), and the **ribbon safety clips**
(`clip_sidewalk_over_carriageway` 35.6 % → 2.0 % sidewalk vertices over the
carriageway on `chicago_res`, `clip_ribbon_long_edges`, and
`clip_ribbon_over_junctions` which removes the 0T SW-corner paver tongue;
2,575 tris / 2,152 m² clipped at the default). v0.7.0 adds: **10 scanned CC0 tile
sets** — scanned **asphalt_05** aggregate 1024² at 8 m (roads,
1.28 px/cm, 10 m high-pass 10.5 DN ≥ 8 gate), **concrete_pavers_02** 512² at
2.4 m (sidewalks/kerbs), **rocky_trail_02 + 30 % brown_mud_dry** dry-ground
mix 512² at 4 m (tile R−G +20.41 DN), **rock_face_03** refresh (luma 0.380,
sat 0.166, normal XY 1.10, hp 0.40), and **Grass004 lawn tone v7** (tile mean
R/G 1.00, B/G 0.62 → chroma ×0.22, luma 0.400; capture-tone G−R +14.34 DN,
sat 0.159; pure `lawn_tone_v7` + calibration constants); **`biome_ground_for`**
(dry/lush `GroundPalette` by WorldCover dominant class; `bake_chunk_material_v4_palette`);
**`road_wear_for` / `road_wear_at` / `road_wear_masks`** (wheel-track polish
−0.128 roughness at full polish, longitudinal variation, kerb grime, gutter
streaks; RGBA mask channel contract); KI-37 resolved as **not library-side**
(sun-angle specular glint, kept/accepted), KI-38 (wear coverage/model limits)
and KI-39 (asphalt pore-slip risk) filed. All v0.6.0 and earlier APIs and
legacy outputs stay unchanged; the v0.6.0 fixtures for unchanged kinds remain
byte-identical (detail_ground, grass normal/orm).

## Contract

Everything lives in `namespace terrain` across `src/terrain.blood` (noise +
heightfield + queries), `src/dem_grid.blood` (DEM-grid heightfield path),
`src/mesh.blood` (polar ring LOD meshes + texture budget),
`src/material.blood` (v0.1–v0.3 procedural splat + baked chunk textures + ORM
+ legacy detail overlay), `src/material_v4.blood` (v0.4 material tiles, splat
v4, triplanar/cavity/macro bake, detail normal+height tiles),
`src/roads.blood` (draped roads + markings + road distance + kerb/sidewalk
ribbons + polyline offset), `src/roads_network.blood` (v0.6.0 road-network
graph, junction polygons + clustered junction merges, trimmed strips,
kerb/sidewalk loops + chamfers, trimmed markings, draped junction surfaces;
v0.8.0 kerb profile / apron UVs / ribbon safety clips; v0.9.0 ArcLength kerb
UVs, gutter lane, tactile strips, decal markings, apron/paint junction UVs),
`src/road_tile.blood` (v0.9.0 road-tile atlas lanes + PNG/manifest bake)
and `src/placement.blood` (point rules, density
maps, building pads, vegetation DensityGrid), `src/wear.blood` (v0.7.0 road
wear rules + RGBA mask bake, v0.8.0 shipped gains, v0.9.0 wear normal). World units are metres, +Y up;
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
- **v0.9.0 nested near-patch contract.** `DemPatch { grid: DemGrid,
  origin_x, origin_z, cell_m, priority }` places a
  higher-resolution grid over a region of the base `DemGrid` (its own
  placement, so `grid.origin_*`/`grid.cell_m` may differ):
  - `dem_patch_valid(p) -> bool` — valid height array + positive finite
    placement; `dem_patch_covers(p, x, z) -> bool` — inclusive extent with half
    a cell of tolerance.
  - `dem_patch_sample(patches, x, z) -> Option<f64>` — highest `priority`
    covering patch (ties keep the lower patch index; deterministic), `.None`
    when no patch covers the point.
  - `dem_grid_sample_nested(grid, patches, x, z) -> f64` — the patch sample or
    the base grid bilinear sample; `dem_grid_sample_at(grid, x, z)` exposes the
    base sampler. Fixture: a synthetic 1 m patch over the 10 m base grid
    (`tests/roads_v9_tests.blood`); 3DEP Golden 1 m data is Wave 16 content.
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

Ten tileable PBR materials (`MAT_GRASS 0`, `MAT_DRY 1`, `MAT_SOIL 2`,
`MAT_SCREE 3`, `MAT_ROCK 4`, `MAT_GRAVEL 5`, `MAT_SNOW 6`, v0.7.0
`MAT_ASPHALT 7`, `MAT_CONCRETE 8`, `MAT_DRY_GROUND 9`; `MAT_COUNT 10`) with
three maps each:

- `albedo` RGBA8 sRGB, A = 255
- `normal_height` RGBA8: RGB = tangent-space micro normal (`n*0.5+0.5`, +X =
  +u, +Y = +v rows, +Z out), A = micro height 0.5-centred (`metres =
  (A/255 − 0.5)·2·mat_height_amp_m(kind)`)
- `orm` RGBA8: R = AO, G = roughness, B = 0 (metal, dielectric), A = 255

World tile size `mat_tile_m(kind)`: grass/dry/dry_ground 4 m, soil 3 m, scree
5 m, rock 8 m, gravel 2.5 m, snow 6 m, asphalt 8 m, concrete 2.4 m; tile
resolution: asphalt 1024² (1.28 px/cm), every other kind 512² (e.g. concrete
2.13 px/cm, dry_ground 1.28 px/cm, grass 1.28 px/cm); `mat_height_amp_m`:
0.050 / 0.045 / 0.040 / 0.075 / 0.130 / 0.022 / 0.070 / 0.012 / 0.030 / 0.055 m;
`mat_normal_scale`: 0.55 / 0.50 / 0.65 / 0.75 / 0.80 / 0.80 / 0.60 / 0.85 /
0.85 / 0.60; `mat_name(kind)` returns the kind string.

**Sources (CC0).** The shipped tile art is nine Poly Haven photogrammetry
sets and one ambientCG procedural PBR set, all CC0 1.0, rasterised by
`scripts/gen_material_tiles.py` (dev-only; Pillow + numpy; network at
generation only; URLs + pinned sha256 in `scripts/material_sources.json`;
outputs + derivation in `tests/fixtures/materials/SOURCES.md`):
`Grass004` (grass, ambientCG 1K-JPG zip sha `4b63495f459db848…`, Color
`9e1c60da…`, NormalGL `8014a81d…`, Rough `70658098…`, Disp `8268bbb7…`),
`grass_ground` (dry), `farm_soil` (soil), `rocks_ground_03` (scree),
`rock_face_03` (rock, v0.7.0 calibration), `rock_ground` (gravel), `snow_02`
(snow), v0.7.0 **`asphalt_05`** (asphalt, 1K maps, sha pinned in
`material_sources.json`), **`concrete_pavers_02`** (concrete) and
**`rocky_trail_02`** + grain **`brown_mud_dry`** (dry_ground, 70 % / 30 % mix).
Per tile: albedo = source diffuse (wrap-resized), tone-calibrated (chroma →
target saturation, gain → target luma); normal = source `nor_gl` wrap-resized,
XY scaled per kind and renormalised, green inverted (GL +Y up → library v-down);
height (normal A) = source displacement p1..p99 stretch; ORM R = height-cavity
AO (periodic box blur r=8 px / 0.22 · 0.70, clamp 0.35..1), G = source
roughness, B = 0. Tile bytes: 3 × 3 × 1024² × 4 (asphalt) + 9 × 3 × 512² × 4 =
**40,894,464 B (39.0 MiB)** raw, build-time only (never uploaded; committed
PNGs 25,611,404 B = 24.4 MiB, 32 PNGs incl. both detail tiles), +18.9 MiB
raw / +10.4 MiB on disk vs v0.6.0.

**v0.7.0 scanned sets + lawn tone v7 (Wave 13 0M calibration).** Measured on
the committed fixtures (`v07_tiles` in `terrain_measured.json`):

| kind | source | n | tile_m | luma | sat | R−G / capture |
|---|---|---|---|---|---|---|
| asphalt | Poly Haven asphalt_05 | 1024² | 8.0 m | 0.190 | 0.112 | 10 m high-pass **10.5 DN** ≥ 8 gate (was 2.3 DN procedural); capture G−R +4.14 |
| concrete | Poly Haven concrete_pavers_02 | 512² | 2.4 m | 0.560 | 0.103 | hp gain 0.60; capture G−R +12.71 |
| dry_ground | rocky_trail_02 70 % + brown_mud_dry 30 % | 512² | 4.0 m | 0.461 | 0.442 | tile R−G **+20.41 DN** (capture ≈ +8.9, 0M); capture-tone projection −1.71 G−R / sat 0.407 |
| rock (refresh) | Poly Haven rock_face_03 | 512² | 8.0 m | 0.380 | 0.166 | normal XY 0.80 → 1.10, hp 0.40, rms 0.020 |
| grass (v7) | ambientCG Grass004 | 512² | 4.0 m | 0.398 | **0.096** | tile mean R = G = 102.44, B 93.54 (B/G 0.913); capture G−R **+14.34**, sat **0.159** (v0.6.0: +15.8 tile / sat 0.42; capture was +31.5 / 0.545 at 0M) |

Asphalt composition: calibrate (0.190, 0.100) → high-pass 1.80 about a 2 px
Gaussian → recalibrate; normal XY 1.30; ORM as above (mean rough 0.86, AO
0.815). Concrete: calibrate (0.560, 0.100) → hp 0.60 → recalibrate; normal XY
1.40. Dry ground: rocky_trail_02 warm-calibrated (0.500, 0.200; R>G>B balance)
plus brown_mud_dry high-pass ×1.2, 70/30 mix → R gain `(mG + 8/255)/mR`, B ×0.94
→ warm push R ×1.10, B ×0.92 → **+20.4 DN**; normal/height/roughness from
rocky_trail_02. Rock refresh: (0.380, 0.160), normal XY 1.10, hp 0.40. The
other six kinds are byte-identical to v0.4.0/v0.6.0 except grass albedo.
**Lawn tone v7** is the pure function `lawn_tone_v7(rgb, tile_mean_rgb)` with
exposed constants `LAWN_TONE_V7_R_RATIO 1.00`, `LAWN_TONE_V7_B_RATIO 0.62`,
`LAWN_TONE_V7_CHROMA 0.22`, `LAWN_TONE_V7_TARGET_LUMA 0.400`,
`TERRAIN_CAPTURE_TONE_{R,G,B} 0.88/1.02/0.94`, gates
`LAWN_TONE_V7_CAPTURE_G_MINUS_R_{MIN,MAX} 12/20` and
`LAWN_TONE_V7_CAPTURE_SAT_MAX 0.35`, plus `lawn_v7_capture_probe(rgb)`. The
generator applies the identical transform to the quantised Grass004 tile
(byte-exact with the 0M sweep). **Biome palette**: `@derive(Copy, Eq) struct
GroundPalette { dry, grass_kind, dry_kind }`, `GroundPalette.lush()` /
`.dry_biome()`, `biome_ground_for(dominant_class: u8)` (WorldCover
`CLASS_NONE 0` / `CLASS_SCRUB 2` → dry palette; grass/tree/built/water →
lush), `dominant_class_from_fracs([f64; 6])`, `biome_ground_for_fracs`,
`ground_palette_kind(pal, kind)` (grass/dry slots remapped only), and
`bake_chunk_material_v4_palette(hf, chunk, params, m, sm, pal)` — `.lush()`
is byte-identical to `bake_chunk_material_v4`; `.dry_biome()` bakes the Golden
ground palette (flat 1700 m chunk mean R−G ≥ +8 DN). The v0.6.0 Grass004
tile/bake test is updated to v7 (tile R/G 1.00, B/G 0.9135, luma 0.398,
capture G−R 14.3, sat ≤ 0.35). New kinds' procedural fallbacks
(`mat_tile_new`, `mat_set_new`) exist and stay ~1.7/5 art (KI-19).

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
  texel: tile samples at footprint-matched mips (v0.6.0 KI-34: texel footprint
  is `max(2π·rad / w, radial row step)` using the texture width `w`, not
  `chunk.segments`), triplanar rock/scree on steep texels
  (`w_cliff = smoothstep(cliff_slope, cliff_slope+0.10, slope+noise)`,
  (x,h)/(z,h) planes blended by |n.x|,|n.z|), tile-normal slopes projected onto
  the ring tangent frame (`-slope·normal_strength`), macro 900/420 m + meso
  60/18/6 m + **v0.6.0 lawn macro** (34 m + 9 m: luma ×1±(0.16·l1+0.09·l2),
  R/B green↔straw drift `±(0.30·l1+0.16·l2)` weighted by `sw.grass·(1−w_cliff)`)
  + band-limited micro bands (10/3.4/1.2/0.5 m faded by
  `smoothstep(2·foot, 4·foot, λ)`), ORM R = tile AO × DEM cavity AO ×
  (1 − 0.12·steep) clamped 0.35..1, G = blended tile roughness, B = 0.
  **Heightfield contract (KI-33):** pass an **absolute-metre** heightfield
  (e.g. `heightfield_from_dem_grid`); snow / high-altitude outcrop rules
  compare `height_at` against `snow_alt_m`. Slope, curvature, flow and every
  macro field are shift-invariant, so geometry meshes may stay on the
  origin-shifted heightfield while this bake uses the absolute one. Returns
  the same `ChunkTex` as v3 (`chunk_*_png`, `chunk_mean_roughness`,
  `chunk_tex_*_bytes` helpers apply unchanged).
- `mat_set_bytes(m: view MatSet) -> u64` — base bytes summed per kind from
  each tile level's own `n` (`3·n²·4`; v0.7.0: 40,894,464 B = 39.0 MiB).
- v0.7.0 **lawn tone v7 / biome palette**: `lawn_tone_v7(rgb, tile_mean_rgb) ->
  [f64; 3]`, `lawn_v7_capture_probe(rgb) -> [f64; 3]`, constants above;
  `@derive(Copy, Eq) struct GroundPalette { dry, grass_kind, dry_kind }`,
  `GroundPalette.lush()`, `GroundPalette.dry_biome()`,
  `biome_ground_for(dominant_class: u8) -> GroundPalette`,
  `dominant_class_from_fracs(fracs: [f64; 6]) -> u8`,
  `biome_ground_for_fracs(fracs: [f64; 6]) -> GroundPalette`,
  `ground_palette_kind(pal: GroundPalette, kind: u64) -> u64`,
  `bake_chunk_material_v4_palette(hf, chunk, params, m, sm, pal: GroundPalette)
  -> ChunkTex`.
- Heights are **byte-identical**: baking never mutates `hf.heights` (FNV
  `12492395923984373128` Golden / `17359076287340344659` Chicago identical
  before/after, 0/64 `height_at` mismatches; KI-14). Measured 5-ring release
  bake with the v0.7.0 10-kind set (1024² asphalt + nine 512²):
  **Golden 1,910 ms**, **Chicago 2,599 ms** (v0.6.0 was 1,176 / 1,340 ms; the
  1024² asphalt tile adds ~0.7–1.2 s of tile sampling; `terrain_measured.json
  v4_bakes` carries the current numbers).
  Speckle probe (spike 0e): ring-1 flat luma residual after 3×3 blur 0.0586
  (v3) → 0.0016 (v4) = −97 %; cliff/flat high-frequency ratio 0.62–0.68
  (≤ 1.5); grazing stretch 1.00–1.04 (KI-20: triplanar is neutral on Golden's
  ring 3–4 cliffs, mechanism verified on a synthetic 35° plane). The v3
  `bake_chunk_material` is kept unchanged (its fixture bytes/tests still pass).

### Road wear rules (`src/wear.blood`, v0.7.0 + v0.8.0 gains)

Pure field functions + baked RGBA masks for the road ribbon bake/draw path
(Wave 13 0M: v0.6.0-style constant bands read as stripes; wheel polish must be
**roughness-driven** rather than mostly albedo).

| quantity | rule | constant |
|---|---|---|
| wheel tracks | 2 lanes at 25 % / 75 % of width, 4 tracks at ±0.35 m, **0.60 m band in v0.8.0** (core 0.21 m, feather to 0.30 m; was 0.50 m), lateral wander ±0.20 m, intensity floor 0.40 with ~22 m + ~6 m longitudinal noise | `ROAD_WEAR_WHEEL_OFFSET_M 0.35`, `ROAD_WEAR_WHEEL_HALF_M 0.30` |
| wheel polish | roughness −= **0.128**·R (0.86 → 0.732 at full polish), albedo ×= 1 + 0.06·R | `ROAD_WEAR_WHEEL_ROUGH_DELTA 0.128`, `ROAD_WEAR_WHEEL_ALBEDO_GAIN 0.06` |
| kerb grime | 0.25 m band at both edges × (0.55 + 0.45·noise), albedo ×= 1 − 0.22·G, roughness += 0.10·G | `ROAD_WEAR_KERB_BAND_M 0.25`, `ROAD_WEAR_KERB_DARKEN 0.22`, `ROAD_WEAR_KERB_ROUGH_GAIN 0.10` |
| gutter streaks | 0.16 m edge band × broken lengthwise streak (0.25 + 0.75·smoothstep noise), albedo ×= 1 − 0.12·B, roughness += 0.04·B | `ROAD_WEAR_GUTTER_BAND_M 0.16`, `ROAD_WEAR_GUTTER_DARKEN 0.12`, `ROAD_WEAR_GUTTER_ROUGH_GAIN 0.04` |

**Mask texture contract (RGBA8, `u` across the carriageway 0..1, rows along
the strip `v_m = (py + 0.5)/h · length_m`): R = wheel polish, G = kerb grime,
B = gutter streak, A = 255.** Apply `roughness' = clamp(roughness +
roughness_delta, 0.05, 1)` and `albedo' = albedo · (1 + albedo_gain)` from
`RoadWearSample` (helpers `road_wear_apply_albedo`, `road_wear_apply_roughness`).

- `road_wear_for(width_m: f64, length_m: f64, seed: u64) -> RoadWear` (width
  clamps 3.0..20.0 m, length ≥ 1 m; `@derive(Copy) struct RoadWear { width_m,
  length_m, lane_offset_m, wheel_half_m, wander_m, coeff_var_min, kerb_band_m,
  gutter_band_m, seed }`).
- `road_wear_at(w: RoadWear, u: f64, v_m: f64) -> RoadWearSample` — pure,
  deterministic sample (`@derive(Copy) struct RoadWearSample { wheel, kerb,
  gutter, roughness_delta, albedo_gain }`).
- `road_wear_masks(w: RoadWear, tex_w: u64, tex_h: u64) -> WearMasks`
  (`struct WearMasks { w, h, width_m, length_m, rgba: Vec<u8> }`) and
  `road_wear_png(m: WearMasks) -> png.Image`.
- Measured on a 4 m × 8 m strip, 256×512 mask, seed 4242 (`v07_wear` in
  `terrain_measured.json`): wheel mean 0.328 / coverage >0.05 **0.484**;
  kerb mean 0.068 / coverage **0.111** (0M blurred band measured 0.149);
  gutter mean 0.024 / coverage 0.068; wheel-track mean 0.749 with
  longitudinal **CV 0.141** (was constant in v0.6.0 bands); peak wheel 0.909
  at a fixed track sample (Δroughness −0.116; −0.128 at exact track centre),
  roughness 0.86 → 0.744 sampled; kerb edge mask 0.890, combined edge albedo
  gain −0.269. Limits: KI-38 (2-lane 25/75 model only; coverage/band
  parameters approximate; the mask applies to the carriageway strip, not
  junctions; no traffic-load or tire-stripe model).
- **v0.8.0 shipped gains (spike 0T; KI-42):** `ROAD_WEAR_WHEEL_GAIN_MIN 0.42`,
  `ROAD_WEAR_WHEEL_GAIN 0.45`, `ROAD_WEAR_WHEEL_GAIN_MAX 0.48` — the 0T
  prototype at gain 0.62 measured +32.3 DN at 10 m and overshot on junction
  aprons, so the shipped default is the mid of the 0.42–0.48 window (≈ 20–22 DN
  against the scanned 0.190-luma asphalt). `ROAD_WEAR_KERB_GAIN` /
  `ROAD_WEAR_GUTTER_GAIN 0.30`, `ROAD_WEAR_EDGE_BAND_M 0.60`,
  `ROAD_WEAR_EDGE_GAIN 0.34` (quadratic edge ramp), `ROAD_WEAR_ROUGH_GAIN 1.15`
  (wheel roughness −0.128 → −0.147) and `ROAD_WEAR_WHEEL_ALBEDO_DN 15.0` (the
  AC7 contrast gate).
- **v0.8.0 apply helpers:** `road_wear_albedo_mult(s: RoadWearSample, u: f64)
  -> f64` = `(1 + 0.45·wheel − 0.30·kerb − 0.30·gutter) · (1 − 0.34·edge²)`
  with the edge term 0 for `u` 0.15–0.85, so a junction-apron u (from
  `apron_strip_uvs`) gets no kerb-edge darkening; `road_wear_albedo_mult_gain`
  sweeps the gain; `road_wear_apply_albedo_v8(s, albedo, u)` and
  `road_wear_apply_roughness_v8(s, roughness)` clamp the result. The v0.7.0
  mask contract (`road_wear_at`, `road_wear_apply_albedo`,
  `road_wear_apply_roughness`) is unchanged and stays the raw-mask path.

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
  `detail_ground.png` (1024², 2,065,135 B, sha `09ad2c7e7041ed0d…`, height
  mean 0.4586 std 0.1561 — Grass004 + specks + KI-34 mip fix) and
  `detail_rock.png` (1024², 683,956 B, sha `b8309b48…`, height mean 0.5551
  std 0.2135). Detail tile stays 32 m world / strength 0.5 (KI-35). 2 × 4 MiB
  = **8.0 MiB** runtime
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

### Road network (`src/roads_network.blood`, v0.5.0)

Wave 11 Phase 5.2a + Wave 12 Phase 3b: pure road-network helpers that replace
per-way independent ribbons at junctions. Pipeline:
`road_network_from_polylines` → **`junction_polygons_clustered`** (v0.6.0; the
v0.5.0 `junction_polygons` remains as the unmerged compatibility entry) →
`trimmed_road_strips` / `trimmed_kerb_sidewalk` / `road_markings_trimmed`
(+ `junction_surface_mesh` for the junction asphalt). Legacy `drape_road` /
`kerb_ribbon_mesh` / `sidewalk_ribbon_mesh` are unchanged (byte-identical,
pinned hashes in the tests).

**Class widths (`LANE_CLASS_*`, `road_width_for_class`, `road_class_name`).**

| class | const | default m | override range m | centre line |
| --- | --- | --- | --- | --- |
| unclassified | `LANE_CLASS_UNCLASSIFIED` 0 | 6.5 | 5.5–8.0 | yes (width >= 6.0) |
| service | `LANE_CLASS_SERVICE` 1 | 5.0 | 4.5–6.0 | never |
| residential | `LANE_CLASS_RESIDENTIAL` 2 | 7.0 | 6.0–8.0 | yes |
| living_street | `LANE_CLASS_LIVING_STREET` 3 | 6.0 | 5.0–6.5 | never |
| tertiary | `LANE_CLASS_TERTIARY` 4 | 8.5 | 7.0–10.0 | yes |
| secondary | `LANE_CLASS_SECONDARY` 5 | 11.0 | 9.0–13.0 | yes |
| primary | `LANE_CLASS_PRIMARY` 6 | 14.0 | 11.0–17.0 | yes |
| footway | `LANE_CLASS_FOOTWAY` 7 | 0.0 | path-only (0) | never |

- `road_class_min_width(class)`, `road_class_max_width(class)`,
  `road_width_clamped(class, width_m)` (`<= 0` / non-finite → class default;
  footway always 0), `road_is_path_class(class)` (footway: no carriageway, no
  junction polygon, no strip, no kerb, no markings),
  `road_class_has_center_line(class, width_m)` (residential / tertiary /
  secondary / primary / unclassified with `width >= 6.0`; never service,
  living street or footway), `road_class_name(class)` (unknown codes ≥ 8 fall
  back to unclassified; `LANE_CLASS_COUNT = 8`).
- `RoadWay { points_xz, class, width_m, oneway }`; constructors
  `road_way(points_xz, class)` (class default width, two-way) and
  `road_way_width(points_xz, class, width_m, oneway)`.

**Graph — `road_network_from_polylines(ways: Vec<RoadWay>) -> RoadNetwork`.**
Vertices of different ways within `0.5 m` become one node (shared OSM junction
vertices; consecutive vertices of the same way are never merged); a way
endpoint within another way's carriageway half-width `+ 0.25 m` of that way's
interior segment snaps onto the projection point and inserts a node into the
other way (T junction); ways split at every shared node; half-ways shorter
than `1 m` are dropped; crossings without a shared node or a qualifying
endpoint stay unmerged. `RoadNetwork { nodes, half_ways }`:
`RoadNode { id, x, z, incident: Vec<NodeIncident> }` (`NodeIncident { half_id,
at_from, class }`), `RoadHalfWay { id, from, to, points_xz, class, width_m,
oneway, length_m, source_way }`. Deterministic order: nodes by first
appearance, half-ways by (way, chunk). `network_stats(network) -> NetworkStats`
(`nodes, junctions [>= 3 carriageway half-ways], dead_ends [1], pass_through
[2], half_ways, path_half_ways, total_length_m, carriageway_length_m,
path_length_m, carriageway_area_m2, min_width_m, max_width_m`).

**Junction polygons — `junction_polygons(network, opts: JunctionOpts) -> Vec<Junction>` (v0.5.0-compatible, unmerged) and `junction_polygons_clustered(network, opts: JunctionOpts) -> Vec<Junction>` (v0.6.0).**
One `Junction` per node with at least one carriageway approach (path-only
approaches excluded): `Junction { node_id, node_ids, x, z, degree,
fillet_radius_m, corner_arcs, arc_segments, ring_xz, approaches, area_m2,
corner_base, corner_count }` (`node_ids: Vec<u64>` = sorted cluster member
node ids, single-node junction = `[node_id]`) and `JunctionApproach { half_id, at_from, class, width_m,
dir_x, dir_z, trim_m, trim_x, trim_z, low_x, low_z, high_x, high_z, low_index,
high_index, low_corner, high_corner, gap_corner }`. `JunctionOpts {
fillet_radius_m, arc_segments_per_quarter }`; `JunctionOpts.default()` =
automatic radius (0) and 6 chords per quarter.

Rules:
- Each approach buffers its first straight segment to the road half-width with
  a disc of radius `max half-width` at the node. Between adjacent approaches
  (angular order, `atan2` in `[0, 2π)`): angular gap `< π` → the facing side
  lines meet at a concave corner `P`, filleted by a circular arc tangent to
  both sides at `r * cot(gap/2)` from `P` with radius `r <= R = clamp(max
  half-width, 2.5, 8.0)` (the radius tightens when the tangency would exceed
  `2R`); angular gap `>= π` (cul-de-sac, bend, collinear pass-through) → disc
  bridge: side line to the node disc, disc arc, next side line. `corner_arcs`
  = filleted corners (`gap < π`): X 4, T 2, Y 3, skew-4 4, bend-2 1,
  cul-de-sac and collinear 0.
- `trim_m` per approach = furthest corner tangency / bridge point /
  half-width; the mouth (seam) is the straight cross-section at `trim_m`
  perpendicular to the approach direction, with seam corners `low` (-N side,
  ring entry) and `high` (+N side, ring exit) at `± width/2`. Each mouth edge
  is one ring edge (2 seam vertices, `JUNCTION_SEAM_POINTS = 2`).
- `ring_xz` is CCW in (x, z) (positive `ring_signed_area_xz`), no closing
  duplicate, seam corners at `low_index` / `high_index`, arcs sampled at
  `ceil(sweep / (π/2) * arc_segments_per_quarter)` chords. `corner_base` +
  `corner_count` give globally unique corner ids (low = base + 2a, high =
  base + 2a + 1) used by the kerb builder.
- Measured probe (60 m residential arms, test heightfield): X ring 28 verts /
  4 arcs / 157.954 m² / trim 7.0; T 17 / 2 / 127.977; Y 15 / 3 / 65.847 /
  trim 4.041; skew-4 34 / 4 / 190.821; cul-de-sac cap 15 / 0 / 43.523;
  collinear deg-2 6 / 0 / 49.0 (7 × 7 m box); bend-2 16 / 1 / 98.0.
- Ring helpers: `ring_signed_area_xz`, `ring_area_xz`, `ring_contains_xz`
  (even-odd), `tri_area_xz`, `tri_overlap_area_xz` (convex clip; used by the
  overlap asserts).
- **v0.6.0 clustered merge (`junction_polygons_clustered`).** Base junction
  rings are built with (a) every approach trim clamped to
  `min(trim, 0.5·half_way length)`, (b) a **60° narrow-fork cap**: adjacent
  approaches with angular gap `< π/3` cap both trims at the mouth-side-line
  intersection (`sp`/`tp`, no fillet arc), (c) **closed-loop ways** (a
  half-way with `from == to`): no junction polygon at the loop node. Junctions
  joined by a half-way with `trim_a + trim_b > length` or whose rings overlap
  are unioned (union-find → ring polygon union; shared reverse edges dropped,
  largest CCW loop kept), short links partition both rings at the mid-plane,
  remaining ring overlaps are split by the nodes' perpendicular bisector,
  approach mouth corners are re-seated on the union ring (swallowed arms ray
  cast to the far boundary), and global corner ids are re-assigned. Internal
  half-ways (both ends in the same junction) are skipped by strips, kerbs and
  markings; `rn_find_approach` matches `(half_id, at_from)`.
  **Measured gates on the four real `roads.json` networks**
  (`tests/fixtures/loc/`, OSM ODbL — see `tests/fixtures/loc/NOTES.md`):
  junction∩junction 2640.47/594.36/36.86/2244.15 m² → **0.0 all**;
  strip∩junction 6.60/0/99.68/49.29 m² → **0.0 all**; closed-loop trim
  59.70 → **0.0 m** (chicago_ind loop node dropped); junctions 218→182,
  121→112, 45→43, 264→233 (22/9/1/24 clusters, 49/18/2/53 members); CCW
  100 %; stale seam metadata after corner snapping 4/0/0/2 approaches;
  strip seam match 433/12, 286/0, 88/0, 579/10. `junction_polygons` keeps the
  exact v0.5.0 geometry (no clamp/fork/loop/clip).

**Strips — `trimmed_road_strips(hf, network, junctions, opts: RoadStripOpts) -> RoadStripMesh`.**
Carriageway quad strips for every non-path half-way: row 0 = junction A seam
corners (`high`, `low`), interior rows every `~step_m` (3 columns: left edge,
centre, right edge), last row = junction B seam corners (`low`, `high`);
strips whose available length `length_m - trim_a - trim_b < 0.5 m` are skipped.
Every vertex is `height_at(hf, x, z) + lift_m` with `normal_at` and
world-anchored uv `(x / uv_tile_m, z / uv_tile_m)` (default 8 m tile; matches
junction surfaces and markings — unlike legacy `drape_road`'s across/along uv).
First and last rows are bit-identical with the junction seam corners, so strips
and junction polygons tile without overlap or gaps (asserted: zero overlap
area, union = sum of parts, no strip triangle inside any junction ring).
`RoadStripOpts { lift_m 0.02, step_m 2.0, uv_tile_m 8.0, smooth true }`;
`RoadStripMesh { positions, normals, uvs, indices, tris, verts, strips,
seam_verts, length_m, bounds }`; 3 columns, `4 * n_seg - 2` tris per strip
(**200 tris / 151 verts per 100 m**; X arm 49.5 m = 98 tris; 100 m straight
residential = 93 m / 186 tris). **v0.6.0 exact clipping:** after strips are
built, every strip triangle that overlaps any ear-clipped junction triangle
(area > 1e-4 m²) is replaced by its exact convex outside pieces re-emitted at
`height_at + lift` with world UVs; untouched triangles copy original f32
vertices bit-for-bit. The junction lookup uses a 32 m uniform grid over
junction bboxes (candidates sorted ascending → identical output to the
unindexed scan; golden strip stage 12.99 → 5.43 ms min-of-5, total road build
25.75 → 17.43 ms; spike 0R's unindexed golden total was ≈ 65 ms).

**Kerb + sidewalk — `trimmed_kerb_sidewalk(hf, network, junctions, opts: KerbSidewalkOpts) -> KerbSidewalkMesh`.**
Boundary chains: every half-way contributes its left and right strip edge
polylines (junction A seam corner to junction B seam corner) and every junction
contributes its ring gaps (side remainders + fillet arcs + disc bridges, never
a mouth edge); edges and gaps are chained at the global corner ids into closed
loops around the road/block boundary (CW chains reversed to CCW so the road
lies on the left and legacy side `(tz, -tx)` points away from the road). Per
chain: v0.8.0 **8-column kerb profile** (8 verts / 8 tris per station:
0.30 m concrete gutter pan 5 mm above the asphalt overlapping the outer
`gutter_w_m` of the strip, inner face, 0.24 m × 0.15 m kerbstone top, outer
face buried 0.02 m; `u = arc / 8 m`, `v = column / 7` — the same profile as
`kerb_profile_mesh`) and sidewalk band `kerb_width_m .. kerb_width_m +
sidewalk_width_m` (3 columns, edges at `lift + kerb height`, mid column
`+ crown_m`; `u` 0..1 across, `v = arc / 8 m`). Miter offsets (closed wrap
join) at `kerb_width`, `kerb_width + sidewalk_width / 2`, `kerb_width +
sidewalk_width` follow the fillet arcs (arc stations are radial). Kerb and
sidewalk never cross a mouth (asserted: zero sidewalk overlap with strips and
junction surfaces; the gutter pan intentionally overlaps the strip's outer
0.30 m). `KerbSidewalkOpts { kerb_width_m 0.24 (clamps 0.15–0.30),
kerb_height_m 0.15 (0.02–0.50; v0.8.0 raised 0.12 → 0.15), gutter_w_m 0.30
(0–0.60), sidewalk_width_m 2.0 (1.7–2.2), crown_m 0.02,
lift_m 0.02, dropped_height_m 0.02, dropped_ramp_m 1.5, junction_arcs true,
zones: Vec<DroppedKerb>, face_road_fix true, clip_over_carriageway true }`
(v0.6.0 widens default kerb 0.18→0.24 m and ramp
1.0→1.5 m so the kerb face reads ≥ 3 px at capture scale; also
`DROPPED_KERB_HALF_LEN_M = 3.4` documented as the recommended zone
half-length); `DroppedKerb { x, z, half_len_m }`,
`kerb_opts_add_zone(mut opts, x, z, half_len_m)`: a zone applies to a loop when
its centre lies within `DROPPED_KERB_MATCH_M` (3 m) of the loop, flattening the
kerb to `dropped_height_m` within `half_len_m` arc distance of the nearest
station with a linear `dropped_ramp_m` ramp back to `kerb_height_m`.
`KerbSidewalkMesh { kerb: RibbonMesh, sidewalk: RibbonMesh, paths,
closed_loops, corner_arcs, dropped_kerbs, kerb_chamfers, orient_flips,
ribbon_clip_tris, ribbon_clip_m2, gutter_w_m }` (v0.6.0:
`kerb_chamfers` counts 0.6 m chamfers on sharp kerb noses — turn > 120° with
both adjacent segments ≥ 1.2 m; closed-loop ways emit outer + inner closed
kerb boundary loops; v0.8.0 `orient_flips` counts chains reversed by
`rn_chain_faces_road`; `ribbon_clip_tris` / `ribbon_clip_m2` sum the kerb
long-edge clip + sidewalk carriageway clip + junction-ring clip, 2,575 tris /
2,152.3 m² at the defaults on `chicago_res`); `junction_arcs = false` emits the
strip-edge polylines only (open paths, `paths = 2` per half-way, no arcs). X:
1 closed loop, 280 stations, 2,240 kerb tris / 2,240 verts, 1,120 sidewalk
tris / 840 verts, loop length 489.79 m (4 × 49.5 m edges + 4 × 90° arcs +
4 dead-end caps); T 2 arcs, Y 3, skew 4, cul-de-sac 0 — always one closed loop
around the road; budgets ≤ 480 kerb tris / 240 sidewalk tris per 100 m
(v0.7.0 was 6-column L-prism at 1,680 tris / ≤ 360 per 100 m).

**Markings — `road_markings_trimmed(hf, network, junctions, opts: MarkingOpts) -> MarkingMesh`.**
**v0.9.1:** junction paint is decal geometry inside the junction polygon.
Centre dashes and edge lines are clipped `clip_m` (2 m) before each junction
seam; stop bars sit `stop_bar_inset_m` (1.0 m) **inside** each approach mouth of
a junction with degree `>= 3`; zebra bars start `zebra_offset_m` (2.0 m)
**inside** the mouth. Centre dashes (`center_width_m 0.12`, `dash_m 3.0` /
`gap_m 6.0`) only where `road_class_has_center_line`; solid edge lines
`edge_width_m 0.12` inset `edge_inset_m 0.12` from the carriageway edge,
sampled every `edge_step_m 4.0`, built with `offset_polyline`; stop bars
`stop_bar_width_m 0.4` across the carriageway minus `edge_bar_m` (0.15) per
side; zebra bars spanning the carriageway for each
`marking_opts_add_zebra(mut opts, half_id, at_from)` request: `zebra_bar_m 0.5`
bars every `0.5 + 0.6 m`, at most `zebra_max_bars 4`. Heights `height_at +
surface_lift_m (0.02) + paint_lift_m (0.0)` — **decal contract**: paint rests
on the road strip (`lift_m 0`, `decal = true`), the renderer draws it with a
depth-equal decal pass (ε 0.02 m); uv world-anchored `(x, z) / uv_tile_m`;
winding always +Y (chosen from each quad's 2D signed area). `MarkingMesh {
positions, normals, uvs, indices, tris, verts, bounds, center_dashes,
edge_lines, stop_bars, zebra_bars, lift_m, decal, roles, strip_decals,
junction_decals, dropped_in_junction }`; every role is `StripDecal` and
`junction_decals` counts quads centred inside a junction ring (X: 4 stop-bar
decals inside the ring). Paint albedo belongs to the app material: keep it
`<= ROAD_PAINT_ALBEDO_MAX` (0.34 linear). X: 20 dashes, 8 edge lines, 4 stop
bars (240 tris); zebra request adds 8 bars (256 tris). Service / living street
/ footway: 0 centre dashes; straight 100 m residential: 10 dashes, 2 edge
lines (112 tris).

### Kerb profile, apron UVs, ribbon clips (`src/roads_network.blood`, v0.8.0)

Spike 0T road-ground set, all pure and deterministic.

- **Kerb profile.** `@derive(Copy) struct KerbProfile { height_m, gutter_w_m,
  dropped }` (`KerbProfile.default()` = 0.15 / 0.30 / false);
  `kerb_profile_for(way_class: u64, crossing: bool) -> KerbProfile` (crossing →
  `{ 0.0, 0.30, true }`, else the raised profile);
  `@derive(Copy) struct KerbProfileColumns { column, lateral_m: [f64; 8],
  rise_m: [f64; 8] }` and
  `kerb_profile_columns(profile, kerb_width_m, dropped_height_m) ->
  KerbProfileColumns` — lateral `[-g, 0, 0, 0, 0, k, k, k]`, rises
  `[0.005, 0.005, 0.005, h, h, h, h, -0.02]` (`h` = the dropped height when
  `profile.dropped`, else `height_m`; width 0.15–0.30, gutter 0–0.60).
  `kerb_profile_mesh(hf, polyline_xz: [f64], width_m, profile, lift_m, uv:
  KerbUv) -> RibbonMesh` builds one polyline's 8-column profile (`KerbUv.Legacy`:
  `u = arc / 8 m`, `v = column / 7`; `KerbUv.ArcLength` — v0.9.0 default in
  `trimmed_kerb_sidewalk`: `u = arc / ROAD_KERB_JOINT_M 1 m`, `v = profile
  perimeter fraction`; 4 quads / 8 tris per station; a 2-point polyline is
  subdivided at 2 m first; 100 m straight = 832 verts / 824 tris).
  Constants: `KERB_PROFILE_HEIGHT_M 0.15`, `KERB_PROFILE_GUTTER_W_M 0.30`,
  `KERB_PROFILE_GUTTER_LIFT_M 0.005` (gutter 4–6 mm above the road-strip
  surface, else it is invisible), `KERB_PROFILE_BURY_M 0.02`,
  `KERB_PROFILE_COLUMNS 8`, `KERB_PROFILE_QUADS 4`.
- **Apron UVs.** `ROAD_UV_ROLE_LANE 0` / `ROAD_UV_ROLE_APRON 1` /
  **`ROAD_UV_ROLE_GUTTER 2`** (v0.9.0);
  `@derive(Copy, Eq) enum ApronUvMode { LaneRelative, PlanarApron, GutterBand }`,
  `apron_uv_mode(role: u64) -> ApronUvMode`,
  `apron_uv_mode_name(mode) -> str` (`"lane-relative"` / `"planar-apron"` /
  `"gutter-band"`).
  `@derive(Copy) struct ApronFrame { found, approach_index, dir_x, dir_z,
  trim_x, trim_z, width_m }`; `apron_frame(junction: Junction) -> ApronFrame`
  picks the **widest non-path approach** (ties: lower index).
  `apron_strip_uvs(junction, pos: [f32]) -> Vec<f32>` projects each apron
  vertex on that one planar frame: `u = 0.15 + 0.70·clamp(0.5 + lateral/width,
  0, 1)` (clamped `APRON_UV_U_MIN 0.15` .. `APRON_UV_U_MAX 0.85`, so the
  0.60 m kerb-edge grime ramp and gutter streak never land on an apron) and
  `v = along / 32 m` (`APRON_UV_V_TILE_M 32.0`). One frame per apron — a
  per-segment strip projection fans the wear into radial smears.
- **Ribbon safety clips.** `clip_sidewalk_over_carriageway(network, mesh,
  clearance_m) -> RibbonClip` drops sidewalk triangles whose centroid lies in
  a non-path half-way's carriageway rectangle shrunk by `clearance_m`
  (`RIBBON_CLIP_CLEARANCE_M 0.05`); `clip_ribbon_long_edges(mesh,
  max_edge_m) -> RibbonClip` drops kerb bridge triangles longer than
  `KERB_RIBBON_MAX_EDGE_M 5.0`; `ribbon_point_in_junction(junctions, x, z) ->
  bool` and `clip_ribbon_over_junctions(junctions, mesh) -> RibbonClip` drop
  sidewalk triangles whose centroid lies inside a junction polygon ring (the
  apron surface is `junction_surface_mesh`) — this removes the 0T
  SW-corner paver tongue. `struct RibbonClip { mesh, tris_before, tris_after,
  removed_tris, removed_m2, verts_before, verts_after, verts_inside_before,
  verts_inside_after }`; `ribbon_clip_passthrough(mesh)` for the off path.
  `KerbSidewalkOpts.face_road_fix` (chain-side normalisation,
  `rn_chain_faces_road`) and `.clip_over_carriageway` (all three clips) are
  ON by default.
- **Measured on `chicago_res` (four real-site fixture, default opts):** 31
  mirrored chains flipped; sidewalk vertices inside the carriageway
  21,723 / 61,092 = **35.6 % → 1,209 = 2.0 %** after the flip, **306 =
  0.51 %** after the clips; 2,575 triangles / 2,152.3 m² removed (949 kerb
  long-edge + 1,539 sidewalk-over-carriageway + 87 junction-ring); kerb
  162,872 → 161,923 tris, sidewalk 81,436 → 79,810 tris; 492 of 79,810
  remaining triangles touch road or junction (edge-crossing). Site tri total
  836,055 → 876,773 (+40,718, +4.9 %) from the 8-column profile. Limits:
  KI-41 (chain orientation is start-point based — an 8-station majority vote
  mis-flipped the `net_x` loop and left the res fixture unchanged);
  KI-44 (junction ring clip is centroid-based, not a polygon subtraction);
  KI-45 (strip-seam wear v-phase mismatch at apron/strip seams).

### Kerb / gutter / crossing redesign + road-tile atlas (`src/roads_network.blood`, `src/road_tile.blood`, v0.9.0)

Wave 15 Phase C.2. All pure and deterministic; the v0.8.0 geometry is kept
except where the dropped-kerb profile and tactile strip say otherwise.

- **Kerb arc-length UVs.** `@derive(Copy, Eq) enum KerbUv { ArcLength, Legacy }`
  + `kerb_uv_name`; `ROAD_KERB_JOINT_M 1.0`.
  `kerb_profile_v_fractions(profile, kerb_width_m, dropped_height_m) -> [f64; 8]`
  returns the cumulative cross-section perimeter fraction per column (default
  profile 0.855 m: `[0, 0.3509, 0.3509, 0.5205, 0.5205, 0.8012, 0.8012, 1]`).
  `trimmed_kerb_sidewalk` now emits `KerbUv.ArcLength` UVs
  (`u = arc / 1 m`, `v = the station's perimeter fraction`, recomputed with the
  local dropped height), so one 1.0 m stone-joint tile spans exactly one
  kerbstone; `kerb_profile_mesh` takes the mode explicitly (Legacy keeps the
  v0.8.0 UVs for byte-identity). Positions/normals are identical between modes
  (pinned in tests).
- **Gutter pan lane.** `GUTTER_LANE [0.0, 0.3509]` / `KERB_STONE_LANE
  [0.3509, 1.0]` are the v bands of the kerb profile atlas; `ROAD_LANE_GUTTER`
  is a dirt-streaked concrete cell with a dark lip line and lip AO at the kerb
  toe (AO in ORM, no geometry).
- **Corner-fan paver remap (v0.9.1).** `@derive(Copy, Eq) enum RoadFanUv
  { Radial, ArcLength }` + `road_fan_uv_name`; `KerbSidewalkOpts.fan_uv`
  defaults to `.ArcLength`. `sidewalk_fan_uv(fan, column, arc_m, radial_m)`
  returns `(u, v)`: ArcLength = `(column_arc / 2.4 m, radial / 2.4 m)`;
  Radial (legacy) = `(column · 0.5, column_arc / 2.4 m)`. Each of the three
  columns uses its own offset-polyline arc, so the paver grid stays square
  around fillet arcs; `sidewalk_fan_stretch(mesh, fan)` measures the maximum
  per-axis texel stretch across the band (ArcLength 1.000 on `net_x`, Radial
  1.200; gate ≤ 1.25). Positions are identical between the modes (only UVs
  differ).
- **Dropped kerbs.** `KERB_DROPPED_HEIGHT_M 0.0` (flush lip),
  `DROPPED_RAMP_M 1.75` (1.5–2.0 m band), `TACTILE_W_M 0.6` /
  `TACTILE_PAD_DEPTH_M 0.6`, `dropped_kerb_height(arc, half_len, drop_h, full_h,
  ramp) -> f64` (pure ramp profile: drop inside `half_len`, linear blend over
  `ramp`, full beyond). `KerbSidewalkOpts.default()` uses 0.0 / 1.75.
  `KerbSidewalkMesh` carries `tactile: RibbonMesh` and `tactile_zones` /
  `tactile_pads`. **v0.9.1 pads:** one straight pad per crossing approach
  (`TACTILE_PADS_PER_CROSSING` 1) — 0.6 m deep from the kerb edge, width =
  the zone's crossing width (`2 · half_len_m`), tangent-aligned at the nearest
  station and subdivided every `TACTILE_PAD_SEG_M` 0.5 m. A pad never follows
  the kerb chain, so corner return arcs get no tactile ribbon. `net_x` + one
  3.2 m zone: 1 pad, 28 verts / 26 tris; the four-arm + corner fixture is 5
  pads. Tactile UVs are `u` 0..1 across the depth, `v = width_along / 0.6 m`;
  the 512² `road_tactile` cell carries the blister domes.
- **Road-tile atlas (`src/road_tile.blood`).** `ROAD_LANE_{ASPHALT, APRON,
  GUTTER, KERB, TACTILE, PAINT}`, `ROAD_LANE_COUNT 6`,
  `ROAD_LANE_CELL 512`, `ROAD_KERB_ATLAS_{W 1024,H 512}`; `road_lane_name`,
  `road_lane_stem`, `road_lane_uv_role`, `RoadLaneTex { lane, w, h, v0, v1,
  albedo, orm }`; generators `road_lane_asphalt` (wear-baked, same rules as
  the app road tile), `road_lane_apron` (contrast ×0.35, no wheel/edge grime),
  `road_lane_gutter`, `road_lane_kerb` (pan rows `0..GUTTER_LANE[1]`; v0.9.1
  stone joint: 18 mm band / 8.1 mm core at each `u` wrap, `joint_dn` 43.4 DN at
  the view texel; lip AO), `road_lane_tactile`, `road_lane_paint`
  (0.4 m stop bar + two 0.5 m zebra bars per 4.4 m cell, **baked at 2×
  texel density**, `ROAD_PAINT_TEXEL_SCALE` 2 → 512 input is a 1024² cell);
  `road_atlas_bake(seed, n) -> Vec<RoadLaneTex>`; stats
  `road_lane_mean_luma` / `road_lane_contrast` (apron ≤ 0.6 × asphalt),
  `road_lane_kerb_joint_dn` (`ROAD_KERB_JOINT_CONTRAST` 12 DN gate) and
  `road_lane_edge_gradient` (`ROAD_PAINT_EDGE_GRADIENT_MIN` 120 DN/px), PNG
  views `road_lane_albedo_png` / `road_lane_orm_png`, and
  `road_atlas_manifest(lanes) -> str` (TSV `file lane w h v0 v1 mean_luma
  contrast joint_dn edge_dn albedo_sha256`). The example writes
  `tests/fixtures/roads/` (`road_*_albedo.png` / `_orm.png` +
  `road_atlas_manifest.tsv`, 512² except the 1024² paint lane, ~3.2 s
  release); the app copies `road_lane_*` as `road_albedo.png` / `road_orm.png`
  plus the new lane cells.
- **Markings are decals (v0.9.1).** `MarkingOpts` defaults to `paint_lift_m
  0.0`; `road_markings_trimmed` returns `lift_m 0`, `decal = true`,
  `roles: Vec<MarkingRole>` (one `StripDecal` per quad), `strip_decals`,
  `junction_decals` and `dropped_in_junction` (always 0);
  `MarkingRole` has the single `StripDecal` variant (`JunctionPaint` retired,
  KI-50) + `marking_role_name`. Stop bars sit inside each degree-≥3 approach
  mouth (`stop_bar_inset_m` in from the seam); zebra bars sit inside the
  junction (`zebra_offset_m` in from the mouth). The lifted path
  (`ROAD_PAINT_LIFT_M`) is retired.
- **Wear normal.** `road_wear_apply_normal(sample, normal, strength) -> [f64;3]`
  — wheel polish flattens the normal (tangent ×(1−0.55·strength·wheel)), kerb /
  gutter grime roughens it (× (1+0.80·strength·(kerb+gutter))), renormalised.
- **Kerb tri budgets** (unchanged geometry from v0.8.0): 8 columns / 4 quads
  per station → 824 tris / 832 verts per 100 m straight; `net_x` closed loop
  2,240 kerb tris / 2,240 verts, 1,120 sidewalk tris; the tactile strip only
  exists inside dropped runs.

**Junction surface — `drape_polygon_mesh(hf, ring_xz, lift_m, uv_tile_m) -> DrapedPoly`, `junction_surface_mesh(junctions, hf, lift_m, uv_tile_m, paint: bool) -> DrapedPoly`.**
Ear-clip triangulation of a simple ring (collinear boundary points dropped,
closing duplicate dropped, CW or CCW input normalised to CCW, zero-area ring →
empty), one vertex per ring vertex at `height_at + lift_m`, `normal_at`;
**v0.9.1 UVs:** every apron vertex takes `apron_strip_uvs` per junction (the
clean apron lane, u 0.15–0.85). The legacy `paint` flag no longer switches UVs
— baked junction paint is retired (KI-50) and zebra/stop-bar paint is
`StripDecal` geometry from `road_markings_trimmed`; `junction_paint_uvs` is
kept for v0.9.x callers (remove in v1.0). `DrapedPoly` keeps `paint: bool`
(reported value).
Triangles are wound +Y (CCW ear-clip triangles reversed). `DrapedPoly {
positions, normals, uvs, indices, tris, verts, bounds,
parts, ring_verts, paint }`; `junction_surface_mesh` concatenates every junction ring
(`parts` = junction count; X = 5 parts, 78 tris, 88 verts = 26 centre + 4 × 13
caps). Kerb returns along the junction boundary are the kerb mesh's arc
segments (`trimmed_kerb_sidewalk`); the junction surface is asphalt only.

**Example (junction → meshes).**

```blood
let net = terrain.road_network_from_polylines(ways)
// v0.6.0: clustered merge (use junction_polygons for the v0.5.0 unmerged geometry)
let js = terrain.junction_polygons_clustered(net, terrain.JunctionOpts.default())
let lift = 0.02
let strips = terrain.trimmed_road_strips(hf, net, js, terrain.RoadStripOpts.default())
let jt = terrain.junction_surface_mesh(js, hf, lift, 8.0)
let ks = terrain.trimmed_kerb_sidewalk(hf, net, js, terrain.KerbSidewalkOpts.default())
let mk = terrain.road_markings_trimmed(hf, net, js, terrain.MarkingOpts.default())
```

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

## Non-goals (v0.7.0)

- **No road-wear field beyond the carriageway strip** (KI-38): two lanes at
  25 % / 75 % only (no multi-lane, turning lanes, parking bays or junction
  aprons); kerb/gutter masks are continuous fields at the strip edges with
  no drain inlets, potholes, tire marks or traffic-load model; wheel-track
  coverage/longitudinal contrast are heuristic; the mask is applied by the
  caller's road bake/draw path (no library road texture bake).
- **No new material art beyond CC0 sources** (KI-19/26/39): scanned sets are
  tone-calibrated PBR approximations (not raw PBR); procedural fallbacks for
  the three new kinds stay placeholder art; the 1024² asphalt tile's aggregate
  can pore-slip/alias at very close/grazing views and is box-filtered in the
  mip chain.
- No biome tile *art* per biome: `biome_ground_for` picks between the lush
  (grass + dry) and dry (dry_ground) palettes only; no per-class custom
  palettes, altitude/slope palette switching inside the palette map.
- **No GPU/web/IO/app concerns**: upload, batching, shadows, noise/ambient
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
  (KI-18). The v0.6.0 road network covers junction geometry (KI-27..KI-32,
  KI-33..KI-36 elsewhere): **no lane-level turning lanes or lane markings per
  direction, no traffic islands / medians / slip lanes, no bridges, tunnels or
  grade separation, no oneway-aware lane geometry (the tag is carried on
  ways/half-ways only), no kerb-return design radius per corner (one heuristic
  fillet radius; narrow forks capped at the mouth intersection), no tactile
  paving or crosswalk paint beyond the fixed zebra bars, no paint
  colour/material, no 3D kerb returns around building pads, and no network
  validation/repair (unmerged crossings stay unmerged by design).** Cluster
  merge residuals (KI-27): 4 chicago / 2 golden clipped mouths keep stale seam
  metadata, the chicago_ind closed-loop strip self-overlaps at the 5° teardrop
  tip and its stem kerb has no loop-end junction. **Far-ring 2048×512 is an
  opt-in preset** (`ring_specs_far_hires`), default stays 1024×256; the
  Golden far-ridge seam seen in `golden_day` was diagnosed in v0.7.0 as a
  sun-angle specular glint (not the ring 3/4 geometry — KI-37), so the app
  side can enable the preset with reduced haze once the specular is handled.
  Detail tile stays 32 m / 0.5 (KI-35).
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
  placement/cut masks, `road_network_from_polylines` + `junction_polygons` for
  junction footprints/overlap QA (`ring_area_xz`, `ring_contains_xz`,
  `tri_overlap_area_xz`).
- **trail planner** — `height_at`/`slope_at` profiles along routes,
  `road_distance_segments` buffers, `pad_fit` for camp/shelter footprints.
- **landscape 3D scenes** — `chunk_meshes` + `bake_chunk_material` +
  `drape_road` + `tree_density`/`grass_density` generic ground layer (not
  tied to any sky app; usable by any gpu3d/Three.js viewer).
- **street-level 3D viewers** — the v0.6.0 road network:
  `junction_polygons_clustered` + `trimmed_road_strips` +
  `junction_surface_mesh` as one asphalt surface, `trimmed_kerb_sidewalk` for
  kerbs/sidewalks with corner arcs, chamfers and dropped kerbs,
  `road_markings_trimmed` for centre dashes / edge lines / stop bars / zebra
  crossings (no app-specific vocabulary; any viewer with a `Heightfield` can
  call them).
- **map / urban twin apps** — per-class widths, junction polygons (area,
  corner arcs, trims), `network_stats`, dropped-kerb zones and trimmed
  markings as queryable data for dashboards, accessibility audits (dropped
  kerbs, crossing placements) and simplified block/boundary extraction from
  the kerb loops.

## Testing

- `tests/terrain_tests.blood` — **59 pure tests** (the 52 v0.6.0 tests +
  6 v0.7.0 additions: scanned tile tone gates + asphalt 10 m high-pass,
  `lawn_tone_v7` pure constants, `biome_ground_for` palette + slot remap,
  dry-palette bake vs lush wrapper identity, road-wear field rules with
  longitudinal variation, road-wear RGBA mask channel contract; the v0.6.0
  Grass004 test is updated to the v7 tone): determinism,
  bilinear/bicubic math,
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
  CC0 fixture tiles decode + seam metric + normal/ORM validity + 39 MiB set
  bytes (v0.7.0: asphalt 1024² + nine 512²) + 1024² detail fixture hashes, `surface_maps` determinism + heights
  untouched, `splat_v4_at` normalized sums + slope/snow/dry-bias response, v4
  bake determinism + heights byte-identical + ranges, triplanar cliff switch
  (synthetic 35° differs; flat identical), detail tile rebuild from materials,
  DEM fixture FNV height hashes pinned, DensityGrid set/query/validity,
  max-per-cell rule with nested polygons, `tree_density_grid`
  identity/multiplication, class mapping + species weights.
- `tests/roads_network_tests.blood` — **20 pure tests** (v0.5.0): class width
  table + path-only flag + width clamps + centre-line gating; X junction
  topology (shared vertex splits both ways, incident records, 60 m half-ways,
  `network_stats`); T junction snap (endpoint within half-width + 0.25 m
  inserts a node into the main way; 0.4 m vertex-epsilon merge; 0.2 m interior
  snap; 10 m no-snap); crossings without a shared node stay unmerged;
  < 1 m ways dropped; duplicate points collapse; footway path-only (no
  junction / strip / kerb / markings); Y junction trims + cul-de-sac caps +
  rebuild determinism; junction polygons (X/T/Y/skew ring vertex counts,
  areas, trims, seam corners, arc vertices on radius R around the fillet
  centres, CCW rings, fillet radius heuristic + override); collinear
  pass-through 7 × 7 box, bend node 1 arc, cul-de-sac cap, ring/tri helpers;
  strips watertight seam (bit-identical y with junction corners), zero
  strip∩junction overlap, union = sum of parts, area pins; no strip crossing
  between approaches (disjoint arm boxes), tris per 100 m, world uv,
  determinism hashes pinned; kerb arcs per network (4/2/3/4/0), one closed
  loop, profile heights + sidewalk crown, zero overlap with strips/junction
  (no band across a mouth), budgets, determinism hashes pinned; dropped-kerb
  zone flatten + ramp + no-zone control + `junction_arcs` off open paths;
  marking class gating + dash period + edge-line clip + stop bars; markings
  never inside any junction polygon (all five networks), stop-bar/zebra
  vertex pins, determinism hashes pinned; `drape_polygon_mesh` ear clip (CW
  input, collinear point, closing duplicate, degenerate rings, area, uv,
  winding) + `junction_surface_mesh` merge; pinned junction probe table;
  legacy `drape_road` / `kerb_ribbon_mesh` / `sidewalk_ribbon_mesh` outputs
  byte-identical (FNV hashes pinned).
- Fixtures: `tests/fixtures/terrain_measured.json`, `chunk_albedo.png`,
  `chunk_normal.png`, `chunk_rough.png`, `chunk_orm.png` (v0.4: baked with
  `bake_chunk_material_v4` from the CC0 tiles; re-baked for the v0.7.0 tile
  set), `detail_overlay.png` (v0.3 legacy luma, seed 7),
  `materials/mat_<kind>_{albedo,normal,orm}.png` (30 tiles: asphalt 1024²,
  the other nine 512²), `materials/detail_ground.png` + `detail_rock.png`
  (1024²), `materials/SOURCES.md` + `NOTES.md`, and
  `tests/fixtures/dem/{chicago,golden}_z14_512.f32` (+ `dem_fixtures.json`,
  `NOTES.md`). Generated by `scripts/gen_material_tiles.py` (CC0 tiles),
  `blood run --release terrain.main` (chunk PNGs + measurement JSON) and
  `scripts/gen_dem_fixtures.py` (DEM grids); provenance and numbers in
  `tests/fixtures/NOTES.md`, `materials/SOURCES.md` and `dem/NOTES.md`.
- `tests/roads_clustered_tests.blood` — **5 tests** (4 v0.6.0 + 1 v0.8.0 ribbon-clip): short-link node
  cluster (node_ids sorted, every approach trim ≤ 0.5·L, internal link has no
  strip, deterministic), 60° narrow fork cap (v0.5.0 trim > 20 m → capped
  ≤ 16 m, valid ring/seams), closed-loop way (no loop-node junction, untrimmed
  80 m strip, two closed kerb loops), and the four real `roads.json` site
  probe (pinned junction/cluster/strip/kerb/marking counts, jj/sj overlap ≤
  gates = 0, loop trim 0, seam counts; §Real-site probe table in
  `tests/fixtures/NOTES.md`).
- `tests/roads_v9_tests.blood` — **11 tests (8 v0.9.0 + 3 v0.9.1)**: kerb
  arc-length UVs (perimeter fractions, monotone u/v, Legacy geometry identity),
  road atlas (lanes, apron contrast ≤ 0.6 × asphalt, gutter row in the
  manifest + fixture PNG, stone-joint seam, determinism), dropped kerbs
  (flush 0.0 m lip, 1.75 m ramp pins, v0.9.1 straight 0.6 m tactile pad =
  width × depth, chord collinearity, no ribbon), decal markings (lift 0, all
  `StripDecal`, stop/zebra decals inside the junction, `JunctionPaint` gone),
  wear normal stats, nested `DemPatch` sampling + priority + ties, corner-fan
  UV (arc-length u monotone, stretch 1.000 ≤ 1.25, Radial control 1.200,
  geometry identity), junction apron UVs (legacy `paint` flag no-op), **v0.9.1
  kerb joint** (43.4 DN ≥ 12 at the view texel, manifest `joint_dn`),
  **v0.9.1 tactile pads per crossing** (5 zones → 5 pads, corner-return pad
  straight) and **v0.9.1 paint lane** (2× density, edge 169.3 DN/px ≥ 120).
- Fresh workspace copy verification: `blood check .` ok;
  `BLOOD_NO_VERDICT_CACHE=1 blood test . --release` → **95/95 passed**
  (59 `terrain_tests` + 20 `roads_network_tests` + 5
  `roads_clustered_tests` + 11 `roads_v9_tests`; v0.9.1 — v0.10.0 adds
  `tests/building_base_tests.blood` (4 tests), **99 total**).

- `tests/building_base_tests.blood` — **4 v0.10.0 tests**: `edge_profile` / `building_base_profile` / `building_seat` on synthetic and real footprints (datum/seat heights, degenerate rings).

## Known issues

See `docs/known-issues.md` (KI-1..KI-53): analytic erosion approximation,
texture memory/bake cost, polar-ring pinch handling, uniform Catmull-Rom road
overshoot, simple markings, visual residuals from the v0.1 sheet review,
DEM-grid cell/fixture limits, no DEM erosion, ORM/detail limits, ribbon
limits and the skipped junction fillet; v0.4.0 adds KI-19 (CC0 tile
calibration/provenance + honest vision ratings), KI-20 (triplanar neutral on
Golden), KI-21 (DEM curvature/flow approximations), KI-22 (fixed
macro/meso/micro rules), KI-23 (z16 dead, no inset), KI-24 (DensityGrid
resolution/laws + `grid` field API note), KI-25 (detail tile world scale,
no world-UV parallax, art rating) and KI-26 (material tiles build-time only,
21 MiB, dev script deps); v0.5.0 adds KI-27 (network limits: no turning lanes,
traffic islands, grade separation, no junction polygon merging for short
half-ways, oneway tag unused for geometry), KI-28 (heuristic fillet radius /
one arc per corner / tangency cap / chord sampling), KI-29 (3-column strips,
2-vertex seams, flat cross-section, linear mouth-edge interpolation),
KI-30 (kerb loops on the ring boundary, bend/cul-de-sac disc radius, dropped
zone matching), KI-31 (markings geometry only: paint albedo cap, uniform dash
pattern, full-width stop bars) and KI-32 (no network validation/repair,
O(n²) clustering, 144-byte `JunctionApproach` Copy advice; v0.6.0 adds
`Junction.node_ids` breaking struct literals). **v0.6.0 adds KI-33 (fixed:
absolute-metre heightfield contract for altitude rules; unit test 1900 m base
+ 280 m plateau snows above 2120 m), KI-34 (fixed: tile mip footprint uses
texture width `w`, not `chunk.segments`; ring 0 normal detail restored),
KI-35 (accepted: detail-normal slot contributes ≤ +0.3 DN at 3–30 m; tile
stays 32 m / 0.5; AC re-scoped to patch luma std ≥ 20 / hp ≥ 7) and KI-36
(accepted/app prerequisite: reduced haze reveals a cyan ring 3/4 L-shaped seam
on the Golden right hill; far-ring 2048×512 + fog 150–4000 / Aerial 0.00008 /
sun_hint 0.80 are app Phase 5 params, preset exposed via
`ring_specs_far_hires()`).** **v0.7.0 adds KI-37 (kept/accepted — the
`golden_day` far-ridge seam is a sun-angle specular glint on ring 4, not a
terrain geometry/DEM/tile gap: updated with the Phase 2 diagnosis and probe
numbers), KI-38 (road-wear coverage/model limits: 2-lane 25/75 strip only,
kerb coverage 0.111 vs 0M 0.149 blurred, 0.40–1.0 longitudinal variation,
no drain/traffic model) and KI-39 (scanned asphalt 1024² pore-slip risk at
close/grazing views and box-filter mip smoothing; 10 m gate 10.5 DN).**
**v0.8.0 adds KI-41 (kerb profile / chain-orientation scope: start-point
normalisation kept after the multi-station vote mis-flipped the `net_x` loop;
the 8-column profile is on `trimmed_kerb_sidewalk` / `kerb_profile_mesh` while
the legacy `kerb_ribbon_mesh` stays 6-column), KI-42 (wheel-gain trade-off:
0.45 default in the 0.42–0.48 window, the 0.62 prototype's +32.3 DN is not
what ships; the 20–22 DN projection is a tile-gain estimate, re-measured in the
app re-capture), KI-43 (planar apron UVs: one frame per apron on the widest
approach, so skewed aprons are not lane-accurate and the v phase starts at the
approach trim), KI-44 (ribbon clips are centroid-based triangle drops, not
exact polygon subtraction — 492 of 79,810 res sidewalk triangles still touch
road/junction; the SW-corner paver tongue is removed in geometry, vision
confirmation deferred to the A2.4 re-capture) and KI-45 (apron/strip wear
v-phase mismatch: apron v = along/32 m from the trim, strip v is world-anchored
|x/z / 8, so the wear noise phase jumps at the seam).**
**v0.9.0 adds KI-46 (kerb arc-length UV limits: `u` wraps at each 1.0 m joint,
a closed loop's seam repeats the joint; `v` is recomputed from the local
dropped height, so a ramp cross-section compresses the stone band), KI-47
(dropped-kerb tactile strip — **superseded by the v0.9.1 pad contract**, KI-52),
KI-48 (road-tile atlas limits: apron contrast floor is procedural, the app's
scanned base may differ; the junction-paint cell is one 4.4 m period phase-
locked to the widest approach — **junction paint is retired in v0.9.1**, KI-50)
and KI-49 (nested `DemPatch`: patches are sampled by their own placement and
priority; no blending/feathering at a patch edge and no heightfield-resample
helper for patches yet — Wave 16 3DEP/CHMv1 data).**
**v0.9.1 adds KI-50 (junction paint retired to `StripDecal` decals inside the
junction polygon; `junction_surface_mesh` always uses the apron lane and the
`paint` flag is a no-op; `junction_paint_uvs` kept until v1.0), KI-51 (corner-
fan limit: the ArcLength mapping removes the across-band stretch but a pad/
paver still crosses a corner return as a straight tangent frame; `Radial`
remains for byte-identity and measures 1.200), KI-52 (tactile pad contract: one
straight pad per crossing approach, width = `2·half_len_m`, 0.6 m deep; a zone
shorter than 0.6 m still emits a 0.6 m pad, and a zone within 3 m of two chains
gets one pad per chain) and KI-53 (paint-lane texel density: the lane is baked
at 2× density (1024²), and the pinned `edge_dn` 169.3 DN/px is a texture-space
stat — the app still has to prove `marking_edge_gradient` on `kerb_straight`).**

