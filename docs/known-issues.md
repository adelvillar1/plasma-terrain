# Known issues — terrain v0.9.1

## Burn-down status (2026-12-29)

53 KI rows (KI-1..KI-53) — 2 fixed (KI-33, KI-34), 0 open, 51 accepted/documented
(KI-37 kept/accepted with the Phase 2 diagnosis; KI-46/47/48 partly superseded
by the v0.9.1 contracts). Version v0.9.1 (Blood 0.0.19, macOS arm64); evidence:
fresh workspace copy `blood check .` ok,
`BLOOD_NO_VERDICT_CACHE=1 blood test . --release` **95/95 passed**, probe tables
and pinned hashes in `tests/fixtures/NOTES.md`. v0.9.1 is Wave 16 Phase 0 KL-t:
**kerbstone joint contrast** (18 mm joint / 8.1 mm core, `joint_dn` 43.4 DN at
the view texel, gate 12), **tactile pads per crossing** (`TACTILE_PADS_PER_CROSSING`
1, one straight 0.6 m pad per approach, no corner ribbon), **corner-fan
arc-length UV** (`RoadFanUv.ArcLength`, stretch 1.000, gate 1.25), **2× paint
lane** (`ROAD_PAINT_TEXEL_SCALE`, edge 169.3 DN/px) and **junction paint retired
to decals** (`MarkingRole.JunctionPaint` removed, stop/zebra `StripDecal`
inside the junction ring, clean apron lane kept; KI-W15-1 closes as retired).
v0.9.0 was Wave 15 Phase C.2:
**kerb arc-length UVs** (`KerbUv.ArcLength`, u = arc/1 m, v = profile perimeter
fraction), **gutter lane + lip AO**, **corner-fan paver remap**, **dropped-kerb
redesign** (flush 0.0 m lip, 1.75 m ramp, 0.6 m tactile strip), **road-tile
atlas lanes** (asphalt / apron / gutter / kerb stone-joint / tactile / junction
paint, PNG + manifest), **decal markings** (lift 0, no quad inside a junction),
**wear normal** and the **nested `DemPatch`** contract. v0.8.0 is Wave 14B A2.1 (spike
0T): **8-column kerb profile** (0.30 m gutter pan 5 mm above the asphalt +
0.15 m kerbstone, dropped kerbs at crossings; res kerb 122,154 → 162,872 tris,
site +40,718 / +4.9 %), **planar per-apron UVs** (widest approach frame,
u 0.15–0.85), **shipped road-wear gains** (wheel 0.45 in the 0.42–0.48 window,
0.60 m band, kerb/gutter 0.30, 0.60 m edge ramp, roughness gain 1.15) and the
**ribbon safety clips** (sidewalk vertices over the carriageway 35.6 % → 2.0 %
after the chain-side fix → 0.51 % after carriageway + junction-ring clips;
2,575 tris / 2,152.3 m² removed on `chicago_res`). v0.7.0 was Wave 13 Phase 2: **scanned CC0 material
sets** (asphalt_05 1024² 8 m high-pass 10.5 DN; concrete_pavers_02 512² 2.4 m;
rocky_trail_02 70 % + brown_mud_dry 30 % dry_ground tile R−G +20.41 DN;
rock_face_03 refresh; Grass004 lawn tone v7 capture G−R +14.34 DN / sat 0.159),
**biome palette** (`biome_ground_for`, `GroundPalette`, palette bake),
**road wear** (`road_wear_for`/`road_wear_at`/`road_wear_masks`: wheel polish
roughness −0.128, kerb grime, gutter streaks, RGBA mask contract), and the
KI-37 seam diagnosis (sun specular glint, not geometry) + KI-38..KI-40 limits.
v0.6.0 was Wave 12 Phase 3b: **roads**
— `Junction.node_ids`, `junction_polygons_clustered` (trim clamp
`min(trim, 0.5·L)`, 60° narrow-fork cap at the mouth intersection, closed-loop
ways with no loop-node junction + untrimmed strip, overlapping/trim-linked
junction ring union, short-link mid-plane clipping + bisector separation, exact
strip-vs-junction triangle subtraction with a spatial grid, narrow kerb-nose
chamfers; per-site gates jj/sj 0.0 and loop trim 0.0 on the four real networks;
kerb defaults 0.24 m / 1.5 m ramp / `DROPPED_KERB_HALF_LEN_M` 3.4), **material
v4** — ambientCG Grass004 CC0 lawn tile (green balance, clover/weed specks,
roughness ≥ 0.75), 34 m + 9 m lawn macro, KI-34 tile-mip footprint fix
(`arc = 2π·rad / w`), KI-33 absolute-metre heightfield contract, **far-ring
2048×512 preset** (`ring_specs_far_hires`, +9 MiB, build-time bake note), KI-35
(detail tile stays 32 m / 0.5) and KI-36 (ring 3/4 seam). `junction_polygons`
kept as the v0.5.0 geometry-compatible entry; legacy `drape_road` /
`kerb_ribbon_mesh` / `sidewalk_ribbon_mesh` unchanged.

### Open (0)

### Fixed (2)

- **KI-33 — Altitude rules unreachable on the origin-shifted heightfield →
  fixed v0.6.0 (absolute-metre contract).** `splat_v4_at` compares
  `height_at` with `snow_alt_m` and the high-altitude rock outcrop band in
  absolute metres, but the app baked with the origin-shifted heightfield
  (`height_at(0,0) = 0`, Golden observer at 1729.55 m) so snow above 2120 m /
  outcrops at 2030 m were unreachable anywhere (`snow_frac` 0.000). v0.6.0
  documents the contract on `bake_chunk_material_v4` (bake with an absolute
  heightfield, e.g. `heightfield_from_dem_grid`; slope, curvature, flow, macro
  and lawn macro are shift-invariant, so geometry meshes may stay shifted) and
  adds the unit test "material v4: altitude rules read absolute metres (KI-33
  contract; base 1900 m snows above 2120 m)": synthetic 1900 m base + 280 m
  plateau → snow > 0.8 at 2180 m, 0 at 1900 m plain, 0 on a 1729.55 m flat,
  0 on the shifted 0-base copy, normals shift-invariant to 1e-6. Spike 0T
  verified on the golden DEM: `snow_frac` 0.009 vs 0.000 shifted; ring 4 gets
  87 snow texels (0.03 %), 0 on rings 0–3; Golden observer stays snow-free
  (correct). App Phase 5 must pass the absolute heightfield at the runtime
  fallback bake too.
- **KI-34 — Tile mip footprint used the mesh segment count → fixed v0.6.0
  (`arc = 2π·rad / w`).** `bake_chunk_material_v4` selected the material-tile
  mip from `2π·rad / chunk.segments` (mesh vertex spacing 0.2–0.6 m on ring 0)
  instead of the baked texture's texel column width `2π·rad / w` (0.03 m on
  ring 0), over-mipping tiles 6–20× tangentially and baking albedo/normal to
  flat paint on rings 0–2. v0.6.0 uses `w` (chunk texture width) and adds the
  regression test "material v4: KI-34 tile mip footprint uses texture width
  (w), not chunk.segments": same geometry/segments (16) with tex_w 256 vs 16
  must pick a lower tile mip (mean |n.xy| ratio > 1.25; measured 1.48 on the
  fixture heightfield) and a ring-0-like chunk keeps mean |n.xy| > 0.04
  (spike ring0 normal XY std 0.189 after re-bake vs 0.044 ring1). Fixture
  chunk PNGs re-pinned in `tests/fixtures/NOTES.md`.

### Verified / resolved by investigation (0)

### Accepted / documented (51)

- **KI-1 — Analytic erosion approximation, not a physical solver.**
  Shaping is domain-warped fBm + ridged multifractal (`ridge_mix`), high-
  frequency rolling detail (`detail_m`) and terracing, followed by 3 Jacobi
  thermal-erosion passes on the grid (`talus_slope`, 4-neighbour material
  transfer). There is no hydraulic erosion, sediment transport, river network
  or flow accumulation. It gives crisp ridges/valleys at the default preset
  (relief 311 m over ±2.5 km, slope mean 0.081, steep `> 0.17` on ~5–7 % of
  samples) but lacks gullies and alluvial fans; accept as game-scale terrain,
  revisit if hero vistas need real erosion.
