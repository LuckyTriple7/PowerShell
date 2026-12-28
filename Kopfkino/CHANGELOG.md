# Changelog

Alle nennenswerten Änderungen an diesem Projekt werden hier dokumentiert.

## [0.31.1.0] - 2026-12-28
### Tools
- Geändert: **Alles zurücksetzen** in **Gesicht verschönern** ist jetzt rötlich und hebt sich von den fertigen Looks ab. **Natürliche Hautstruktur** ist blau, weil dafür mit FLUX 3 eine eigene LoRA läuft.

## [0.31.0.0] - 2026-12-28
### Tools
- Neu: **Kopfbedeckung** in **Gesicht verschönern**: abnehmen oder aufsetzen, mit Baseballcap, Sonnenhut, Strohhut, Filzhut, Cowboyhut, Schiebermütze, Baskenmütze und Wollmütze.

## [0.30.1.0] - 2026-12-28
### Tools
- Behoben: Beim Vergleich in **Gesicht verschönern** war die Beschriftung des Schiebers missverständlich. **Vorher** und **Nachher** stehen jetzt direkt im Bild.

## [0.30.0.0] - 2026-12-28
### Tools
- Neu: **Natürliche Hautstruktur** in **Gesicht verschönern** gibt zu glatter Haut wieder feine Poren. Mit FLUX 3 nimmt Kopfkino dafür eine eigene LoRA, wenn sie im Ordner `loras` liegt. Der Link steht in der README.

## [0.29.2.0] - 2026-12-28
### Tools
- Neu: **Gesicht verschönern** kennt beim Ausdruck die Stufe **Lächeln, Zähne leicht sichtbar**. Das bisherige „Lächeln mit Zähnen“ heißt jetzt **Breites Lächeln mit Zähnen**.

## [0.29.1.0] - 2026-12-28
### Tools
- Neu: **Gesicht verschönern**, **Größer machen** und **Hintergrund entfernen** zeigen beim Rechnen Fortschritt, Schritte und Restzeit. Bei mehreren Bildern oder Varianten steht dabei, wann alle fertig sind.

## [0.29.0.0] - 2026-12-28
### Tools
- Neu: **Gesicht verschönern** für Selfies und andere Fotos, auch von der Festplatte. Haut, Hautton, Alter in 5-Jahres-Schritten, Lächeln, Gesichtsform, Augen, Zähne, Bart, Brille, Haare, Make-up, Licht und Hintergrund stehen zur Auswahl und lassen sich kombinieren, dazu vier fertige Looks. Geändert wird nur das Gesicht oder das ganze Foto, mit bis zu vier Varianten, wählbarem Modell und einem Schieber für vorher und nachher.
### Installation
- Neu: Für gezielte Änderungen mit Krea 2 lädt `Install.cmd` jetzt auch die LoRA **General Edit V2** (0,9 GB). Dafür `Install.cmd` noch einmal starten.

## [0.28.0.0] - 2026-12-28
### Meine Bilder
- Neu: **Gesicht ausschneiden** im geöffneten Bild. Der Kopf kommt unverändert auf hellgrauen Hintergrund und liegt danach als eigenes Bild in **Meine Bilder**, zum Beispiel als Vorlage für neue Bilder mit demselben Gesicht. Taste **G**.
- Geändert: Sind mehrere Leute auf dem Bild, richtet sich auch **Trainingsbilder für LoRA machen** nach dem größten Kopf.

## [0.27.0.0] - 2026-12-28
### Meine Bilder
- Neu: **Alle exportieren …** im Explorer kopiert alle Bilder mit der Ordnerstruktur in einen Ordner auf der Festplatte, immer unverschlüsselt. Beim nächsten Export in denselben Ordner kommen nur neue und geänderte Bilder dazu.

## [0.26.0.0] - 2026-12-27
### Modelle
- Geändert: **Modelle und LoRAs** ist neu aufgeteilt. Links stehen die Modelle als Liste, rechts die LoRAs, die zum gewählten Modell passen. Beide Seiten haben ein eigenes Suchfeld und scrollen für sich, die LoRAs lassen sich dort auch nach Tags filtern. Angekreuzte stehen beim Öffnen vorn.
- Geändert: LoRAs ohne passendes Modell oder mit unbekannter Basis stehen getrennt unter **Weitere LoRAs**.
### Bilder erstellen
- Neu: Beim Laden steht dabei, welches Modell oder welche LoRA gerade geladen wird.
- Geändert: Der Knopf **Weiter zum Prompt** in **Modelle und LoRAs** heißt jetzt **Schließen**, wie in den anderen Fenstern.

## [0.25.2.0] - 2026-12-27
### Bilder erstellen
- Neu: Bildgröße **Klein (0,5 Megapixel)**. Voreingestellt bleibt **Normal**.

## [0.25.1.0] - 2026-12-27
### Meine Bilder
- Geändert: **Explorer** steht jetzt oben in der Leiste neben **Meine Bilder** und geht auch, wenn **Meine Bilder** zugeklappt ist. Taste **Alt+9**.

## [0.25.0.0] - 2026-12-27
### Meine Bilder
- Neu: **Explorer** mit zwei Spalten, jede mit Ordnerbaum und Bildern. Bilder und ganze Ordner lassen sich mit der Maus verschieben, Ordner anlegen, umbenennen und löschen. **Rückgängig** nimmt Verschieben und Umbenennen zurück.

## [0.24.0.0] - 2026-12-27
### Meine Bilder
- Neu: Tasten für fast alle Knöpfe, im geöffneten Bild und bei angehakten Bildern. Sie stehen in der Hilfe und im Hinweis am Knopf.
- Neu: **In den Papierkorb** auch im geöffneten Bild. **Strg+Z** holt zuletzt Weggelegtes zurück.
- Geändert: **Entf** legt das geöffnete Bild ohne Rückfrage in den Papierkorb von **Meine Bilder** und zeigt das nächste. Löschen geht jetzt mit **Umschalt+Entf**.

## [0.23.0.0] - 2026-12-27
### LoRAs
- Neu: Beim Stift neben einer LoRA lassen sich eigene **Trigger Words** eintragen, beliebig viele, je Zeile eines und getrennt vom Rufnamen. Sie stehen dann beim **i**, in **Charaktere** und in **Szenen** zum Anklicken bereit.
- Geändert: Was Civitai findet, kommt zu den eigenen Trigger Words dazu und ersetzt sie nicht.

## [0.22.0.0] - 2026-12-27
### Bilder erstellen
- Neu: Feld **Trigger Words** in **Charaktere** und **Szenen**. Was dort steht, kommt vor den Prompt. Bekannte Wörter der angekreuzten LoRAs stehen darunter und lassen sich anklicken. **Charaktere** merkt sie sich beim Speichern mit.

## [0.21.1.0] - 2026-12-27
### Bilder erstellen
- Geändert: In **Charaktere** lassen sich auch LoRAs von Personen ankreuzen und mitspeichern. Kopfkino weist darauf hin, dass dann alle Läufe ein ähnliches Gesicht haben.
- Behoben: Steht im Formular ein Foto, das LoRAs sperrt, benutzt **Charaktere** eine dort noch angekreuzte LoRA nicht mehr unbemerkt mit.

## [0.21.0.0] - 2026-12-27
### Bilder erstellen
- Neu: In **Szenen** lässt sich unter **Bild der Figur** direkt ein Bild aus **Meine Bilder** wählen. Die Figur daraus kommt dann in alle angekreuzten Szenen.
- Behoben: Beim Ankreuzen einer LoRA in **Szenen** wurde das Suchfeld geleert.

