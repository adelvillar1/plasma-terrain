# Known issues — terrain v0.2.0

## Burn-down status (2026-12-26)

12 KI rows (KI-1..KI-12) — 0 open, 12 accepted/documented.
Version v0.2.0 (Blood 0.0.19, macOS arm64); evidence: fresh workspace copy
`blood check .` ok, `BLOOD_NO_VERDICT_CACHE=1 blood test .` **27/27 passed**,
release measurements in `tests/fixtures/terrain_measured.json`. v0.2.0 raises
micro/detail/near chunk textures (1024² micro 0.5–16 m, 1024² detail 16–60 m,
1024×512 near), lifts and desaturates the grass palette (luma 0.37–0.48,
sat mean 0.21–0.23) with high-frequency speckle, dry/soil breakup and stronger micro
detail, and raises the mid ring to 320 segments × 24 rows (1024×256) and the far
ring to 384 segments × 18 rows (64,416 tris / 33,503 verts). The v0.1.0
scratch render sheet (gpu3d v0.12 material v2,
flora v0.4.0 trees) is kept as the visual-probe record:
`~/.hermes/cache/scratch/wave9-terrain-render/out/terrain_v1_{day,closeup,seams,map}.png`
(see `tests/fixtures/NOTES.md`).

### Open (0)

### Accepted / documented (12)

- **KI-1 — Analytic erosion approximation, not a physical solver.**
  Shaping is domain-warped fBm + ridged multifractal (`ridge_mix`), high-
  frequency rolling detail (`detail_m`) and terracing, followed by 3 Jacobi
  thermal-erosion passes on the grid (`talus_slope`, 4-neighbour material
  transfer). There is no hydraulic erosion, sediment transport, river network
  or flow accumulation. It gives crisp ridges/valleys at the default preset
  (relief 311 m over ±2.5 km, slope mean 0.081, steep `> 0.17` on ~5–7 % of
  samples) but lacks gullies and alluvial fans; accept as game-scale terrain,
  revisit if hero vistas need real erosion.
- **KI-2 — No real DEM decoder or georeferencing in v0.1.**
  `heightfield_from_dem` takes caller-provided f32 heights only (square grid,
  metres, origin + half-extent); decoding terrarium/GeoTIFF/OSM elevation and
  projection/CRS belongs to `dem`/`geodesy`/`osmgeo`. No nodata flag: non-finite
  heights are ignored for `min_h/max_h`, `height_at` maps NaN coordinates to
  the minimum corner. No tiled/streaming grids or non-square grids.
- **KI-3 — Texture memory and bake cost.** v0.2.0: default five-ring bake is
  2,752,512 texels/channel: albedo 11.25 MiB, normal (with roughness alpha)
  11.25 MiB, optional separate roughness 11.25 MiB → raw 33.75 MiB, upload
  (albedo + normal) **22.5 MiB**, +33 % mips **30 MiB**, within the 24/32/36 MiB
  visible targets. Release bake cost is **~958 ms for all five rings** (micro
  1024² ~417 ms, detail 1024² ~344 ms, near 1024×512 ~157 ms, mid 512×128
  ~20 ms, far 512×128 ~20 ms); dev builds are several times slower. Baking is
  intentionally app-cached/offline, not per-frame. No shared tiling detail
  atlas yet (per-chunk polar textures); a 1024² micro texture is reused across
  the whole central 16 m disc.
- **KI-4 — Polar ring pinch and seam handling.**
  Ring 0 (0.5–16 m) closes the centre with a centre-cap triangle fan
  (`center_cap`, `cap_vertex`) instead of a degenerate polar column, so there
  is no centre hole or pinched sliver; tests assert no vertex inside `r0`
  except the cap and every triangle area > 1e-5 m². Rings do not share edge
  vertices: adjacent rings differ in angular segmentation, so boundary chords
  can gap up to 7.93 m (radius 900 m). Every boundary carries an inward-facing
  skirt apron (3/8/14/22/36 m) and meshes are built so the gap is always
  covered by the smaller skirt at that joint (measured gaps 0.05/0.30/2.90/
  7.93 m vs 8/14/22/22 m; > 3× margin at 900 m). Skirts add ~2,880 tris and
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
  (measured 1.5e-5 m error); raised shoulders rely on `lift_m`.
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