- **KI-2 — No real DEM decoder or georeferencing (DemGrid is a plain f32 grid).**
  v0.3.0 adds the primary DEM path (`DemGrid` → `heightfield_from_dem_grid`,
  absolute metres), but this library still takes caller-provided heights only:
  terrarium PNG decode, tile fetch/caching, geodesy and OSM georeferencing
  belong to `dem` / `geodesy` / `osmgeo` / `tiles`. No nodata sentinel: a
  non-finite height invalidates the grid (fallback flat 2×2); `height_at`
  maps NaN coordinates to the minimum corner. No tiled/streaming grids or
  non-square target grid (see KI-13).
- **KI-3 — Texture memory and bake cost.** v0.6.0 default ladder: five-ring
  bake is 3,145,728 texels/channel (far ring 1024×256): albedo 12.0 MiB,
  normal (with roughness alpha) 12.0 MiB, ORM 12.0 MiB, optional separate
  roughness 12.0 MiB → raw 48.0 MiB, upload (albedo + normal + ORM) **36.0 MiB**,
  +33 % mips **48.0 MiB**, plus the 2 × 1024² detail normal+height tiles
  (8.0 MiB, 10.67 MiB with mips) → runtime base **44.0 MiB**, 58.7 MiB with
  mips and detail. Release bake cost is **~1,176 ms Golden / 1,340 ms Chicago**
  for all five rings on the fixture DEM (v0.4.0 was 916 / 1,064 ms; the lawn
  macro adds two noise reads per texel; dev builds several times slower).
  **v0.6.0 far-hires preset** `ring_specs_far_hires()` raises ring 4 to
  **2048×512** (3.1 m radial rows; 2.8 m arc at 900 m, 7.7 m at 2500 m):
  +9.0 MiB base upload (36 → 45 MiB, 44 → 53 MiB with detail normal tiles;
  +12 MiB with mips) and **Golden five-ring bake 1,321 → 4,842 ms** (spike 0T,
  build-time only) — not flipped in the library default (KI-36 seam must be
  handled in the app). Baking is intentionally app-cached/offline, not
  per-frame. No shared tiling detail atlas yet (per-chunk polar textures).
- **KI-4 — Polar ring pinch and seam handling.**
  Ring 0 (0.5–16 m) closes the centre with a centre-cap triangle fan
  (`center_cap`, `cap_vertex`) instead of a degenerate polar column, so there
  is no centre hole or pinched sliver; tests assert no vertex inside `r0`
  except the cap and every triangle area > 1e-5 m². Rings do not share edge
  vertices: adjacent rings differ in angular segmentation, so boundary chords
  can gap up to 3.71 m at radius 900 m (v0.3 far ring 512 segments). Every
  boundary carries an inward-facing
  skirt apron (3/8/14/22/36 m) and meshes are built so the gap is always
  covered by the smaller skirt at that joint (measured gaps 0.05/0.30/2.90/
  3.71 m vs 8/14/22/22 m; > 3× margin at 900 m). Skirts add 5,120 tris and
  some overdraw; underground skirt geometry can be visible at extreme grazing
  angles if a terrain cliff exceeds a skirt depth, which the default ladder
  avoids on the preset and tests enforce for chord error.
- **KI-5 — No triplanar texturing; polar UV stretching and per-chunk texture
  seams.** Material textures are baked in the polar ring mapping
  (`ring_world_xz`), not triplanar/object space. Near the cap, angular texel
  density is much lower than radial (micro ring 1024² over 16 m radius:
  ~0.022 m angular vs ~0.016 m radial at mid-radius, coarser at r=0.5 m), so
  ground detail blurs at grazing angles and close to the camera. Chunks are
  separate textures: world-space noise keeps material content consistent in
  pattern, but filtering/tiling differ at ring boundaries (subtle splat
  discontinuity possible on flat uniform ground). Accepted for v0.1; a shared
  detail atlas or triplanar detail pass is future work (Wave 9 next pass).
  **Partially superseded in v0.4.0:** `bake_chunk_material_v4` adds bake-time
  triplanar cliff projection (rock/scree on steep texels), tile-sampled
  materials and band-limited world-anchored micro bands; polar mapping and
  per-chunk seams remain (see KI-20, KI-25).
- **KI-6 — Roads: simple markings, spline overshoot, no cut/fill.**
  `drape_road` produces one flush ribbon (5 columns: shoulder/edge/centre/
  edge/shoulder) with no embankment cut, retaining wall, bridge, tunnel or
  intersection handling. `road_stripe_mask`/`road_marking_uv` are helpers
  only; dashed lane stripes are a separate mesh in the consumer. The default
  Catmull-Rom smoothing is uniform and uses clamped end tangents: on sparse,
  uneven control polylines it bulges/overshoots (90° corner with 100 m legs:
  smooth arc 204.1 m vs 200 m control polygon) and can create a tight elbow
  visual near coarse bends; feed dense OSM-style polylines or pre-resample.
  `smooth: false` drapes straight segments. Roads follow `height_at` flush
  (measured 1.5e-5 m error); raised shoulders rely on `lift_m`. v0.3.0 keeps
  `drape_road` byte-identical (unguarded smoothing) while kerb/sidewalk
  ribbons share the same Catmull-Rom densifier **with** the overshoot guard
  (points clamped to the local control-segment AABB; sparse 90° corner
  stays 200.0 m instead of 204.1 m); see KI-17.
- **KI-7 — Visual residuals on the v0.1 render sheet (vision review).**
  The sheet beats the Phase 0 prototype on the named defects: relief range is
  311 m with distinct ridges/valleys and rock on slopes (no flat foreground);
  splat transitions are threshold-crisp and muted (albedo saturation mean
  0.224–0.277, max ≤ 0.37; green palette near `#5a6b45` instead of saturated
  uniform green); rock strata/scree appear on steep faces and snow on high
  peaks; road is continuous and textured with 1.2 m gravel shoulders and edge
  lines; no hairline ring cracks/specks or far-right chunk step (five rings).
  Residuals honestly observed by the final vision round: **day 2/5 overall
  (relief 3/5)** — macro topography reads but material/texture transitions
  look soft/streaky from the elevated camera, road bend at the foreground
  crest reads as a dark wedge, trees are sparse cutouts, lighting reads flat
  with weak visible cast shadows; **closeup 2/5** — foreground micro detail is
  still blurred/stretched by the polar texture at grazing, the road ribbon
  looks like a flat strip without embankment, tree is sparse/cutout with
  little visible shadow; **seams 2/5 overall with seam integrity 4/5** — "no
  obvious ring seam, crack, hole or sky discontinuity", road continuous but
  angular elbow/shoulder pinch, weak shadows; **map 2.5/5 (hillshade 3/5,
  zones 3/5, road 2/5)** — ridges/gullies read in lower right, but clipped
  black shadow bands, blowout white snow with blue-grey interior holes, noisy
  green/tan transitions, thin low-contrast road crossing snow. Follow-ups:
  app-side SSAO/contact shadows, darker tree shadows with denser cards,
  triplanar/shared detail near-field texture, denser road control points.
- **KI-8 — Scratch render sheet is not shipped with the library.**
  The sheet lives in `~/.hermes/cache/scratch/wave9-terrain-render/ws` (a copy
  of the Plasma workspace) with a throwaway `terrainrender` package using
  `terrain`, `geom`, `png`, `gpu3d v0.12` (`allow_ffi`, `gpu3d_*`) and
  `flora v0.4.0`. Its sky is a custom MSL fullscreen shader (not part of
  terrain); **terrain chunks are excluded from shadow-map casting** (only
  trees cast) because the 720 m / 2048 shadow map produced blobby terrain
  self-shadow; terrain relief is carried by vertex normals + sun shading.
  Tree cast shadows are subtle because flora v0.4 cutout cards are sparse.
  Mesh/texture upload, material params, camera, fog and HDR post are all
  scratch choices; prose in README gives the reusable gpu3d recipe.
