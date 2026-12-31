"""Capstone site builder: plan (site.json) + terrain grid -> web data for assets/site_starter/index.html.

  python site_build.py --demo OUTDIR                      # synthetic hill + sample plant, no downloads
  python site_build.py site.json WORKDIR/grid.npz OUTDIR  # real site; copies WORKDIR/terrain.jpg when it exists

Writes OUTDIR/data/{data.json,terrain.bin,cut.bin[,terrain.jpg]}. Copy the starter's index.html into OUTDIR.
Units: metres, x = east, y = north, z = up, origin = site lat/lon. Pads: u along L, v along W, ang = degrees counter-clockwise.
Exits with an error on data that would draw a wrong plant; prints WARN for things to explain or fix. Needs numpy and scipy.
"""
import json, math, os, shutil, sys
import numpy as np
from scipy.ndimage import binary_dilation, distance_transform_edt, map_coordinates
from scipy.spatial import cKDTree

CUT, FILL = 1.0, 0.5   # batter slopes (tan): cut 1H:1V, fill 2H:1V. Assumptions, not a geotechnical design

DEMO = {
    'title': 'Demo plant', 'subtitle': 'Sample values, synthetic terrain', 'site': {'lat': 0, 'lon': 0}, 'lang': 'en',
    'attribution': 'Synthetic terrain', 'trees': 5000,
    'kpi': [['50,000', 't/y', 'Product'], ['74', '%', 'Recovery']],
    'types': {'solids': {'name': 'Solids', 'color': '#f2b25c'}, 'liquor': {'name': 'Leach liquor', 'color': '#38e0c8', 'liquid': True}},
    'areas': [{'id': '1', 'name': 'Crushing', 'cx': -300, 'cy': 180, 'ang': 20, 'L': 140, 'W': 80},
              {'id': '2', 'name': 'Leaching', 'cx': 0, 'cy': 0, 'ang': 20, 'L': 200, 'W': 110},
              {'id': '3', 'name': 'Electrowinning', 'cx': 330, 'cy': -140, 'ang': 0, 'L': 120, 'W': 70}],
    'roads': [{'name': 'Access road', 'w': 9, 'max_grade': 0.10, 'via': [[-900, 420], [-560, 200], [-366, 156]]},
              {'name': 'Plant road', 'w': 9, 'max_grade': 0.10, 'via': [[-234, 204], [-150, 170], [-150, 0], [-94, -34]]},
              {'name': 'Plant road 2', 'w': 9, 'max_grade': 0.10, 'via': [[94, 34], [180, 60], [200, -140], [270, -140]]}],
    'equipment': [{'tag': 'CR-101', 'name': 'Crusher', 'area': '1', 'u': -20, 'v': 0, 'size': [14, 10, 9]},
                  {'tag': 'TK-201', 'name': 'Leach tank', 'area': '2', 'u': -30, 'v': 0, 'size': [16, 16, 12], 'shape': 'tank', 'data': [['Residence time', '6 h']]},
                  {'tag': 'P-201', 'name': 'Liquor pump', 'area': '2', 'u': 40, 'v': 10, 'size': [4, 2, 2], 'pump': True},
                  {'tag': 'EW-301', 'name': 'EW cells', 'area': '3', 'u': 0, 'v': 0, 'size': [60, 16, 5]}],
    'streams': [{'id': 'S-01', 'name': 'Crushed ore', 'type': 'solids', 'src': 'CR-101', 'dst': 'TK-201', 'rate': '1,400 t/h'},
                {'id': 'S-02', 'name': 'Pregnant liquor', 'type': 'liquor', 'src': 'TK-201', 'dst': 'P-201', 'rate': '2,300 t/h'},
                {'id': 'S-03', 'name': 'Liquor to EW', 'type': 'liquor', 'src': 'P-201', 'dst': 'EW-301', 'rate': '2,300 t/h'}],
    'stops': [{'area': '1', 'dist': 260, 'title': 'Crushing', 'text': 'Ore is crushed.', 'streams': ['S-01'], 'figs': [['1,400', 't/h', 'Ore']]},
              {'area': '2', 'dist': 320, 'title': 'Leaching', 'text': 'Acid dissolves the metal.', 'streams': ['S-02', 'S-03'], 'note': 'Tank layout is illustrative.'},
              {'tag': 'EW-301', 'dist': 200, 'title': 'Electrowinning', 'text': 'Metal plates onto cathodes.', 'streams': ['S-03']}],
    'assumptions': ['Terrain, layout and sizes are samples.'],
}