## [0.20.2.0] - 2026-12-27
### Bilder erstellen
- Neu: Die LoRA-Auswahl in **Charaktere** und **Szenen** lässt sich nach Tags filtern, wie im Formular.

## [0.20.1.0] - 2026-12-27
### Modelle
- Beim Filtern nach Tags genügt jetzt einer der gewählten Tags, bei LoRAs und Modellen. Bisher mussten alle passen.

## [0.20.0.0] - 2026-12-27
### Bilder erstellen
- Neu: LoRAs lassen sich direkt in den Fenstern **Charaktere** und **Szenen** ankreuzen, mit Stärke. In **Szenen** steht jetzt auch das Modell. Beides gilt auch im Formular.
- Gespeicherte Charaktere merken sich die LoRAs mit.

## [0.19.0.0] - 2026-12-27
### Bilder erstellen
- Neu: **Listen-Editor**. Unter **Eigene Liste → Editor öffnen** lassen sich Kleidung, Frisuren, Länder, Szenen und alle anderen Einträge in einem Formular ergänzen, ändern und löschen, ohne die Datei von Hand zu bearbeiten. Bei Kleidung zeigt er, was im Prompt steht.
- Behoben: Eigene Kleidung ohne Oberteil oder mit Angaben nur für ein Geschlecht wurde angenommen, der Prompt war dann unvollständig. Jetzt sagt Kopfkino beim Laden, was fehlt.
- Behoben: Eine eigene Frisur ohne Zusatz konnte bei krausem Haar das Erstellen verhindern.
- Bei jeder Kleidung ohne Schuhe wechselt der Ausschnitt von **Porträt** auf **Ganze Figur**, bisher nur bei Unterwäsche.

## [0.18.0.0] - 2026-12-27
### Bilder erstellen
- Neu: Länder, Merkmale und Szenen stehen in eigenen Dateien. In den Fenstern **Charaktere** und **Szenen** lässt sich unter **Eigene Liste** eine Kopie speichern, mit einem Texteditor ändern und wieder laden. Das Original bleibt unverändert, und bei einem Fehler zeigt Kopfkino die Stelle.

## [0.17.3.0] - 2026-12-27
### Bilder erstellen
- Neu: Gruppe **Nordamerikanisch** in **Charakter erschaffen** mit USA und Kanada. Afroamerikanisch und Indigene Nordamerikas stehen jetzt auch dort. Bei **Latino** sind Chile, Dominikanische Republik, Peru, Puerto Rico und Venezuela dazugekommen.

## [0.17.2.0] - 2026-12-27
### Bilder erstellen
- Neu: 22 weitere europäische Länder in **Charakter erschaffen**, zum Beispiel Rumänien, Portugal, Österreich und Ungarn. Die Länder in Europa sind jetzt alphabetisch sortiert.

## [0.17.1.1] - 2026-12-27
### Technik
- Die Seite spricht ComfyUI jetzt über die neuen Adressen mit `/api` an. Die Warnungen „called without the /api prefix“ im Textfenster fallen damit weg, und Kopfkino läuft auch weiter, wenn ComfyUI die alten Adressen entfernt.

## [0.17.1.0] - 2026-12-27
### Bilder erstellen
- **Genaue Werte** und **Startwert behalten** stehen jetzt direkt unter dem Modell.

## [0.17.0.1] - 2026-12-27
### Modelle
- Behoben: **Von der Modellseite laden** meldete immer, die Seite sei nicht erreichbar. Nach dem Update muss Kopfkino einmal neu gestartet werden.

## [0.17.0.0] - 2026-12-27
### Modelle
- Neu: Empfohlene Werte je Modell. Beim Stift neben **Modell** lassen sich Sampler, Scheduler, Schritte und CFG eintragen oder von der Modellseite bei Civitai und Hugging Face laden. **Übernehmen** setzt sie ins Formular.

## [0.16.1.0] - 2026-12-27
### Bilder erstellen
- Neu: Zwischengrößen. **Bildgröße** geht jetzt von 1 bis 4 Megapixel in halben Schritten, **Größer machen** von 1,5- bis 4-fach.

## [0.16.0.0] - 2026-12-27
### Bilder erstellen
- Neu: **Presets** merken sich jetzt auch Prompt, Szenen und Merkmale zum Abwechseln, dazu den Startwert, wenn er behalten wird. Sie stehen ganz oben und ersetzen **Eigene Vorlage**. Schon gespeicherte Vorlagen sind weiter da.

## [0.15.6.0] - 2026-12-27
### Bilder erstellen
- Neu: Lockenfrisuren in **Charakter erschaffen**, für Frauen lang und kurz, für Männer kurz und mittellang. Die Haarstruktur stellt sich passend dazu ein.

## [0.15.5.0] - 2026-12-27
### Bedienung
- Geändert: **Szenenkatalog** und **Charakter erschaffen** sind jetzt oben in der Leiste, als **Szenen** und **Charaktere**, auch mit Alt+7 und Alt+8.

## [0.15.4.0] - 2026-12-27
### Bilder erstellen
- Neu: Von selbst ausgefüllte Felder in **Charakter erschaffen** stehen in blauer Schrift da.
- Behoben: Nach dem Schließen und Öffnen wusste der Baukasten nicht mehr, was selbst gewählt war, und eine andere Herkunft überschrieb es.

## [0.15.3.0] - 2026-12-27
### Bilder erstellen
- Neu: In **Charakter erschaffen** trägt die Herkunft typische Merkmale ein, zum Beispiel Finnland blonde Haare und blaue Augen. Auch Alter, Frisur und Gesichtsform passen andere Felder an. Selbst Ausgewähltes bleibt stehen.
- Neu: Herkunft **Finnland**.

## [0.15.2.1] - 2026-12-27
### Bilder erstellen
- Behoben: **Zurücksetzen** ließ die gewählte Wildcard-Liste samt Häkchen offen. Sie ist danach zu, die geladenen Dateien bleiben gespeichert.

## [0.15.2.0] - 2026-12-27
### Meine Bilder
- Neu: **Charakter anpassen** öffnet den Baukasten mit allen Merkmalen der Person auf dem Bild, auch den gewürfelten. Die Merkmale stehen jetzt auch bei den Angaben zum Bild. Geht auch bei Bildern, die schon mit dem Baukasten entstanden sind.

## [0.15.1.0] - 2026-12-27
### Bilder erstellen
- Neu: In **Charakter erschaffen** lässt sich das Modell direkt auswählen.
- Neu: Die Auswahl der Merkmale lässt sich unter einem Namen speichern und wieder laden.
- Neu: Kleidung **Unterwäsche**, schlicht wie im Katalog, um den Körperbau zu sehen.

## [0.15.0.2] - 2026-12-27
### Bilder erstellen
- Geändert: Beim Bart in **Charakter erschaffen** heißt „Glatt rasiert“ jetzt „Kein Bart“.

## [0.15.0.1] - 2026-12-27
### Bilder erstellen
- Behoben: Bei **Charakter erschaffen** war die Größe beim Porträt gesperrt. Sie lässt sich jetzt immer auswählen und stellt den Ausschnitt auf „Ganze Figur“.

## [0.15.0.0] - 2026-12-27
### Bilder erstellen
- Neu: **Charakter erschaffen**, ein Baukasten für neue Figuren. Merkmale wie Alter, Herkunft, Frisur und Körperbau auswählen oder würfeln lassen, dazu die Zahl der Läufe. Jeder Lauf ergibt eine andere Person vor neutralem Hintergrund.

## [0.14.1.0] - 2026-12-27
### Bilder erstellen
- Neu: Geladene **Wildcard-Dateien** lassen sich umbenennen. Gespeichert bleiben sie wie bisher dauerhaft.

