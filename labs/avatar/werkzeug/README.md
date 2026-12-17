# Werkzeuge des Avatar-Labors

Erzeugen die Dateien in `../assets/` aus fünf Gemini-Drehvideos. Ablauf und Aufrufe stehen oben in `stufen.py`.

| Datei | Aufgabe |
|---|---|
| `stufen.py` | Videos lesen, Winkel bestimmen, Ausschnitt und Farben angleichen, Masken übertragen, Fluss rechnen, ausgeben |
| `winkel.py` | Drehwinkel des Bezugsvideos (Stufe 2) aus Symmetrie, Seitenansichten und Drehgeschwindigkeit |
| `ausrichten.py` | Zuordnung zwischen zwei Körperstufen beim gleichen Winkel (Demons-Registrierung auf Umriss, Shorts, Haut, Helligkeit) |
| `stufenmasken.py` | Muskelgruppen von Hand auf Schlüsselbildern von Stufe 2 (höchstens 18,75° auseinander) |
| `quelle/stufeN.jpg` | Vorne-Bild je Stufe (Gemini), Startbild des Videos |
| `quelle/stufeN.mp4` | Drehvideo je Stufe (Gemini/Veo) |

| `markierung/` | Markierung im Look der Gemini-Vorbilder (siehe unten) |

Zwischenstände landen in `arbeit/` (nicht im Repo).

## Gemini-Prompts

**Vorne-Bild einer Stufe** (Werkzeug „Bild erstellen“, `quelle/stufe2.jpg` anhängen):

> Edit the attached image. Keep everything else exactly the same: the faceless man, his height, pose and position in the
> frame, the black compression shorts, the camera angle and framing, the dark teal studio, the lighting and the glowing
> ring on the floor. Only change his body: [BODY]. Same photorealistic 3D render style, landscape 16:9.

**Drehvideo** (Werkzeug „Video erstellen“, Querformat, das Vorne-Bild der Stufe anhängen – Gemini nimmt es als erstes
Videobild, deshalb braucht jede Stufe ihr eigenes Vorne-Bild):

> Use the attached image as the exact reference for the faceless man, the black compression shorts, the dark teal studio,
> the lighting and the glowing ring on the floor. Landscape 16:9, 8 seconds. Static camera at chest height, full body
> always in frame and centered, no camera movement, no zoom, no cuts, lighting never changes. The man stands completely
> still in the same relaxed pose as in the reference, arms hanging slightly away from the body, and is rotated on an
> invisible turntable exactly one full turn (360°) clockwise at constant speed, always in the same direction, never
> turning back, starting and ending facing the camera. Body: [BODY], exactly as in the attached image

| Stufe | [BODY] |
|---|---|
| 1 | untrained and slim, little muscle mass, normal body fat, no visible abs |
| 2 | exactly as in the reference image |
| 3 | very muscular bodybuilder: much bigger chest, shoulders, arms, back and legs, deep muscle definition, low body fat |
| 4 | same muscles as the reference but clearly more body fat (about 25 %), soft belly, definition barely visible |
| 5 | same muscles as the reference but extremely lean (about 6 % body fat), razor-sharp definition, visible veins |

Unbrauchbar ist ein Video, wenn es eine andere Figur zeigt oder das Licht wechselt. Dreht Gemini nur hin und zurück
statt einmal herum, meldet `stufen.py bilder` das; die fehlende Seite wird dann gespiegelt ergänzt (besser: Video neu
erzeugen).

## Ablauf

```
python3 stufen.py analyse [Stufen]   # Video lesen, Ring, Hintergrund, Körper, eigene Winkel
python3 stufen.py bilder [Stufen]    # 96 Bilder je Stufe, an Stufe 2 ausgerichtet (Winkel, Größe, Farbe, Masken)
python3 stufen.py masken             # Muskelgruppen auf Stufe 2
python3 stufen.py fluss [Stufen]     # Bewegungsfeld zwischen Stufe 2 und den anderen Stufen
python3 stufen.py export             # Kachelbögen, Masken, Fluss, Abstandsfelder, Verlässlichkeit nach ../assets
```

## Markierung nach Gemini-Vorbild (`markierung/`)

Die Markierung zeigt den Muskel so, wie Gemini ihn auf unserem Avatar gemalt hat, und folgt ihm beim Drehen.

