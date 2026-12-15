# Lizenzen – Avatar-Labor

Diese Testseite (`labs/avatar/`) ist nicht Teil der App.

| Bestandteil | Datei(en) | Herkunft | Lizenz / Rechte |
|---|---|---|---|
| Vorne-Bilder der fünf Körperstufen | `werkzeug/quelle/stufe1.jpg` … `stufe5.jpg` | mit Google Gemini auf Nicos Konto erstellt; `stufe2.jpg` ist das frühere Vorne-Bild, die anderen sind Bearbeitungen davon (nur der Körper geändert) | Nutzung nach den Bedingungen von Google für Gemini-Ausgaben; keine fremden Fotos |
| Drehvideos der fünf Körperstufen | `werkzeug/quelle/stufe1.mp4` … `stufe5.mp4` | mit Google Gemini (Veo) auf Nicos Konto aus dem jeweiligen Vorne-Bild erstellt, unverändert | Nutzung nach den Bedingungen von Google für Gemini-Ausgaben |
| Drehbilder je Stufe (96 Winkel, Kachelbögen) | `assets/s1_*.webp` … `assets/s5_*.webp` | selbst erstellt aus den Videos mit `werkzeug/stufen.py` | wie das Repo |
| Muskelmasken, Drehfluss, Bewegung zwischen den Stufen, Abstandsfelder, Verlässlichkeit, Hintergrund | `assets/m0.webp` … `m3.webp`, `assets/turn.webp`, `assets/x*.webp`, `assets/a*.webp`, `assets/k*.webp`, `assets/plate.jpg`, `assets/stufen.json` | selbst erstellt mit `werkzeug/stufen.py`; Muskelgrenzen von Hand in `werkzeug/stufenmasken.py` | wie das Repo |
| Markierungs-Vorbilder und Farbkarten | `werkzeug/markierung/vorbild/*`, `werkzeug/markierung/karten/*`, `werkzeug/markierung/beine_b64/*` | mit Google Gemini auf Nicos Konto erstellt: Bearbeitungen der eigenen Videobilder (Muskel rot gemalt bzw. Muskelgruppen farbig), das Brust-Vorbild als eigenes Gemini-Bild | Nutzung nach den Bedingungen von Google für Gemini-Ausgaben |
| Markierung (Zuordnungsbogen, Atlas) | `assets/mk.webp`, `assets/mk_atlas.webp` | selbst erstellt mit `werkzeug/markierung/` aus den Vorbildern und Farbkarten | wie das Repo |
| Anzeige (WebGL2-Shader, Bedienung) | `main.js`, `index.html`, `style.css`, `sw.js` | selbst geschrieben, ohne Bibliotheken | wie das Repo |
| Schriften Barlow / Barlow Condensed | `fonts/*.woff2` | Jeremy Tribby, wie bereits in der App | **SIL Open Font License 1.1** |

## Einzelheiten

**Stufen.** Fünf Gemini-Videos zeigen denselben Mann auf der Drehscheibe: 1 untrainiert, 2 normal trainiert (Bezug), 3 sehr muskulös, 4 mehr Körperfett, 5 sehr definiert. Jedes Video wird am Leuchtring am Boden auf Größe und Lage von Stufe 2 gebracht, in Hintergrund- und Hautfarbe angeglichen und in 96 Bilder à 3,75° zerlegt (0° = vorne). Die Winkel kommen aus dem Vergleich mit Stufe 2 (feine Hell-Dunkel-Muster und Umriss), gestützt durch die eigene Schätzung des Videos (vorne, Seite, hinten, Drehgeschwindigkeit). Dreht ein Video nur hin und zurück statt einmal herum, wird die fehlende Seite aus dem Spiegelbild ergänzt.

**Überblenden.** Der Muskelregler geht von Stufe 1 über 2 nach 3, der Körperfett-Regler von 5 über 2 nach 4. Zwischen Stufe 2 und jeder anderen Stufe gibt es je Winkel ein Bewegungsfeld (mehrkanalige diffeomorphe Registrierung auf Umriss, Shorts, Haut und Graubild), sodass Körperränder, Kopf und Muskelrillen beim Überblenden aufeinanderliegen statt doppelt zu erscheinen. Umriss und Shortsrand kommen beim Überblenden aus den gemischten Abstandsfeldern beider Stufen (`a*.webp`), sodass jeder Bildpunkt Hintergrund, Haut oder Stoff ist und nichts halb durchsichtig erscheint; wo die Stufen trotz Ausrichtung verschieden aussehen (`k*.webp`, z. B. eine Hand an anderer Stelle), wechselt die Farbe rasch statt halb. An den Endstellungen zeigt die Seite das Originalbild unverändert. Die Regler einzelner Muskelgruppen verschieben die Muskelstufe nur innerhalb ihrer Maske.

**Muskelgruppen.** Die neun Gruppen entsprechen `GROUPS` der App. Sie sind auf elf Winkeln von Stufe 2 (höchstens 20° auseinander) von Hand als Polygone entlang der sichtbaren Muskelrillen eingezeichnet, die Rückseite gespiegelt ergänzt; dazwischen werden sie über den optischen Fluss übertragen. Die Shorts kommen aus der Farbe (neutrales Schwarz), Oberschenkel und Po liegen auch unter den Shorts, Hände vor dem Körper gehören zu keiner Gruppe. Danach werden zwei Formen anatomisch nachgeschärft: Die Unterkante der Brust folgt der Schattenlinie unter dem Brustmuskel, und die Wade ist nur der Wadenmuskel (der Unterschenkel wird zeilenweise als Zylinder betrachtet; aus Lage im Querschnitt und Drehwinkel folgt, ob eine Stelle vorne am Schienbein oder hinten liegt). Für die anderen Stufen werden die Masken mit dem Bewegungsfeld mitgenommen. Diese Masken bestimmen, welcher Muskel beim Antippen getroffen wird; wie er markiert aussieht, steht unter „Markierung“. Es wurde kein fremder Anatomie-Datensatz verwendet.

**Markierung.** Ein markierter Muskel zeigt die Textur aus dem Gemini-Vorbild der Gruppe, an seine Lage im jeweiligen Winkelbild angepasst und im Licht des Avatars nachgehellt oder abgedunkelt; außen ein schmaler roter Schein. Wo das Vorbild nur eine Körperseite zeigt, bleibt die Gruppe von der anderen Seite aus unmarkiert (z. B. Bauch von hinten). Antippen und Übungen nutzen weiter die Muskelmasken oben.

**Frühere Fassungen.** Das 3D-Modell (MakeHuman/MPFB2, CC0; three.js, MIT), die Einzelbilder mit Verformungsfeldern und das Bankdrückbild stehen nur noch in der Git-Historie.