## [0.14.0.0] - 2026-12-27
### Bilder erstellen
- Neu: **Wildcard-Listen** zeigen ihren Inhalt. Zeilen lassen sich ankreuzen und als Szenen eintragen, jede wird ein eigenes Bild.
- Neu: Nennt eine Zeile oder Szene eine LoRA (`<lora:name:0.8>`), wird sie nur für dieses Bild dazugeschaltet. Ein genanntes Modell wird nur angezeigt. Früher geladene Dateien dafür einmal neu laden.
- Geändert: **Einfügen** heißt jetzt **Zufällig ziehen**. Bei Krea 2 fallen Gewichte wie in `(rost:1.2)` weg.

## [0.13.2.0] - 2026-12-27
### Bilder erstellen
- Behoben: In der Szene **Aus dem Meer zum Handtuch** war die Person manchmal von hinten zu sehen. Sie kommt jetzt auf die Kamera zu.

## [0.13.1.0] - 2026-12-27
### Meine Bilder
- Neu: Ist ein Bild angekreuzt, wählt **Alle** in der Leiste unten alle Bilder aus, die Filter und Ordner gerade zeigen.

## [0.13.0.0] - 2026-12-27
### Meine Bilder
- Neu: **Unterordner**. In einem geöffneten Ordner legt **Neuer Unterordner** weitere an, **Ordner verschieben** steckt einen vorhandenen Ordner in einen anderen. Ein Ordner zeigt auch die Bilder seiner Unterordner.

## [0.12.2.0] - 2026-12-27
### Bilder erstellen
- Neu: Szenen **Wasserski** und **Jetski** im **Szenenkatalog**.
- Geändert: **Surfen**, **Mit Surfbrett** und **Stand-up-Paddling** im **Szenenkatalog** jetzt mit Badeshorts statt Shirt oder Neoprenanzug.

## [0.12.1.0] - 2026-12-27
### Bilder erstellen
- Neu: 13 Szenen im **Szenenkatalog**: Surfen, drei vom Tag am Strand und die Gruppe **Mit Tieren**, zum Beispiel Reiten, Katze und Alpaka.
- Geändert: **Stand-up-Paddling** ist neu geschrieben. Bei **Bergwanderung** und **Fußball im Park** steht die Kamera höher, weil Beine von unten zu dick wirken.

## [0.12.0.0] - 2026-12-27
### Bilder erstellen
- Neu: Der **Szenenkatalog** geht auch ohne Charakter-LoRA. Ist ein selbst erstelltes Bild zum Bearbeiten ausgewählt, kommt die Figur aus diesem Bild. Kopfkino trägt den Text dafür ein und stellt **Ähnlichkeit zum Bild** auf „Stark“.

## [0.11.4.0] - 2026-12-26
### Bilder erstellen
- Geändert: Der **Szenenkatalog** trägt bei **Wer ist zu sehen?** den Rufnamen der LoRA ein statt ihres Anzeigenamens.

## [0.11.3.0] - 2026-12-26
### Bilder erstellen
- Neu: Szene **In der Sauna** im **Szenenkatalog**, mit umgebundenem Handtuch.
- Behoben: In der Szene **Im Pool** trug die Person einen Badeanzug statt einer Badehose. Die anderen schwimmen jetzt, statt Ball zu spielen.

## [0.11.2.0] - 2026-12-26
### Bilder erstellen
- Behoben: Bei Ganzkörper-Szenen aus dem **Szenenkatalog** konnte der Kopf abgeschnitten sein. Die Texte verlangen jetzt Kopf und Füße im Bild, sieben Szenen haben ein höheres Format.

## [0.11.1.0] - 2026-12-26
### Bilder erstellen
- Neu: Der **Szenenkatalog** hat eine Gruppe **In Gesellschaft** mit 12 Szenen, in denen noch andere Leute zu sehen sind, zum Beispiel in der U-Bahn, beim Spieleabend und im Pool.

## [0.11.0.0] - 2026-12-26
### Bilder erstellen
- Neu: **Szenenkatalog** mit 69 fertigen Szenen zum Ankreuzen. Jedes Bild bekommt das passende Format. Eigene Szenen lassen sich hinzufügen, ändern und löschen.
- Neu: Bei **Szenen** kann vor jeder Zeile ein eigenes Bildformat stehen, zum Beispiel `[9:16]`.

## [0.10.3.0] - 2026-12-26
### Tools
- Geändert: Stammen die Bilder aus **Meine Bilder**, landen die Ergebnisse auch dort, im Ordner des Originals und ohne „Speichern unter“. Nur bei Dateien von der Festplatte gibt es einen Download.
- Neu: Ein zugeschnittenes eigenes Bild behält Prompt und Kommentar.

## [0.10.2.0] - 2026-12-26
### Tools
- Neu: Der Knopf **Aus „Meine Bilder“** zeigt die eigenen Bilder mit ihren Ordnern zum Anklicken, auch mehrere auf einmal. Das geht auch bei verschlüsselten Bildern.

## [0.10.1.0] - 2026-12-26
### Trainingsbilder
- Geändert: Die Szene mit dem Joggen spielt auf einem gepflasterten Weg und nennt die Kleidung genau. Vorher kam manchmal ein Sandstrand ohne Fußspuren heraus.

## [0.10.0.0] - 2026-12-26
Kopfkino danach einmal schließen und neu starten.

### Tools
- Neu: **Zuschneiden, verkleinern**, zum Beispiel quadratisch, 9:16 oder mit frei gezogenem Rahmen.
- Neu: **Hintergrund entfernen** für beliebige Bilder, als PNG mit durchsichtigem Hintergrund.
- Neu: **Collage** aus mehreren Bildern, auf Wunsch mit Beschriftung.
- Neu: **Prompt auslesen** aus einer Bilddatei und ins Formular übernehmen, auch aus ComfyUI, Automatic1111 und Civitai.
- Neu: **Größer machen** nimmt mehrere Bilder auf einmal.
- Neu: Der Knopf **Tools** in **Meine Bilder** öffnet ein Bild oder mehrere angehakte in den Werkzeugen.
- Behoben: Wurde ein Bild vergrößert, während ein Auftrag mit einer Vorlage und mehreren Bildern lief, konnte der Auftrag das falsche Bild als Vorlage nehmen.

## [0.9.33.0] - 2026-12-26
### Tools
- Neu: Bilder lassen sich auch in **WebP** umwandeln.
- Geändert: „Bild größer machen“ und „Format umwandeln“ stehen zusammen unter **Tools**. Der Bereich ist zugeklappt und merkt sich, wenn er offen war.

## [0.9.32.0] - 2026-12-26
Kopfkino danach einmal schließen und neu starten.

### Bilder erstellen
- Neu: Die **Warteliste** bleibt erhalten, wenn die Seite neu geladen oder Kopfkino geschlossen wird. Ein Bild, das beim Neuladen gerade entsteht, wird übernommen. Bei verschlüsselten Bildern ist auch die Liste verschlüsselt.
- Neu: Stürzt das Programm ab, geht der laufende Auftrag nicht mehr verloren. **Weitermachen** setzt ihn fort.
- Neu: **Werte vergleichen** macht je Schrittzahl, Rechenverfahren oder Scheduler ein Bild. Ein Knopf unter dem Bild merkt sich den Wert als Standard.
- Geändert: Beim **Bildformat** steht jetzt, was ohne eigene Auswahl herauskommt, zum Beispiel „Automatisch: quadratisch“.
- Neu: **Eigene Vorlagen** speichern Modell, LoRAs, Stil, Bildformat und Werte unter einem Namen.

