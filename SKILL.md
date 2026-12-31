---
name: process-plant-3d
description: Turns a process flow diagram (PFD/BFD, mass balance, equipment list), plus optional photos, into an interactive 3D web app (Three.js). Two modes. Warehouse: the whole line inside one industrial hall, with clickable equipment, step-by-step assembly and animated streams, as one offline HTML file. Capstone site: a complete plant on its real terrain, with process areas, roads, pipes, a guided tour and a phone layout for a poster QR code. Use this whenever the user wants a 3D model, 3D layout, walkthrough or animated simulation of a plant, factory, refinery, smelter or process line (Indonesian: "model 3D pabrik", "visualisasi 3D proses", "denah 3D", "pabrik dalam gudang", "3D capstone", "tugas perancangan pabrik", "dashboard 3D pabrik", "pabrik di terrain asli"), or hands over a PFD and asks for HTML, Three.js, a 3D app or a presentation visual, even if they never say "3D engine" or name this skill. Not for 2D flowsheets (draw.io/PFD drawing), CAD/BIM files or single-part product renders.
---

# Process plant → interactive 3D app

## 0. Pick the mode

| | Warehouse | Capstone site |
|---|---|---|
| Use for | One line in one building, assembly story, a single file to hand over | A whole plant at a real location: capstone or final design project, poster with QR code, mine, refinery with ponds and tailings |
| Starts from | `assets/example_plant.html` | `assets/site_starter/index.html` + `scripts/site_build.py` |
| Install | Nothing (Three.js from CDN, or embedded for offline) | Python with numpy, scipy, Pillow; a terrain download; see the table in the reference |
| Read | Sections 1-8 below | `references/site-capstone.md` first, then section 1 below |

If the user has a site location, several process areas or a poster, choose the capstone site. If it is not clear, ask. Section 1 (numbers only from the PFD, everything else marked as an assumption) and the ask-before-download rule hold in both modes. In the capstone site mode follow the reference instead of sections 2-8; section 6 is still worth reading before you animate equipment. A site can also use a warehouse-style hall as one of its areas.

The rest of this file describes the warehouse mode. The output is one HTML file: a warehouse with the process laid out as a continuous assembly line, a left panel (title block with the key PFD numbers, mode, camera, display, process simulation, equipment list), an inspector for the clicked unit, an assembly timeline, and a stream legend. A complete, tested example ships with this skill: `assets/example_plant.html` (a generic metal refinery with sample values, 7 zones, 12 assembly steps). Build every new plant by copying it and replacing its plant sections. Writing the engine again from scratch costs hours and repeats bugs that the example has already fixed.

## 1. Read the inputs and write a plant brief

Read the PFD, stream table, mass balance and photos fully before writing code. Then write a short brief for yourself (scratch notes):

- **Equipment list:** ID, name, zone, "from → to", key numbers. Every unit on the PFD gets an inspector entry.
- **Streams:** group them into 6–10 stream types (molten metal, electrolyte, gas, slag, waste, by-product, reagent, solid transfer…), each with one colour. These become `STREAMS` and the legend.
- **Zones:** the order along the line, following the PFD from feed to product. One zone per major operation; the biggest or most important unit gets the widest zone.
- **Numbers for the title block and labels:** take them from the PFD only.

Why the numbers rule matters: people put these visuals into reports, papers and presentations. A figure the PFD does not contain reads as a claim. Mark everything else as an assumption in the UI. The example carries sample values, so its footer says "Sample values · layout & sizes are visual assumptions"; change it to "Reference PFD values · layout & sizes are visual assumptions" once the numbers come from the user's PFD. Mark computed values (e.g. a Faraday current) as "estimate". List all assumptions in your reply.

Use the photos for geometry only: shell shape, legs, ports, valves, roof trusses, skylights. Do not reproduce brand names or logos.

Write the UI text in the language of the user's request for the app. Ask the user only if something blocks you, for example an unreadable PFD.

## 2. Copy the example and keep the engine

Copy `assets/example_plant.html` into the user's project as the master file (e.g. `figures/<Plant>_3D.html`). Then read `references/architecture.md`. It maps every section of the file, says what to keep, adapt or replace, and lists the helper API (`unit`, `meta`, `dyn`, `label`, `line`, `makeFlow`, `box`, `cyl`, `vtank`, `pump`, `railing`, `stairs`, floor-paint helpers…). Read the generic sections of the example once. Read a plant section only when you need a model for similar equipment (the map says which step has tanks, conveyors, a crane, a ladle and so on).

Build in passes, then test:
1. Layout constants, zones, title block numbers, `STREAMS`, step 1–3 (building and markings; mostly reused, retuned to the new zone boundaries).
2. Equipment steps, one zone at a time, each item a `unit(step, anim, meta(...))`, with its pipes as `line(...)` so the flow arrows come for free.
3. `STEP[]` texts and camera poses, then the process simulation.

## 3. Layout and look

