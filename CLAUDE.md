# Formkurve – Projektwissen für Claude

Formkurve ist Nicos Trainings-App für Kraft, Kampfsport (Boxen) und Ausdauer (mit GPS). Sie läuft als Web-App (PWA) auf GitHub Pages und als iPhone-App (Capacitor-Hülle, per SideStore installiert).
Live: https://nicorickert116-cmd.github.io/Formkurve/

## So arbeitest du mit Nico
- Antworte auf Deutsch, kurz und praktisch. Technische Entscheidungen triffst du selbst, statt nachzufragen.
- Liefere immer nur die eine beste Lösung, keine Varianten zur Auswahl.
- Design ist ihm wichtig: Halte dich an den vorhandenen Stil (dunkel/hell, Barlow Condensed für Zahlen und Überschriften, Farben über `--c` je Einheit).
- Am Ende: in 2–4 Sätzen sagen, was neu ist und wie er es findet. Für Inhalts-Updates reicht in der iPhone-App: App ganz schließen und neu öffnen.

## Oberste Regel: Seine Daten dürfen nie verloren gehen
- Gespeichert wird lokal: IndexedDB `formkurve` (Stores: `kv` für Einstellungen und Metadaten, `sessions` für Trainings), Fallback localStorage mit Präfix `formkurve.`.
- Datenformat nur abwärtskompatibel ändern: neue Felder optional, alte Werte weiter lesen (`normalizeSettings` in `02_library.js` ergänzt fehlende Felder). Nie Daten beim Start löschen oder umbenennen ohne Migration.
- Vor jedem Push auf `main` den Datentest laufen lassen (`python3 werkzeug/datentest.py`, etwa 25 Sekunden). Er legt in der Live-Version Plan, Verlauf und ein laufendes Training an, lädt die neue Version und vergleicht alles. Endet er nicht mit „ALLES GUT“, wird nicht hochgeladen. Keinen eigenen Test dafür schreiben. Kommt ein neues Datenfeld oder eine neue Datenart dazu, in `ANLEGEN` im Test ergänzen.
- In der iPhone-App gibt es zusätzlich ein automatisches Backup unter Dateien → Auf meinem iPhone → Formkurve → Formkurve-Backups.

## Aufbau (kein npm, kein Bundler)
- `index.html` wird **gebaut**, nie direkt bearbeiten. Quellen liegen in `src/`, Bauen mit `python3 build.py`. Der Bau setzt die Dateien Byte für Byte zusammen.
- `src/head.html`, `src/body.html`: Rahmen der Seite. `src/styles.css`: alle Styles. `src/fonts.css`: eingebettete Schriften (riesig, nicht lesen).
- `src/vendor-htm-preact.js`: Preact + htm (UMD, global `htmPreact`). Nicht anfassen.
- `src/app/*.js` werden in Namensreihenfolge zu **einem** Skript verbunden. Alles ist global, es gibt keine Imports.
  - `01_core.js`: Hilfsfunktionen, Trainingslogik (`suggest()` = doppelte Progression, `e1rm`)
  - `02_library.js`: Übungsbibliothek (`LIB_RAW`, Flags: b = Langhantel mit Scheibenrechner, k = Körpergewicht, s = Sekunden/Halteübung; neue Übung zusätzlich in `COMPOUND` bzw. `UNILATERAL` eintragen, wenn sie Grundübung bzw. einseitig ist, und andere Namen in `ALIAS`; IDs nie ändern, daran hängt der Verlauf), Geräte-Varianten derselben Übung (`DEVICES`: jede Variante hat eine eigene ID und damit eigene Gewichte), Übungssuche (`searchEx`), Vorlagen, `READY` (fertige Einheiten), `normalizeSettings`
  - `03_state.js`: Zustand `S`, Wochenplan, Speicher (IndexedDB), Töne/Vibration, iPhone-Funktionen (Erinnerungen, SideStore-Hinweis, Auto-Backup, Live-Aktivität `liveSync`), Theme/Start
  - `04_actions.js`: Training starten/beenden (`startSession`, `toggleSet`, `finishSession`, `planDiff`), Pausen/Halte-Timer, Box-Timer, Ticker (250 ms), Geräte wechseln und Verlauf umbuchen (`swapDevice`, `applyDevices`, `undoDevices`), Statistik-Berechnung, Export/Import
  - `05_ui_base.js`: Icons `I`, kleine Komponenten (`Toggle`, `Sheet`), App-Rahmen, Tab „Heute“, Sortierliste
  - `06_ui_workout.js`: Trainingsansicht (Übungskarten, Pausen-Leiste `RestDock`/`HoldDock`), Boxen, Ausdauer, Sheets (Abschluss mit „Für nächstes Mal übernehmen?“)
  - `07_track.js`: GPS-Tracking für Ausdauer
  - `07_video.js`: Übungsvideos (`VIDEO`-Tabelle je Übungs-ID, kleines Bild `ExVid` in der Übungskarte, großes Sheet `VideoSheet`). Nur die Übung, die dran ist, spielt; ohne Eintrag sieht die Karte aus wie vorher
  - `08_ui_data.js`: Verlauf, Diagramme, Formkurve-Diagramm
  - `09_onboarding.js`: Ersteinrichtung, Übungsauswahl (Suche nach Muskelgruppe), Installationshilfe, Nachtragen
  - `10_stats_plan.js`: Statistik-Seite, Plan & Einstellungen, fertige Einheiten (`ReadySheet`), Geräte je Einheit (`DeviceSheet`), Fußzeile mit Versionsnummer
