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
