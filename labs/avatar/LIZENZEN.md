# Lizenzen – Avatar-Labor

Diese Testseite (`labs/avatar/`) ist nicht Teil der App.

| Bestandteil | Datei(en) | Herkunft | Lizenz / Rechte |
|---|---|---|---|
| Avatar-Bilder (vorne, schräg, Seite, hinten, Bankdrücken) | `assets/front.jpg`, `assets/q34.webp`, `assets/side.webp`, `assets/back.webp`, `assets/bench.jpg` | von Nico mit Google Gemini erstellt, unverändert | Nutzung nach den Bedingungen von Google für Gemini-Ausgaben; keine fremden Fotos |
| Drehvideo (360°) | `werkzeug/quelle/drehung.mp4` | von Nico mit Google Gemini (Veo) erstellt, unverändert | Nutzung nach den Bedingungen von Google für Gemini-Ausgaben |
| Abgeleitete Dateien (Muskelmasken, Verformungsmasken, Bankbild ohne Leuchten, unscharfe Fassungen) | `assets/*_m0..m3.png`, `assets/*_wm.png`, `assets/bench_off.jpg`, `assets/*_blur.jpg` | selbst erstellt aus den Bildern mit `werkzeug/masken.py` | wie das Repo |
| Drehbilder samt Masken, Bewegung und Hintergrund | `assets/turn_*` | selbst erstellt aus dem Drehvideo und den Masken der Einzelbilder mit `werkzeug/drehen.py` | wie das Repo |
| Anzeige (WebGL2-Shader, Bedienung) | `main.js`, `index.html`, `style.css`, `sw.js` | selbst geschrieben, ohne Bibliotheken | wie das Repo |
| Schriften Barlow / Barlow Condensed | `fonts/*.woff2` | Jeremy Tribby, wie bereits in der App | **SIL Open Font License 1.1** |

## Einzelheiten

**Muskelgruppen.** Die neun Gruppen entsprechen `GROUPS` der App. Ihre Flächen sind von Hand als Polygone entlang der sichtbaren Muskelrillen auf die Bilder gelegt (`werkzeug/masken.py`) und auf die erkannte Haut (in Seiten- und Schrägansicht mit dem hellen Randlicht) bzw. die Shorts beschnitten. Hände und Unterarme vor dem Körper gehören zu keiner Gruppe. Es wurde kein fremder Anatomie-Datensatz verwendet.

**Drehen.** Das Video zeigt eine Drehung von etwa 29° (schräg) bis 350° (fast vorne). Gemini lässt die Figur im Lauf des Videos heller und blasser werden; das wird als gleichmäßiger Farbverlauf ausgeglichen. Die fehlenden knapp 40° vorne sind Zwischenbilder: Jeweils eines der beiden Endbilder wird entlang von Hand gesetzter Passpunkte (Kopf, Schultern, Arme, Hände, Nabel, Bund, Knie, Knöchel, Zehen) in die Zwischenform verformt und vor den ruhenden Hintergrund gesetzt, ohne Überblenden (das ergäbe doppelte Arme). Die Muskelmasken stammen aus den Einzelansichten schräg, Seite und hinten (für die zweite Hälfte gespiegelt) und werden über den optischen Fluss auf alle 96 Bilder übertragen. Unter den Shorts erbt jede Stelle die Gruppe des Oberschenkels direkt darunter (vorne Beine, hinten Po & Beinbeuger), damit das Leuchten durch den Stoff geht. Beim Drehen blendet die Seite entlang der Bewegung zwischen zwei Nachbarbildern über.

**Leuchten.** Im Bankdrückbild ist das rote Leuchten von Gemini bereits enthalten. `bench_off.jpg` ist dieselbe Aufnahme mit zurückgerechneter Hautfarbe, damit andere Übungen dort andere Muskeln leuchten lassen können. Beim Bankdrücken zeigt die Seite das Original-Leuchten.

**Frühere 3D-Fassung.** Der erste Versuch mit einem 3D-Modell (MakeHuman/MPFB2, CC0; three.js, MIT) ist nicht mehr Teil der Seite. Er steht nur noch in der Git-Historie (Commit 2bccb38).