### Meine Bilder
- Neu: **Vergleichen** zeigt zwei angekreuzte Bilder groß nebeneinander.
- Neu: Der **Doppelpfeil** auf einem Bild zeigt es groß, auch wenn schon andere angekreuzt sind.

## [0.9.31.0] - 2026-12-26
### Einstellungen
- Neu: Ein **„i“** neben Rechenverfahren und Scheduler zeigt eine Tabelle für das gewählte Modell: was gut passt, was länger dauert und was du besser nicht nimmst.
- Geändert: Bildformat, Bildgröße, Anzahl und „Genaue Werte“ stehen jetzt direkt unter dem Modell, die LoRAs ganz am Ende. Dazu passend springt **Alt+3** zum Bildformat und **Alt+4** zu den LoRAs.

## [0.9.30.0] - 2026-12-26
### Einstellungen
- Neu: Der **Würfel** neben dem Startwert würfelt eine neue Zahl. Sie bleibt dann stehen, bis der Haken bei „Startwert behalten“ entfernt wird.

## [0.9.29.0] - 2026-12-26
### Einstellungen
- Neu: Unter **Genaue Werte** steht neben Schritten, CFG, Rechenverfahren und Scheduler ein **Stern**. Er merkt sich den eingestellten Wert als Standard für das gewählte Modell.

## [0.9.28.0] - 2026-12-26
### Trainingsbilder
- Die 5 Nahaufnahmen bei **Körper rundherum** entstehen jetzt nur aus dem Bild mit dem ganzen Körper. Mit dem Gesicht als zweiter Vorlage wurden manche zu einem Porträt.
- Bei den Nahaufnahmen der Beine steht jetzt in der Beschreibung, was die Figur trägt.

## [0.9.27.0] - 2026-12-26
### Ergebnis
- Neu: Bei mehreren Bildern steht ab dem zweiten, wann ungefähr alle fertig sind. Gerechnet wird mit den Zeiten des laufenden Auftrags. Die bisherige Dauer steht jetzt in Minuten und Sekunden.

### LoRA-Training
- Neu: **LoRA umwandeln.cmd** im Installationsordner macht eine Krea-2-LoRA von fal.ai für Kopfkino passend. Datei daraufziehen, Namen eingeben, fertig.
- Neu in der Anleitung: das Training bei fal.ai Schritt für Schritt.

## [0.9.26.0] - 2026-12-26
### Großansicht
- Neu: Die Pfeiltasten **←** und **→** wechseln auch in der Großansicht das Bild, im Ergebnis, in **Meine Bilder** und beim Prüfen der Trainingsbilder. Ist ein Bild in Originalgröße breiter als das Fenster, verschieben sie es stattdessen.

## [0.9.25.0] - 2026-12-26
### Ergebnis
- Neu: Die Pfeiltasten **←** und **→** wechseln zwischen den gerade erstellten Bildern, auch während weitere entstehen. Steht der Cursor in einem Textfeld, bewegen sie wie gewohnt den Cursor.

## [0.9.24.2] - 2026-12-26
### Trainingsbilder
- Beim Ankreuzen der Trainingsbilder steht nur noch die Anzahl, die geschätzte Dauer ist weg.

## [0.9.24.1] - 2026-12-26
### Meine Bilder
- **Papierkorb**, **Bilder hinzufügen**, **Neuer Ordner** und die übrigen Knöpfe daneben haben jetzt eine eigene Farbe und heben sich von den Ordnern ab.

## [0.9.24.0] - 2026-12-26
### Trainingsbilder
- Welche Bilder entstehen, wird jetzt angekreuzt: **Alltag**, **Unterwäsche**, **Körper rundherum** und **Kamera oben und unten**. Darunter stehen die Anzahl und die ungefähre Dauer.
- Neu: **Körper rundherum** mit 12 Bildern, 7 von der ganzen Figur aus allen Richtungen und 5 Nahaufnahmen von Brust und Bauch, Oberkörper, Rücken und Beinen.
- Schlichte Unterwäsche ersetzt die Badekleidung. Die 8 Bilder kommen jetzt dazu, statt einen Teil der 24 zu ersetzen.

## [0.9.23.0] - 2026-12-26
### Meine Bilder
- Neu: Zu jedem PNG-Bild lässt sich ein eigener **Kommentar** eintragen. Er wird im Bild selbst gespeichert, und die Suche findet ihn. Dafür muss Kopfkino nach dem Update einmal neu gestartet werden.

## [0.9.22.1] - 2026-12-26
### Trainingsbilder
- Bei älteren Läufen fragt Kopfkino nur noch ein einziges Mal nach der Vorlage und merkt sie sich dann. Mit **Andere Vorlage wählen** lässt sie sich ändern.

## [0.9.22.0] - 2026-12-26
### Trainingsbilder
- Neu: **Diesen Trainingslauf laden** bringt einen ganzen Lauf auf die Hauptseite zurück, mit Vorlage, Szenen, Modell und allen Bildern.
- Neu: **Durch neues ersetzen** rechnet ein schlechtes Trainingsbild neu. Das neue steht an derselben Stelle, das alte liegt im Papierkorb von „Meine Bilder“. Mehrere lassen sich nacheinander anklicken, wartende sind blass.

## [0.9.21.0] - 2026-12-26
### Trainingsbilder
- Neu: „Meine Bilder“ hat einen Filter **Trainingsbilder**, für alle zusammen oder für einen einzelnen Lauf. Er findet auch Bilder, die vor diesem Update entstanden sind.
- Neu: Ein Lauf lässt sich dort jederzeit wieder öffnen und ändern. Weggelassene Bilder und geänderte Beschreibungen bleiben gespeichert.
- Neu: **Nochmal erstellen** auch im Prüffenster, auf Wunsch mit geänderter Beschreibung.
- Mit ✕ weggelassene Bilder verschwinden nicht mehr, sie werden blass und lassen sich zurückholen.

## [0.9.20.0] - 2026-12-26
### Bild erstellen
- Neu: Knopf **Nochmal erstellen** unter jedem fertigen Bild. Es entsteht ein weiteres mit demselben Text und denselben Einstellungen. Das erste bleibt erhalten, das neue steht direkt daneben.

## [0.9.19.0] - 2026-12-26
### Trainingsbilder
- Neu: **Bild mit dem ganzen Körper** als zweite Vorlage. Das Gesicht kommt vom Porträt, der Körper vom zweiten Bild.
- Behoben: Pfeiltasten und Entf wirkten auf das Bild dahinter, während ein weiteres Fenster offen war.

## [0.9.18.0] - 2026-12-26
### Trainingsbilder
- Neu: Auf Wunsch entstehen 4 Bilder mehr, 2 von leicht oben und 2 von leicht unten. Die LoRA lernt das Gesicht dann auch aus diesen Blickwinkeln.

## [0.9.17.1] - 2026-12-26
### Meine Bilder
- Der Startordner ist jetzt an der blauen Farbe zu erkennen statt am Wort „Start“.

## [0.9.17.0] - 2026-12-26
### Kopfkino schließen
- Neu: Beim Schließen mit dem X fragt der Browser nach, damit es nicht aus Versehen passiert.
- Neu: Danach beendet sich das Programm samt dunklem Textfenster von selbst. Ein Bild, das gerade entsteht, wird vorher noch fertig.
- Beides lässt sich im **Zahnrad** unter **Kopfkino schließen** abschalten. Dafür muss Kopfkino nach dem Update einmal neu gestartet werden.