- **KI-9 — Placement and density are heuristic masks, not simulation.**
  `placement_ok`, `tree_density`, `grass_density` and `pad_fit` use slope/
  altitude thresholds, grove fBm and radial road/pad buffers; they do not
  model soil fertility, aspect, wind, water or species niches. There is no
  minimum spacing between scattered instances (app Poisson/grid spacing),
  no rotation/scale choice, and `pad_fit` is a 3×3 footprint sample (large
  pads can miss local bumps). Tuned for the default height scale; retune
  `max_slope`/`snow_alt_m`/grove params for other presets.
- **KI-10 — Two height fields by design (bilinear vs bicubic).**
  `height_at` is bilinear and drives mesh vertices, road vertices, placement
  and texture-bake altitude samples; `height_smooth`/`gradient_at`/`normal_at`/
  `slope_at` use a Catmull-Rom bicubic surface for C1 smooth shading and
  material classification. They agree at grid vertices; between vertices the
  mesh surface (linear) and shading normals (bicubic) differ slightly
  (documented and tested against finite differences). A 1024² heightfield
  stores 4 MiB of f32 heights; grids are square only.
- **KI-11 — `geom` declared as a dependency but unused in src.**
  `package.blood` declares `geom` and `png` per the library contract; `png` is
  used for `png.Image` return types (`chunk_*_png`), while `geom` is not
  referenced by `src/` (APIs use plain f64/f32 arrays to stay dependency-light
  for non-gpu3d consumers). Kept for consumer/workspace parity and future
  vector helpers; no geom types leak into the public API.
- **KI-12 — Palette/snow tuning and anti-tiling bounds.**
  Snow line is absolute (`snow_alt_m 112`, softness 6 m) with region/breakup
  noise and slope suppression; palettes are muted defaults (grass ~0.35 rel.
  saturation, dry ~0.30–0.32, rock ~0.12–0.18, soil ~0.28, snow ~0.05–0.07;
  baked mean sat 0.224–0.277, max 0.369 on the default rings). Snow can read
  slightly blown (0.88–0.97 sRGB base) and soft at its noisy edge. Anti-tiling
  is world-space noise + polar mapping (`diff_alb` > 4/255 between chunks at
  the same material on the flat anti-tiling test); extreme uniform flats can
  still show the 0.0065–0.011 1/m noise scale as broad blotches, and low-
  frequency gravel path bands are deliberately sparse (mean gravel 0.37 % of
  area). Tuning is exposed through `MaterialParams`.
- **KI-13 — DEM-grid geometry, fixtures and cell limits.**
  v0.3.0 `DemGrid` is a square-or-rect nominal plain f32 grid with no nodata
  sentinel (non-finite heights invalidate the grid), and
  `heightfield_from_dem_grid` always resamples onto the fixed canonical
  1024² ±2500 m / cell 4.8876 m terrain grid centred on the DEM's geometric
  centre (`origin + 0.5*(n-1)*cell`), clamping outside the source. Consumer
  world mapping is flat-earth (no CRS/geoid/curvature; `lat = lat0 - z/111320`)
  and is owned by the consumer. The committed fixtures are 512² downsamples
  (cell 9.7847 m) of the real z14 1024² grids (cell 4.8876 m, DEM post
  spacing 7.1–7.4 m): the downsample loses sub-9.8 m peaks (relief 12.08 →
  12.05 m Chicago, 546.71 → 546.30 m Golden) and error vs the 512² fixture is
  0.015 m / 0.130 m, inside `cell + 2 m` (6.89 m output / 11.78 m fixture).
  Extreme relief (Boulder ~897 m) exceeds the spike's nearest-pixel tolerance
  and is not a fixture. No streaming/tiled DEM grid, no LOD beyond the single
  1024² grid, no GPU/CPU budget for grids >1024² (resample ~5.7 ms release).
- **KI-14 — No erosion or reshaping of real DEM heights.**
  DEM heights are never altered: no hydraulic erosion, sediment transport,
  river carving, terrace smoothing or cut/fill in the heightfield.
  `dem_micro_detail` adds at most ±1.0 m zero-mean noise at ~110 m wavelength
  (clamped `0..=1`, default off, mean abs 0.245 m / max 0.798 m at amp 1 on
  Chicago; still ≤ 1 m error bound), purely to break up flat spots below DEM
  resolution. Real slopes therefore put buildings on sloped ground — Golden
  pad_fit fills: house p50 0.91 / p90 4.10 m, block p50 1.66 / p90 7.85 m
  (spike numbers; app uses `pad_fit` plinths, `slope_limit 0.18` rejects ~1.5 %
  of 1 km footprints). The procedural `heightfield_new` path keeps its
  thermal erosion as the fallback only; there is no erosion regeneration step
  for DEM terrain (spike 0f Decision 16).
- **KI-15 — ORM maps are heuristic, single-class, dielectric and full-size.**
  `ChunkTex.orm_rgba` (same dims as albedo/normal, adding 12.0 MiB to the
  upload: 36.0 MiB chunk maps, 48.0 MiB with mips) encodes AO from a
  slope/crack/seam/soil-noise agent clamped to `0.6..1.0` (fixture chunk mean
  0.989, min 0.886), roughness from the same per-class splat values already
  packed in normal alpha (grass 0.91 / dry 0.93 / soil 0.95 / rock 0.81 /
  gravel 0.87 / snow 0.60, wet spots subtract up to 0.34), metalness always
  `0` (ground is dielectric) and alpha 255 (no room-id/reserved packing). No
  ray-traced/SSAO-captured AO, cavity map, per-pixel metal or PBR calibration;
  AO ignores nearby meshes and the DEM macro-relief beyond local slope, and
  rock cracks only darken AO where rock is the dominant splat. PNG fixture
  `chunk_orm.png` (3,527 B) round-trips; v0.2 albedo/normal/rough fixtures are
  untouched.
- **KI-16 — Detail overlay is luma-only and one global tile.**
  `detail_overlay_texture(seed)` is a 512² RGBA8 luma tile (1.0 MiB; 1.33 MiB
  with mips) clamped 0.25..0.75, meant for gpu3d v0.13 slot 9 luma multiply
  with world-UV at `DETAIL_OVERLAY_TILE_M = 32 m` (gpu3d v0.13.1's
  `detail_normal` perturbation is for normal-encoded tiles such as facade's
  512² brick tile — this overlay encodes no normal/height). It uses periodic
  value-noise fBm (8-cell base, 4 octaves) + 128/256-cell grain; seams are
  periodic by construction (wrap steps match interior steps) but value-noise
  lattice alignment is faintly visible at very high amplitude. Stats seed 42:
  mean 0.5048, std 0.0854, min 0.251, max 0.749; seed 7 fixture mean 0.5108,
  std 0.0823. One global tile serves all rings/materials (no per-material
  overlay atlas), and its grazing-band benefit (+68 % far std in the spike
  probe) has not been re-verified in a GPU render inside this library.
  **Superseded in v0.4.0** by the 2 × 1024² detail normal+height tiles
  (`detail_normal_tile` / `detail_tile_from_materials`, `detail_normal_png`,
  gpu3d v0.14 slot 9 normal mode); the luma API stays for v0.3 consumers
  (see KI-25).
- **KI-17 — Kerb/sidewalk ribbons: limits and guarded smoothing.**
  `kerb_ribbon_mesh` / `sidewalk_ribbon_mesh` are open cross-section strips
  with no end caps, no intersections, no cut/fill or retaining walls, and no
  pad splitting (the consumer splits polylines around pads). They follow
  `height_at` at every vertex with a constant `lift_m` (no slope-aware kerb
  reveal, no drainage/clamping to a max grade); kerb width clamps `0.15..0.30`,
  height `0.02..0.50`, sidewalk width `1.7..2.2`, crown `>= 0`, step fixed at
  2 m (`RoadOpts.default().step_m`; not configurable), UVs only (no kerb /
  paving texture or normal assets shipped). Kerb is 6 verts / 6 tris per step
  (300 tris per 100 m), sidewalk 3 verts / 4 tris per step (200 tris per
  100 m). Both use `catmull_densify` with the KI-6 overshoot guard
  (`guard = true`): densified points are clamped to the local control
  segment's AABB, so sparse corners stay at the control point (90° corner
  length 200.0 m, no outward bulge; no inward rounding either — feed dense
  polylines for smooth bends); `drape_road` keeps its legacy unguarded path
  for fixture stability. `offset_polyline` miter factor is clamped at
  `1/0.35` (sharp spikes truncate near the miter limit; no arc joins, no
  self-intersection cleanup on tight loops).
