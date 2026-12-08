# Lizenzen – Avatar-Labor

Diese Testseite (`labs/avatar/`) ist nicht Teil der App.

| Bestandteil | Datei(en) | Herkunft | Lizenz / Rechte |
|---|---|---|---|
| Avatar-Bilder (vorne, schräg, Seite, hinten, Bankdrücken) | `assets/front.jpg`, `assets/q34.webp`, `assets/side.webp`, `assets/back.webp`, `assets/bench.jpg` | von Nico mit Google Gemini erstellt, unverändert | Nutzung nach den Bedingungen von Google für Gemini-Ausgaben; keine fremden Fotos |
| Drehvideo (360°) | `werkzeug/quelle/drehung.mp4` | von Nico mit Google Gemini (Veo) erstellt, unverändert | Nutzung nach den Bedingungen von Google für Gemini-Ausgaben |
| Abgeleitete Dateien (Muskelmasken, Verformungsmasken, Bankbild ohne Leuchten, unscharfe Fassungen) | `assets/*_m0..m3.png`, `assets/*_wm.png`, `assets/bench_off.jpg`, `assets/*_blur.jpg` | selbst erstellt aus den Bildern mit `werkzeug/masken.py` | wie das Repo |
| Drehbilder samt Masken, Bewegung und Hintergrund | `assets/turn_*` | selbst erstellt aus dem Drehvideo mit `werkzeug/drehen.py`, Muskelgrenzen von Hand in `werkzeug/drehmasken.py` | wie das Repo |
| Anzeige (WebGL2-Shader, Bedienung) | `main.js`, `index.html`, `style.css`, `sw.js` | selbst geschrieben, ohne Bibliotheken | wie das Repo |
| Schriften Barlow / Barlow Condensed | `fonts/*.woff2` | Jeremy Tribby, wie bereits in der App | **SIL Open Font License 1.1** |

## Einzelheiten

**Muskelgruppen.** Die neun Gruppen entsprechen `GROUPS` der App. Ihre Flächen sind von Hand als Polygone entlang der sichtbaren Muskelrillen auf die Bilder gelegt (`werkzeug/masken.py`) und auf die erkannte Haut (in Seiten- und Schrägansicht mit dem hellen Randlicht) bzw. die Shorts beschnitten. Hände und Unterarme vor dem Körper gehören zu keiner Gruppe. Es wurde kein fremder Anatomie-Datensatz verwendet.

**Drehen.** Das Video zeigt eine Drehung von etwa 29° (schräg) bis 350° (fast vorne). Verwendet wird nur die zweite Hälfte (Videobild 143 genau hinten bis 240): Sie deckt 180° bis 350° ab, ihr Spiegelbild die Seite von 10° bis 180°. Gemini dreht die Figur symmetrisch, Körper und Licht passen gespiegelt aufeinander, deshalb gibt es weder einen Farbsprung noch Bilder, die über große Winkel verbogen werden müssen. Nur vorne bleiben knapp 20° zwischen Videobild 240 und seinem Spiegelbild: Videobild 240 wird entlang von Passpunkten (links/rechts-Paare an Hals, Schultern, Armen, Händen, Taille, Bund, Knien, Waden, Knöcheln, Füßen sowie Punkte auf der Körpermitte) in die Zwischenform verformt, ohne Überblenden; jenseits der Mitte stehen die Spiegelbilder. Die Muskelgruppen sind auf sieben Videobildern (hinten, schräg hinten, dazwischen, Profil, dazwischen, schräg vorne, vorne) von Hand entlang der sichtbaren Muskelrillen eingezeichnet, Unterarm und Hand davor ausgespart, Oberschenkel und Po auch unter den Shorts. Dazwischen werden sie über den optischen Fluss von beiden Nachbarn übertragen und gemischt; die Shorts kommen aus der Farbe, neu sichtbare Stellen am Rand erben die nächste Gruppe. Die unscharfe Fassung für die Muskeldefinition ist nur aus Haut gemittelt, damit am Körperrand kein Saum entsteht. Beim Drehen blendet die Seite entlang der Bewegung zwischen zwei Nachbarbildern über.

**Leuchten.** Im Bankdrückbild ist das rote Leuchten von Gemini bereits enthalten. `bench_off.jpg` ist dieselbe Aufnahme mit zurückgerechneter Hautfarbe, damit andere Übungen dort andere Muskeln leuchten lassen können. Beim Bankdrücken zeigt die Seite das Original-Leuchten.

**Frühere 3D-Fassung.** Der erste Versuch mit einem 3D-Modell (MakeHuman/MPFB2, CC0; three.js, MIT) ist nicht mehr Teil der Seite. Er steht nur noch in der Git-Historie (Commit 2bccb38).
