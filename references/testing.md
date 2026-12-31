# Testing the plant app

Test the **offline** copy (`embed_three.py` output) in the built-in browser. The pane usually has no network, and page tools only reach files inside the project folder. If you build a throwaway test copy, delete it afterwards.

The snippets below run with the browser's JavaScript tool. They rely on the `window.__plant` handle at the end of the file: `{ THREE, scene, camera, controls, state, steps, setStep, startSim, stopSim, equipment, flows, updateSim, updateAnims, SP, S }`. Wait about 3 s after navigation, because building the scene takes a moment.

## 1. Loads cleanly

```js
await new Promise(r => setTimeout(r, 3000));
({ ready: !!window.__plantReady, loading: !!document.querySelector('#loading') })
```
Then read the console with errors only. Expect `ready: true`, `loading: false` and no errors.

## 2. Assembly walk (works even when the pane is hidden)

```js
const P = window.__plant, out = [];
document.querySelector('#mAsm').click();
for (let s = 0; s < P.steps.length - 1; s++) {
  document.querySelector('#tNext').click();
  for (let f = 0; f < 200; f++) P.updateAnims(1/30);          // finish entrance animations
  const g = P.steps[P.state.step].groups;
  const off = g.filter(x => x.visible && x.position.distanceTo(x.userData.home) > 1e-3).length;
  out.push(P.state.step + ' ' + document.querySelector('#tlTitle').textContent + ' | visible ' + g.filter(x => x.visible).length + '/' + g.length + ' off-home ' + off);
}
document.querySelector('#tPrev').click(); document.querySelector('#tReset').click();
out
```
Expect every step titled, `off-home 0`, and no exception. Step 2 shows fewer visible groups than it has while the roof is in cutaway mode; that is intended.

## 3. Simulation: run it and check where things are

```js
const P = window.__plant, T = P.THREE, out = [];
document.querySelector('#mFull').click(); P.startSim();
for (let f = 0; f < 90 * 30; f++) {
  P.updateSim(1/30);
  if (Math.abs(P.S.t % 3) < 1/30) {                         // sample every 3 s of sim time
    const w = o => o.getWorldPosition(new T.Vector3()).toArray().map(v => v.toFixed(2)).join(',');
    out.push(P.S.t.toFixed(0) + ' ' + document.querySelector('#simStat').innerText.replace(/\n/g, ' | '));
    // add one line per moving part, e.g.: out.push('arm tip ' + w(P.SP.arm.tip));
  }
}
out
```
For each moving part, compare its world position at the key moments (pick-up, drop, pour) with the target from the layout constants. Before using `Box3.setFromObject` on moved nested objects, call `P.scene.updateMatrixWorld(true)`. For InstancedMesh contents, transform an instance matrix by `mesh.matrixWorld`:

```js
P.scene.updateMatrixWorld(true);
const m = new T.Matrix4(), v = new T.Vector3(), im = P.SP.stack;   // any InstancedMesh
im.getMatrixAt(0, m); v.setFromMatrixPosition(m).applyMatrix4(im.matrixWorld); v.toArray()
```
Positions far from their tank, pallet or cell usually mean a `recenter()` offset bug (SKILL.md, pitfall 1).

## 4. UI controls

```js
const P = window.__plant, out = [], q = s => document.querySelector(s);
const items = [...document.querySelectorAll('#eqList button')]; items[Math.floor(items.length / 2)].click();
out.push('inspector ' + !q('#inspector').hidden + ' ' + q('#iName').textContent + ' | from ' + q('#iFrom').textContent + ' | to ' + q('#iTo').textContent);
q('#iClose').click(); out.push('closed ' + q('#inspector').hidden);
for (const v of ['front', 'side', 'top', 'overview']) { q(`[data-view="${v}"]`).click(); out.push(v + ' roof ' + P.state.roof); }
for (let i = 0; i < 3; i++) { q('#bRoof').click(); out.push(q('#bRoof').textContent); }
q('#bLabels').click(); out.push('labels ' + P.state.labels); q('#bLabels').click();
q('#bLegend').click(); out.push('legend ' + getComputedStyle(q('#legend')).display); q('#bLegend').click();
q('#bSim').click(); out.push('sim ' + P.state.sim); q('#bSim').click();
out
```
Also check every equipment item: each should have a zone, description, data rows and from/to text.

## 5. Look at it

- Emulate 1600×900 with the viewport tool, and reset it to desktop afterwards. Screenshot the overview, then fly the camera to each zone:
  `P.state.follow = false; P.camera.position.set(x, y, z); P.controls.target.set(x, y, z); P.controls.update();`
- For close-ups, hide the panels (`#left`, `#dock` → `visibility:hidden`) and set `P.camera.filmOffset = 0; P.camera.updateProjectionMatrix();`. Restore both afterwards, or reload.
- Check that labels don't overlap or trail long leader lines, that equipment sits on the floor and not inside other equipment, that pipes connect the right units, and that the markings follow the line.
- Narrow window (about 800 px wide): the panels should scroll and must not overlap.
- If a screenshot looks frozen while the pane is hidden, show the pane. If the session is not in a window, rely on the scripted checks above and say in your reply that real-time playback was not watched.

## 6. Accuracy pass

Read every label, `STEP[].x` text and inspector `desc` against the PFD: species, temperatures, voltages, flows, where each stream goes. The simulation must follow the same routing as the PFD arrows.
