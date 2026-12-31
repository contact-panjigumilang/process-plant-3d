# Anatomy of `assets/example_plant.html`

One HTML file, about 1,880 lines and 147 KB. CSS and DOM come first, then one ES module that imports `three`, `OrbitControls`, `RoomEnvironment` and `BufferGeometryUtils` through the importmap (line 114).

## Section map: keep, adapt, replace

| Lines | Section | What to do |
|---|---|---|
| 1–113 | CSS (title-block UI, responsive rules) | Keep |
| 114 | importmap (CDN, three@0.170.0) | Keep; `scripts/embed_three.py` rewrites it for the offline copy |
| 119–176 | `#left`: title block (4 key figures + footer note), mode, camera, display, process simulation, equipment list | Adapt the title, the 4 figures and units, and the sim note text |
| 177–188 | `#inspector` | Keep |
| 189–214 | `#dock`: `#timeline` + `#legend` | Keep |
| 215–219 | `#loading` + no-WebGL timeout message | Keep |
| 231–387 | Renderer, scene, camera, controls, environment, canvas textures (`T.*`: concrete, hazard tape, corrugated sheet, brick, grating, checker plate, floor symbols), `textTex()`, lights | Keep |
| 391–460 | Materials `M.*` + floor paint `MK.*` | Keep the generic ones and add or rename the process-specific ones (see below) |
| 463–482 | `STREAMS` (type → colour + legend name), `flowMat`, `pipeMat` | Replace the entries with your stream types |
| 483–598 | Geometry helpers | Keep |
| 599–652 | Registry: `NSTEP`, `steps`, `equipment`, `dynList`, `meta`, `unit`, `dyn`, labels, flows | Keep (set `NSTEP`) |
| 653–671 | Layout constants: `HALL`, `roofY`, `ZX` (zone boundaries along x), `BAND` (production band in z), `ZONES`, `ZSHORT`, `NZ`, equipment anchor points, `SP` (moving parts) | Replace the zone names, boundaries and anchors |
| 672–686 | Site (ground, apron, trucks) | Keep |
| 687–777 | Step 01 frame, step 02 roof / walls / doors / floor / epoxy / LEDs | Keep; adjust hall length or doors if needed |
| 778–852 | Step 03 floor markings and signs (driven by `ZX`, `BAND`, `NZ`, `ZSHORT`) | Keep; then retune the equipment outlines, restricted areas and storage bays to your layout |
| 853–1412 | Steps 04–12: the example plant equipment | Replace (use as models, see below) |
| 1413–1444 | Finalise: `bake()` merges static meshes per material per unit, `recenter()` sets the pivot, then `p0/q0/s0` are stored for every `dyn` | Keep |
| 1445–1469 | `STEP[]` texts and cameras, `VIEWS` (overview/front/side/top) | Replace `STEP[]`; adjust `VIEWS` to the hall size |
| 1470–1537 | State, `setStep`, entrance animations, labels culling, `frameOffset`, roof modes, camera tween | Keep |
| 1538–1730 | Process simulation: `kf`, `updateFlows`, `resetDyn`, `startSim`, `stopSim`, `updateSim` | Keep `kf` / `updateFlows` / `start` / `stop`; rewrite `resetDyn` and the body of `updateSim` |
| 1731–1767 | Selection (raycast → `meta` group), inspector, focus | Keep |
| 1768–1841 | UI wiring: equipment list, legend, timeline bar, buttons, keys | Keep; edit the sim note strings |
| 1842–1867 | Render loop, init, `window.__plant` debug handle | Keep the handle (testing needs it) |

## Equipment models to borrow from

| You need | Look at |
|---|---|
| Storage bags/pallets, bins, platform scale, hopper + inclined belt conveyor, forklift on a route | Step 04 (853–908) |
| Kettle/furnace on refractory setting, legs + ring brace, side taps with valves, bottom outlet, burner train, fume hood + duct, platform with stairs and handrails | Step 05 (909–952) |
| Slewing arm with dip/tip keyframes, skips that fill | Step 06 (953–986) |
| Launder with molten flow, casting table + moulds, quench bath, storage rack | Step 07 (987–1042) |
| Rows of electrolytic cells, electrodes, busbars, rectifier cabinets, headers + pumps, walkway, overhead travelling crane | Step 08 (1043–1140) |
| Pipe rack, agitated conical tanks (`vtank`), dosing screw, chemical bund + metering pump, filter press, bag filter + IBC | Step 09 (1141–1234) |
| Membrane stack, water tank, product tank + recycle line | Step 10 (1235–1264) |
| Carrier conveyor, wash booth, stripping machine, remelt furnace, jib crane + tilting ladle | Step 11 (1265–1339) |
| Indexed casting chain, cooling hood, stacked pallets (InstancedMesh), product board | Step 12 (1340–1412) |