def check(s):
    """A wrong tag here would silently drop a unit or a stream from the plant, so stop instead."""
    areas = {a['id'] for a in s['areas']}; tags = [e['tag'] for e in s['equipment']]; ids = [x['id'] for x in s['streams']]
    bad = [f"equipment {e['tag']}: unknown area {e['area']}" for e in s['equipment'] if e['area'] not in areas]
    bad += [f'duplicate tag {t}' for t in {t for t in tags if tags.count(t) > 1}] + [f'duplicate stream {t}' for t in {t for t in ids if ids.count(t) > 1}]
    for x in s['streams']:
        bad += [f"stream {x['id']}: unknown {k} {x[k]}" for k in ('src', 'dst') if x[k] not in tags]
        if x['type'] not in s['types']: bad.append(f"stream {x['id']}: unknown type {x['type']}")
    for i, t in enumerate(s['stops'], 1):
        if t.get('area') not in areas and t.get('tag') not in tags: bad.append(f'stop {i}: needs a known area or tag')
        bad += [f'stop {i}: unknown stream {q}' for q in t.get('streams', []) if q not in ids]
    if bad: sys.exit('site.json is inconsistent:\n  ' + '\n  '.join(bad))

def local(a, X, Y):
    r = math.radians(a['ang']); dx, dy = X - a['cx'], Y - a['cy']
    return dx * math.cos(r) + dy * math.sin(r), -dx * math.sin(r) + dy * math.cos(r)

def smooth_line(via, ds=5.0):
    p = np.array(via, float)
    for _ in range(3):   # Chaikin: round the corners, keep both ends
        q = np.empty((2 * len(p) - 2, 2)); q[0::2] = 0.75 * p[:-1] + 0.25 * p[1:]; q[1::2] = 0.25 * p[:-1] + 0.75 * p[1:]; p = np.vstack([p[:1], q, p[-1:]])
    s = np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))]; t = np.linspace(0, s[-1], max(2, int(s[-1] / ds) + 1))
    return np.c_[np.interp(t, s, p[:, 0]), np.interp(t, s, p[:, 1])], t

def profile(h, z0, z1, s, G):
    """road level: follow the ground, but never steeper than G and exactly z0/z1 at the ends"""
    lo = np.maximum(z0 - G * s, z1 - G * (s[-1] - s)); hi = np.minimum(z0 + G * s, z1 + G * (s[-1] - s)); z = np.clip(h, lo, hi)
    for k in range(1, len(z)): z[k] = np.clip(z[k], z[k - 1] - G * (s[k] - s[k - 1]), z[k - 1] + G * (s[k] - s[k - 1]))
    for k in range(len(z) - 2, -1, -1): z[k] = np.clip(z[k], z[k + 1] - G * (s[k + 1] - s[k]), z[k + 1] + G * (s[k + 1] - s[k]))
    return z

