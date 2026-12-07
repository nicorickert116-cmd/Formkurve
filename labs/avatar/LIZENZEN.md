# Lizenzen – Avatar-Labor

Diese Testseite (`labs/avatar/`) ist nicht Teil der App. Sie bündelt nur Fremdmaterial mit freien Lizenzen.

| Bestandteil | Datei(en) | Quelle | Lizenz |
|---|---|---|---|
| Körpermodell (Basis-Mesh hm08, UV-Layout) | `assets/avatar.glb` | MakeHuman / MPFB2 (github.com/makehumancommunity/mpfb2, Stand 05.12.2026) | **CC0 1.0** |
| Formziele (Muskel, Gewicht, Proportionen, regionale Muskel-Targets) | als Morph-Targets in `assets/avatar.glb` | MakeHuman / MPFB2 | **CC0 1.0** |
| Skelett und Hautgewichte (Rig „game_engine“) | Skin in `assets/avatar.glb` | MakeHuman / MPFB2 | **CC0 1.0** |
| Kopf ohne Gesicht, Hals, Shorts-Geometrie, Muskelregionen, Muskeldefinition | `assets/avatar.glb`, `assets/skin_*.{jpg,png}` | selbst erstellt (prozedural, siehe `pipeline/`) | wie das Repo |
| Hauttextur, Normal Map, AO/Rauheit | `assets/skin_albedo.jpg`, `assets/skin_normal.png`, `assets/skin_orm.jpg` | selbst gebacken, keine fremden Fotos/Texturen | wie das Repo |
| three.js r187 (fest, lokal) | `vendor/three.*.min.js`, `vendor/three-addons.min.js` | github.com/mrdoob/three.js | **MIT** (`vendor/THREE-LICENSE.txt`) |
| meshoptimizer-Decoder (in `three-addons.min.js`) | `vendor/three-addons.min.js` | github.com/zeux/meshoptimizer | **MIT** |
| Schriften Barlow / Barlow Condensed | `fonts/*.woff2` | Jeremy Tribby, wie bereits in der App | **SIL Open Font License 1.1** |

## Einzelheiten

**MakeHuman / MPFB2.** Laut `LICENSE.md` von MPFB2 sind alle Assets (Basis-Mesh, Targets und Modifier, Rigs, Posen, Mesh-Daten) unter CC0 1.0 freigegeben. Der Programmcode von MPFB2 steht unter GPLv3, wird hier aber **nicht** verwendet: Genutzt wurden nur die Daten, verarbeitet mit eigenen Skripten (`pipeline/`). Das MakeHuman-Team erhebt laut derselben Datei keinerlei Anspruch auf Exporte und daraus erzeugte Modelle. Eine Namensnennung ist nicht nötig, sie steht hier trotzdem.

**Gesicht entfernt.** Der Kopf des Basis-Meshes wurde oberhalb des Halses abgeschnitten und durch einen glatten, gesichtslosen Puppenkopf ersetzt (analytische Form, biharmonisch geglättet). Es gibt keine Augen, Nase, Mund oder Haare.

**Muskelregionen.** Die neun Gruppen entsprechen `GROUPS` der App. Sie sind **selbst definiert**, und zwar aus Gelenkpositionen des Skeletts und vermessenen Oberflächenmerkmalen (Brustwarzen, Nabel, Rippenbogen, Schlüsselbein …). Z-Anatomy (CC BY-SA 4.0) wurde **nicht** verwendet, deshalb gilt hier keine Share-Alike-Pflicht.

**Nicht im Paket.** gltf-transform (MIT) und meshoptimizer (MIT) wurden nur als Werkzeuge zum Komprimieren benutzt.