## [0.9.16.0] - 2026-12-26
### Meine Bilder
- Neu: **Unpassende LoRA entfernen**. Nennt ein Bild eine LoRA, die für ein anderes Modell gemacht ist, steht das jetzt dabei, und ein Knopf nimmt den Eintrag aus der Bilddatei. Das Bild selbst bleibt gleich. Dafür muss Kopfkino nach dem Update einmal neu gestartet werden.

## [0.9.15.2] - 2026-12-26
### Modelle und LoRAs
- Die Übersicht zeigt bei einer LoRA kein Bild mehr, das mit einem unpassenden Modell entstanden ist. Dort hatte die LoRA keine Wirkung.

## [0.9.15.1] - 2026-12-26
### Modelle und LoRAs
- Der Knopf **Fertig** in der Übersicht heißt jetzt **Weiter zum Prompt** und springt direkt ins Prompt-Feld.

## [0.9.15.0] - 2026-12-26
### Modelle und LoRAs
- Neu: Modelle und LoRAs lassen sich in der Übersicht löschen. Der Mülleimer legt die Datei in den Papierkorb von Windows. Dafür muss Kopfkino nach dem Update einmal neu gestartet werden.
- LoRAs, für die kein Modell installiert ist, stehen jetzt zusammen unter **Modell fehlt**. Auf der Karte steht, wofür sie gemacht sind.

## [0.9.14.0] - 2026-12-26
### Modelle und LoRAs
- Neu: **Modelle und LoRAs ansehen**, neben der Modellauswahl. Die Übersicht zeigt alle Modelle, auch umgebaute, und darunter die passenden LoRAs mit einem deiner Bilder.
- Ein Klick auf ein Bild wählt Modell oder LoRA aus. Der Stift ändert Name, Tags und Quelle, jetzt bei jedem Modell und nicht nur beim gewählten.
- **Genaue Basis suchen** fragt bei Civitai, ob eine SDXL-Datei für Pony, Illustrious oder NoobAI gemacht ist. Dafür muss Kopfkino nach dem Update einmal neu gestartet werden.
### Meine Bilder
- Neu: Ein Doppelklick auf einen Ordner legt ihn als Start fest. **Meine Bilder** öffnet sich dann immer mit dieser Ansicht. Ein Doppelklick auf **Alle** stellt es zurück.

## [0.9.13.0] - 2026-12-26
### Aussehen
- **Szenen** und **Zufällig abwechseln** sind jetzt zugeklappt, damit Stil und Modell ohne Scrollen zu sehen sind. Ist etwas eingetragen, steht das in der Überschrift. Kopfkino merkt sich, ob sie offen waren.
- **In den Papierkorb** unter dem fertigen Bild ist im hellen Design wieder gut zu erkennen.
- **Wildcard-Datei laden** steht jetzt vor **Datei löschen**.

## [0.9.12.1] - 2026-12-26
### Tags
- Tags von LoRAs und Modellen stehen jetzt immer in Großbuchstaben, egal wie sie eingegeben wurden.

## [0.9.12.0] - 2026-12-26
### Zufällig abwechseln
- Neu: **Wildcard-Datei laden**. Wortlisten von Civitai und eigene Listen (`.txt` oder `.zip`) lassen sich laden, auswählen und einfügen. Sie bleiben gespeichert.

## [0.9.11.0] - 2026-12-26
### Modelle
- Neu: **Anima Turbo v1.2** für Anime und Zeichnungen, nur aus Text. Die Dateien dafür stehen in der README.
- LoRAs für Anima werden erkannt. Dafür muss Kopfkino nach dem Update einmal neu gestartet werden.

## [0.9.10.0] - 2026-12-26
### Modelle
- Neu: **FLUX.2 Klein 4B**. Es braucht nur 4 Schritte, macht Bilder aus Text und bearbeitet Fotos und Bilder, auch mit zwei Figuren. Die Dateien dafür stehen in der README.
- LoRAs für FLUX.2 Klein 4B werden erkannt. Dafür muss Kopfkino nach dem Update einmal neu gestartet werden.

## [0.9.9.0] - 2026-12-26
### Zwei Figuren in einem Bild
- Im Zahnrad lässt sich ein Tag wählen. Zur Auswahl stehen dann nur noch LoRAs mit diesem Tag.

## [0.9.8.0] - 2026-12-26
### Zwei Figuren in einem Bild
- Neu unter den LoRAs: zwei Figuren wählen, im Prompt schreiben, was beide tun, und das Bild erstellen. Kopfkino macht von jeder Figur ein Einzelbild und setzt beide zusammen, damit nicht zweimal dieselbe Person zu sehen ist. Prompt und Modell sind frei wählbar.
- Die Einzelbilder liegen in **Meine Bilder** und werden wiederverwendet.

## [0.9.7.0] - 2026-12-26
### LoRAs
- Neben LoRAs mit bekannten Trigger Words steht jetzt ein **i**. Es zeigt die Wörter an, ein Klick darauf setzt sie in den Prompt.
- **Trigger Words suchen** fragt für alle LoRAs einmal bei Civitai nach, **Quelle suchen** für eine einzelne. Eindeutige Wörter liest Kopfkino direkt aus der Datei.
- Nach dem Update muss Kopfkino einmal neu gestartet werden.

## [0.9.6.0] - 2026-12-26
### LoRAs
- Neues Feld **Rufname** (Trigger-Wort) beim Stift neben jeder LoRA. Im Prompt genügt dann der Name aus der Liste, Kopfkino setzt beim Erstellen den Rufnamen dafür ein, wenn die LoRA angekreuzt ist.
- Bei den Trainingsbildern heißt **Kennwort** jetzt ebenfalls **Rufname**.

## [0.9.5.0] - 2026-12-26
### Trainingsbilder für eine eigene LoRA
- Bilder in Badekleidung gibt es jetzt auch für weibliche Figuren. Mit der neuen Auswahl **Figur** (erwachsener Mann oder erwachsene Frau) trägt Kopfkino Badeshorts oder einen Badeanzug ein. Bisher standen Mann und Badeshorts fest im Prompt.

## [0.9.4.2] - 2026-12-25
### Trainingsbilder für eine eigene LoRA
- Ein Tattoo auf dem Körper der Vorlage konnte im Gesicht landen. Der Prompt verlangt jetzt ein unverändertes Gesicht, und Kopfkino rät, Tattoos vorher zu entfernen.

## [0.9.4.1] - 2026-12-25
### Mehrere Bilder erstellen
- Behoben: Nach einem Klick auf ein fertiges Bild blieb die Vorschau der folgenden Bilder aus. Beim nächsten Bild erscheint sie jetzt wieder, mit **Zurück zur Vorschau** auch sofort.

## [0.9.4.0] - 2026-12-25
### Trainingsbilder für eine eigene LoRA
- Behoben: Mit einem Bild der ganzen Figur als Vorlage hatten viele Trainingsbilder dieselbe Haltung. Kopfkino empfiehlt dafür jetzt immer ein Porträt. Ohne Porträt stellt es die Ähnlichkeit auf **Normal**, damit sich die Haltung ändern kann.
- Der Prompt verlangt Haltung, Blickrichtung und Ausschnitt ausdrücklich.

## [0.9.3.3] - 2026-12-25
### Trainingsbilder für eine eigene LoRA
- Die Vorgaben unterscheiden sich stärker: Bei Oberkörper und ganzer Figur ist jetzt immer eine Blickrichtung vorgegeben, und die Bilder in Badeshorts haben alle eine andere Haltung und Umgebung.

## [0.9.3.2] - 2026-12-25
### Trainingsbilder für eine eigene LoRA
- Zwei der 8 Bilder in Badeshorts sahen fast gleich aus. Eins davon zeigt jetzt eine andere Haltung an einem See.

