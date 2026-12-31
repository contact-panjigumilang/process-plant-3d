"""Country outline for the opening map: Natural Earth GeoJSON -> small coast.json.

  python -I coastline.py ne_10m_admin_0_countries.geojson coast.json IDN 90 -12 145 10

The input (13 MB, public domain, github.com/nvkelso/natural-earth-vector/geojson) is a download: ask the user first.
Output: {"home": [rings], "other": [rings]}, each ring a list of [lon, lat]. Needs shapely.
"""
import json, sys
from shapely.geometry import box, shape

src, out, iso = sys.argv[1:4]; clip = box(*map(float, sys.argv[4:8])); res = {'home': [], 'other': []}
for f in json.load(open(src, encoding='utf-8'))['features']:
    g = shape(f['geometry'])
    if not g.intersects(clip): continue
    # shortcut: 0.012 deg (~1.3 km) looks straight-edged when the map ends closer than ~3 deg wide; lower it there
    g = g.intersection(clip).simplify(0.012)
    for p in getattr(g, 'geoms', [g]):
        if p.geom_type == 'Polygon' and p.area > 0.0008:
            res['home' if f['properties'].get('ADM0_A3') == iso else 'other'].append([[round(x, 3), round(y, 3)] for x, y in p.exterior.coords])
assert res['home'], f'no polygon for {iso} inside the box'
json.dump(res, open(out, 'w'), separators=(',', ':')); print({k: len(v) for k, v in res.items()})
