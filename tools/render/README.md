# Art pipeline

Every item, character, city and lot container in the game is a **3D render**,
not an emoji. The models are procedural Python, built and rendered headlessly
in Blender — there is no .blend file to lose and no binary to diff.

## Why it is built this way

- **Procedural, not modelled by hand.** `objects*.py` build geometry from code,
  so a change to the lighting rig or a material re-renders all 76 assets
  consistently. Hand-modelled files would drift apart.
- **One studio rig for everything** (`rig.py`). Same camera, same three-point
  lighting, same film settings for a coin and a palace — that shared lighting
  is what makes separate renders read as one photographed set.
- **Rarity is *not* baked into the art.** A "legendary" and a "common" sports
  car are the same render; the UI supplies the rarity colour. One render
  serves all three tiers, which is why 141 catalogue rows need only 57 objects.

## Setup

```bash
pip install bpy pillow        # bpy 5.3+ needs Python 3.11–3.13
```

## Use

```bash
cd tools/render
python3 -I build.py out/ --list          # every builder name
python3 -I check.py                      # build all models, no render (fast error check)
python3 -I build.py out/ coin watch      # render named items
python3 -I build.py out/ --all           # the whole catalogue (~35 min on 2 cores)
python3 -I publish_art.py out/ ../../public/art    # trim, square, resize, WebP
```

`check.py` is the fast feedback loop: it builds all 76 models without
rendering, so a broken model surfaces in seconds instead of 30 seconds in.

## Gotchas worth knowing

- **Flat metal needs something to reflect.** A coin's face rendered solid
  black until an overhead softbox was added — flat polished metal mirrors the
  world, and an empty world is black. Curved metal never shows this, so it is
  easy to miss until a flat object enters the catalogue.
- **Lathe caps are easy to wind backwards.** A reversed face on a metal shader
  renders black rather than obviously broken, so `recalc()` forces outward
  normals on every generated mesh.
- **Smooth shading must be angle-based.** Marking every polygon smooth makes a
  coin's flat face shade like a dome.

## Adding an item

1. Write a builder in `objects*.py` returning a list of objects, and register
   it in that file's `BUILDERS*` dict.
2. `python3 -I check.py` to confirm it builds.
3. Render it, publish it, then add the sprite key to the matching row in the
   backend's `src/db.js` (`CATEGORIES` bases, `JUNK`, `LOTS`, `STAGES`).

The backend keeps the old emoji column alongside `sprite`, so a missing render
degrades to the emoji rather than to a blank square.