## [0.9.3.1] - 2026-12-25
### Trainingsbilder für eine eigene LoRA
- Behoben: Bei **Nur die 8 in Badeshorts** empfahl Kopfkino trotzdem, zuerst ein Porträt zu machen.

## [0.9.3.0] - 2026-12-25
### Trainingsbilder für eine eigene LoRA
- Neue Auswahl **Kleidung**: Auf Wunsch zeigen 8 der 24 Bilder einen erwachsenen Mann nur in Badeshorts, damit die LoRA auch den Körper lernt. Die 8 gibt es auch einzeln, als Ergänzung zu fertigen Trainingsbildern.

## [0.9.2.0] - 2026-12-25
### Meine Bilder
- Neuer Knopf **Bilder hinzufügen**: Bilder von der Festplatte in „Meine Bilder“ kopieren, auch mehrere auf einmal. Der gespeicherte Prompt bleibt erhalten. Ist die Verschlüsselung an, wird die Kopie verschlüsselt.

Dafür Kopfkino einmal neu starten.

## [0.9.1.0] - 2026-12-25
### Trainingsbilder für eine eigene LoRA
- Vor dem Eintragen fragt Kopfkino nach dem **Körperbau** der Figur, zum Beispiel Sportlich, Schlank, Kräftig oder Mit Bauch.
- Ist das Gesicht auf dem Bild klein, empfiehlt Kopfkino **Zuerst ein Porträt machen**. Als Vorlage dient dann nur der Ausschnitt mit Kopf und Schultern. Vorher wurden Augen und Gesicht oft unscharf.

## [0.9.0.0] - 2026-12-25
### Trainingsbilder für eine eigene LoRA
- „Meine Bilder“, geöffnetes Bild: Neuer Knopf **Trainingsbilder für LoRA machen**. Aus einem Bild einer erfundenen Figur entstehen 24 verschiedene Bilder, quadratisch und mit passenden Beschreibungen. Geht nur mit Bildern, die hier aus Text entstanden sind.
- **Prüfen und als Trainingsbilder speichern** erscheint danach unter den Bildern. Misslungene lassen sich mit ✕ weglassen, ein Klick zeigt ein Bild groß.
- Zu jedem Trainingsordner gibt es zusätzlich eine ZIP-Datei zum Hochladen bei einem Trainingsdienst.

Dafür Kopfkino einmal neu starten.

## [0.8.0.1] - 2026-12-25
### Meine Bilder
- Die Leiste mit den Knöpfen für angehakte Bilder bleibt in einer Reihe. Wird es eng, werden Knöpfe und Schrift kleiner.

## [0.8.0.0] - 2026-12-25
### Einstellungen
- Neues **Zahnrad** oben rechts: Bilderordner, Modellordner, SkySend und Zweig lassen sich in der Seite ändern, mit Knopf zum Neustarten. Gespeichert wird weiter in `kopfkino.ini`.

### Bilder verschlüsseln (optional, ausgeschaltet)
- Neue Bilder werden auf Wunsch verschlüsselt gespeichert. Öffnen kann sie nur Kopfkino, mit demselben Windows-Konto am selben PC.
- Vorhandene Bilder lassen sich nachträglich verschlüsseln und wieder entschlüsseln, mit Fortschrittsanzeige und Abbrechen.
- Ein Wiederherstellungsschlüssel öffnet die Bilder nach einem Wechsel des PCs oder aus einem Backup.
- Es wird nichts zusätzlich heruntergeladen, verschlüsselt wird mit Windows (AES-256).

### Meine Bilder
- Neuer Knopf **Kopieren nach …** legt ein geöffnetes oder mehrere angehakte Bilder unverschlüsselt in einen Ordner deiner Wahl.

### Passwort beim Start (optional, ausgeschaltet)
- Kopfkino fragt nach jedem Start danach. Bei vergessenem Passwort hilft der Wiederherstellungsschlüssel.

Nach der Aktualisierung das schwarze Fenster schließen und Kopfkino neu starten.

## [0.7.27.0] - 2026-12-25
### JPG und PNG umwandeln
- Die ausgewählten Bilder werden angezeigt und lassen sich einzeln mit **✕** entfernen.

## [0.7.26.0] - 2026-12-25
### Bild größer machen
- Das ausgewählte Bild wird angezeigt und lässt sich mit **✕** entfernen.

## [0.7.25.0] - 2026-12-25
### Ausgewählte Bilder entfernen
- Jedes ausgewählte Bild im Formular hat ein **✕** zum Entfernen, auch die Vorlage für die Körperhaltung. Text und Einstellungen bleiben stehen.
- Wird bei zwei Bildern das erste entfernt, rückt das zweite nach.

## [0.7.24.0] - 2026-12-25
### Zwei Figuren in ein Bild
- „Meine Bilder“: Zwei Bilder anhaken und mit **Beide als Vorlage nehmen** ins Formular holen. Das zuerst angehakte ist Bild 1.

## [0.7.23.1] - 2026-12-25
### Zwei Figuren in ein Bild
- Die beiden ausgewählten Bilder stehen nebeneinander statt untereinander.

## [0.7.23.0] - 2026-12-25
### Zwei Figuren in ein Bild
- Neues Feld **Zweites Bild** unter „Foto oder Bild bearbeiten“: Zwei Figuren kommen zusammen in eine neue Szene. Das geht mit Krea 2, FLUX 3 und Qwen Image 2.1.
- „Meine Bilder“: Neuer Knopf **Als zweites Bild nehmen**, sobald im Formular ein erstes Bild ausgewählt ist.
- Beide Bilder müssen in Kopfkino aus Text entstanden sein. Mit Fotos geht es nicht.

## [0.7.22.0] - 2026-12-25
### Aufteilung der Seite
- Die Linie zwischen Einstellungen und Bild lässt sich mit der Maus ziehen, auch mit den Pfeiltasten. Doppelklick stellt die normale Breite wieder her. Die Breite bleibt gespeichert.

## [0.7.21.0] - 2026-12-25
### Zufällig abwechseln
- Merkmale wie Haare, Kleidung oder Ort anklicken: Jede Variante bekommt eine andere Möglichkeit aus der Liste. Sonderzeichen sind nicht nötig.
### Körperhaltung übernehmen
- Krea 2 kann die Haltung aus einem Vorlagenbild nachstellen. Gesicht und Kleidung der Vorlage werden nicht übernommen.
- „Meine Bilder“: Neuer Knopf **Haltung übernehmen**.
- Die nötigen Modelle lädt der Installer mit `-Extras`. Wer schon installiert hat, startet `Install.cmd` noch einmal.

## [0.7.20.0] - 2026-12-25
### Installer
- Neue Installationen bekommen ComfyUI 0.50.0. Ein vorhandenes ComfyUI bleibt unverändert.

## [0.7.19.0] - 2026-12-25
### Freigestellte Bilder ändern
- **Bereich ändern** geht jetzt auch bei freigestellten Bildern. Modell, LoRAs und Werte kommen vom Original, das dafür noch in „Meine Bilder“ liegen muss.
### Umwandeln
- Sind nur JPGs ausgewählt, stellt sich das Ziel von selbst auf PNG und umgekehrt. Das eigene Format ist dann nicht wählbar.

## [0.7.18.1] - 2026-12-25
### Behoben
- „Bild größer machen“: Das Feld **Verfahren** steht jetzt in einer Reihe mit den anderen.

