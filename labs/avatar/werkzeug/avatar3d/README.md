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
| Kniebeuge | `mensch.py` mit `bvh.py`: Ablauf aus einer Aufnahme eines Menschen (CMU 86_02), auf den Avatar übertragen (Füße fest, Schwerpunkt über dem Fuß, Arme als Gegengewicht mit Trägheit, Atem); `squat.py` liefert Skelett, Beugeachsen und die Haltungsreihe, für die die Hose gerechnet ist; `tuch.py` legt die Hose an die neue Haltung an |
| Zeitablauf Bank, Klimmzug | `takt.py` (Tempo, Atem, Pendeln; drei leicht verschiedene Wiederholungen) |
| Hose | `hose_sport.py` (Schnitt und Stufe 2), `hose_s.py` (übrige Stufen), `stoff.c` |
| Bankdrücken, Klimmzug | `uebung.py` (Haltung, Griff), `geraet.py` (Bank, Hantel, Stange), `hose_u.py`, `ao_u.py`, `rein.py` (Stellen mit Schatten aus dem Stand), `ueb_bild.py`, `klar.py` (Vorschau) |
| Saubere Haut und Flanke | `haut_rein.py` (eingebrannte Schatten und Petrolstreifen heraus), `flanke.py` (harte Kante zum Rücken weich); Ausgang sind die Dateien aus Commit `6cd2a2a` (`w/haut_vor/`, `w/avatar_vor.json`, `w/stufen_vor.json`) |
| Gelenkorte und Haltungen | `squat.py` (anatomische Orte von Knie, Ellbogen, Schulter, Scharnierachse des Ellbogens; `squat_alt.py` liefert die abgestimmte Kniebeuge, deren Rumpf- und Oberschenkelhaltung bleibt), `pose_pack.py` (trägt Haltungen und Gewichte in `assets/avatar.json` ein) |
| Schulter und Achsel als Wegweiser | `vorlage.py`, `gelenk.py` (Vorbildkörper MHR an den Avatar anpassen und in die Haltungen stellen) → `w/gelenk_*.npz` |
| Knie und Ellbogen | `knie.py`, `knie_ein.py`: Form rund ums Gelenk aus dem gelernten Körper MHR (echte Scans), Gliedmitten bleiben wie im Stand → `w/weich_*.npz` |
| Knochen, Sehnen, Muskeln am Gelenk | `anat.py` (Achsen), `relief.py` (Ellenbogenspitze, Oberarmknorren, Kniescheibe mit mitwandernder Rinne, Sehnen und Muskelbäuche drücken durch die Haut), `schulter.py` (Schultermuskel, Schulterblatt, großer Rückenmuskel, Handgelenkknöchel), `relief_ein.py` (in alle Haltungen und Stufen einsetzen; liest `w/alt12/weich_*.npz`, das ist die Ausgabe von `knie_ein.py`) → `w/weich_*.npz`, `w/beuge_*.npz` |
| Schulter und Arme als Weichgewebe | `weich.py` mit `fem.c` (Knochen, Kniescheibe, Elle; Gewebe form- und raumtreu), `weich_lauf.py` (alles zusammensetzen) → `w/weich_*.npz`; `ao_sq.py`, `ao_u.py` (Verdeckung, freie Sicht zum Kantenlicht) |
| Prüfen der Form | `treue.py` (jeder Abschnitt gegen den Stand), `gschau.py` (Knetansicht), `gelenke.py` (Nahaufnahmen der Seite), `gross.py` |
| Verdeckung, Muskelzeichnung | `ao_s.py`, `muskel.py`, `muskel2.py`, `muskel3.py` |
| Nacken und Unterarme | `gruppe11.py` (Bereiche), `muskel4.py` (Zeichnung, braucht `w/mfertig.npz` aus `muskel3.py`) |
| Zwischenstand | `pack4.py` → `seite4/avatar.json`, `stufen.json`, `haut*.webp`, `licht*.webp`; danach `ueb_pack.py` → `seite4/uebung.json`. Fertige `avatar.json`, `stufen.json` liegen in Commit `dd3c4e0` unter `labs/avatar/assets/` |
| Ausgabe | `packen.py` mit `netzpack.py` → `assets/v13/koerper.json`, `uebung.json` (4 statt 20 MB: Netzwerte aus den Nachbarpunkten vorhergesagt, nur der Rest gespeichert, deflate); `bau12.py` hat `main.js` aus der Fassung in `dd3c4e0` erzeugt, seither wird `main.js` direkt geändert; `version.py` trägt Fassung und Dateigrößen ein |
| Prüfen | `shot5.py` (Bilder), `test5.py` (Bedienung), `punkte.py` (Markierung nur auf ihrem Muskel), `neben.py` |