- **KI-18 — `junction_fillet` skipped.**
  Corner fillet fan geometry at polyline junctions is not implemented
  (explicitly optional in the Wave 10 Phase 4 scope). At a junction either
  overlap the two straight ribbons, pre-fillet the polyline before calling
  `kerb_ribbon_mesh`/`sidewalk_ribbon_mesh`, or add capped corner fan tris
  app-side; the library ships only the continuous strips and
  `offset_polyline`. Recorded as a documented skip rather than a silent gap.
- **KI-19 — Material tiles are CC0-derived with documented tone calibration, not raw PBR.**
  The 7 512² tiles in `tests/fixtures/materials/` come from six Poly Haven
  photogrammetry sets (CC0 1.0: grass_ground, farm_soil, rocks_ground_03,
  rock_face_03, rock_ground, snow_02) and **ambientCG Grass004** (procedural
  PBR, CC0 1.0; v0.6.0 grass lawn tile), rasterised by
  `scripts/gen_material_tiles.py` (Pillow + numpy, network at generation only;
  URLs + sha256 pinned in `scripts/material_sources.json`). Each tile is
  **tone-calibrated**: chroma scaled about luma to a target mean saturation,
  exposure gained to a target mean luma, normal XY scaled per material and
  renormalised (weak grass/dry/soil/snow boosted 1.5–2.2×, harsh rock tamed
  0.8×), ORM R is a height-cavity AO derived from the displacement map (box
  blur r=8 / 0.22 · 0.70, clamp 0.35..1; the source AO map is unused), G is the
  source roughness, B=0; height (normal A) is the p1..p99 displacement stretch;
  green inverted (GL +Y up → library v-down). **v0.6.0 lawn tile** (ambientCG
  Grass004 1K-JPG zip sha `4b63495f…`, Color `9e1c60da…`, NormalGL `8014a81d…`,
  Rough `70658098…`, Disp `8268bbb7…`): luma 0.400, sat 0.420, green balance
  mean R = 0.86·G / B = 0.62·G, normal ×2.2, 420 clover + 160 weed periodic
  specks (seed 1206) in albedo/height/normal, source roughness remapped ≥ 0.75
  (`0.75 + 0.25·r`), tile albedo sha `1d3a39075e16f26a…`; the other six tiles
  are byte-identical to v0.4.0. So albedo/roughness/AO are not physical
  measurements and highlight/shadow response is not photometric. Vision: v0.4
  tiles 3–4/5 (grass dry leaf litter 3/5, procedural fallback ~1.7/5); spike 0T
  Grass004 lawn sheet ranked #1 for whole-lawn read ("rich green, densest
  clumping, no obvious tiling") and #2 at 1.6 m closeup, still mid-grade
  rather than high-end. The procedural `mat_tile_new` generator stays as the
  offline fallback and art-quality benchmark. Re-baking needs network + dev
  deps; tests read the committed PNGs only.
- **KI-20 — Triplanar cliff projection is a mechanism that is numerically neutral on Golden.**
  `bake_chunk_material_v4` switches rock/scree sampling to (x,h)/(z,h) planes
  on texels with `slope >= cliff_slope` (weight `w_cliff`, blended by |n.x|,
  |n.z|). On the delivered Golden ladder cliffs (>30°) exist only in rings 3–4
  (1.1 % / 9.8 % of texels) where the texel footprint is 8–33 m against the 8 m
  rock tile, so the tile mip collapses and v4-with/without-triplanar output is
  effectively identical (spike 0e: identical probe numbers; cliff/flat
  high-frequency luma 0.62–0.68 ≤ 1.5; grazing stretch 1.00–1.04). A synthetic
  35° plane does switch (along-slope energy +61 %). Height-plane u coordinate
  uses raw world height `hgt / tile_m` (seamless only if height crosses a tile
  multiple away from a visible cliff). No vertex-space triplanar, no slope-aware
  normal blending beyond the 0.10 blend band; the cliff slopes still come from
  the chunk normal map. Do not expect a visual gain on Golden's ring 3–4.
- **KI-21 — Flow and curvature masks are DEM-derived approximations, not hydrology.**
  `surface_maps(hf)` computes 3×3 Laplacian curvature (clamped borders),
  cavity AO `1 − 0.55·clamp(curv/1.10)` (0.40..1, mean 0.980 Golden / 0.998
  Chicago), a single-receiver D8 steepest-descent accumulation (ties/edges
  clamped, topological queue, log-normalised `log2(1+acc)/log2(1+2500)`) and
  two periodic 96² macro grids (~900 m / ~420 m wavelength). No rainfall,
  soil, infiltration, multi-flow, depression filling or erosion; flow feeds
  only soil/gravel splat weights and is suppressed on slopes > 0.16. Cost
  40–41 ms release on the 1024² DEM fixtures. Heights are never written.
- **KI-22 — Macro/meso/micro variation frequencies are fixed world-space rules.**
  `bake_chunk_material_v4` multiplies albedo by macro (0.12 at 900/420 m),
  meso (noise at 60/18/6 m; 0.26/0.20/0.14), a **v0.6.0 two-scale lawn macro**
  on grass-weighted texels (34 m + 9 m noise; ±16 %/9 % luma, ±30 %/16 %
  green↔straw R/B drift, `sw.grass·(1−w_cliff)` weight) and band-limited micro
  bands (10/3.4/1.2/0.5 m, each faded with `smoothstep(2·foot, 4·foot, λ)` so
  rings do not jump frequency), plus a mild warm/cool tint (0.12/0.06).
  Strengths are parameters (`macro_strength`, `meso_strength`, `micro_strength`),
  not per-biome or per-material; no seasonal/snow-depth modulation; no
  slope-aligned strata shift beyond the rock tile's own bedding.
- **KI-23 — z16 near-inset DEM NOT implemented (source dead).**
  Wave 11 spike 0e measured Mapzen terrarium `s3.amazonaws.com/elevation-tiles-
  prod/terrarium/16/{x}/{y}.png` → HTTP 404 for Chicago (16/16815/24357),
  Golden (16/13613/24868) and SF; z15 = 200 (max zoom 15). z16 would have
  spanned 455 m / 1.78 m posts (Chicago), 470 m / 1.84 m (Golden), 6 tiles for
  ±300 m. z15 fallback seats within 0.004 m Chicago / 0.085 m Golden vs z14 but
  adds only +2–3 % 30 m high-pass relief and would need a composite near
  heightfield (512² ±300 m = 1.17 m posts, 1 MiB) threaded through every
  `height_at` user. Dropped from Decision 8; no inset ring, mesh change or
  `heightfield_from_dem_grid` near path exists. If near relief is needed later,
  use `dem_micro_detail` (≤ 1 m, existing) or add a composite heightfield as a
  separate change.
- **KI-24 — DensityGrid is a coarse cover-class/density raster, not a scatter model.**
  `DensityGrid` stores one normalised tree density (`trees_per_ha /
  ref_trees_per_ha`, default ref from caller) and one `CLASS_*` (0 none, 1
  grass, 2 scrub, 3 tree, 4 built, 5 water) per cell — no fractional class mix,
  no `veg_fraction`/`mean_crown_m` fields yet. `density_from_cells` estimates
  each sample's cell coverage with a 5×5 sub-cell point-in-polygon test (no
  exact polygon-cell clipping), applies `class_factor` (tree 1.0, scrub 0.6,
  grass 0.2, built/water/none 0) and takes the **max** candidate per sample per
  cell (never sums nested polygons; class = winner, or largest-coverage class
  when all candidates are zero). O(cells × samples × 25). `density_at` is
  bilinear between cell centres and returns 0 outside the grid rectangle (the
  grid extent therefore bounds scatter unless the caller pads it);
  `class_at` is nearest-cell (no interpolation); species weights are a fixed
  per-class table (tree 0.62/0.26/0.10/0.02, scrub 0.10/0.05/0.65/0.20, grass
  0/0/0.10/0.90, built/water/none zero) shared with flora v0.7.0
  `species_mix_for(class, cell)`. `tree_density_grid` multiplies `tree_density`
  (grove gate still applies) by the grid term and equals `tree_density`
  byte-identically when `params.grid` is `.None`. API note: `DensityParams`
  gained a `grid: Option<DensityGrid>` field — struct-literal consumers must
  add `grid: .None` (or use `DensityParams.default()`); `density_set_grid`
  takes `mut params` + `move grid`.
