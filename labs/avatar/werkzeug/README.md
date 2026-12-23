# Werkzeuge des Avatar-Labors

Quelle sind fünf Gemini-Drehvideos. Die aktuelle Seite zeigt den **3D-Avatar**, siehe [`avatar3d/README.md`](avatar3d/README.md); `stufen.py` liefert dafür
die ausgerichteten Videobilder je Stufe. Die übrigen Werkzeuge gehören zur früheren Fassung aus überblendeten Videobildern.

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
   Weitere Vorbilder: Gemini malt auf weiteren Winkeln alle Beinmuskeln rot (`beine_b64/k{Winkel}.b64`) bzw. die
   Schultern von hinten (`beine_b64/schultern_k48.b64`), ausgepackt mit `decleg.py`.
2. **Farbkarten** (`karten/`): Gemini färbt auf acht Winkeln (0°, 45°, … 315°) jede Muskelgruppe flächig in einer eigenen
   Farbe (Oberkörper: Brust rot, Schultern gelb, Bizeps grün, Rücken cyan, Trizeps blau, Bauch magenta; Beine: vorne rot,
   Po und Beinbeuger blau, Waden grün). Die Seite wird im Browser nach Farbton ausgewertet und als komprimierte
   Zeilenlauflänge gespeichert (`k{Winkel}_{oben|unten}.b64`, Auswertung in `karten.py`).
3. **Bisherige Felder** (`allgroups.py`, `rungroup2.py`, `multiref.py`): Fläche und Vorbildstelle je Winkelbild aus den
   Karten der Nachbarwinkel, zur Form gezogen. Sie dienen nur noch als Ersatz, wo der Bewegungsfluss nicht gilt, und
   für den Bizeps (dünner Arm nah am Rumpf).
4. **Unsichtbares 3D-Modell** (`modell/`): Hautpunkte werden über die Drehung verfolgt (`track.py`, `track2.py`), daraus
   ergeben sich der echte Winkel jedes Bilds, ein kleiner Versatz und 3D-Punkte (`sfm*.py`, Lochkamera in `cam.py`).
   `modell.py` baut daraus eine Hülle aus den Umrissen und eine aus den Punkttiefen verschmolzene Oberfläche
   (`carve.c`, `tsdf.c`) und bestimmt für jeden Körperpixel jedes Bilds die Stelle auf dem Modell (`raycast.c`).
   `lab3d.py` legt die Gruppen der Farbkarten aller Schlüsselwinkel einmal auf das Modell (frontal gesehene Winkel
   zählen mehr, die Gemini-Vorbilder haben Vorrang) – so passen die Karten aller Winkel zusammen.
5. **Mitführen** (`modell/carry.py`): Ausgangspunkt ist an jedem Vorbildwinkel genau die gemalte Fläche und die
   Vorbildtextur. Von dort werden Fläche und Vorbildstelle Bild für Bild allein mit dem Bewegungsfluss mitgeführt
   (beide Flussrichtungen gemittelt, kein Ziehen zu einer Formvorlage, keine Glättung über die Zeit). So klebt die
   Markierung wie die Haut am Körper. Nur wo der Fluss nicht gilt, wird ergänzt: Löcher mitten im Körper aus den
   Nachbarn, neu sichtbare Stellen am Rand aus den bisherigen Feldern bzw. dem 3D-Modell. Zwischen zwei Vorbildwinkeln
   wird über höchstens 6 Bilder um die Mitte übergeblendet, beide Texturen sind dabei mitgeführt.
6. **Ausgabe** (`modell/mkexport4.py`, mit `QU=2 SM=0.8`): `../../assets/mk.webp` (je Winkelbild auf 1/3 Auflösung:
   Vorbildstelle in halben Pixeln, in den oberen 3 Bit die Dehnung, Randabstand, Gruppe; Lichtausgleich, Deckkraft und
   Überblendanteil; zweite Vorbildstelle) und `../../assets/mk_atlas.webp`. Wo das Vorbild für einen Winkel stark
   gedehnt wäre (Stellen, die im Vorbild nur schräg zu sehen sind), färbt der Shader den Muskel mit seinem eigenen
   Licht und Relief rot statt die Textur zu verschmieren.

Arbeitsdateien (Videobilder `stufe2_k{Winkel}.jpg`, Flüsse `flows96.npy`, `brust_uv.npz`, `brust_regions.npz`,
`res2_*.pkl`, `res3_*.pkl`) liegen nicht im Repo, sondern im Ordner `markierung/`:

```
cd markierung
python3 rungroup2.py Rumpf Schultern Bizeps Beine Rücken Trizeps 'Po & Beinbeuger' Waden
python3 multiref.py Beine 'Po & Beinbeuger' Waden Schultern
cd modell
python3 track.py && python3 sfm.py && python3 sfm4.py && python3 track2.py && python3 sfm5.py && python3 sfm6.py
python3 modell.py && (cd .. && python3 modell/keys3d.py)
RCD=rc3 MOUT=out3 BOOST=1000 python3 lab3d.py
python3 carry.py
QU=2 SM=0.8 python3 mkexport4.py ../../../assets   # danach mk.json in stufen.json als "mk" eintragen
```

Prüfen, ob die Markierung klebt: Bild k+1 per Fluss auf Bild k zurückziehen und die Feinzeichnung in der Markierung
vergleichen (örtliche Korrelation). Auf der Haut ohne Markierung ergibt das denselben Wert wie auf der Markierung,
wenn diese fest sitzt.

Prompt für die Farbkarten (Werkzeug „Bild erstellen“, Videobild des Winkels anhängen):

> Edit the attached image. Keep everything else exactly identical: the same faceless man, body shape, pose, black
> shorts, studio, lighting, camera and framing, pixel for pixel. Only change: paint each visible upper-body muscle group
> as an anatomy chart with a solid, flat, fully opaque color exactly along its real anatomical borders: chest
> (pectoralis major) pure red, shoulders (deltoid) pure yellow, biceps pure green, triceps pure blue, abs and obliques
> pure magenta, back muscles (latissimus dorsi, trapezius, rhomboids) pure cyan. Paint every visible part of each
> muscle, nothing else. Forearms, neck, head, hands, legs and shorts stay unchanged. No outlines, no text, no labels.

Für die Beine gleich aufgebaut: front thigh (quadriceps) pure red, glutes and hamstrings pure blue, calves pure green;
Muskeln unter den Shorts werden in ihrer Form über die Shorts gemalt.