## [0.7.18.0] - 2026-12-25
### Fotos schärfen und Stellen suchen
- „Bild größer machen“: Neues Verfahren **Gründlich** mit SeedVR2, auch für alte und unscharfe Fotos. Über etwa 4,5 Megapixel übernimmt Real-ESRGAN den Rest, damit der Grafikspeicher reicht.
- „Bild größer machen“: Neue Größe **Gleich groß, nur schärfer**.
- „Bereich ändern“: Statt zu malen lässt sich ein Wort wie „Jacke“ eingeben, **Markieren** sucht die Stelle mit SAM 3.1.
- Der Installer bietet beide Modelle zusammen an (5,3 GB, `-Extras`). Wer schon installiert hat, startet `Install.cmd` noch einmal.

## [0.7.17.0] - 2026-12-25
### Person freistellen
- „Meine Bilder“: Im geöffneten Bild schneidet **Person freistellen** die Person aus und setzt sie auf hellgrauen Hintergrund. Nichts wird neu gemalt.
- Der Installer lädt dafür BiRefNet (0,4 GB). Wer schon installiert hat, startet `Install.cmd` noch einmal.

## [0.7.16.0] - 2026-12-25
### Nach neuer Version suchen
- Die Hilfe zeigt jetzt auch die Version von ComfyUI. **Nach neuer Version suchen** fragt auf Klick bei GitHub nach neuen Versionen von Kopfkino und ComfyUI.
- Neuer Eintrag `Branch` in `kopfkino.ini`: `main` (stabil) oder `dev` (das Neueste). Danach richten sich die Suche, der Download und die Links in der Hilfe.

## [0.7.15.0] - 2026-12-25
### Stil ändern ohne Text
- Sind ein Bild und ein Stil ausgewählt, muss im Textfeld nichts mehr stehen. Alles außer dem Stil soll dann gleich bleiben.

## [0.7.14.0] - 2026-12-25
### Stil auswählen
- Neue Auswahl **Stil** mit elf Stilen, zum Beispiel Schwarz-Weiß-Foto, Ölgemälde, Aquarell oder Anime. Sie gilt auch für mehrere Szenen und beim Bearbeiten eines Bildes.

## [0.7.13.0] - 2026-12-25
### Foto auffrischen
- Ist ein Foto ausgewählt, trägt **Foto auffrischen** einen fertigen Text für alte oder unscharfe Fotos ein und stellt die Ähnlichkeit auf „Stark“.

## [0.7.12.0] - 2026-12-25
### Vergrößertes Bild gleich weglegen
- **In den Papierkorb** gibt es jetzt auch bei „Bild größer machen“. Das Original bleibt erhalten.

## [0.7.11.0] - 2026-12-25
### Neues Bild gleich weglegen
- Unter einem fertigen Bild legt **In den Papierkorb** es sofort weg. Zurückholen und endgültig löschen geht wie bisher unter „Meine Bilder“.

## [0.7.10.0] - 2026-12-25
### Sprung zum Bildformat
- Oben in der Leiste und mit **Alt+4** geht es direkt zum Bildformat. „Größer machen“ liegt jetzt auf **Alt+5**, „Meine Bilder“ auf **Alt+6**.

## [0.7.9.0] - 2026-12-25
### Megapixel im geöffneten Bild
- „Meine Bilder“: Neben Breite und Höhe steht jetzt auch die Größe in Megapixeln (MP).

## [0.7.8.0] - 2026-12-25
### Anderes Format beim Bearbeiten
- Beim Bearbeiten eines Bildes lässt sich mit Krea 2 und FLUX ein neues **Bildformat** wählen. Ohne Auswahl bleibt das Format wie bisher.
### Neustart nach einem Absturz
- Stürzt ComfyUI ab, weil der Speicher der Grafikkarte voll ist, startet Kopfkino von selbst neu und die Seite meldet es. Bisher wartete sie endlos auf das Bild.

## [0.7.7.0] - 2026-12-25
### Vorschau
- **Vorschau** neben „Bild erstellen“ macht ein kleines Probebild mit den aktuellen Einstellungen. Bei mehreren Szenen, Varianten oder Stärken entsteht nur ein Bild. Es landet nicht in „Meine Bilder“.

## [0.7.6.0] - 2026-12-25
### Bilder groß ansehen ohne neuen Tab
- Ein Klick auf ein Bild zeigt es groß in der Seite selbst, ein weiterer Klick in voller Auflösung an der angeklickten Stelle. Mit Strg+Klick öffnet sich weiter ein neuer Tab.
- „Meine Bilder“: Nach dem Verschieben in einen Ordner steht im geöffneten Bild, dass es gespeichert ist. Der Knopf „Einstellungen übernehmen“ heißt jetzt **Einstellungen ins Formular übernehmen**.

## [0.7.5.0] - 2026-12-25
### Schneller Papierkorb
- „Meine Bilder“: Der Mülleimer auf einem Bild blendet es jetzt sofort aus, statt nach dem Löschen zu fragen. Die Datei bleibt liegen.
- Unter „Papierkorb“ lassen sich Bilder wiederherstellen oder wirklich löschen.

## [0.7.4.0] - 2026-12-25
### Direkt vergrößern
- „Meine Bilder“: Im geöffneten Bild starten **2× größer machen** und **4× größer machen** das Vergrößern sofort.

## [0.7.3.0] - 2026-12-25
### JPG und PNG umwandeln
- Neuer Bereich „JPG und PNG umwandeln“ für beliebige Bilder, auch mehrere auf einmal.
- „Meine Bilder“: **Als JPG speichern** für ein oder mehrere Bilder. Prompt, Modell und LoRAs stehen nicht in der neuen Datei.

## [0.7.2.0] - 2026-12-25
### Ordner in „Meine Bilder“
- Bilder lassen sich in eigene Ordner legen, einzeln oder mehrere auf einmal. Ordner lassen sich umbenennen und löschen, die Bilder bleiben dabei erhalten.
- Die Dateien selbst werden nicht verschoben.

## [0.7.1.0] - 2026-12-25
### Link und Passwort zusammen kopieren
- Nach dem Teilen kopiert **Beides kopieren** Link und Passwort in einem Schritt.

## [0.7.0.0] - 2026-12-25
### Bilder per Link teilen (optional)
- Mit einem eigenen SkySend-Server erstellt **Link erstellen** in „Meine Bilder“ einen verschlüsselten Link mit Passwort, Ablaufzeit und Zahl der Downloads.
- Prompt, Modell und LoRAs werden vorher aus den Kopien entfernt, auf Wunsch bleiben sie drin.
- Neuer Eintrag `SkySend` in `kopfkino.ini`. Leer heißt aus, dann sind die Knöpfe nicht zu sehen.

## [0.6.13.2] - 2026-12-25
### Beschriftung
- „optional“ steht jetzt auch beim negativen Prompt.

## [0.6.13.1] - 2026-12-25
### Beschriftung
- Felder, die leer bleiben dürfen, heißen jetzt „(optional)“ statt „(freiwillig)“.

## [0.6.13.0] - 2026-12-25
### Bild direkt bearbeiten
- „Meine Bilder“: Im geöffneten Bild übernimmt **Bild bearbeiten** das Bild gleich als Vorlage ins Formular.
- Das Feld heißt jetzt „Foto oder Bild bearbeiten“, weil es auch für Landschaften und Gegenstände gedacht ist.
- In schmalen Fenstern sind im geöffneten Bild wieder alle Knöpfe zu sehen.

## [0.6.12.0] - 2026-12-25
### Bearbeitete eigene Bilder bleiben frei
- Ein Bild aus Text, das in Kopfkino bearbeitet wurde, lässt sich weiter mit LoRAs, Rebalance und umgebauten Modellen bearbeiten. Das gilt auch nach „Bereich ändern“.
- Ganz bearbeitete Bilder aus älteren Versionen bleiben gesperrt, weil in ihnen die Herkunft fehlt.
- Fotos und daraus bearbeitete Bilder bleiben gesperrt.

