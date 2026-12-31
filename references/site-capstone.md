# Capstone site mode: a whole plant on its real terrain

For a final-year design project (capstone, "tugas perancangan pabrik"), a thesis or a poster: process areas on real ground, joined by roads and pipes, opened from a QR code on a phone. Every number shown comes from the project's own mass balance.

Contents: 1 install · 2 workflow · 3 site.json · 4 terrain · 5 layout, roads, pipes · 6 viewer and zoom · 7 UI rules · 8 motion and tour · 9 pitfalls · 10 test · 11 publish

## 1. What to install

Check first, install only what is missing, and ask the user before any download (say what, from where, how big).

| Need | What | How |
|---|---|---|
| Always | Python 3.10+ with `numpy`, `scipy`, `Pillow` | `python -m pip install numpy scipy pillow` |
| Always | Three.js. The starter loads 0.187.0 from cdn.jsdelivr.net, so nothing to install | For offline or no-CDN use: `npm install three@0.187.0`, copy `build/three.module.js`, `build/three.core.js` and the addons you import into `vendor/`, and point the importmap there. Keep `three` and its addons on the same version |
| Always | A local web server, because `file://` blocks the data files | `python -m http.server 8000` in the output folder |
| Real site | Terrain fetcher: `scripts/site_terrain.py` (no key, no account). It prints the tile count and size, and fetches only with `--download` | Hosts: s3.amazonaws.com (elevation), tiles.maps.eox.at (satellite photo). A 6 km site is about 2-3 MB |
| National DEM | `tifffile` to read GeoTIFF | `python -m pip install tifffile` |
| Opening map | `shapely` for `scripts/coastline.py`, plus Natural Earth `ne_10m_admin_0_countries.geojson` (13 MB, public domain, github.com/nvkelso/natural-earth-vector) | `python -m pip install shapely` |
| Numbers in Excel | `openpyxl` (`data_only=True` reads the calculated values) | `python -m pip install openpyxl` |
| Detailed equipment | Any tool that exports GLB: Blender, Fusion (via Blender), or code-built geometry | Optional. The starter draws labelled solids until a GLB exists |
| Publishing | `git`, and `gh` for GitHub Pages | Optional |

## 2. Workflow

Run the demo first. It needs no downloads and proves the setup works:

```
python scripts/site_build.py --demo out
cp assets/site_starter/index.html out/
cd out && python -m http.server 8000
```

Then, for the real plant:

1. **Collect.** Site coordinates, mass and heat balance, equipment list, PFD, equipment sizes. List what is missing. Agree with the user on the areas (usually 5-10) and what the poster must show.
2. **Terrain.** `site_terrain.py LAT LON HALF_KM work` shows the download. With the user's OK add `--download`.
3. **Plan.** Write `site.json` (section 3). Export equipment and streams from the workbook with a small script. Never retype them: when the balance changes, the export runs again.
4. **Build.** `site_build.py site.json work/grid.npz out`. It stops on unknown tags, overlapping pads and roads that are too short for their climb. Read every `WARN`, then fix it or explain it to the user.
5. **Look**, with the starter as it is. Settle layout and roads before modelling any equipment. Moving an area later costs far more.
6. **Detail.** One GLB per area, then motion, tour, opening screen, trees.
7. **Test** (section 10), then **publish** (section 11).

## 3. site.json

Metres; x = east, y = north, origin = the site coordinates. The `DEMO` dictionary in `site_build.py` is a complete example.

| Key | Content |
|---|---|
| `title`, `subtitle`, `lang`, `site` | `site` is `{lat, lon}` |
| `kpi` | `[value, unit, label]`, as text, already in the reader's number format |
| `types` | Stream types: `{key: {name, color, liquid?}}`. 5-8 at most |
| `areas` | `{id, name, cx, cy, ang, L, W, z?, model?}`. `ang` is counter-clockwise. Without `z` the pad takes the median ground level. `model` is a GLB path: y up, origin at the pad centre, floor at 0 |
| `roads` | `{name, w, max_grade, via: [[x, y], ...]}`. Start and end on a pad edge |
| `equipment` | `{tag, name, area, u, v, size: [l, w, h], shape?, pump?, data?}`. `u` runs along L, `v` along W. Set `pump: true` on real pumps |
| `streams` | `{id, name, type, src, dst, rate}` |
| `stops` | Tour: `{area or tag, dist, title, text, streams, figs, note?}` |
| `assumptions` | Sentences shown in the panel |
| `trees`, `zoom`, `attribution` | Tree count; `{min, max}` in metres to override the calculated zoom limits; credit line |

