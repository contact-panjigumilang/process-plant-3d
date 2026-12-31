# process-plant-3d

A Claude skill that turns a PFD, mass balance and equipment list into an interactive 3D plant in the browser (Three.js).

- **Warehouse mode:** one process line inside an industrial hall, with assembly steps and simulation. One HTML file, works offline.
- **Capstone site mode:** a whole plant on its real terrain, with areas, roads, pipes, a guided tour and a phone layout for a poster QR code.

## Install

```
git clone https://github.com/contact-panjigumilang/process-plant-3d ~/.claude/skills/process-plant-3d
```

Then ask Claude, for example: "Buatkan 3D capstone dari PFD dan neraca massa ini".

Capstone site mode also needs Python 3.10+ with `numpy scipy pillow`. The full list, with optional tools, is in [references/site-capstone.md](references/site-capstone.md).

## Try the site mode without any data

```
python scripts/site_build.py --demo out
cp assets/site_starter/index.html out/
cd out
python -m http.server 8000
```

Open http://localhost:8000. The demo uses synthetic terrain and sample values.
