"""Real terrain for a capstone site: elevation tiles + satellite photo -> grid.npz + terrain.jpg.

  python site_terrain.py LAT LON HALF_KM WORKDIR              # only prints what would be downloaded
  python site_terrain.py LAT LON HALF_KM WORKDIR --download   # downloads, then builds the grid

Sources: AWS Terrain Tiles (Terrarium, ~30 m real detail) and Sentinel-2 cloudless 2016 by EOX (CC BY 4.0).
Keep the attribution string that site_build.py writes. A national DEM (Indonesia: DEMNAS, ~8 m) is better: see the reference.
Grid: x = east, y = north, metres from LAT/LON, row 0 = north. Needs numpy and Pillow.
"""
import argparse, math, os, urllib.request
import numpy as np
from PIL import Image

SRC = {'dem': (13, 'https://s3.amazonaws.com/elevation-tiles-prod/terrarium/{z}/{x}/{y}.png'),
       's2': (15, 'https://tiles.maps.eox.at/wmts/1.0.0/s2cloudless_3857/default/g/{z}/{y}/{x}.jpg')}

def tile_xy(lat, lon, z):
    n = 2 ** z
    return (lon + 180) / 360 * n, (1 - np.arcsinh(np.tan(np.radians(lat))) / math.pi) / 2 * n

def bilinear(a, u, v):
    u = np.clip(u, 0, a.shape[1] - 1.001); v = np.clip(v, 0, a.shape[0] - 1.001)
    u0, v0 = np.floor(u).astype(int), np.floor(v).astype(int); du, dv = u - u0, v - v0
    if a.ndim == 3: du, dv = du[..., None], dv[..., None]
    return a[v0, u0] * (1 - du) * (1 - dv) + a[v0, u0 + 1] * du * (1 - dv) + a[v0 + 1, u0] * (1 - du) * dv + a[v0 + 1, u0 + 1] * du * dv

def main():
    p = argparse.ArgumentParser(); p.add_argument('lat', type=float); p.add_argument('lon', type=float)
    p.add_argument('half_km', type=float); p.add_argument('work'); p.add_argument('--download', action='store_true')
    p.add_argument('--step', type=float, default=20.0, help='grid spacing, m')
    a = p.parse_args()
    kx, ky = 111320 * math.cos(math.radians(a.lat)), 110574
    half = round(a.half_km * 1000 / a.step) * a.step; n = int(2 * half / a.step) + 1
    todo, box = [], {}
    for k, (z, url) in SRC.items():
        x0, y0 = tile_xy(a.lat + half / ky, a.lon - half / kx, z); x1, y1 = tile_xy(a.lat - half / ky, a.lon + half / kx, z)
        x0, y0, x1, y1 = int(x0), int(y0), int(x1), int(y1); box[k] = (z, x0, y0, x1, y1)
        for x in range(x0, x1 + 1):
            for y in range(y0, y1 + 1):
                f = os.path.join(a.work, 'raw', k, f'{z}_{x}_{y}.img')
                if not os.path.exists(f): todo.append((url.format(z=z, x=x, y=y), f))
    print(f'grid {n} x {n}, step {a.step:g} m | {len(todo)} tiles to fetch, about {len(todo) * 0.06:.1f} MB from s3.amazonaws.com and tiles.maps.eox.at')
    if todo and not a.download: print('Nothing fetched. Get the user\'s OK, then add --download.'); return
    for url, f in todo:
        os.makedirs(os.path.dirname(f), exist_ok=True)
        with urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': 'site-terrain/1.0'}), timeout=30) as r: b = r.read()
        with open(f, 'wb') as h: h.write(b)

    def mosaic(k):
        z, x0, y0, x1, y1 = box[k]; img = Image.new('RGB', ((x1 - x0 + 1) * 256, (y1 - y0 + 1) * 256))
        for x in range(x0, x1 + 1):
            for y in range(y0, y1 + 1): img.paste(Image.open(os.path.join(a.work, 'raw', k, f'{z}_{x}_{y}.img')).convert('RGB'), ((x - x0) * 256, (y - y0) * 256))
        return np.asarray(img).astype(float), z, x0, y0
    def sample(arr, z, x0, y0, X, Y):
        u, v = tile_xy(a.lat + Y / ky, a.lon + X / kx, z); return bilinear(arr, (u - x0) * 256 - 0.5, (v - y0) * 256 - 0.5)
    g = np.linspace(-half, half, n); X, Y = np.meshgrid(g, g[::-1])
    d, *o = mosaic('dem'); E = sample(d[..., 0] * 256 + d[..., 1] + d[..., 2] / 256 - 32768, *o, X, Y)
    g = np.linspace(-half, half, 1536); TX, TY = np.meshgrid(g, g[::-1])
    s, *o = mosaic('s2'); Image.fromarray(np.clip(sample(s, *o, TX, TY), 0, 255).astype('u1')).save(os.path.join(a.work, 'terrain.jpg'), quality=88)
    np.savez_compressed(os.path.join(a.work, 'grid.npz'), E=E, step=a.step)
    print(f'elevation {E.min():.0f}-{E.max():.0f} m, centre {E[n // 2, n // 2]:.0f} m -> grid.npz, terrain.jpg')

if __name__ == '__main__': main()