- **KI-25 — Detail normal tiles: 32 m world tile, no parallax on world-UV, art is mid-grade.**
  2 × 1024² RGBA8 normal+height tiles (8.0 MiB base; 10.67 MiB with mips;
  replacing the 1 MiB luma overlay → +7 MiB, terrain runtime 44.0 MiB) for
  gpu3d v0.14 slot 9 `detail_normal = true`; alpha is normalised height
  (0.5-centred) but gpu3d parallax only runs on mesh-UV surfaces (facade), not
  world-UV terrain, so terrain gets normal perturbation only. Tiles cover 32 m
  (`DETAIL_NORMAL_TILE_M`): ground blends grass+soil at 8 repeats (4 m),
  rock repeats 4× (8 m), both sampled at the material mip matching the 3.1 cm
  output texel. Committed art is generated in Python from the CC0 tiles
  (detail_ground 2,093,213 B, detail_rock 683,956 B); `detail_tile_from_*
  materials` is the pure Blood rebuild path (bilinear + periodic 4-cell mask,
  not byte-identical to the Lanczos fixtures). Vision at 1:1 crops: rock normal
  3/5 / height 2/5 (coherent facets, visible cell repetition at 4×4), ground
  normal 2/5 / height 1/5 (fine grain/fizz rather than readable tufts — the
  4 m repeat is the material's true world scale; chunk bake + world micro bands
  break it up in-scene). No mips/aniso upload code here — the app must upload
  with `texture_mip(..., mipmaps=true, aniso=true)`; `detail_strength` 0.5–0.7
  and `detail_scale` 32 recommended. No per-biome detail tile. Scratch
  software-lit sheet (wave11-t4-shot): Golden 2/5 → 3/5 with detail normal,
  Chicago 1/5 → 2/5 (bare harness, no shadows/specular/AO; detail reads as
  grain in the proxy) — see `tests/fixtures/NOTES.md`.
- **KI-26 — Material tiles are build-time only; the library never uploads them.**
  7 × 3 × 512² RGBA8 = 22,020,096 B (21.0 MiB raw; **15,385,136 B = 14.7 MiB**
  PNG committed under `tests/fixtures/materials/`, 23 PNGs incl. 2 detail
  tiles; grass PNGs are written with Pillow's default encoder so their bytes
  match the pinned spike-0T shas); runtime terrain base level is 44.0 MiB
  (36 MiB chunk albedo/normal/ORM + 8 MiB detail normal tiles), 61.5 MB with
  +33 % mips. `mat_set_from_tiles` builds box-filtered mip chains in memory
  (baker only); `mat_set_new` is the procedural fallback (48²-test size, 512²
  shipping); `mat_set_bytes` reports base-level bytes. `gen_material_tiles.py`
  needs network + Pillow + numpy and is documented dev-only — tests never run
  it; the example exits 1 if the committed tile PNGs are missing. The v0.6.0
  script also fetches/extracts the verified ambientCG Grass004 zip. Re-baking
  with different sources requires re-running the script and updating
  `materials/SOURCES.md` + the fixture tests' pinned hashes.
- **KI-27 — Road-network scope limits: no turning lanes, islands or grade separation; clustered merge residuals.**
  The graph+junction model is a 2D centreline network: one carriageway
  width per half-way (no lane-level turning lanes, lane arrows, medians,
  traffic islands or slip-lane radii), no bridges/tunnels/grade separation
  (a crossing without a shared node is deliberately left unmerged, and a
  shared node is always a flat at-grade junction), `oneway` is carried on
  `RoadWay`/`RoadHalfWay` but does not change geometry or markings (stop bars
  span the whole carriageway). **v0.6.0 `junction_polygons_clustered`** merges
  any junction pair joined by a half-way whose end trims overlap
  (`trim_a + trim_b > length`) or whose rings overlap geometrically: union of
  the member rings, short-link mid-plane partition, perpendicular-bisector
  separation, trim clamp `min(trim, 0.5·L)`, 60° narrow-fork cap at the mouth
  intersection, no junction at a closed-loop node (untrimmed loop strip);
  four-site gates: junction∩junction 2640/594/37/2244 → **0.0 m²**, strip∩junction
  6.6/0/99.7/49.3 → **0.0 m²**, loop trim 59.7 → **0.0 m**, CCW 100 %,
  watertight seams (exact strip-vs-junction triangle subtraction, untouched
  triangles bit-identical). Residuals: (a) stale seam corner metadata on
  clipped mouths after ring-edge snapping = **4 chicago / 0 res / 0 ind /
  2 golden** approaches (down from 7/0/0/7; mesh overlap is 0 but kerb
  chaining at those corners uses stale corner ids); (b) the `chicago_ind`
  self-loop strip is untrimmed open-ended at the loop node and its 5° teardrop
  tip self-overlaps over < 59 m (same asphalt material, z-fighting risk at the
  same lift) while the loop stem kerb has no junction at the loop end;
  (c) capped narrow forks end in a sharp mouth-intersection corner (no fillet);
  (d) the union keeps the largest CCW loop (holes filled) — no general
  hole/self-intersection repair for pathological rings; (e) junction clusters
  can still fail to cover a way shorter than ~2 × (max half-width + fillet) if
  its trims do not overlap a neighbour ring. No kerb-return geometry around
  building pads, no lane splits at forks beyond the generic fillet/cap, and
  no frontage/access-driveway handling. `Junction` gained `node_ids: Vec<u64>`
  (cluster members, single = `[node_id]`); struct-literal consumers must add
  it. `junction_polygons` stays the v0.5.0 unmerged geometry-compatible entry.
- **KI-28 — Junction fillet is a heuristic (single radius, one arc per corner, chord-sampled; narrow forks capped).**
  Every concave corner between adjacent approaches is one circular arc of
  radius `r <= R = clamp(max half-width at the node, 2.5, 8.0)`; when the
  tangency distance `R * cot(gap/2)` would exceed `2R` the radius tightens
  (`r = 2R / cot(gap/2)`), so closely spaced arms get sharper corners and
  there is no per-corner design radius, no separate left/right-turn radii, no
  compound/spiral curves, no tangent-to-kerb offset variants. Arcs are chord
  polylines sampled at `ceil(sweep / (π/2) * arc_segments_per_quarter)` (6 per
  quarter by default → 5 interior points per 90°), so a junction ring is a
  polygon: area/overlap probes are exact for the polygon, not the ideal arc
  (X centre 157.954 m² vs 158.6 for a continuous arc). Ring gaps with angular
  gap >= π use the node disc of radius `max half-width` (so a bend-2 node's
  outer corner is rounded with the road half-width, and a cul-de-sac cap is a
  semicircle of that radius). Trims are never shorter than the half-width and
  the mouth edge is straight across the approach (no skewed/bowed
  cross-sections). **v0.6.0 clustered path:** for adjacent approaches with
  angular gap < 60° (`π/3`) both trims are capped at the mouth-side-line
  intersection (`sp`/`tp`) instead of `sp + fillet tangent` (30–40° forks
  drop from 26–29 m to ~10–16 m), the corner arc is skipped (sharp mouth
  corner), and every trim is clamped to `min(trim, 0.5·half_way length)`; a
  perpendicular arm shorter than the junction ring can be lost if a short-link
  clip cuts its mouth (degenerate synthetic layouts only).