1. **Vorbild je Gruppe** (`vorbild/`): Gemini bearbeitet ein Videobild von Stufe 2 (vorne bzw. hinten) und malt nur den
   Muskel in kräftigem Rot. Die Brust stammt von einem Gemini-Bild eines anderen Körpers und wird über von Hand
   gezogene Umrisse übertragen (`brustkeys.py`, `brustframes.py`, `brustuv.py`).
2. **Farbkarten** (`karten/`): Gemini färbt auf acht Winkeln (0°, 45°, … 315°) jede Muskelgruppe flächig in einer eigenen
   Farbe (Oberkörper: Brust rot, Schultern gelb, Bizeps grün, Rücken cyan, Trizeps blau, Bauch magenta; Beine: vorne rot,
   Po und Beinbeuger blau, Waden grün). Die Seite wird im Browser nach Farbton ausgewertet und als komprimierte
   Zeilenlauflänge gespeichert (`k{Winkel}_{oben|unten}.b64`, Auswertung in `karten.py`).
3. **Fläche je Winkelbild** (`allgroups.py`): Die Karten der beiden Nachbarwinkel werden mit dem optischen Fluss
   herübergetragen und über ihre Randabstände gemischt; auf der Haut bzw. dem Körper beschnitten, Hände vor den Shorts
   gehören nie zu Bein oder Po. Winkel, auf denen eine Gruppe nur von der anderen Körperseite her texturiert werden
   könnte, bleiben bewusst leer (`DROP` in `rungroup2.py`).
4. **Vorbildstelle je Bildpunkt** (`rungroup2.py`): Vom Bezugswinkel aus wird jede Stelle mit dem Körper mitgetragen
   und laufend zur Form der heutigen Fläche hingezogen (Dünnplattenspline je Teilmuskel), danach leicht geglättet.
5. **Mehr Vorbilder** (`multiref.py`): Gemini malt auf weiteren Winkeln alle Beinmuskeln rot
   (`beine_b64/k{Winkel}.b64`) bzw. die Schultern von hinten (`beine_b64/schultern_k48.b64`), ausgepackt mit
   `decleg.py`. Ein Winkelbild in der Nähe so eines Winkels nimmt dessen Textur, sonst das Hauptvorbild; so wird nirgends
   weit um den Körper herum getragen. Beim Wechsel blenden zwei Bilder auf jeder Seite weich über.
   Flächen, die beim Drehen klein werden, blenden über die Deckkraft aus statt abrupt zu verschwinden.
6. **Ausgabe** (`mkexport2.py`): `../../assets/mk.webp` (je Winkelbild auf 1/3 Auflösung: Vorbildstelle in
   Viertelpixeln, Randabstand, Gruppe; Lichtausgleich, Deckkraft und Überblendanteil; zweite Vorbildstelle für die
   Überblendung) und `../../assets/mk_atlas.webp` (die genutzten Ausschnitte der Vorbilder).

Die Skripte laufen in einem Arbeitsordner mit den Videobildern der acht Schlüsselwinkel (`stufe2_k{Winkel}.jpg`)
und den Flüssen zwischen Nachbarbildern (`flows96.npy`, `chain.py`):

```
cd markierung
python3 rungroup2.py Rumpf Schultern Bizeps Beine Rücken Trizeps 'Po & Beinbeuger' Waden
python3 multiref.py Beine 'Po & Beinbeuger' Waden Schultern
python3 mkexport2.py
```

Prompt für die Farbkarten (Werkzeug „Bild erstellen“, Videobild des Winkels anhängen):

> Edit the attached image. Keep everything else exactly identical: the same faceless man, body shape, pose, black
> shorts, studio, lighting, camera and framing, pixel for pixel. Only change: paint each visible upper-body muscle group
> as an anatomy chart with a solid, flat, fully opaque color exactly along its real anatomical borders: chest
> (pectoralis major) pure red, shoulders (deltoid) pure yellow, biceps pure green, triceps pure blue, abs and obliques
> pure magenta, back muscles (latissimus dorsi, trapezius, rhomboids) pure cyan. Paint every visible part of each
> muscle, nothing else. Forearms, neck, head, hands, legs and shorts stay unchanged. No outlines, no text, no labels.

Für die Beine gleich aufgebaut: front thigh (quadriceps) pure red, glutes and hamstrings pure blue, calves pure green;
Muskeln unter den Shorts werden in ihrer Form über die Shorts gemalt.
