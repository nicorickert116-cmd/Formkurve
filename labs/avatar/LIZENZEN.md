# Lizenzen – Avatar-Labor

Diese Testseite (`labs/avatar/`) ist nicht Teil der App.

| Bestandteil | Datei(en) | Herkunft | Lizenz / Rechte |
|---|---|---|---|
| Avatar-Bilder (vorne, schräg, Seite, hinten, Bankdrücken) | `assets/front.jpg`, `assets/q34.webp`, `assets/side.webp`, `assets/back.webp`, `assets/bench.jpg` | von Nico mit Google Gemini erstellt, unverändert | Nutzung nach den Bedingungen von Google für Gemini-Ausgaben; keine fremden Fotos |
| Abgeleitete Dateien (Muskelmasken, Verformungsmasken, Bankbild ohne Leuchten, unscharfe Fassungen) | `assets/*_m0..m3.png`, `assets/*_wm.png`, `assets/bench_off.jpg`, `assets/*_blur.jpg` | selbst erstellt aus den Bildern mit `werkzeug/masken.py` | wie das Repo |
| Anzeige (WebGL2-Shader, Bedienung) | `main.js`, `index.html`, `style.css`, `sw.js` | selbst geschrieben, ohne Bibliotheken | wie das Repo |
| Schriften Barlow / Barlow Condensed | `fonts/*.woff2` | Jeremy Tribby, wie bereits in der App | **SIL Open Font License 1.1** |

## Einzelheiten

**Muskelgruppen.** Die neun Gruppen entsprechen `GROUPS` der App. Ihre Flächen sind von Hand als Polygone entlang der sichtbaren Muskelrillen auf die Bilder gelegt (`werkzeug/masken.py`) und auf die erkannte Haut (in Seiten- und Schrägansicht mit dem hellen Randlicht) bzw. die Shorts beschnitten. Hände und Unterarme vor dem Körper gehören zu keiner Gruppe. Es wurde kein fremder Anatomie-Datensatz verwendet.

**Leuchten.** Im Bankdrückbild ist das rote Leuchten von Gemini bereits enthalten. `bench_off.jpg` ist dieselbe Aufnahme mit zurückgerechneter Hautfarbe, damit andere Übungen dort andere Muskeln leuchten lassen können. Beim Bankdrücken zeigt die Seite das Original-Leuchten.

**Frühere 3D-Fassung.** Der erste Versuch mit einem 3D-Modell (MakeHuman/MPFB2, CC0; three.js, MIT) ist nicht mehr Teil der Seite. Er steht nur noch in der Git-Historie (Commit 2bccb38).
