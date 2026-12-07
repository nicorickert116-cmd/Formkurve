#!/bin/bash
# Baut assets/avatar.glb und assets/skin_*.{jpg,png} neu (Laufzeit etwa 2 Minuten).
# Voraussetzungen: Python 3 mit numpy scipy pillow trimesh embreex, Node 20+, Daten aus MPFB2 (siehe README.md).
set -e
cd "$(dirname "$0")"
export MPFB_DATA=${MPFB_DATA:-mpfb2/src/mpfb/data}
PY=${PY:-python3}
$PY build.py        # Grundkörper, Morph-Deltas, Puppenkopf, Skelett
$PY build2.py       # Unterteilung (Catmull-Clark) und Muskelregionen
$PY bake.py 2048    # Muskeldefinition, Haut, AO -> tex/*.png und detail.pkl
$PY build3.py detail  # Morph-Targets, Shorts, Skin -> avatar_raw.glb
[ -d node_modules ] || npm install --no-audit --no-fund
node compress.mjs avatar_raw.glb ../assets/avatar.glb
$PY - <<'PYEOF'
from PIL import Image
A = '../assets/'
Image.open('tex/albedo.png').save(A + 'skin_albedo.jpg', quality=88, subsampling=0)
Image.open('tex/normal.png').save(A + 'skin_normal.png', optimize=True)
Image.open('tex/orm.png').resize((1024, 1024), Image.LANCZOS).save(A + 'skin_orm.jpg', quality=88, subsampling=0)
PYEOF
ls -la ../assets
