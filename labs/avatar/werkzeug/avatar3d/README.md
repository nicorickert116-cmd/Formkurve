# 3D-Avatar des Labors

Ein Netz (41 014 Punkte), ein Skelett und eine UV-Karte für alle sechs Körperstufen. Form, Haut und Licht kommen aus den
fünf Gemini-Drehvideos in `../quelle/` (Stufe 0, sehr schwach, ist aus Stufe 1 weitergerechnet), das Ausgangsnetz mit Skelett aus MakeHuman/MPFB2 (CC0).

`stand.tar.xz` enthält alles, was für neue Bewegungen oder Änderungen am Körper nötig ist (Netz, Skelett, Gewichte,
Stufen 0, 1, 3, 4, 5 als Verschiebung zu Stufe 2, Hose, Licht, Muskelgruppen). Die Haut liegt fertig in `../../assets/haut*.webp`
(= exp(Farbe) · 0,5). Alle Skripte erwarten den Ordner `/home/claude/m3d` als Arbeitsordner: `stand.tar.xz` dort auspacken,
Skripte daneben legen, C-Teile bauen (`gcc -O3 -march=native -ffast-math -shared -fPIC rast.c -o librast.so`, ebenso
`carve.c` → `carve.so`, `stoff.c` → `stoff.so`).

Einheit: 1 = 1 Bildpunkt an der Drehachse, 356 je Meter; y nach oben, z nach vorne, x zur linken Seite der Figur.

| Schritt | Skripte |
|---|---|
| Kamera und Grundform Stufe 2 | `cam_ba.py`, `fit1.py`, `fit2.py`, `cleft.py`, `head2.py`, `photo.py`, `post.py` |
| Haut und Licht Stufe 2 | `flows2.py`, `light2.py`, `mcfix.py`, `bake3.py`, `compose.py`, `haut2.py`, `rest.py` |
| Videobilder und Masken je Stufe | `../stufen.py analyse`/`bilder`, `smask.py`, `skm.py` |
| Stufen 1, 3, 4, 5 anpassen | `fit_s.py` (Umriss + Merkmale), `stufe1.sh` (Relief), `stufe2.sh` (Haut), `licht_s.py`, `rest.py` |
| Gemeinsame Ruhelage | `ruhe_s.py` (Armhaltung heraus, Kopf und Füße gleich) → `w/stufen.npz` |
| Schwacher Körper (Stufe 0) | `stufe0.py` (nach jedem Lauf von `ruhe_s.py` erneut starten) |
| Kniebeuge | `squat.py` (Schwerpunkt über den Füßen), `waage.py` (Prüfung je Stufe) |
| Hose | `hose_sport.py` (Schnitt und Stufe 2), `hose_s.py` (übrige Stufen), `stoff.c` |
| Bankdrücken, Klimmzug | `uebung.py` (Haltung, Griff), `geraet.py` (Bank, Hantel, Stange), `hose_u.py`, `ao_u.py`, `rein.py` (Stellen mit Schatten aus dem Stand), `ueb_bild.py`, `klar.py` (Vorschau) |
| Saubere Haut und Flanke | `haut_rein.py` (eingebrannte Schatten und Petrolstreifen heraus), `flanke.py` (harte Kante zum Rücken weich); Ausgang sind die Dateien aus Commit `6cd2a2a` (`w/haut_vor/`, `w/avatar_vor.json`, `w/stufen_vor.json`) |
| Gelenkorte und Haltungen | `squat.py` (anatomische Orte von Knie, Ellbogen, Schulter, Scharnierachse des Ellbogens; `squat_alt.py` liefert die abgestimmte Kniebeuge, deren Rumpf- und Oberschenkelhaltung bleibt), `pose_pack.py` (trägt Haltungen und Gewichte in `assets/avatar.json` ein) |
| Schulter und Achsel als Wegweiser | `vorlage.py`, `gelenk.py` (Vorbildkörper MHR an den Avatar anpassen und in die Haltungen stellen) → `w/gelenk_*.npz` |
| Gelenke als Weichgewebe | `weich.py` mit `fem.c` (Knochen, Kniescheibe, Elle; Gewebe form- und raumtreu), `weich_lauf.py` (alles zusammensetzen) → `w/weich_*.npz`; `ao_sq.py`, `ao_u.py` (Verdeckung, freie Sicht zum Kantenlicht) |
| Prüfen der Form | `treue.py` (jeder Abschnitt gegen den Stand), `gschau.py` (Knetansicht), `gelenke.py` (Nahaufnahmen der Seite), `gross.py` |
| Verdeckung, Muskelzeichnung | `ao_s.py`, `muskel.py`, `muskel2.py`, `muskel3.py` |
| Nacken und Unterarme | `gruppe11.py` (Bereiche), `muskel4.py` (Zeichnung, braucht `w/mfertig.npz` aus `muskel3.py`) |
| Ausgabe | `pack4.py` → `assets/avatar.json`, `stufen.json`, `haut*.webp`, `licht*.webp`; danach `ueb_pack.py` → `uebung.json` |
| Prüfen | `shot5.py` (Bilder), `test5.py` (Bedienung), `punkte.py` (Markierung nur auf ihrem Muskel), `neben.py` |

**Gelenke.** Die reine Knochenverformung knickt Knie und Ellbogen wie einen Schlauch, und gebeugt wird nur dann richtig, wenn der Drehpunkt
anatomisch sitzt. Darum: (1) Drehpunkte nach Kniescheibe, Ellbogenspitze und Schulterhöhe des Netzes; (2) das eigene Netz jeder Körperstufe wird mit
Tetraedern gefüllt und um feste Knochen gerechnet (`weich.py`, Projective Dynamics), die Gliedmitten bleiben dabei starr wie im Stand und behalten alle Details;
(3) an Schulter und Achsel zieht der offene Körper MHR (Meta, Apache 2.0) sanft in die richtige Form. Gespeichert ist nur die Abweichung zur
Knochenverformung als wenige Grundformen (`gelenk` in `uebung.json`), im Achsenkreuz des Leitknochens; der Schader dreht sie mit `bindMatrixInverse` zurück in den Körper.
Ablauf: `gelenk.py` je Übung → `weich_lauf.py` → `ao_sq.py`, `ao_u.py` → `pose_pack.py` → `ueb_pack.py`. C-Teil: `gcc -O3 -march=native -ffast-math -shared -fPIC fem.c -o libfem.so`.
Nötig: `pip download mhr==1.2.2` und die Modelldateien `rig.npz`, `lod1.npz` in `/home/claude/mhr/k/assets`; `gelenk.tar.xz` enthält die fertige Anpassung.

Die Seite (`../../main.js`, three.js) verschiebt bei jeder Reglerbewegung die Netzpunkte, rechnet die Flächenrichtungen neu
und mischt Haut und Verdeckung einmal in eine Textur; danach kostet ein Bild nur noch Skelett, Stoff und Zeichnen.
