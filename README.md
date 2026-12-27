# terrain

Use when you need deterministic procedural terrain as data for a 3D app:
seeded fBm/ridged heightfields with analytic height/slope/normal queries,
crack-free polar-ring chunked LOD meshes (5 rings, ~41.7k tris), per-chunk
splat material baking (muted grass / dry grass / soil / rock / gravel /
altitude snow with micro albedo, tangent normal detail and roughness), draped
road ribbons with marking helpers, and placement/density helpers for trees,
buildings and ground cover. Pure L1 library; no GPU, I/O, services or
failures.

Status: **v0.2.0** (Blood 0.0.19, macOS arm64). Pure library: no `needs`, no
failures, no I/O. Dependencies `geom` and `png` (`Dep { name: "geom" }`,
`Dep { name: "png" }`; `png` is only used for `png.Image` return types —
callers call `png.encode`). No app/sky vocabulary.

## Contract

Everything lives in `namespace terrain` across `src/terrain.blood` (noise +
heightfield + queries), `src/mesh.blood` (polar ring LOD meshes), 
`src/material.blood` (splat + baked chunk textures), `src/roads.blood` (draped
roads + markings + road distance) and `src/placement.blood` (point rules,
density maps, building pads). World units are metres, +Y up; X/Z are the ground
plane. All outputs are deterministic for the given params/seed/arguments;
fixtures pin the outputs (`tests/fixtures/NOTES.md`).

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
| 3 | mid | 400–900 | 1.0 | 320 | 24 | 22 | 1024×256 | 16,640 | 8,667 |
| 4 | far | 900–2500 | 1.0 | 384 | 18 | 36 | 512×128 | 15,360 | 8,085 |
| — | **total** | — | — | — | — | — | — | **64,416** | **33,503** |

  Grid triangles: 59,648; centre-cap fan (ring 0): 160; skirts: 4,608
  (ring 0 outer only + rings 1–4 inner and outer). Mesh build ~1.4 ms. v0.2.0
  doubles the micro/detail/near texel resolution (1024² micro 0.5–16 m, 1024²
  detail 16–60 m, 1024×512 near) and raises the far ring to 384 segments ×
  18 rows for a smoother 0.9–2.5 km silhouette.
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
0.05 / 0.30 / 2.90 / 7.93 m at radius 16 / 60 / 400 / 900 m). Every ring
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
- `pub struct ChunkTex { w, h, albedo_rgba, normal_rgba, roughness_rgba, mean_roughness }`
  — `w*h*4` bytes each: albedo sRGB RGBA (alpha 255); normal linear RGBA
  tangent-space micro-detail normal (`n*0.5+0.5`, +X=+u, +Y=+v, +Z out) with
  **roughness packed in alpha**; `roughness_rgba` repeats roughness in RGB
  with alpha 255 for engines preferring a separate map.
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
  `chunk_rough_png(tex: ChunkTex) -> png.Image` — PNG-ready images for
  `png.encode`.
- `chunk_mean_roughness(tex: ChunkTex) -> f32` — mean baked roughness, handy
  as gpu3d's scalar `MeshOpts.roughness`.
- `chunk_tex_bytes(tex) -> u64` (`w*h*4*3`),
  `chunk_tex_upload_bytes(tex) -> u64` (`w*h*4*2` albedo+normal),
  `chunk_tex_mip_bytes(tex) -> u64` (upload + 33 %).

Measured default bake (release, macOS arm64): **~1061 ms total** for the five
rings (micro 435 ms for 1024², detail 364 ms for 1024², near 161 ms for
1024×512, mid 80 ms for 1024×256, far 21 ms for 512×128). Albedo stats: luma
mean 0.37–0.48, std 0.06–0.18; saturation mean **0.210–0.226**, max
≤ 1.0 on isolated dark-speckle texels (muted mean, not saturated green); roughness mean 0.85–0.89,
range 0.545–0.965. Fixture chunk (64×40 on the fixture DEM): luma mean 0.4116,
sat mean 0.2681, sat max 0.50, rough mean 0.909.

Texture budget (`lod_texture_budget(specs) -> TexBudget`):
`albedo_bytes` 11,796,480 (11.25 MiB), `normal_bytes` 11,796,480,
`roughness_extra_bytes` 11,796,480, `raw_all_bytes` 35,389,440 (33.75 MiB),
`upload_bytes` (albedo + normal only) 23,592,960 (**22.5 MiB**),
`upload_mip_bytes` 31,457,280 (**30 MiB**, +33 % mip estimate). Fits the
v0.2 target (upload ≤ 24 MiB, upload + mips ≤ 32 MiB, raw ≤ 36 MiB).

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
- `pub struct DensityParams { max_slope, min_alt_m, max_alt_m, alt_soft_m, grove_freq, grove_threshold, grove_soft, road_buffer_m, road_soft_m, pad_buffer_m, pad_soft_m, seed, roads_xz, pads }`
  — defaults `max_slope 0.20`, alt unlimited (`alt_soft_m 10`), grove
  `freq 0.011` / `threshold 0.48` / `soft 0.10`, road buffer 6 (+ soft 14),
  pad buffer 3 (+ soft 8), `seed 1`.
  `DensityParams.default() -> DensityParams`;
  `density_add_polyline(mut params: DensityParams, polyline_xz: [f64])`;
  `density_add_pad(mut params: DensityParams, pad: BuildingPad)`.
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