## 4. Terrain

- **Pick the size from the plant.** The builder warns when the terrain is too small to frame the site without showing its edge. Start with a half-width of about twice the distance from the centre to the farthest pad corner, and add room for tailings, ponds or a pit.
- **Resolution matters more than area.** The tiles hold about 30 m of real detail, so a pad edge can be several metres off. A national DEM is better. Indonesia: DEMNAS (about 8 m, free account at tanahair.indonesia.go.id; the user downloads the sheet). Resample any GeoTIFF to `np.savez(grid, E=E, step=step)` with row 0 = north, square, with the origin in the centre cell. Sample at pixel centres (`- 0.5`); a half-pixel shift costs metres on a slope.
- **Forest height.** Radar DEMs measure the canopy. Smooth the ground inside the site after clearing, or pads get a bumpy rim.
- **Credit** DEM and imagery on screen. EOX Sentinel-2 cloudless 2016 is CC BY 4.0. Later years do not allow commercial use.
- **Far view.** For a horizon, add a ring of coarse terrain (about 100 m grid, 20 km out) that is lowered 1 m below the inner terrain, so that it never pokes through.
- **Do not paint roads or pads into the satellite texture.** They stay behind when the layout moves and look like broken roads in the forest.

## 5. Layout, roads, pipes

- **Place areas by function.** Follow the process order, keep gravity flows downhill, put ponds and tailings low, keep dust upwind of offices, offices near the gate. Compare a few positions by cut and fill (`earthwork` in the output).
- **Roads** need length for their climb: rise / grade. For mine haul roads 8% sustained is a common design limit and light vehicles manage 10%; ask for the project's own standard. Leave a level landing at every pad (the builder does). Prefer one wide bend over many small ones. Let a road from outside enter at the edge of the map: a road that stops in the forest looks broken.
- **Liquids do not climb by themselves.** The builder warns when a liquid stream rises and its source is not a pump. A pump at the high end does not help, because suction lift is limited to roughly 7 m. If the balance has no pump there, tell the user: it is a finding for the PFD, not only for the picture.
- **Pipes** leave from the side of a unit, run at rack level and clear what they cross. The starter draws straight elbows and does not know about buildings. For a roofed area give the real route: through the wall below the eaves, clear of the crane, ending on a nozzle or header. A pipe that ends in the air or cuts a roof is the first thing visitors notice.
- **Solids** go by conveyor with transfer towers, not by pipe.
- **Tailings, pit, camp, substation, water supply:** show them, and say which ones are illustrative.

## 6. Viewer and zoom

`assets/site_starter/index.html` is one file: terrain, pads, roads, units, streams with moving markers, pins, info card, looping tour, phone layout. Adapt its look per project (section 7). For a large project split it into modules.

**Base the zoom limits on the site.** A 200 m workshop and a 6 km mine need different numbers, so never copy limits from another project.

| Limit | Based on | Starter |
|---|---|---|
| Zoom in | The smallest thing a visitor must read. Go closer only if the models hold detail at that distance | 1.5 × the largest side of the smallest unit |
| Zoom out | The distance that frames all areas, and the distance where the edge of the terrain appears. Take the smaller | min(2 × whole-site view, 1.7 × terrain half-width) |
| Opening a unit | Its own size and the room around it, so that its pipes stay readable | The larger of 4 × the unit and 0.4 × the pad's short side |
| Pan | The terrain that exists | Target stays within 85% of the half-width |
| Tilt | The horizon: looking along the ground shows the map edge | 1.42 rad from vertical. Lower it without a far ring |
| Ground | Camera never below the terrain | min(3 m, half the zoom-in limit) |

With a far terrain ring the outer limit can grow to what the ring covers. Override with `zoom` in `site.json` when the user wants something else. Test both ends on a phone and a laptop. Also:

- The near clipping plane follows the distance (distance / 100). A small fixed value makes roads flicker from far away.
- Use `zoomToCursor`, so that wheel and pinch go where the user points.
- On portrait screens the horizontal view is narrow: move back about 1.5 times.
- Shift the camera (`setViewOffset`) so that the subject sits in the area the card leaves free.
- Shadows: size the sun's shadow box to the view distance, or they are coarse close up.