## Registry API

```js
meta(name, zone, desc, data = [[label, value], …], from = '—', to = '—', extra = {})   // extra.list:false hides it from the list
const g = unit(step, anim, meta(...))   // anim: 'rise' | 'drop' | 'grow' | 'slide'; one group per inspectable item
dyn(obj)                                // moving part: excluded from baking, gets userData.p0/q0/s0 after finalise
label(step, [title, sub…], [x,y,z], { leader: [x,y,z], accent: '#hex' })   // sprite label, screen-constant size
setLabelText(sprite, [title, sub…])
line(parent, type, points, r = .06, { spacing, speed, id })   // pipe tinted by stream type + moving arrows
makeFlow(type, points, { spacing, speed, size, id, geo })     // arrows only (floor transfer paths, y ≈ .35)
flowById[id].active = bool                                    // switch one flow on/off during the sim cycle
```

The roof parts that the cutaway mode hides carry `g.userData.roofPart = 'near' | 'front'`.

## Geometry helpers (all take the parent group first; y = bottom of the object)

```js
box(p, w, h, d, x, y, z, mt)            cyl(p, r, h, x, y, z, mt, seg = 24, rTop = r)
rod(p, A, B, r, mt, seg)                beam(p, A, B, w, h, mt, side)        ibeam(p, A, B, depth, width, mt, s)
pipe(p, [[x,y,z], …], r, mt)            railing(p, [[x,y,z], …], h = 1.05, mt = M.yellow)
stairs(p, x, z, y0, y1, dx, dz, w)      valve(p, x, y, z, mt)                 pump(p, x, z, rot, mt)
vtank(p, x, z, r, yBottom, h, coneH, mt, { cap })                             cabinet(p, x, z, w, h, d, rot, mt)
pallet(p, x, z, w, d)                   mesh(geometry, material, parent)
// floor paint (flat strips at y ≈ .014)
strip(p, x0, z0, x1, z1, w, mt, uTile)  hz(p, x0, z0, x1, z1, w)  hzRect(...)  lineRect(..., w, mt)  dashed(...)
flat(p, w, d, x, z, mt, rot)            stencil(p, [lines], x, z, w, h, color, rot)
textTex([lines], { w, h, bg, border, sizes, colors })   // canvas texture for signs and boards
V(x,y,z), A([x,y,z]), UP
```

## Materials

Generic, keep: `frame purlin roof clad wall skylight floor footing epoxy ground apron steel stainless dark black green yellow blue red copper frp frpSolid hdpe refractory glass rubber grating checker bag wood binPaint hazardPost led lampGreen lampRed lampAmber water`.
Process-specific in the example (rename or replace): `cellBody cellCap molten hotIngot metal anode electrolyte liquidA liquidB skipA skipB cake slagA memA memB flame`.
`M.molten` and the lamps are emissive; liquids are transparent with `depthWrite:false`.

## Simulation helpers

```js
kf([[t0, a, b…], [t1, a, b…], …], t)   // smoothstep keyframes, returns [a, b…]
sst(a, b, x), lerp(a, b, t), homeOf(obj)   // homeOf = userData.p0 (build pose)
S.t (sim time), SP.* (moving parts you register while building)
```

Pattern for a cycle (see the kettle, crane and jib blocks in `updateSim`): `const u = t % T;`, keyframe the pose, set positions as `home + offset`, toggle `flowById[...]`, update a label and a `#simStat` field.

Positioning a `dyn` object at a world point: `obj.position.copy(world).sub(obj.parent.position)`.
Writing InstancedMesh instances at world points: subtract `parent.position + mesh.position` (see the ingot stack and tank particles).