## Example: gpu3d v0.12 material-v2 recipe

```blood
// 1. Terrain data (pure; bake/cache these in the app).
let hf = terrain.heightfield_new(terrain.HeightParams.default(), 0.0, 0.0, 2500.0, 1024u64)
let chunks = terrain.chunk_meshes(hf, 0.0, 0.0)
// 2. Per chunk: upload mesh + bake material textures.
let tex = terrain.bake_chunk_material(hf, chunks[k], terrain.MaterialParams.default())
let albedo = ctx.texture_mip(tex.albedo_rgba.view_of(), tex.w, tex.h, true, false)?    // sRGB
let normal = ctx.texture_mip(tex.normal_rgba.view_of(), tex.w, tex.h, false, false)?  // linear, roughness in A
// 3. Draw with material v2 (gpu3d v0.12): tangent-TBN normal map, GGX specular,
//    env reflection, aerial fog, directional shadows.
let o = gpu3d.MeshOpts.default()
o.albedo = .Some(albedo)
o.normal_texture = .Some(normal)
o.normal_strength = 1.0
o.roughness = terrain.chunk_mean_roughness(tex)   // ~0.85-0.89; or per-texel map
o.specular = 0.04                                  // dielectric
o.env_reflect = 0.03
o.hemi = .Some(gpu3d.Hemi.new([0.18, 0.25, 0.38], [0.06, 0.055, 0.045]))
o.fog = fog                                        // aerial Fog
rt.draw_mesh(chunk_gpu_mesh, cam, o)?
// 4. Roads: drape_road + same recipe with an asphalt albedo/normal texture
//    (u = 0..1 across; road_carriageway_u gives carriageway bounds;
//    road_marking_uv for a separate dashed stripe mesh); lift_m ~ 0.2-0.3
//    and shoulder_drop_m ~ 0.06 for a visible raised shoulder.
// 5. Trees/rocks: scatter with tree_density(hf, dp, x, z) / placement_ok(...),
//    seat instances at height_at(hf, x, z); pads via pad_fit(...).
```

The v0.1 render sheet (`~/.hermes/cache/scratch/wave9-terrain-render/out/`)
uses exactly this recipe with gpu3d v0.12 and flora v0.4.0 trees.

## Non-goals (v0.2.0)

- No GPU/web/IO/app concerns: upload, batching, shadows, noise/ambient
  occlusion are the renderer's job; no sky or app vocabulary.
- No real DEM decoding or georeferencing: `heightfield_from_dem` accepts
  caller-provided heights only; terrarium/geoid/OSM data belongs to `dem` /
  `geodesy` / `osmgeo`.
- No hydraulic erosion solver, river networks, water or simulation: shaping
  is fBm + ridged + domain warp + terraces + grid thermal erosion only.
- No triplanar/object-space texturing: per-chunk polar-UV baked textures
  (ring mapping); no multi-ring tiling atlas or streaming.
- No collision, physics, navigation or LOD switching policy beyond the ring
  ladder and skirt seams.
- No road markings geometry beyond helpers (stripe mask/UV); no intersections,
  bridges, tunnels or cut-and-fill (roads follow terrain flush).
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

- `tests/terrain_tests.blood` — 27 pure tests: determinism, bilinear/bicubic
  math, finite-difference gradient vs `normal_at`, DEM validation, ring/ladder
  and tri budgets, mesh validity/finite/winding/area, vertex heights and
  normals, skirt vertex geometry, centre-cap/no-polar-pinch, seam chord gaps
  vs skirt depths, splat classes (flat grass / steep rock / high snow /
  snow-off / dry bias / gravel bands + normalized weights), bake ranges,
  normal-map unit length + roughness packed alpha, per-material roughness
  ordering + wet bias, detail non-uniformity + anti-tiling (chunk A ≠ chunk B,
  same chunk identical), PNG encoders + fixture byte equality, texture memory
  budget, road flush/width/uv/winding/crown, curved smoothing no folds, road
  distance/marking helpers, placement rules, density gates/pads/exclusions,
  `pad_fit`, Bounds helpers.
- Fixtures: `tests/fixtures/terrain_measured.json` plus
  `chunk_albedo.png`, `chunk_normal.png`, `chunk_rough.png` (64×40 fixture
  DEM chunk) — regenerated by `blood run --release terrain.main` from
  `examples/gen_fixtures.blood`; provenance and numbers in
  `tests/fixtures/NOTES.md`.
- Fresh workspace copy verification: `blood check .` ok;
  `BLOOD_NO_VERDICT_CACHE=1 blood test .` → **27/27 passed**.

## Known issues

See `docs/known-issues.md` (KI-1..KI-12): analytic erosion approximation,
no DEM decoder, texture memory/bake cost, polar-ring pinch handling, uniform
Catmull-Rom road overshoot on sparse control points, no triplanar, simple
markings, visual residuals from the v0.1 sheet review.