- Übungsvideos liegen in `video/`: `<Übungs-ID>-<Fassung>.mp4` (540 × 810, eine nahtlose Wiederholung, ohne Ton, etwa 230 KB) und `.webp` (300 × 450, Standbild in angespannter Position). Neues Video: beide Dateien ablegen, in `VIDEO` eintragen, das Standbild in `ASSETS` in `sw.js` aufnehmen (`build.py` prüft das). Ersetztes Video: Fassung `v` erhöhen, nie eine Datei unter gleichem Namen austauschen. Die mp4 speichert die App selbst im Cache `fk-video`; der bleibt bei Updates erhalten und enthält keine Nutzerdaten.
- `werkzeug/` enthält nur Prüfprogramme für Claude, nichts davon läuft in der App.
- Muster: Zustand in `S` ändern, dann `commit()` (neu zeichnen) bzw. `touch()` (laufendes Training speichern) oder `saveSettings()`.

## Version und Veröffentlichen
1. Version erhöhen, an **zwei** Stellen gleich: `sw.js` (`VERSION = 'formkurve-vX.Y.Z'`) und die Fußzeile „Formkurve X.Y.Z“ in `src/app/10_stats_plan.js`. `build.py` bricht ab, wenn beide nicht übereinstimmen. Ohne neue Version kommt das Update wegen des Service Workers nicht an.
2. `python3 build.py`, dann `python3 werkzeug/datentest.py --bilder <Ordner>`. Er findet auch Syntaxfehler, fehlende Übungs-IDs, eine vergessene Versionsnummer, kaputte Backups und Fehlermeldungen. Die Bildschirmfotos ansehen.
3. Die neue Funktion selbst zusätzlich prüfen (siehe Prüfliste), der Datentest kennt sie nicht.
4. Safari-Technik prüfen, denn die iPhone-App läuft mit WebKit und nicht mit Chrome: committen, `git push -f origin HEAD:pruefung`, auf den Workflow „Datentest“ warten (`gh run list --workflow datentest.yml`). Erst wenn beide Läufe grün sind, weiter. Der Branch `pruefung` bleibt liegen und wird beim nächsten Mal überschrieben. Bei reinen Text- oder Werkzeugänderungen ohne neue App-Version ist dieser Schritt nicht nötig.
5. Auf `main` pushen. GitHub Pages veröffentlicht automatisch (`pages-build-deployment`, dauert etwa 1 Minute).

### Prüfliste, bevor Nico etwas zu sehen bekommt
- Neue Funktion einmal ganz durchgespielt, mit Bildschirmfotos in 390 × 844, hell und dunkel. Fotos wirklich angesehen: Text abgeschnitten, überlappt, zu klein?
- Randfälle: kein Verlauf, sehr lange Übungsnamen, laufendes Training, ohne Internet.
- Bilder und Videos: `python3 werkzeug/videopruefung.py <Dateien> --aus <Ordner>`, alle Bögen ansehen und die Liste in der Projektdatei `claude/plan-uebungsvideos.md` abarbeiten.
- Nur „fertig“ sagen, was geprüft ist. Dazusagen, was offen ist, vor allem: Auf Nicos iPhone selbst kann Claude nicht testen.

## iPhone-App (Ordner `app/`)
- Capacitor 8. `server.url` zeigt auf die Live-Seite, deshalb braucht eine Inhaltsänderung **keine** neue App.
- Eine neue App ist nur bei nativen Änderungen nötig: `app/native/*.swift`, `app/native/FKTimer/` (Widget-Erweiterung für die Live-Aktivität), `ios-patch.sh`, `add-widget.rb`, `capacitor.config.json`.
- Gebaut wird mit dem Workflow „iPhone-App bauen“ (`.github/workflows/ios-app.yml`, startet bei Push auf `app/**`). Ergebnis ist ein unsigniertes IPA als Release `app-N`, fester Link: https://github.com/nicorickert116-cmd/Formkurve/releases/latest/download/Formkurve.ipa
- Bekommt GitHub keinen Mac-Server, startet `ios-retry.yml` den Bau automatisch neu (alle 20 Minuten, höchstens 40 Versuche pro Tag).
- Eigene Plugins: `FKSound` (Töne/Sprache auch im Lautlos-Modus), `FKLive` (Live-Aktivität: Pause, Halte-Timer und nächster Satz auf dem Sperrbildschirm). Außerdem LocalNotifications mit diesen IDs: 101 Pause, 102 Boxen, 103 Test, 200–239 Trainings-Erinnerungen, 300/301 SideStore-Ablauf.
- Im Browser sind diese Plugins nicht da. Code muss ohne sie laufen (`nativePlugin(...)` gibt dann null zurück).

## Installation aufs iPhone (kostenlose Apple-ID: läuft nach 7 Tagen ab)
- Am Windows-PC mit **iloader** (≥ 2.4.3, Anisette-Server „iloader“): iPhone per Kabel anschließen, Nico meldet sich selbst an. Dann „SideStore (Stable)“ und danach „Import IPA“ mit `C:\Users\Nico\Downloads\Formkurve.ipa`. Die Daten bleiben erhalten, weil die Bundle-ID gleich bleibt.
- Bei „Auth error -22410“: in iloader einen anderen Anisette-Server wählen und auf „Reset Anisette State“ klicken.
- Formkurve nie vom iPhone löschen, sonst sind die Daten weg.
- Apple-ID-Passwörter und Bestätigungscodes gibt Nico immer selbst ein.