## 7. UI rules

The 3D view is the product. Everything else gives way to it.

1. **Phone first.** The QR code opens on a phone. The card is a bottom sheet, at most about 40% of the height, with more on request; on a laptop it is a side panel. Test 375 × 812.
2. **Panels never cover the subject.** Opening one shifts the camera.
3. **One job per screen.** Opening screen: name, 3-4 key figures, two choices (follow the process, explore freely). Area: its units. Unit: its streams and data. A back button at each level.
4. **Look.** Take fonts and colours from the user's poster or brand. Ask for them. One accent colour, neutral surfaces. Stream colours are data: keep them out of buttons, and always show a legend with names.
5. **Touch targets** at least 40 px, visible keyboard focus, `aria-label` on icon buttons, text contrast 4.5:1, body text 14 px or more and nothing under 12, `env(safe-area-inset-*)` on phones.
6. **Labels.** Pins for areas; unit names only when close or selected. Hide pins during the tour.
7. **Say what you do not know.** Mark illustrative things where they appear and list them in the panel. A computed value is an "estimate".
8. **Numbers** use the reader's format and units (Indonesian: 1.234,5), and equal the report's. Never type a figure into the viewer.
9. **Text** in the language of the audience, short, from the PFD. No slogans.
10. **Loading and errors.** Show progress. Name the missing file when something fails.
11. **Nothing decorative that moves.** Pulsing rings and bouncing icons tell the visitor nothing.

## 8. Motion and tour

- Motion explains the process: ore on belts, rakes and agitators, stackers, cranes, drip lines, plates in cells. Keep one clock, pause it when the tab is hidden, and offer a pause button.
- `prefers-reduced-motion`: no autoplay, no moving markers, camera cuts instead of flights.
- Stream markers need to stay visible from tour distance. The starter thickens them with camera distance and uses a one-direction comet pattern; chevrons wrapped around a thin tube become noise.
- **Tour:** 6-10 stops in process order, about 11 s each, with previous, pause, next and exit. Each stop shows only its own streams, one short paragraph and 2-3 figures. After the last stop it returns to the first, with a slower flight because that is the longest one.
- Roofed areas: open the roof at that stop.
- People and vehicles give scale. Put operators where the process needs them. They are illustrative.
- Repeated things (trees, plates, people, idlers) are `InstancedMesh`.

## 9. Pitfalls that already cost time

1. **Order of terrain work:** pads, then roads, then lock the pads again. In another order an embankment buries a neighbouring pond.
2. **Winding order and sides** of hand-made strips: use `DoubleSide` or roads vanish from above.
3. **Axes.** Plan (x, y, z up) is Three.js (x, z, -y). Do the conversion in one function.
4. **Label anchors are not nozzles.** Do not end a pipe at a label point.
5. **Stale files.** Simple servers let the browser reuse old modules and data. Refetch with `{cache: 'reload'}` before you judge a change, and check that you look at the right tab.
6. **`Box3.setFromObject`** needs `scene.updateMatrixWorld(true)` first.
7. **Layout changes move the forest.** Regenerate roads, terrain, cut mask and trees together.

## 10. Test

The starter exposes `window.__site` (`step`, `area`, `unit`, `site`, `tour`, `flows`, `camera`, `controls`).

- Load: no console errors, no missing files.
- Walk each area, each unit and the full tour; let autoplay pass from the last stop to the first.
- Zoom to both limits and pan to the edges. No clipping, no underside of the terrain, no edge of the world.
- Look at every pipe end, road end and pad edge from close by. The scripts cannot judge these.
- 1600 × 900 and 375 × 812, then a real phone on mobile data: loading time and smoothness. The phone's limits are what visitors get.
- Compare ten random numbers with the report.

## 11. Publish

Publishing is public: ask first, and show what goes out. Leave the report, raw spreadsheets, personal data and commercial DEM files out of the folder. Check the DEM licence: a derived height grid may count as redistribution.

GitHub Pages serves the folder as it is. Use a no-reply commit address, wait for the Pages build, then open the live address and check it. Make the QR code from the final address, and scan the printed poster from arm's length. After an update, visitors may need to reload.

Aim for less than about 15 MB before the first view. Pack heights as 16-bit integers (the builder does), compress GLBs, load area models after the terrain.

In your reply: the address or folder, how to open it, all assumptions, every `WARN` that is left, and what you did not check.