- **KI-29 — Strips are 3-column, 2-vertex seams, flat cross-section; mouth edges interpolate linearly.**
  Network strips carry 3 vertices per interior row (left edge, centre, right
  edge) and 2 vertices on each seam row (`JUNCTION_SEAM_POINTS = 2`, the
  junction mouth corners) — no shoulder band in the network strip (legacy
  `drape_road` shoulders stay legacy-only), no cross-slope/crown/banking
  (every vertex sits at `height_at + lift_m`; a 7–14 m road is one bilinear
  sheet), no mid-lane vertices and no extra columns for wide primaries (a
  14 m primary strip is 3 columns, 7 m between columns). Junction rings carry
  only their seam corners and arc vertices, so the junction surface
  interpolates linearly between ring vertices (a mouth edge between corner
  heights has no centre sample). Strips are skipped where available length is
  < 0.5 m; a half-way whose junction approach is missing (e.g. caller passed
  partial `junctions`) falls back to a seam at the node. `smooth = false`
  skips the guarded Catmull-Rom densifier (straight segments). `h > 0` lifts
  are uniform: no per-vertex terrain-conforming shoulder drop like
  `RoadOpts.shoulder_drop_m`.
- **KI-30 — Kerb/sidewalk loops follow the ring boundary; dropped-kerb zones match within 3 m; v0.6.0 chamfers/defaults.**
  Kerbs and sidewalks are built only along the road-edge boundary chains
  (strip edges + junction ring gaps) — no sidewalks across parking lots, no
  separate sidewalk network, no building-frontage segments, no gap for
  driveways/crossings other than the dropped-kerb height flattening. Chains
  close around the whole road component (a tree network gives one loop around
  the outside; a road cycle gives one loop per face); `closed_loops` counts
  them. Kerb/sidewalk stations are the boundary polyline vertices (strip rows
  every ~2 m, arc chords ~0.9 m at R = 3.5 m) with miter offsets, so a long
  straight side-line remainder of a large junction keeps only its endpoint
  chord (no intermediate stations on that straight segment). A bend node's
  outer kerb follows the node disc (radius = max half-width) rather than a
  designed kerb return. A `DroppedKerb` zone applies to every loop whose
  nearest station is within `DROPPED_KERB_MATCH_M` (3 m) of its centre (two
  loops near the same crossing are both flattened), flattens the kerb top to
  `dropped_height_m` over `± half_len_m` of arc distance around the nearest
  station, and ramps linearly to the full height over `dropped_ramp_m`; there
  is no true crosswalk ramp (sidewalk dips with the kerb), no tactile paving,
  no driveway apron geometry, and `junction_arcs = false` removes all corner
  arcs (open paths ending at the mouths). **v0.6.0:** a 0.6 m chamfer replaces
  sharp kerb noses (turn > 120°, both adjacent segments ≥ 1.2 m;
  `kerb_chamfers` in `KerbSidewalkMesh`, 21/48/15/44 on chicago/res/ind/golden);
  defaults widened to kerb `0.24 m`, dropped ramp `1.5 m` and
  `DROPPED_KERB_HALF_LEN_M = 3.4 m` (option defaults documented; app re-pins
  2.2→3.4 / 1.0→1.5 / 0.18→0.24 in Phase 5); closed-loop ways emit the outer +
  inner closed kerb boundary loops (chicago_ind loop). Residual: the self-loop
  stem half-way has no junction at the loop end, so its kerb edges are not
  emitted; dropped-kerb zone↔3 px capture gate is an app Phase 5 check.
- **KI-31 — Markings are geometry only: paint albedo is the app's job; one uniform dash pattern; full-width stop bars.**
  `road_markings_trimmed` emits white-paint quads with no colour/material;
  the app must keep the paint albedo `<= ROAD_PAINT_ALBEDO_MAX` (0.34 linear)
  and render it with `paint_lift_m` (0.02 m) above the strip lift (default
  total 0.04 m above `height_at`). Centre lines are gated only by
  `road_class_has_center_line` (residential/tertiary/secondary/primary/
  unclassified with width >= 6.0) and use one 3 m dash / 6 m gap pattern for
  every class (no per-class patterns, no double centre lines, no lane
  separators for multi-lane roads, no arrows, stop text, hatching or parking
  bays); dashes start at `trim + clip_m` (2 m) from the seam. Edge lines are
  clipped `clip_m` before every junction seam and are straight-offset with
  `offset_polyline` (miter clamp 0.35, so an extreme sharp bend can pinch).
  Stop bars span the full carriageway minus `edge_bar_m` (0.15 m) per side at
  every approach of a degree >= 3 junction (no per-direction or oneway
  awareness; degree-2 and dead-end caps get none). Zebra crossings are opt-in
  per `(half_id, at_from)`, fixed 0.5 m bars with 0.6 m gaps starting 2.0 m
  beyond the seam, at most 4 bars (`zebra_max_bars`), spanning the
  carriageway minus `edge_bar_m`; no staggered/diagonal crossings, no signal
  stop placement logic.
- **KI-32 — No network validation or repair; O(n²) clustering; Copy advice; `Junction.node_ids` field.**
  `road_network_from_polylines` clusters vertices within 0.5 m by a linear
  scan over nodes (O(points²) in the worst case — fine for city bundles of a
  few thousand points, not tuned for continent-scale data), snaps only way
  *endpoints* within `other half-width + 0.25 m` of another way's interior
  segment (T junctions; a way endpoint that lands inside a third way's width
  at a node is not re-snapped), never splits a way at a self-crossing or an
  interior-interior crossing (by design: crossings without a shared node stay
  unmerged), does not merge duplicate ways or remove zero-area loops, and
  keeps a way's first way/point order (no normalized orientation). There is
  no network simplification, no face/block polygon extraction from the kerb
  loops, no heading or slope checks beyond `height_at`, and no error type
  (degenerate input yields empty meshes/junctions, not diagnostics).
  `JunctionApproach` carries `@derive(Copy)` at 144 bytes (lint advice
  `large_copy_struct`, same class as `MaterialParams`); `NetworkStats` is
  96 bytes with `@derive(Copy)` (advice). `Junction.ring_xz` and
  `RoadHalfWay.points_xz` are flat `Vec<f64>` copies (callers cannot borrow
  the graph without cloning). v0.6.0 adds `Junction.node_ids: Vec<u64>`
  (breaking for struct-literal consumers) and a 32 m-grid spatial bucket in
  the strip-vs-junction clip (golden strip stage 12.99 → 5.43 ms, total
  25.75 → 17.43 ms min-of-5; candidate junctions stay in ascending order so
  output is bit-identical to the unindexed scan).

- **KI-35 — Detail-normal tile contributes ≤ +0.3 DN at street distance; plan's 12 DN detail-normal AC unreachable.**
  The gpu3d slot-9 detail tile is 1024² over a 32 m world tile (3.1 cm texels,
  mip-filtered at 3–30 m) and gpu3d caps `detail_strength` at 1.0; spike 0T
  swept strength 0.25→0.75→1.0, world scale 32→12 m and ×3/×6 boosted
  `detail_ground` normals: high-pass luma std stayed within ±0.3 DN of
  baseline (7.2–10.4 DN at distance, 3.2–5.8 close) — only the capture patch
  luma std (20.8–26.2 DN) passes. v0.6.0 keeps the detail tile at 32 m /
  strength 0.5 (no runtime throb) and re-scoped the Wave 12 AC to patch luma
  std ≥ 20 / hp ≥ 7; fixing the detail slot needs a design change (luma
  detail + normal or a closer repeat with LOD), not a strength tweak.
- **KI-36 — Bright cyan L-shaped seam on the ring 3/4 hill slope when haze is reduced.**
  Spike 0T's far-ring 2048×512 + warm tint + reduced haze (fog 150–4000,
  Aerial 0.00008, sun_hint 0.80) raised Golden ridge-band p10–p90 contrast
  37.2 → 79.6 DN (2.14×) but revealed a bright cyan/white L-shaped seam near
  capture (x≈1120–1279, y≈250–300) that the old heavy haze masked; it is not
  present in baseline captures. Root cause is app-side (ring 3/4 skirt/seam
  colour/normal or tint interaction), not reproduced by the pure library bake
  (chunk meshes are unchanged; skirt depths/seam chord gaps pinned). Recorded
  as an app Phase 5 prerequisite: fix the seam (or mask it) before enabling
  `ring_specs_far_hires()` + the haze table; the library default stays
  1024×256 and the far-hires preset is opt-in. **v0.7.0 Phase 2 update
  (KI-37):** the `golden_day` seam was localized to **ring 4 interior**
  (r 1,591–2,244 m, θ 230–235°, NOT the 900 m ring 3/4 boundary) and proven
  to be a sun-angle specular glint, not geometry; see KI-37. The two entries
  describe the same `golden_day` pale line family (KI-36 from the 0T haze
  experiment, KI-37 from the shipped `golden_day` capture).