def main():
    if len(sys.argv) == 3 and sys.argv[1] == '--demo':
        s, out, photo, st = json.loads(json.dumps(DEMO)), sys.argv[2], None, 10.0; g = np.arange(-1000, 1001, st); X, Y = np.meshgrid(g, g[::-1])
        E0 = 300 - 0.06 * X + 45 * np.sin(X / 420) * np.cos(Y / 360) + 6 * np.sin(X / 90 + Y / 70)
    elif len(sys.argv) == 4:
        s = json.load(open(sys.argv[1], encoding='utf-8')); f = np.load(sys.argv[2]); E0, st, out = f['E'], float(f['step']), sys.argv[3]
        photo = os.path.join(os.path.dirname(sys.argv[2]), 'terrain.jpg'); half = (len(E0) - 1) * st / 2
        g = np.linspace(-half, half, len(E0)); X, Y = np.meshgrid(g, g[::-1])
    else: sys.exit(__doc__)
    check(s); n, half = len(E0), float(X.max()); E = E0.copy(); warn = []
    at = lambda A, x, y: map_coordinates(A, [(half - np.asarray(y, float)) / st, (np.asarray(x, float) + half) / st], order=1, mode='nearest')

    # 1. pads: flat at the median ground level unless 'z' is given, with batters around them
    pads = []
    for a in s['areas']:
        u, v = local(a, X, Y); m = (abs(u) <= a['L'] / 2) & (abs(v) <= a['W'] / 2)
        if m.sum() * st * st < 0.7 * a['L'] * a['W']: sys.exit(f"area {a['id']} is outside the terrain or smaller than the grid can show")
        a.setdefault('z', round(float(np.median(E0[m])), 1))
        d = np.hypot(np.maximum(abs(u) - a['L'] / 2 - st, 0), np.maximum(abs(v) - a['W'] / 2 - st, 0))   # one extra cell flat, so no slope cuts the pad edge
        E = np.clip(E, a['z'] - FILL * d, a['z'] + CUT * d); pads.append((d == 0, a['z']))
    for i, (m, z) in enumerate(pads):
        for j, (k, _) in enumerate(pads[:i]):
            if (m & k).any(): sys.exit(f"areas {s['areas'][j]['id']} and {s['areas'][i]['id']} overlap")
        E[m] = z

    # 2. roads: a level profile first, then every cell takes the slope limits of all road points near it
    pts, tol = [], 1e-6
    for r in s.get('roads', []):
        P, t = smooth_line(r['via']); G = r.get('max_grade', 0.10); h = at(E, P[:, 0], P[:, 1])
        on = [any(m[int(round((half - y) / st)), int(round((x + half) / st))] for m, _ in pads) for x, y in (P[0], P[-1])]
        lead = [2.5 * st * k for k in on]; tl = np.clip(t - lead[0], 0, max(0.0, t[-1] - sum(lead)))   # level landing where a road meets a pad, or the pad edge buries it
        if abs(h[-1] - h[0]) > G * tl[-1]: sys.exit(f"road {r['name']}: {abs(h[-1] - h[0]):.0f} m rise needs {abs(h[-1] - h[0]) / G:.0f} m at {G:.0%}, it has {tl[-1]:.0f} m between landings. Lengthen it")
        z = profile(h.copy(), h[0], h[-1], tl, G); grade = float(np.max(np.abs(np.diff(z)) / np.diff(t))); assert grade <= G + tol
        r['pts'] = [[round(float(x), 1), round(float(y), 1), round(float(q), 2)] for (x, y), q in zip(P, z)]; r['len'] = round(float(t[-1]))
        pts.append(np.c_[P, z, np.full(len(P), r['w'] / 2 + st)]); print(f"road {r['name']}: {t[-1]:.0f} m, max grade {grade:.1%}, cut {np.max(h - z):.1f} m, fill {np.max(z - h):.1f} m")
    if pts:
        Q = np.vstack(pts); dist, k = cKDTree(Q[:, :2]).query(np.c_[X.ravel(), Y.ravel()], k=min(24, len(Q)), distance_upper_bound=140)
        ok = np.isfinite(dist); k = np.where(ok, k, 0); ex = np.where(ok, np.maximum(dist - Q[k, 3], 0), np.inf)
        hi = np.min(np.where(ok, Q[k, 2] + CUT * ex, np.inf), 1); lo = np.max(np.where(ok, Q[k, 2] - FILL * ex, -np.inf), 1)
        e = np.minimum(np.maximum(E.ravel(), lo), np.maximum(hi, lo)); bench = ok[:, 0] & (dist[:, 0] <= Q[k[:, 0], 3]); e[bench] = Q[k[bench, 0], 2] - 0.05
        E = e.reshape(E.shape)
        for m, z in pads: E[m] = z   # pads win, or a road embankment buries the plant
    for r in s.get('roads', []):
        P = np.array(r['pts']); T = np.gradient(P[:, :2], axis=0); T /= np.linalg.norm(T, axis=1)[:, None]
        b = sum(int(np.sum(at(E, P[:, 0] - T[:, 1] * o, P[:, 1] + T[:, 0] * o) > P[:, 2] + 0.25)) for o in (0, r['w'] / 2, -r['w'] / 2))
        if b: warn.append(f"road {r['name']}: ground covers it at {b} of {3 * len(P)} points (it probably meets a pad at another level)")

    # 3. physics that a viewer will ask about: liquid does not climb without a pump, and a pump cannot suck from far below
    eq = {e['tag']: e for e in s['equipment']}; z = {a['id']: a['z'] for a in s['areas']}
    for x in s['streams']:
        rise = z[eq[x['dst']]['area']] - z[eq[x['src']]['area']]
        if s['types'][x['type']].get('liquid') and rise > 3 and not eq[x['src']].get('pump'):
            warn.append(f"stream {x['id']} climbs {rise:.0f} m from {x['src']}, which is not a pump" + ('; the pump at the far end cannot lift it (suction limit about 7 m)' if eq[x['dst']].get('pump') else ''))

    c = np.mean([[a['cx'], a['cy']] for a in s['areas']], 0); need = 3.2 / 1.7 * max(math.hypot(a['cx'] - c[0], a['cy'] - c[1]) + math.hypot(a['L'], a['W']) / 2 for a in s['areas'])
    if half < need: warn.append(f'terrain reaches {half:.0f} m from the centre; about {need:.0f} m is needed to frame the whole site without showing its edge')

    # 4. write
    dE = E - E0; cut = binary_dilation(abs(dE) > 0.3); data = os.path.join(out, 'data'); os.makedirs(data, exist_ok=True); rng = np.random.default_rng(7); trees = []
    if s.get('trees'):
        far = distance_transform_edt(~cut) * st; c = np.argwhere((far > 1.5 * st) & (far < 500)); c = c[rng.permutation(len(c))[:s['trees']]]
        trees = [[round(float(X[i, j] + dx)), round(float(Y[i, j] + dy))] for (i, j), (dx, dy) in zip(c, rng.uniform(-0.4 * st, 0.4 * st, (len(c), 2)))]
    z0 = float(E.min()); dz = max(0.05, float(np.ptp(E)) / 65000); np.round((E - z0) / dz).astype('<u2').tofile(os.path.join(data, 'terrain.bin')); (cut * 255).astype('u1').tofile(os.path.join(data, 'cut.bin'))
    s['terrain'] = dict(n=n, step=st, half=half, z0=z0, dz=dz, photo=bool(photo and os.path.exists(photo))); s['trees'] = trees
    if s['terrain']['photo']: shutil.copy(photo, os.path.join(data, 'terrain.jpg'))
    s.setdefault('attribution', 'DEM: AWS Terrain Tiles. Imagery: Sentinel-2 cloudless 2016 by EOX (CC BY 4.0, contains modified Copernicus Sentinel data 2016)')
    s['earthwork'] = dict(cut_m3=round(float(-dE[dE < 0].sum() * st * st), -3), fill_m3=round(float(dE[dE > 0].sum() * st * st), -3))
    json.dump(s, open(os.path.join(data, 'data.json'), 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    print(f"{len(s['areas'])} areas, {len(s['equipment'])} units, {len(s['streams'])} streams, {len(trees)} trees | earthwork {s['earthwork']}")
    for w in warn: print('WARN', w)

if __name__ == '__main__': main()
