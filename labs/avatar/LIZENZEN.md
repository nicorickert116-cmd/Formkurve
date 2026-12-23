# Lizenzen – Avatar-Labor

Diese Testseite (`labs/avatar/`) ist nicht Teil der App.

| Bestandteil | Datei(en) | Herkunft | Lizenz / Rechte |
|---|---|---|---|
| Vorne-Bilder der fünf Körperstufen | `werkzeug/quelle/stufe1.jpg` … `stufe5.jpg` | mit Google Gemini auf Nicos Konto erstellt; `stufe2.jpg` ist das frühere Vorne-Bild, die anderen sind Bearbeitungen davon (nur der Körper geändert) | Nutzung nach den Bedingungen von Google für Gemini-Ausgaben; keine fremden Fotos |
| Drehvideos der fünf Körperstufen | `werkzeug/quelle/stufe1.mp4` … `stufe5.mp4` | mit Google Gemini (Veo) auf Nicos Konto aus dem jeweiligen Vorne-Bild erstellt, unverändert | Nutzung nach den Bedingungen von Google für Gemini-Ausgaben |
| Markierungs-Vorbilder und Farbkarten | `werkzeug/markierung/vorbild/*`, `werkzeug/markierung/karten/*`, `werkzeug/markierung/beine_b64/*` | mit Google Gemini auf Nicos Konto erstellt: Bearbeitungen der eigenen Videobilder (Muskel rot gemalt bzw. Muskelgruppen farbig), das Brust-Vorbild als eigenes Gemini-Bild | Nutzung nach den Bedingungen von Google für Gemini-Ausgaben |
| 3D-Körper: Netz, Skelett, Gewichte, UV | `assets/avatar.json`, `assets/stufen.json`, `werkzeug/avatar3d/stand.tar.xz` | Ausgangsnetz und Skelett aus MakeHuman/MPFB2; Form selbst an die Gemini-Videos angepasst mit `werkzeug/avatar3d/` | Ausgangsnetz **CC0**, Anpassung wie das Repo |
| Haut, Verdeckung, Muskelzeichnung, Hintergrund | `assets/haut*.webp`, `assets/licht*.webp`, `assets/muskel.webp`, `assets/bereich.png`, `assets/studio.jpg` | selbst erstellt aus den Gemini-Videos und Markierungs-Vorbildern mit `werkzeug/avatar3d/` | wie das Repo |
| Hose und Kniebeuge | in `assets/avatar.json`, `assets/stufen.json` | selbst erstellt (eigene Stoffsimulation `werkzeug/avatar3d/stoff.c`) | wie das Repo |
| three.js r187 | `assets/three.core.min.js`, `assets/three.module.min.js` | https://threejs.org | **MIT** |
| Punktverfolger CoTracker3 (offline) | nicht im Repo; seine verfolgten Hautpunkte wurden einmal genutzt, um Kamera und Grundform des 3D-Körpers zu bestimmen | Meta Platforms, https://github.com/facebookresearch/co-tracker | **CC BY-NC 4.0** (Code und Gewichte): nur nicht-kommerzielle Nutzung |
| Gelenkform in den Übungen | `gelenk` in `assets/uebung.json`, `werkzeug/avatar3d/gelenk.tar.xz` | selbst berechnet mit `werkzeug/avatar3d/weich.py` und `gelenk.py`; Wegweiser für Schulter, Achsel und die Achse des Ellbogens ist der Körper MHR (Momentum Human Rig), Meta Platforms, https://github.com/facebookresearch/MHR. Das Modell selbst liegt nicht im Repo | MHR: **Apache 2.0** |
| Anzeige und Bedienung | `main.js`, `index.html`, `style.css`, `sw.js` | selbst geschrieben (Darstellung mit three.js) | wie das Repo |
| Schriften Barlow / Barlow Condensed | `fonts/*.woff2` | Jeremy Tribby, wie bereits in der App | **SIL Open Font License 1.1** |

## Einzelheiten

**Stufen.** Fünf Gemini-Videos zeigen denselben Mann auf der Drehscheibe: 1 untrainiert, 2 normal trainiert (Bezug), 3 sehr muskulös, 4 mehr Körperfett, 5 sehr definiert. Für jede Stufe wurde dasselbe 3D-Netz an Umriss, Merkmale und Schattierung aller 96 Winkel angepasst; Haut und Licht sind aus den Videobildern zurückgerechnet.

**Regler.** Gesamtmuskulatur geht von Stufe 1 über 2 nach 3, Körperfett von 5 über 2 nach 4, die Gruppenregler verschieben die Muskelstufe nur an ihrer Muskelgruppe. Gemischt werden Netzpunkte, Haut, Licht und Stoff.

**Muskelgruppen.** Die neun Gruppen entsprechen `GROUPS` der App. Grenzen und Zeichnung stammen aus den eigenen Gemini-Vorbildern, übertragen auf das Netz. Es wurde kein fremder Anatomie-Datensatz verwendet.

**Nicht-kommerziell.** Weil CoTracker3 unter CC BY-NC 4.0 steht, ist die Seite nur für nicht-kommerzielle Nutzung gedacht. Soll der Avatar in eine kommerzielle App, muss die Grundform ohne diesen Verfolger neu bestimmt werden (z. B. nur aus Umrissen und Bildfluss, wie bei den Stufen 1, 3, 4, 5).

**Frühere Fassungen.** Die Fassung aus überblendeten Videobildern steht in der Git-Historie.