- **KI-37 — Far-ridge pale seam in `golden_day` is a sun-angle specular glint, NOT terrain geometry (kept/accepted; not library-side).**
  **Symptom:** 1–2 px pale blue-white diagonal seam (luma 183–186, RGB
  ≈ [173,188,202]) on the upper-right ridge of `golden_day.png`, running
  (1184,261) → (1206,301) then kinking right (~x 1278); 144 high-pass pixels
  (window x 1040–1280, y 200–360; the earlier 186 px mask counted the fainter
  second leg). Colour equals the local sky-dome pixel within ~1 DN (median),
  and it is invariant under AO/bloom/env/shadows/SSR/far-hires/veg/material
  path (`SKY_TERRAIN_TILES=off` procedural tiles show the identical seam;
  `SKY_TERRAIN_DEM=off` procedural terrain has none).
  **Terrain-library diagnosis (v0.7.0):** (1) The app DEM was rebuilt exactly
  in a scratch probe (16 Mapzen z14 terrarium tiles → `dem_grid_from_tiles`
  1024² → `terrain_heightfield_shifted`, h0 1729.5095 m; H range −34.256…512.453 m;
  relief 546.709 m matches the source). (2) CPU ray-cast against the library's
  own ring ladder (`chunk_mesh_ring` geometry, ring 4 26,163 verts / 51,200
  tris): **0/144 seam rays miss**; all hit ring-4 triangles, r
  **1,591–2,244 m**, slope 13–42° (median ~30°), grazing angle 0.6–39°
  (median 16°, i.e. not a silhouette tangent), barycentric interior
  (min edge 0.001, median 0.079) — the ring 3/4 mesh is watertight there.
  (3) Coverage compare of the model vs the capture over the ridge
  (1,012 samples, 3×4 px): 7 mismatches, all on the seam line — geometry
  matches the capture everywhere else. (4) **Sun sweep**: at
  `SKY_CAPTURE_JD 2461213.30` the seam is absent (1 matching px), at .32/.34/.35
  it is present with the centroid moving (1206→1214→1224), at .37 it moves on;
  golden hour (.6) and sunset (.72) show none. (5) At night
  (JD 2461395.75) the same pixels are normal dark terrain (night sky at that
  azimuth is B≈25, seam B=13). (6) `SKY_DETAIL=off` / `SKY_NORMAL=off` do not
  change it → not normal-map/data art. **Conclusion:** the seam is a direct
  **sun specular highlight** (GGX grazing-angle glint contour) on the far
  ridge, a gpu3d shader/lighting matter; the terrain library cannot remove it
  (unless a roughness floor/normal bake change were requested — it is already
  roughness ~0.86 there and `terrain_roughness 1.0`). Kept as accepted;
  app/gpu3d fix: clamp grazing-angle sun specular / raise roughness floor for
  far rings / cut `TERRAIN_SPECULAR` at distance, then `ring_specs_far_hires`
  + reduced haze can be enabled. The 1–2 px pale line in `golden_day` is
  expected to remain until that shader change.
- **KI-38 — Road wear field is a 2-lane 25 %/75 % strip model; coverage and contrast are heuristic.**
  `road_wear_for` models two lanes only (lane centres at 0.25·W / 0.75·W,
  tracks ±0.35 m, 0.50 m band, lateral wander ±0.20 m, intensity floor 0.40,
  ~22 m + ~6 m longitudinal noise). Multi-lane carriageways, turning lanes,
  parking bays, junction aprons, drains/inlets, tire marks and traffic-load
  variation are not modelled. On a 4 m × 8 m strip, seed 4242 (256×512 mask):
  wheel mean/coverage 0.328 / 0.484, kerb 0.068 / 0.111 (0M's blurred mask
  measured 0.149; our 0.25 m band × noise breakup is sharper), gutter
  0.024 / 0.068; wheel-track mean 0.749 with longitudinal CV 0.141 (the 0M
  complaint was that bands read as constant stripes); roughness at a fixed
  track sample 0.86 → 0.744 (Δ −0.116; −0.128 at exact track centre where
  polish = 1); kerb edge mask 0.890 with combined edge albedo gain −0.269.
  The mask only covers the carriageway strip (caller applies it to road UVs);
  the library does not bake the road texture.
- **KI-39 — Scanned asphalt 1024² aggregate can pore-slip/alias at very close or grazing views; mip chain is box-filtered.**
  The 8 m asphalt tile is 1024² (1.28 px/cm) with albedo high-pass gain 1.80
  about a 2 px Gaussian (10 m footprint = 2×2 block-average → 512²: high-pass
  std **10.5 DN** ≥ 8 gate, v0.6.0 procedural was 2.3 DN; luma 0.190, sat
  0.112, normal XY 1.30). At < ~2 m distance or on near-grazing slopes the
  aggregate stones sit below the 10 m gate and will pore-slip (sub-texel
  shimmer) under the renderer's sampler until mip 1–2; `mat_tile_mips` uses
  a plain 2×2 box filter, which softens normal/albedo aggregate over the
  chain (no variance-preserving normal mip, no parallax). Mitigation is the
  renderer's anisotropy/mip bias; the gate in the tests is the 10 m 512²
  high-pass ≥ 8 DN.
- **KI-40 — Dry-ground tile is tuned for Golden's capture; the palette only swaps ground slots.**
  `MAT_DRY_GROUND` tile R−G is **+20.41 DN** (target +20.4; capture projection
  in 0M measured R−G ≈ +8.9 after the app's capture tone — the library's
  gain-only probe over the tile gives capture G−R −1.71 / sat 0.407 because
  the capture additionally adds light/haze; the library test asserts only the
  tile R−G and the dry-palette chunk bake ≥ +8 DN R−G). `biome_ground_for`
  remaps only the `grassy`/`dry` splat slots (soil/scree/rock/gravel/snow
  pass through) and keys on the WorldCover dominant class alone (no
  fractional mix, no elevation/slope biome switching, no per-site bespoke
  palette).
- **KI-41 — Kerb profile / chain-orientation scope (v0.8.0; accepted).**
  The 8-column profile (gutter pan, inner face, 0.15 m kerbstone, buried outer
  face; 8 verts / 8 tris per station) is emitted by `trimmed_kerb_sidewalk`
  and `kerb_profile_mesh`; the legacy `kerb_ribbon_mesh` stays the 6-column
  L-prism, so a consumer mixing the two gets two different kerb cross-sections.
  `kerb_profile_mesh` clamps width 0.15–0.30 m and gutters 0–0.60 m, and it
  subdivides a 2-point polyline at 2 m (`rn_densify` itself only resamples
  ≥ 3 points). Chain-side normalisation remains **start-point based**
  (`rn_chain_faces_road`, 0.75 m probe): v0.8.0 also tried an 8-station
  majority vote — it left all 31 `chicago_res` chain decisions unchanged and
  mis-flipped the `net_x` closed loop (118.8 m² of sidewalk back over the
  strips), so it was reverted. Dropped kerbs stay via `DroppedKerb` zones
  (ramped); a profile-level dropped kerb (`kerb_profile_for(crossing)` +
  `kerb_profile_columns(.., dropped_height_m)`) is flush and carries no ramp.
