# Avatar-Assets bauen

Diese Skripte erzeugen `../assets/avatar.glb` und die Hauttexturen aus den freien MakeHuman/MPFB2-Daten (CC0). Die Webseite braucht sie nicht, sie liegen nur zum Nachbauen hier.

1. Daten holen: `git clone --depth 1 https://github.com/makehumancommunity/mpfb2` (in diesen Ordner oder `MPFB_DATA` auf `…/mpfb2/src/mpfb/data` setzen).
2. Python-Pakete: `pip install numpy scipy pillow trimesh embreex`
3. `./bauen.sh` ausführen.

| Skript | Aufgabe |
|---|---|
| `mhlib.py` | Basis-Mesh, Targets, Rig und Gelenke aus MPFB2 lesen |
| `build.py` | Körperbau (Makro- und Regionalziele), kräftigerer Hals, Kopf ohne Gesicht (`head.py`, `fair.py`), Hautgewichte |
| `build2.py` | Catmull-Clark-Unterteilung (`geom.py`), Muskelregionen je Gruppe (`regions.py`) |
| `detail.py` | Anatomische Feinform als Höhenfeld (Bauchmuskeln, Brust, Sägezahn, Rücken, Arme, Beine, Adern, Shorts) |
| `bake.py` | Normal Map (passend zu three.js' Tangentenraum aus Ableitungen), Haut-Albedo, AO (Embree) + Rauheit + Shorts-Maske |
| `build3.py` | Morph-Targets (Muskulatur, untrainiert, Fett, schlank, Definition, 9 Gruppen), Shorts-Geometrie, glTF schreiben |
| `compress.mjs` | glTF quantisieren und mit meshopt komprimieren (Skelett bleibt erhalten) |
| `addons-entry.js` | Einstieg für das esbuild-Bündel `../vendor/three-addons.min.js` |

Die Reihenfolge der Muskelgruppen im Modell (Attribute `_GROUPS_A/B/C`) ist dieselbe wie `GROUPS` in der App. `_GROUPS_C.y` ist die Shorts-Maske.