## [0.6.11.1] - 2026-12-25
### Hilfe beginnt oben
- In kleinen Fenstern öffnet die Hilfe am Anfang statt am Ende.

## [0.6.11.0] - 2026-12-25
### Hilfe auf der Seite
- Das Fragezeichen oben rechts zeigt Version, Tastenkürzel, Tipps und Links zur Anleitung.

## [0.6.10.0] - 2026-12-25
### Taste zum Zurücksetzen
- Alt+R wirkt wie der Knopf „Zurücksetzen“.

## [0.6.9.0] - 2026-12-24
### Schnell springen
- Die Leiste oben bleibt stehen und springt zu Prompt, Modell, LoRAs, „Bild größer machen“ und „Meine Bilder“.
- Tastenkürzel: Alt+1 bis Alt+5 für dieselben Ziele, Strg+Enter erstellt das Bild.

## [0.6.8.0] - 2026-12-24
### Zeigen, was übernommen wurde
- Ein i-Symbol neben „Einstellungen aus dem Prompt übernommen“ öffnet eine Liste aller übernommenen Werte.
- LoRAs aus Metadaten der Form „Lora_0 Model name: …, Lora_0 Strength model: …“ werden übernommen.
- Auch die Schreibweise „sampler_name“ wird gelesen.

## [0.6.7.0] - 2026-12-24
### Breite und Höhe aus dem Prompt
- Auch „width: 1344, height: 768“ und „Resolution: 1344x768“ werden übernommen, ebenso Metadaten in der Form {"width": 1344}.
- Eine einzelne eingefügte Angabe ändert nur diesen Wert. LoRAs, Startwert und Sampler bleiben, wie sie waren.

## [0.6.6.0] - 2026-12-24
### Hinweise zu fehlenden LoRAs
- Die Auswahlfelder ragen nicht mehr aus dem Kasten, jede fehlende LoRA steht nur einmal da und die Erklärung kommt nur einmal.

## [0.6.5.0] - 2026-12-24
### Feinere Pfeile
- Die Pfeile bei LoRA-Stärke, CFG und Rebalance gehen in Zehntelschritten. Eingetippte Werte wie 0,65 bleiben möglich.

## [0.6.4.0] - 2026-12-24
### Modelle nach Tags filtern
- Die Liste zeigt nur noch Modelle mit den gewählten Tags. Passt das gewählte Modell nicht, wird das erste passende ausgewählt.

## [0.6.3.0] - 2026-12-24
### Modelle und LoRAs alphabetisch
- Beide Listen sind nach dem angezeigten Namen sortiert, auch nach dem Vergeben eigener Namen.

## [0.6.2.0] - 2026-12-24
### Eingefügte Prompts vollständiger übernehmen
- Sampler und andere Werte aus dem Prompt bleiben erhalten, wenn danach das Modell von Hand gewählt oder ein Foto ausgewählt wird.
- Direkt von einer Webseite kopierte Angaben werden erkannt: Bezeichnung und Wert in getrennten Zeilen, aneinandergeklebt oder nur durch Leerzeichen getrennt.
- Der negative Prompt wird auch ohne weitere Werte erkannt.
- Aus der Civitai-Liste („Civitai resources“) werden Modell und LoRAs mit Stärke gelesen.

## [0.6.1.0] - 2026-12-24
### Weniger Platz für unpassende LoRAs
- LoRAs, die nicht zum Modell passen, stehen in einer eingeklappten Liste mit Anzahl.
- Die Filter in „Meine Bilder“ stehen wieder auf einer Linie.

## [0.6.0.0] - 2026-12-24
### Chroma1-HD
- Neues Modell Chroma1-HD für Bilder aus Text, mit negativem Prompt und passenden LoRAs. Der Installer lädt es auf Wunsch (`-Chroma`).

## [0.5.2.0] - 2026-12-24
### Prüfsumme anzeigen
- „Quelle suchen“ zeigt die Prüfsumme (SHA256) der Datei an und speichert sie, auch wenn Civitai nichts findet.

## [0.5.1.0] - 2026-12-24
### Quellseite öffnen
- „Quellseite öffnen“ direkt im Fenster für Name, Tags und Link. Eine gefundene Seite lässt sich ansehen, bevor sie einen vorhandenen Link ersetzt.

## [0.5.0.0] - 2026-12-24
### Quelle suchen
- Neuer Knopf beim Link zur Quelle von Modellen und LoRAs: findet über die Prüfsumme der Datei die passende Seite bei Civitai und speichert den Link. Gesucht wird nur auf Klick.

## [0.4.1.0] - 2026-12-24
### Abstürze werden erkannt
- Wird das Programm während eines Auftrags beendet und neu gestartet, meldet Kopfkino den verlorenen Auftrag, statt endlos zu warten. Wartende Aufträge bleiben erhalten.
- Hinweis, wenn drei Minuten lang keine Rückmeldung kommt.
- Verständliche Meldung, wenn der Speicher der Grafikkarte nicht reicht.

## [0.4.0.0] - 2026-12-24
### Trainingsbilder für eigene LoRAs
- „Als Trainingsbilder speichern“ in „Meine Bilder“ legt angekreuzte Bilder mit je einer Textdatei in einen eigenen Ordner. Beschreibungen lassen sich vorher anpassen, ein Kennwort kommt auf Wunsch davor.
- Geht nur mit Bildern, die nachweislich ganz aus Text entstanden sind.

## [0.3.1.0] - 2026-12-24
### LoRA-Liste zuklappbar und durchsuchbar, Namen verknüpfen
- Die LoRA-Liste lässt sich zuklappen und zeigt dann, wie viele LoRAs angekreuzt sind. Der Zustand bleibt gespeichert.
- Suchfeld über der LoRA-Liste: findet Name, Dateiname und Tags.
- Heißt ein Modell oder eine LoRA im eingefügten Prompt anders als die Datei, lässt sich der Name einmalig mit ihr verknüpfen.

## [0.3.0.0] - 2026-12-24
### Helle und dunkle Ansicht, INI mit eingetragenen Pfaden
- Umschalter für helle und dunkle Ansicht oben rechts. Die Auswahl bleibt gespeichert.
- `kopfkino.ini` ist immer vorhanden und enthält die benutzten Ordner für Bilder und Modelle.
- „Bereich ändern“: Die angemalte Stelle ist jetzt auch auf dunklen Bildern gut zu sehen. Ein einzelner Klick malt einen Punkt.

## [0.2.0.0] - 2026-12-24
### Eigene Ordner, Temperaturen, App-Fenster
- `kopfkino.ini` legt eigene Ordner für Bilder und Modelle fest. Der Installer nimmt sie auch direkt an (`-Modelle`, `-Bilder`).
- Die Auslastungsanzeige zeigt die Temperatur der Grafikkarte und, falls Windows einen Sensor liefert, die nahe der CPU.
- Kopfkino startet in einem eigenen Fenster ohne Adressleiste und lässt sich im Browser als App installieren.
- Nach einer Aktualisierung zeigt der Browser sofort die neue Seite.

## [0.1.0.0] - 2026-12-24
### Erste Version
- Oberfläche für ComfyUI: Bilder aus Text und Fotos, Szenen, Varianten, LoRAs, Warteschlange, Live-Vorschau, Vergrößern, Bilderübersicht mit Filtern und Favoriten, Ändern einzelner Bereiche.
- Installer für ComfyUI 0.49.0, Krea 2 und wahlweise Z-Image-Turbo und SDXL, mit Prüfsummen und Fortsetzen abgebrochener Downloads.