- **Hall:** portal frames every 7.5 m, about 30 m span, 9 m eaves, 12.5 m ridge, corrugated roof with skylight strips, block-and-cladding walls, loading door at the feed end and dispatch door at the product end. Make the hall as long as the zones need (the example is 90 m).
- **Line:** the process runs along +x in PFD order. The production band sits in the middle of the floor. The pipe rack runs along the back, the walkway and forklift aisle along the front, and storage and waste bays sit against the walls.
- **Floor paint (always step 3):** one continuous yellow–black hazard boundary around the whole line, zone dividers, a chevron material-flow lane, a white pedestrian walkway with zebra crossings, yellow outlines around equipment, red hatched restricted/hazardous-waste areas, zone signs on the back wall, worn paint. These markings are what make it read as a real plant rather than a model on a grey plane.
- **Colours:** industrial green steel, stainless, dark grey, concrete, safety yellow, red emergency, blue control cabinets. Equipment colour follows what the photo or real plant uses.
- **UI:** keep the example's "drawing title block" style: paper panels, 1.5 px ink borders, a hard offset shadow, safety yellow as the only accent, condensed DIN-like font, tabular numbers. It suits engineering material and is already tested at desktop and narrow widths.

## 4. Assembly mode

- `NSTEP` (default 12) sets the step count everywhere. Steps 1–3 are frame, envelope (roof, walls, floor, lights) and markings. After that, use one step per zone or major unit, in process order. If you change the count, change `NSTEP` and give `STEP[]` exactly `NSTEP + 1` entries (entry 0 is the empty site).
- Each `STEP[n]` holds `t` (title), `x` (what is installed, with its PFD numbers), `c` (how it connects to the previous step) and `cam` (`[[camera], [target]]` framing that step's units).
- Per-unit entrance animation: `'rise'` for columns, tanks and frames, `'drop'` for things lowered in, `'grow'`, or `'slide'` for vehicles.

## 5. Process simulation

- Pipes are `line(parent, type, points, radius)`: the pipe is tinted by stream type and arrows move along it while the simulation runs. Floor transfers (forklift routes, slag to the door) are `makeFlow(type, points)` at y ≈ 0.35.
- Moving parts (arms, cranes, ladles, conveyors, mould chains, agitators) are wrapped in `dyn()`. `updateSim(dt)` animates them as offsets from their build pose (`userData.p0`). Cycles use `kf([[t, …values], …], u)` keyframes with smoothstep, about 15–30 s each. Label text changes go through `setLabelText`. `resetDyn()` must put every moving part back.
- Show what is happening in `#simStat` (current phase, counters) so the user can follow the cycle.

## 6. Pitfalls that already cost time

1. **`recenter()` offsets.** After baking, every unit group is moved to its bottom centre and its children are shifted by −c. To place a `dyn` object at a world point, set `obj.position = world − obj.parent.position`; this works because you overwrite the object's own position. For InstancedMesh *instance matrices* the offset is `parent.position + mesh.position`, because the mesh itself keeps −c. Getting this wrong put the ingot stack and the tank particles 40 m away from their tanks.
2. **Stale matrices.** `Box3.setFromObject` does not update parent world matrices. Call `scene.updateMatrixWorld(true)` before measuring moved, nested objects, or use `getWorldPosition` (which does update them).
3. **Baked children.** Static meshes inside a `dyn` group are merged into that group and still move with it. Don't look for the original meshes after the bake.
4. **Labels.** Sprites use `sizeAttenuation:false`, so their screen size stays constant. Hide them by camera distance (`LABEL_RANGE`). Keep each label within about 2 m of its leader anchor and stagger heights, because long leader lines cross the whole view.
5. **Angles.** A rest pose halfway between two yaw targets on either side of ±π points the wrong way. Compute it the short way round, or set it explicitly.
6. **Process text.** Check every label against the PFD, above all where each species leaves the unit. A label can be good chemistry in general and still contradict this plant's own routing.
7. **Layout.** `frameOffset()` (camera `filmOffset`) centres the scene in the area beside the left panel. Panels need `overflow:auto` and a `max-height` or they overlap in narrow windows.

## 7. Test before delivering

Follow `references/testing.md`: load without console errors, walk all assembly steps, run the simulation for 60–120 simulated seconds while sampling moving parts against their targets, click through the inspector, views and toggles, then take screenshots at 1600×900 and at about 800 px wide. Two environment facts shape how to test:

- The built-in browser pane usually has **no network**, so a CDN import fails (`ERR_BLOCKED_BY_CLIENT`). Test the offline (embedded) copy, and keep it inside the project folder, because page tools cannot reach files outside it.
- When the pane is **hidden**, `requestAnimationFrame` stops. Drive the app yourself: the example exposes `window.__plant` with `updateSim`, `updateAnims`, `SP` (moving parts) and `S` (sim state). Keep that handle.

## 8. Deliver

- **Master file:** importmap pointing at `cdn.jsdelivr.net/npm/three@0.170.0`. It is small, easy to edit and works as a claude.ai artifact.
- **Offline copy:** run `python -I scripts/embed_three.py MASTER.html LIBDIR OFFLINE.html`. It inlines Three.js and the addons the page imports as data: URLs (about 1.1 MB), so the file opens with a double-click and no internet. Fetching Three.js is a download, so first ask the user: the four files come from cdn.jsdelivr.net and total about 760 KB. With their yes, add `--fetch`. The offline file is also the one you test in the browser pane.
- **Artifact (if the session has the artifact tools):** offer to publish the master, not the offline copy. Artifact pages may load scripts only inline or from listed CDNs such as jsdelivr, so data: module URLs are likely blocked there. Add a `<meta name="claude:search">` after `<title>`.
- **Reply:** say where the files are and how to open them, list the assumptions, and say what you did not check (for example, real-time frame rate on a weak laptop, or Safari).