- **KI-42 — Wheel-track gain trade-off (v0.8.0; accepted; re-measure in app).**
  The 0T prototype at gain 0.62 measured **+32.3 DN** at 10 m but overshot on
  junction aprons, so the library ships `ROAD_WEAR_WHEEL_GAIN` **0.45** in the
  recommended 0.42–0.48 window with the band widened 0.50 → 0.60 m
  (`ROAD_WEAR_WHEEL_HALF_M 0.30`) and roughness gain 1.15 (−0.147 at full
  polish). The ≈ 20–22 DN figure is a tile-gain projection against the scanned
  0.190-luma asphalt, not an in-scene measurement: the app re-capture must
  confirm the AC7 ≥ 15 DN gate and that the bands do not over-read at a
  junction. `ROAD_WEAR_WHEEL_ALBEDO_DN 15.0` is the gate constant.
- **KI-43 — Planar apron UVs are one frame per apron (widest approach).**
  `apron_strip_uvs` projects every apron vertex on the widest non-path
  approach frame (`apron_frame`), u squeezed 0.15..0.85 (no kerb-edge grime /
  gutter streak on an apron) and v = along/32 m from that approach's trim.
  Consequences: a skewed/irregular apron's wear is not lane-accurate on the
  other approaches, the junction polygon is not split per approach, and the v
  phase is anchored to the trim rather than the world grid. The alternative
  (per-segment nearest projection) was rejected in 0T — it fans the wear into
  radial smears.
- **KI-44 — Ribbon safety clips are centroid-based triangle drops.** The
  SW-corner paver tongue (0T residual 2) is removed by
  `clip_ribbon_over_junctions` (bounding-box-guarded `ring_contains_xz` on the
  triangle centroid): 87 extra triangles / 66.4 m² on `chicago_res`, giving
  306 / 60,124 vertices (0.51 %) and 492 / 79,810 triangles still touching
  road or junction (edge-crossing only — no triangle centroid is inside).
  This is not an exact polygon subtraction; `clip_sidewalk_over_carriageway`
  drops by centroid with a 5 cm shrink, and `clip_ribbon_long_edges` uses a
  fixed 5 m edge threshold. Vision confirmation of the tongue (and that no
  sidewalk gap opens at the corner) needs the app A2.4 re-capture — no app
  edits are in scope for this library phase.
- **KI-45 — Apron/strip wear v-phase mismatch at the seam (0T residual 4;
  accepted, not fixed).** An apron's wear v is `along / 32 m` measured from
  the approach trim on the apron frame; a through-strip's v is world-anchored
  `x/8, z/8` (`RoadStripOpts.uv_tile_m 8.0`), so the wheel-noise phase jumps
  where an apron meets a strip. Fixing it needs a shared wear-v anchor across
  strips, aprons and junction surfaces (a bake-path contract change), so the
  seam discontinuity is documented rather than patched in v0.8.0; it is low
  visibility at capture scale (0T) but visible in a 3 m close-up.
- **KI-46 — Kerb arc-length UV limits (v0.9.0; accepted).** `KerbUv.ArcLength`
  maps `u = arc_length / ROAD_KERB_JOINT_M (1.0 m)` and `v` to the profile
  perimeter fraction (`kerb_profile_v_fractions`). Consequences: one stone
  joint repeats at every `u` wrap, so a closed kerb loop repeats the joint at
  its seam rather than aligning a whole number of stones; `v` is recomputed
  from the local dropped height, so a ramp cross-section compresses the
  kerbstone band and the pan/face boundary is not at a constant `v` (the
  `GUTTER_LANE` constant is the raised-profile band; consumers sampling the
  pan should clamp to `v < GUTTER_LANE[1]`). Geometry (positions/normals) is
  unchanged from v0.8.0 — only UVs differ, pinned in
  `tests/roads_v9_tests.blood`.
- **KI-47 — Dropped-kerb tactile strip follows the 2 m kerb station spacing
  (v0.9.0; superseded by the v0.9.1 pad contract, KI-52).** The old
  `KerbSidewalkMesh.tactile` ribbon is gone; v0.9.1 emits one straight pad per
  crossing approach instead. `DROPPED_RAMP_M 1.75` remains a linear blend
  (`dropped_kerb_height`), not a smooth curve.
- **KI-48 — Road-tile atlas / junction-paint limits (v0.9.0; junction paint
  retired in v0.9.1, KI-50).** The baked atlas lanes are procedural in the
  library (`road_lane_*`); the app re-bakes its scanned asphalt base, so the
  measured apron/asphalt contrast ratio here (0.004 / 0.032 ≈ 0.13) is a
  reference, not the shipped number. The paint lane keeps one 4.4 m period
  phase-locked to the widest approach and is now baked at 2× texel density
  (KI-53); `junction_paint_uvs` is legacy only — the junction surface always
  uses the apron lane and junction paint is decal geometry.
- **KI-49 — Nested `DemPatch` contract limits (v0.9.0; accepted).** Patches are
  sampled by their own placement (`origin_x/origin_z/cell_m`) and the highest
  `priority` wins (ties: lower index); there is **no feather/blend** at a patch
  edge, no `heightfield_from_dem_grid` analogue that consumes patches (the
  Wave 16 3DEP Golden / CHMv1 data path adds it), and a patch whose grid
  placement disagrees with `grid.origin_*` is legal by construction (the
  placement fields win). The fixture is a synthetic 1 m patch over a 10 m base
  grid; real 1 m 3DEP data is Wave 16.
- **KI-50 — Junction paint retired to decals (v0.9.1; accepted; closes app
  KI-W15-1 as retired).** `MarkingRole.JunctionPaint` is removed;
  `road_markings_trimmed` emits stop bars and zebra bars as `StripDecal` quads
  **inside** the junction polygon (`decal = true`, `lift = 0`), and
  `junction_surface_mesh` always uses the clean `apron_strip_uvs` lane (the
  legacy `paint` flag still reports its argument but no longer switches UVs).
  `junction_paint_uvs` / `JUNCTION_PAINT_V_TILE_M` are kept for v0.9.x callers
  that still bake their own cell; remove in v1.0. Consequence: a consumer must
  draw the marking decals over the junction surface (no baked zebra in the
  apron) and keep the apron lane clean. X fixture: 4 stop-bar decals inside the
  ring (`junction_decals` 4), `dropped_in_junction` 0.
- **KI-51 — Corner-fan UV limit: ArcLength removes the across-band stretch, not
  the fan shear (v0.9.1; accepted).** `RoadFanUv.ArcLength` maps
  `u = column_arc / SIDEWALK_PAVER_TILE_M` and `v = radial / tile`, so the
  per-axis texel stretch is 1.000 on `net_x` (gate 1.25); the legacy
  `RoadFanUv.Radial` mapping (`u = column · 0.5`, `v = column_arc / tile`)
  measures 1.200 on the same mesh. Across a corner the paver grid still fans
  (the along-arc phase differs between columns), which is the intended polar
  mapping, not a texture stretch. `sidewalk_fan_stretch` skips offset quads
  compressed below 0.25 m at chamfered junction noses.
- **KI-52 — Tactile pad contract (v0.9.1; accepted).** One straight pad per
  crossing approach (`TACTILE_PADS_PER_CROSSING` 1): 0.6 m deep
  (`TACTILE_PAD_DEPTH_M`) from the kerb edge, width = the zone's crossing width
  (`2 · half_len_m`, clamped 0.3–20 m), tangent-aligned at the zone's nearest
  station and subdivided every `TACTILE_PAD_SEG_M` 0.5 m. The pad does not
  follow the kerb chain, so corner return arcs carry no tactile ribbon; a zone
  whose half-length is ≤ 0.1 m falls back to `DROPPED_KERB_HALF_LEN_M` 3.4 m,
  and a zone within `DROPPED_KERB_MATCH_M` 3 m of two chains gets one pad per
  chain (one per approach). `tactile_zones` counts zone applications,
  `tactile_pads` counts emitted pads (equal at 1 per crossing).
- **KI-53 — Paint-lane texel density is a texture-space stat (v0.9.1;
  accepted).** `road_lane_paint` bakes at `ROAD_PAINT_TEXEL_SCALE` 2
  (512 → 1024²) and `road_lane_edge_gradient` pins 169.3 DN/px (`edge_dn`,
  gate 120 DN/px); the app still owns the `marking_edge_gradient` DN/px
  measurement on `kerb_straight` because no view-distance coordinate is
  available in the library. The lane keeps the 4.4 m stop/zebra pattern; the
  clean apron lane is separate and unchanged.