**Gelenke.** Die reine Knochenverformung knickt Knie und Ellbogen wie einen Schlauch, und gebeugt wird nur dann richtig, wenn der Drehpunkt
anatomisch sitzt. Darum: (1) Drehpunkte nach Kniescheibe, Ellbogenspitze und Schulterhöhe des Netzes; (2) das eigene Netz jeder Körperstufe wird mit
Tetraedern gefüllt und um feste Knochen gerechnet (`weich.py`, Projective Dynamics), die Gliedmitten bleiben dabei starr wie im Stand und behalten alle Details;
(3) an Schulter und Achsel zieht der offene Körper MHR (Meta, Apache 2.0) sanft in die richtige Form. Gespeichert ist nur die Abweichung zur
Knochenverformung als wenige Grundformen (`gelenk` in `uebung.json`), im Achsenkreuz des Leitknochens; der Schader dreht sie mit `bindMatrixInverse` zurück in den Körper.
Ablauf: `gelenk.py` je Übung → `BEINE=ohne weich_lauf.py` → `knie_ein.py` → `ao_sq.py`, `ao_u.py` → `ueb_pack.py` → `packen.py` → `relief_ein.py` (`kette12.sh` bis `kette15.sh`). C-Teil: `gcc -O3 -march=native -ffast-math -shared -fPIC fem.c -o libfem.so`.
Nötig: `pip download mhr==1.2.2` und die Modelldateien `rig.npz`, `lod1.npz` in `/home/claude/mhr/k/assets`; `gelenk.tar.xz` enthält die fertige Anpassung sowie Verdeckung und Hosenformen von Fassung 12.

Die Seite (`../../main.js`, three.js) verschiebt bei jeder Reglerbewegung die Netzpunkte, rechnet die Flächenrichtungen neu
und mischt Haut und Verdeckung einmal in eine Textur; danach kostet ein Bild nur noch Skelett, Stoff und Zeichnen.

**Gegen den Schlauch-Eindruck (Fassung 13).** Ein glatt gebeugtes Rohr sieht auch mit richtiger Dicke nach Schlauch aus. Menschlich wird es erst durch Knochen und Sehnen,
die beim Beugen hervortreten. `beuge` in `uebung.json` sagt je Punkt, wie weit das Gelenk gebeugt ist: dort blendet der Schader die Hautzeichnung des gestreckten Gelenks aus
(sie würde an die falsche Stelle rutschen), und `gelenkTaste` in `main.js` betont die Flächenrichtungen, damit das weiche Studiolicht die Form zeigt.
Ablauf nach einer Änderung an `relief.py` oder `schulter.py`: `kette15.sh`. Vorschau als Knetmodell: `BILD="squat:7:0:calf_l:75:20/345/65" python3 relief.py`; auf der Seite: `nah.py`.

**Laden.** `main.js` zeigt den Avatar erst, wenn Körper, alle Übungen und die Haut für die Grundstellung da sind (mit Prozentanzeige). Vorher lief die Kniebeuge
bis zu 16 Sekunden ohne die Gelenkformen, das sah wie ein geknickter Schlauch aus. Alle Dateien liegen im Ordner der Fassung (`assets/v13/`), damit nie alte Daten aus dem
Zwischenspeicher mit neuem Programm gemischt werden: bei einer neuen Fassung neuen Ordner anlegen und alten löschen.

**Bewegung.** Die Kniebeuge ist eine Schleife von 352 Bildern (vier leicht verschiedene Wiederholungen). Beine und Arme haben im Schader getrennte Gelenkformen, weil die Arme
nachschwingen. `film.py` lässt die Seite mit eigener Uhr laufen und nimmt sie Bild für Bild auf, `reihe.py` zeigt einzelne Zeitpunkte, `wk.py` prüft in WebKit (Safari-Technik).
