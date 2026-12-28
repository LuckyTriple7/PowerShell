# Kopfkino

Aktuelle Version: **0.31.1.0**. Änderungen stehen in [`CHANGELOG.md`](CHANGELOG.md).

Bilder mit KI auf dem eigenen Windows-Rechner erstellen, ohne Konto und ohne Cloud. Kopfkino ist eine einfache deutsche Oberfläche für [ComfyUI](https://github.com/Comfy-Org/ComfyUI). Der Installer richtet alles ein: ComfyUI, die Bildmodelle, die Seite und ein Desktop-Symbol.

## Voraussetzungen

| | |
|---|---|
| Windows | 10 oder 11, 64 Bit |
| Grafikkarte | NVIDIA mit mindestens 8 GB Speicher, Treiber 580 oder neuer |
| Arbeitsspeicher | 32 GB empfohlen |
| Freier Platz | etwa 26 GB, mit allen Modellen etwa 65 GB |
| Internet | nur für die Installation (etwa 16 GB Download) sowie für **Quelle suchen**, **Von der Modellseite laden**, **Trigger Words suchen** und **Nach neuer Version suchen** |

## Installation

1. Eine der beiden ZIP-Dateien laden und entpacken: [**main**](https://github.com/LuckyTriple7/PowerShell/archive/refs/heads/main.zip) ist stabil, [**dev**](https://github.com/LuckyTriple7/PowerShell/archive/refs/heads/dev.zip) hat das Neueste und ist weniger getestet. Fehlt in `main` der Ordner `Kopfkino`, ist er dort noch nicht angekommen, dann `dev` nehmen.
2. Im Ordner `Kopfkino` die Datei **`Install.cmd`** doppelt anklicken. Warnt Windows vor einer unbekannten Datei: **Weitere Informationen → Trotzdem ausführen**.
3. Installationsordner bestätigen und zusätzliche Modelle auswählen. Danach läuft alles von selbst.
4. Kopfkino über das Symbol auf dem Desktop starten.

Administratorrechte sind nicht nötig. Bricht ein Download ab, `Install.cmd` noch einmal starten: Der Installer macht an derselben Stelle weiter. Jede geladene Modelldatei wird mit einer Prüfsumme kontrolliert.

Ohne Rückfragen, zum Beispiel auf Laufwerk D und mit allen Modellen:

```powershell
.\Install.cmd -Target D:\Kopfkino -ZImage -Chroma -SDXL -Extras -Yes
```

### Eigene Ordner für Modelle und Bilder

Sollen Modelle oder Bilder woanders liegen, zum Beispiel auf einer zweiten Festplatte, gibt es zwei Wege.

**Bei der Installation:** Der Installer lädt die Modelle gleich in den gewünschten Ordner und trägt beide Pfade in `kopfkino.ini` ein.

```powershell
.\Install.cmd -Target C:\Kopfkino -Modelle D:\KI\Modelle -Bilder D:\Bilder\Kopfkino
```

**Später:** In Kopfkino auf das **Zahnrad** oben rechts klicken, die Ordner ändern, **Speichern** und **Jetzt neu starten**. Startet Kopfkino nicht, geht es auch von Hand: die Datei `kopfkino.ini` im Installationsordner mit dem Editor öffnen, den Pfad hinter dem `=` ändern und speichern. Die Datei ist immer da, und beide Ordner sind schon eingetragen:

```ini
; Hier landen die fertigen Bilder.
Bilder=C:\Kopfkino\Bilder

; Hier liegen die Modelle.
Modelle=C:\Kopfkino\ComfyUI\models

; Optional: Adresse eines eigenen SkySend-Servers. Leer heißt aus.
SkySend=

; Woher neue Versionen von Kopfkino kommen: main oder dev.
Branch=main

; Neue Bilder verschlüsselt speichern: an oder aus.
Verschlüsselung=aus
```

| Eintrag | Bedeutung | Voreinstellung |
|---|---|---|
| `Bilder` | Ordner für die fertigen Bilder, wird bei Bedarf angelegt | `Bilder` im Installationsordner |
| `Modelle` | Modellordner mit den Unterordnern `background_removal`, `checkpoints`, `diffusion_models`, `loras`, `text_encoders`, `upscale_models`, `vae` und `vae_approx` | `ComfyUI\models` im Installationsordner |
| `SkySend` | optional, siehe [Bilder per Link teilen](#bilder-per-link-teilen-optional) | leer, also aus |
| `Branch` | Zweig auf GitHub, nach dem sich die Suche nach neuen Versionen und die Links in der Hilfe richten: `main` (stabil) oder `dev` (das Neueste) | wie die geladene ZIP-Datei, sonst `main` |
| `Verschlüsselung` | `an` oder `aus`, bitte über das Zahnrad ändern, siehe [Bilder verschlüsseln](#bilder-verschlüsseln-optional) | `aus` |

- Änderungen gelten ab dem nächsten Start: das dunkle Textfenster schließen und Kopfkino neu starten.
- Bei den Ordnern sind vollständige Pfade nötig. Leerzeichen und Umlaute sind erlaubt, Anführungszeichen nicht nötig, Angaben wie `%USERPROFILE%\Pictures\Kopfkino` gehen auch.
- Vorhandene Dateien werden nicht verschoben. „Meine Bilder“ zeigt nur den eingestellten Ordner, ältere Bilder also bei Bedarf selbst dorthin kopieren.
- `ComfyUI\models` wird immer mitbenutzt, Modelle dürfen auf beide Ordner verteilt sein.
- Fehlt die Datei, legt Kopfkino sie beim nächsten Start neu an. Nach dem Verschieben des Installationsordners die Pfade anpassen.
- Eine Aktualisierung lässt `kopfkino.ini` unverändert.

### Modelle

| Modell | Wofür | Download |
|---|---|---|
| Krea 2 Turbo mit Identity Edit und General Edit | immer dabei: Bilder aus Text und aus Fotos | 14 GB |
| Z-Image-Turbo | Bilder aus Text | 10 GB |
| Chroma1-HD | Bilder aus Text, viele Stile, langsamer | 14 GB |
| SDXL 1.0 | älter, dafür gibt es sehr viele LoRAs | 6,5 GB |
| SeedVR2, SAM 3.1 und SDPose | alte und unscharfe Fotos schärfen, Stellen im Bild suchen, Körperhaltung übernehmen | 7,4 GB |

**FLUX 3 Klein** verlangt eine Anmeldung bei Hugging Face, deshalb lädt der Installer es nicht. Für **Natürliche Hautstruktur** in **Gesicht verschönern** gibt es dazu eine [LoRA](https://huggingface.co/yang520333/Flux3-image-klein-natural-facial-skin-texture-lora): `Flux3 image klein Natural facial skin texture_000005000.safetensors` (0,3 GB) in den Ordner `loras` legen. Für sie gilt die Lizenz auf der verlinkten Seite.

**FLUX.2 Klein 4B** (nur 4 Schritte, Bilder aus Text und aus Fotos) lädt der Installer ebenfalls nicht. Es braucht drei Dateien im Modellordner:

- `diffusion_models`: [`flux-2-klein-4b-fp8.safetensors`](https://huggingface.co/black-forest-labs/FLUX.2-klein-4b-fp8) (4 GB)
- `text_encoders`: `qwen_3_4b_fp8_mixed.safetensors`, kommt mit Z-Image-Turbo
- `vae`: [`flux2-vae.safetensors`](https://huggingface.co/Comfy-Org/flux2-dev/tree/main/split_files/vae), in `flux2_vae.safetensors` umbenannt

Die Version „base“ braucht andere Einstellungen und ist nicht vorgesehen.

**Anima Turbo v1.2** (Anime und Zeichnungen, nur aus Text) braucht zwei Dateien von [Hugging Face](https://huggingface.co/circlestone-labs/Anima/tree/main/split_files): `anima-turbo-v1.2.safetensors` in `diffusion_models` und `qwen_3_06b_base.safetensors` in `text_encoders`, zusammen 5,4 GB. Das Modell darf nur nicht-kommerziell genutzt werden. Die Versionen „base“ und „aesthetic“ sind nicht vorgesehen.

## Benutzen

Kopfkino öffnet sich in einem eigenen Fenster ohne Adressleiste (Chrome oder Edge). Das dunkle Textfenster gehört zum Programm. Es muss offen bleiben, solange du Kopfkino benutzt. Schließt du das Kopfkino-Fenster mit dem X, fragt der Browser nach. Danach beendet sich das Programm nach etwa 10 Sekunden von selbst, und auch das Textfenster schließt sich. Ein Bild, das gerade entsteht, wird vorher noch fertig. Beides lässt sich im **Zahnrad** abschalten. Stürzt das Programm ab, weil der Speicher der Grafikkarte voll ist, startet es dort von selbst neu. Das erste Bild dauert länger, weil die Modelle geladen werden.

- **Bild erstellen:** Text eingeben, auf **Bild erstellen** klicken. Während ein Bild entsteht, lassen sich weitere Aufträge einreihen. Sind es mehrere Bilder, wechseln die Pfeiltasten ← und → zwischen ihnen, auch in der Großansicht. Gefällt das Ergebnis nicht, macht **Nochmal erstellen** unter dem Bild ein weiteres mit demselben Text. **In den Papierkorb** legt es weg.
- **Warteliste:** Wartende Aufträge bleiben erhalten, auch wenn du die Seite neu lädst oder Kopfkino schließt. Nach dem Neuladen geht es von selbst weiter, nach einem neuen Start mit **Weitermachen**. Die Liste liegt im Browser auf deinem Rechner. Sind deine Bilder verschlüsselt, ist sie es auch.
- **Vorschau:** Macht ein kleines Probebild, um Prompt, Stil und LoRAs schnell zu prüfen. Es wird nicht gespeichert. Das große Bild ist wegen der anderen Größe anders aufgebaut.
- **Szenenkatalog:** Oben in der Leiste auf **Szenen** klicken. 97 fertige Szenen von Porträt bis Beruf und Reise, auch mit anderen Leuten und mit Tieren, zum Ankreuzen, jede mit passendem Bildformat. Oben stehen Modell und LoRAs, beides gilt auch im Formular, und wer zu sehen ist. Bei einer angekreuzten Charakter-LoRA trägt Kopfkino ihren Rufnamen ein. Ohne LoRA geht es mit einem Bild: bei **Bild der Figur** auf **Aus „Meine Bilder“** klicken und eines wählen, das hier aus Text entstanden ist. Den passenden Satz trägt Kopfkino ein. Fotos gehen dafür nicht, weil darauf eine echte Person sein könnte. Am besten eignet sich ein scharfes Bild mit großem Gesicht. Mit **Eigene Szene** kommen neue dazu, der Stift ändert vorhandene, auch die mitgelieferten. Gute Szenen beschreiben genau: Handlung, Kleidung mit Material, Ort, Objektiv und woher das Licht kommt. Wörter wie „masterpiece“ oder „8k“ bringen bei Krea 2 nichts. Bei Szenen mit mehreren Personen kann eine Charakter-LoRA ihr Gesicht auch den anderen geben. Dann noch ein Bild machen oder die Stärke der LoRA etwas senken. Gespeichert sind sie in `ComfyUI\user\default\scene-catalog.json`.
- **Charakter erschaffen:** Oben in der Leiste auf **Charaktere** klicken. Der Baukasten macht neue Figuren aus Merkmalen: Geschlecht, Alter, Herkunft, Hautton, Körperbau, Größe, Haare, Bart, Augen, Gesicht, Ausdruck, Kleidung und Besonderheiten wie Sommersprossen oder Brille. Was auf **Zufällig** steht, würfelt Kopfkino bei jedem Lauf neu, passend zu Herkunft und Alter. Eine gewählte Herkunft trägt ein, was dort typisch ist: Hautton, Haarfarbe, Haarstruktur und Augen. Ab 60 Jahren werden die Haare grau, ein Afro bringt krauses Haar mit. Von selbst Eingetragenes steht in Blau da. Was du selbst ausgewählt hast, bleibt stehen, und alles lässt sich ändern. Der Hintergrund ist neutral. **Läufe** legt fest, wie viele verschiedene Personen entstehen, höchstens 50. Unter jedem Bild steht, was gewürfelt wurde. Modell und LoRAs stehen oben im Baukasten und gelten auch im Formular. Die Tags über der Auswahl filtern sie. Braucht eine LoRA Trigger Words, gehören sie in das Feld **Trigger Words**: Sie kommen vor den Prompt. Bekannte Wörter der angekreuzten LoRAs stehen darunter, ein Klick setzt sie ein. In **Szenen** gibt es dasselbe Feld. **Speichern** merkt sich alle Merkmale, das Modell, die LoRAs, die Trigger Words und die Läufe unter einem Namen, die letzte Auswahl bleibt auch so stehen. Bei der Kleidung **Unterwäsche** trägt ein Mann eine schlichte Unterhose, eine Frau BH und Unterhose, damit man den Körperbau sieht. Zufällig kommt sie nie vor. Auch die LoRA einer Person lässt sich ankreuzen. Dann kommt das Gesicht von ihr, und alle Läufe sehen sich ähnlich. Die Bildgröße gilt wie im Formular. Die Texte sind für Krea 2 geschrieben. **Diesen Text ins Formular** übernimmt den gezeigten Text zum Ändern. Alle Merkmale stehen im Bild, auch die gewürfelten: In **Meine Bilder** zeigen die Angaben die Zeile **Charakter**, und **Charakter anpassen** öffnet den Baukasten mit genau dieser Person, zum Beispiel für eine andere Frisur. Mit dem Startwert des Bildes wird sie ähnlich, aber nicht genau gleich. Gefällt eine Figur, geht es mit ihrem Porträt weiter: in **Meine Bilder** öffnen, dann **Trainingsbilder für LoRA machen** oder **Bild bearbeiten** mit dem Szenenkatalog.
- **Szenen:** Eine Beschreibung oben, unter **Szenen** (aufklappen) pro Zeile eine Szene. Jede Zeile ergibt ein eigenes Bild. Szenenlisten lassen sich speichern. Mit `[9:16]` am Anfang bekommt eine Zeile ihr eigenes Bildformat.
- **Zufällig abwechseln:** Aufklappen, ein Merkmal wie **Haare** oder **Ort** anklicken und die Liste nach Wunsch ändern, zum Beispiel „Haare: blond, braun, rot“. Jede Variante bekommt aus jeder Zeile eine andere Möglichkeit. Welche es war, steht unter dem Bild.
- **Wildcards:** Unter **Zufällig abwechseln** lädt **Wildcard-Datei laden** fertige Wortlisten, zum Beispiel von Civitai, als `.txt` oder `.zip`. Geladene Dateien bleiben dauerhaft in Kopfkino gespeichert, auch nach einem Neustart. Das Original auf der Festplatte wird danach nicht mehr gebraucht, eine ZIP-Datei muss nicht entpackt werden. **Umbenennen** gibt ihnen einen eigenen Namen. Unter der Auswahl stehen alle Zeilen der gewählten Liste. Fertige Bildbeschreibungen ankreuzen und auf **als Szenen eintragen** klicken: Jede Zeile wird ein eigenes Bild und lässt sich vorher noch ändern. Ganz oben steht dann nur noch, wer zu sehen ist. Bei Wortlisten wie Farben oder Orten gibt **Zufällig ziehen** jedem Bild eine andere Zeile. Nennt eine Zeile eine LoRA (`<lora:name:0.8>`), schaltet Kopfkino sie nur für dieses Bild dazu, wenn sie installiert ist und zum Modell passt. Ein genanntes Modell wird nur angezeigt. Bei Krea 2 fallen Gewichte wie in `(rost:1.2)` weg, das Wort bleibt. Vor Version 0.14 geladene Dateien enthalten keine LoRA-Angaben mehr und müssen dafür neu geladen werden. Listen dürfen Auswahlen wie `{rot|blau}` und andere Listen (`__name__`) enthalten. Dateien im Format `.yaml` gehen nicht.
- **Körperhaltung übernehmen (nur Krea 2):** Ein Vorlagenbild auswählen oder ein Bild in **Meine Bilder** öffnen und auf **Haltung übernehmen** klicken. Kopfkino zeichnet daraus ein Strichmännchen ohne Gesicht, nur das geht an das Bildmodell. Die Person im neuen Bild kommt aus dem Text. Fehlt das Feld, `Install.cmd` noch einmal starten.
- **Stil:** Foto, Schwarz-Weiß, Ölgemälde, Anime und weitere. Die Auswahl hängt eine passende englische Beschreibung an den Prompt an, das Textfeld bleibt unverändert. Mit einem ausgewählten Bild wird dessen Stil geändert, das Textfeld darf dann leer bleiben.
- **Prompt verfeinern und übersetzen:** Ein Sprachmodell auf dem eigenen Rechner schreibt den Text aus oder übersetzt ihn ins Englische.
- **Foto oder Bild bearbeiten:** Datei auswählen oder ein Bild in **Meine Bilder** öffnen und auf **Bild bearbeiten** klicken. Dann beschreiben, was sich ändern soll, zum Beispiel „Setz Bäume auf die Wiese“. Mit Krea 2 und FLUX lässt sich auch ein anderes Bildformat wählen, das Modell ergänzt dann die Ränder. **Foto auffrischen** trägt einen fertigen Text für alte oder unscharfe Fotos ein. Das Modell malt das Foto dabei neu, Gesichter können leicht abweichen.
- **Modelle und LoRAs ansehen:** Der Knopf neben **Modell** öffnet eine Übersicht: links alle Modelle, rechts die LoRAs, die zum gewählten Modell passen. Ein Klick links wählt das Modell, ein Klick rechts kreuzt eine LoRA an oder ab. Das Bild dazu ist dein neuestes Bild damit, ein Favorit geht vor. Beide Seiten haben ein eigenes Suchfeld. Die Suche rechts zeigt darunter auch Treffer bei anderen Modellen, ein Klick darauf wählt das passende Modell mit aus. **Schließen** führt zurück zum Prompt. Der Stift ändert Name, Tags und Quelle, der Mülleimer legt die Datei in den Papierkorb von Windows. LoRAs, für die kein Modell installiert ist, stehen links unten unter **Modell fehlt**. Modelle und LoRAs für Pony, Illustrious und NoobAI bekommen eigene Gruppen, wenn Civitai oder der Dateiname sie verrät.
- **Was passt zu welchem Modell:** Das „i“ neben **Rechenverfahren** und **Scheduler** öffnet eine Tabelle für das gewählte Modell: was gut passt, was länger dauert und was du besser nicht nimmst.
- **Werte vergleichen:** Unter **Genaue Werte** Schritte, Rechenverfahren oder Scheduler wählen. Kopfkino macht je Wert ein Bild, sonst bleibt alles gleich. Den besten Wert übernimmt der Knopf **… als Standard merken** unter dem Bild.
- **Presets:** Ganz oben auf **Speichern** klicken und einen Namen eingeben. Gemerkt werden Prompt, Szenen, Merkmale zum Abwechseln, Modell, LoRAs mit Stärke, Stil, Bildformat, Anzahl und genaue Werte. Der Startwert gehört nur dazu, wenn bei **Startwert behalten** ein Haken ist. Bilder gehören nicht dazu. Ohne den Haken bei **Prompt und Szenen mitspeichern** gilt das Preset für jeden Prompt. Auch aus einem fertigen Bild geht es: in **Meine Bilder** auf **Einstellungen ins Formular übernehmen** klicken und dann speichern.
- **Empfohlene Werte eines Modells:** Neben **Modell** auf den Stift klicken. Unten stehen Sampler, Scheduler und Schritte zum Eintragen, bei manchen Modellen auch CFG. **Von der Modellseite laden** liest sie aus der Beschreibung bei Civitai oder Hugging Face und zeigt die Textstelle dazu. Nicht jede Seite nennt solche Werte. Steht dort ein Bereich wie 20 bis 30 Schritte, nimmt Kopfkino die Mitte. **Übernehmen** setzt die Werte ins Formular.
- **Eigener Standard je Modell:** Unter **Genaue Werte** merkt sich der Stern neben Schritten, CFG, Rechenverfahren und Scheduler den eingestellten Wert für das gewählte Modell. Ab dann beginnt das Modell immer damit. Noch ein Klick stellt die Vorgabe von Kopfkino wieder her.
- **LoRAs:** Dateien in den Unterordner `loras` des Modellordners kopieren und auf **Zurücksetzen** klicken. Name, Tags und Link zur Quelle sind frei wählbar. Braucht eine LoRA einen Rufnamen, lässt er sich beim Stift eintragen: Im Prompt genügt dann ihr Name aus der Liste, Kopfkino setzt dafür den Rufnamen ein. Darunter ist Platz für beliebig viele **Trigger Words**, je Zeile eines. Neben LoRAs mit bekannten Trigger Words steht ein **i**: Es zeigt sie an, ein Klick auf ein Wort setzt es in den Prompt. Kopfkino liest sie aus der Datei, wenn sie dort eindeutig stehen. **Trigger Words suchen** fragt bei Civitai nach, auch dabei wird nur die Prüfsumme übertragen. **Quelle suchen** fragt auf Klick bei Civitai nach der passenden Seite, übertragen wird nur die Prüfsumme der Datei. Sie wird angezeigt und gespeichert, auch wenn Civitai nichts findet. Das geht auch bei Modellen. Verschiedene Stärken lassen sich direkt vergleichen. Die Liste ist durchsuchbar und lässt sich zuklappen.
- **Zwei Figuren in einem Bild:** Unter den LoRAs zwei Figuren wählen und im Prompt ihre Namen verwenden, zum Beispiel „Anna und Ben laufen Hand in Hand durch den Wald“. Zwei LoRAs auf einmal geben sonst oft beiden dasselbe Gesicht. Kopfkino macht deshalb von jeder Figur einmal ein Einzelbild und setzt beide danach ohne LoRA zusammen. Prompt und Modell sind frei wählbar, am ähnlichsten werden die Figuren mit Krea 2. Haben die LoRAs mit Figuren einen eigenen Tag, lässt sich die Auswahl im Zahnrad darauf begrenzen.
- **Fertige Prompts einfügen:** Modell, LoRAs und Werte aus kopierten Prompts werden übernommen. Heißt eine Datei hier anders als im Prompt, lässt sich der Name einmalig verknüpfen.
- **Person freistellen:** Schneidet im geöffneten Bild unter **Meine Bilder** den Vordergrund aus und setzt ihn auf hellgrauen Hintergrund, zum Beispiel als Vorlage für neue Szenen. Gesicht und Pose bleiben dabei genau gleich. Fehlt der Knopf, `Install.cmd` noch einmal starten, dann wird das nötige Modell geladen.
- **Gesicht ausschneiden:** Gefällt dir ein Gesicht, schneidet dieser Knopf im geöffneten Bild unter **Meine Bilder** nur den Kopf mit etwas Hals aus und setzt ihn auf hellgrauen Hintergrund. Er wird nicht neu gemalt, jeder Bildpunkt bleibt wie im Original. Das Ergebnis liegt als eigenes Bild in **Meine Bilder** und lässt sich dort mit **Bild bearbeiten** oder in **Szenen** als **Bild der Figur** für neue Bilder verwenden. Bei mehreren Leuten nimmt Kopfkino den größten Kopf. Je größer das Gesicht im Original, desto besser die Vorlage. Fehlt der Knopf, fehlt eines der Modelle für **Person freistellen** oder zum Suchen in **Bereich ändern**.
- **Tools:** Oben Bilder auswählen, darunter das Werkzeug anklicken. **Aus „Meine Bilder“** zeigt die eigenen Bilder mit ihren Ordnern zum Anklicken, **Dateien auswählen** nimmt Bilder von der Festplatte. Ergebnisse aus eigenen Bildern landen in **Meine Bilder**, im Ordner des Originals. Bei Dateien von der Festplatte landen sie im Ordner „Downloads“, vergrößerte und verschönerte immer in **Meine Bilder**. In **Meine Bilder** geht es auch mit dem Knopf **Tools**, im geöffneten Bild oder mit mehreren angehakten.
- **Größer machen (unter Tools):** Auch mehrere Bilder nacheinander. 1,5- bis 4-fache Größe in halben Schritten, oder gleich groß und nur schärfer. Das Verfahren **Gründlich** (SeedVR2) holt auch aus alten und unscharfen Fotos Einzelheiten heraus und bleibt näher am Original als **Foto auffrischen**. Fehlende Einzelheiten errät es. In **Meine Bilder** geht es direkt aus dem geöffneten Bild.
- **Gesicht verschönern (unter Tools):** Verbessert Selfies und andere Fotos, auch von der Festplatte und mehrere nacheinander. Einen Prompt braucht es nicht, alle Änderungen stehen zur Auswahl und lassen sich kombinieren: Haut glätten oder natürliche Hautstruktur, Unreinheiten, Falten und Augenringe weg, Zähne weißer, Hautton, Alter in 5-Jahres-Schritten, Lächeln, schmaleres Gesicht, Augenfarbe, Bart, Brille, Kopfbedeckung, Haarfarbe, Frisur, Make-up, Licht und Hintergrund. **Fertige Looks** stellen mehrere davon auf einmal ein.
  - **Nur das Gesicht** sucht den größten Kopf, ändert nur diesen Ausschnitt und setzt ihn mit weichem Rand zurück. Der Rest des Fotos bleibt unverändert. **Ganzes Foto** malt alles neu, mit höchstens 2 Megapixeln. Für Licht und Hintergrund ist das nötig.
  - Bis zu vier **Varianten** zum Aussuchen, ein Schieber zeigt vorher und nachher. Das Original bleibt erhalten, die Ergebnisse liegen in **Meine Bilder**.
  - Das **Modell** ist wählbar. Krea 2 nimmt dafür die LoRA **General Edit V2**, die gezielte Änderungen besser umsetzt. Fehlt sie, `Install.cmd` noch einmal starten (0,9 GB). FLUX 3 nimmt für **Natürliche Hautstruktur** eine eigene LoRA, wenn sie installiert ist. LoRAs aus der eigenen Liste und umgebaute Modelle bleiben bei Fotos gesperrt.
  - Je mehr sich auf einmal ändert, desto weniger ähnlich wird die Person. Nur für Fotos von Erwachsenen, die einverstanden sind. „Jünger“ bleibt immer erwachsen.
- **Bild groß ansehen:** Ein Klick auf ein fertiges oder geöffnetes Bild oder auf den Doppelpfeil in **Meine Bilder** zeigt es über die ganze Seite, ein weiterer Klick in voller Auflösung. Esc schließt. Mit Strg+Klick öffnet es sich in einem neuen Tab.
- **Zwei Bilder vergleichen:** In **Meine Bilder** zwei Bilder ankreuzen und auf **Vergleichen** klicken. Sie stehen groß nebeneinander. Ein Klick zeigt beide in voller Auflösung an derselben Stelle.
- **Zuschneiden, verkleinern (unter Tools):** Quadratisch, 9:16 fürs Handy, andere Formate oder ein frei gezogener Rahmen. Den Rahmen mit der Maus oder den Pfeiltasten verschieben. Für E-Mails reicht **Ganzes Bild** mit 1600 Pixeln und JPG.
- **Format umwandeln (unter Tools):** Beliebige Bilder in JPG, PNG oder WebP umwandeln, auch mehrere auf einmal. Zum Weitergeben eigener Bilder geht es direkt mit **Als JPG speichern**, bei angehakten Bildern mit **Als JPG**. Die neuen Dateien landen im Ordner „Downloads“, ohne Prompt und Aufnahmeort.
- **Hintergrund entfernen (unter Tools):** Person oder Gegenstand bleibt, der Rest wird durchsichtig. Heraus kommt ein PNG.
- **Collage (unter Tools):** Setzt mehrere Bilder in ein Raster, auf Wunsch mit Beschriftung. **Unterschiede eintragen** schreibt bei Bildern aus Kopfkino von selbst darunter, worin sie sich unterscheiden, zum Beispiel Sampler oder Schritte.
- **Prompt auslesen (unter Tools):** Zeigt Prompt und Werte aus einer Bilddatei, auch aus ComfyUI, Automatic1111 und Civitai, und übernimmt sie ins Formular. Viele Webseiten und Messenger entfernen den Prompt, dann steht nichts mehr drin.
- **Bilder hinzufügen:** Kopiert PNG-, JPG- und WebP-Dateien von der Festplatte nach **Meine Bilder**, in den gerade geöffneten Ordner. Die Originale bleiben, wo sie sind. Bilder aus Kopfkino behalten Prompt und Einstellungen. Alle anderen gelten als Foto, auch KI-Bilder von anderen Seiten.
- **Kopieren nach …:** Legt ein geöffnetes oder mehrere angehakte Bilder aus **Meine Bilder** in einen Ordner deiner Wahl, immer unverschlüsselt und mit Prompt in der Datei. Vorhandene Dateien werden nicht überschrieben. Direkt auf dem Desktop oder in „Dokumente“ erlaubt der Browser das nicht, in einem Unterordner dort schon.
- **Zwei Figuren in ein Bild (Krea 2, FLUX und Qwen Image 2.1):** In **Meine Bilder** zwei Bilder anhaken und auf **Beide als Vorlage nehmen** klicken, das zuerst angehakte ist Bild 1. Einzeln geht es im geöffneten Bild mit **Bild bearbeiten** und **Als zweites Bild nehmen**. Im Text steht, was beide tun, zum Beispiel „Beide gehen Hand in Hand durch den Wald“. Das geht nur mit Bildern, die hier aus Text entstanden sind, nicht mit Fotos.
- **Meine Bilder:** Filtern nach Modell, LoRA, Datum, Text, Trainingsbildern und Favoriten, senden, löschen (Papierkorb von Windows), Einstellungen ins Formular übernehmen, ganze Bilder bearbeiten und einzelne Bereiche ändern. Ist ein Bild angekreuzt, nimmt **Alle** in der Leiste unten auch die übrigen dazu, die der Filter gerade zeigt.
- **Bereich ändern:** Die Stelle anmalen oder ein Wort eingeben, zum Beispiel „Jacke“, und auf **Markieren** klicken. Danach beschreiben, was dort zu sehen sein soll. Bei freigestellten Bildern muss das Original noch in **Meine Bilder** liegen.
- **Papierkorb in Meine Bilder:** Der Mülleimer auf einem Bild blendet es sofort aus, ohne Rückfrage. Die Datei bleibt im Bilderordner. Unter **Papierkorb** holt der Pfeil ein Bild zurück, der Mülleimer löscht es nach einer Rückfrage endgültig, **Papierkorb leeren** alle zusammen. Gelöschte Dateien liegen dann noch im Papierkorb von Windows.
- **Kommentar:** Im geöffneten Bild lässt sich eine eigene Notiz eintragen. Sie steht in der Bilddatei, bei verschlüsselten Bildern ebenfalls verschlüsselt, und die Suche in **Meine Bilder** findet sie. Das geht nur bei PNG-Bildern. Wer die Originaldatei weitergibt, gibt den Kommentar mit, in JPG-Kopien und Trainingsbildern steht er nicht.
- **Unpassende LoRA entfernen:** Nennt ein älteres Bild eine LoRA, die für ein anderes Modell gemacht ist, steht im geöffneten Bild „ohne Wirkung“ dabei. Der Knopf darunter nimmt den Eintrag aus der Bilddatei. Das Bild selbst, der Prompt und alle anderen Angaben bleiben gleich.
- **Ordner in Meine Bilder:** **Neuer Ordner** anklicken, Bilder ankreuzen und unten **In Ordner legen** wählen. Ist ein Ordner geöffnet, legt **Neuer Unterordner** weitere darin an, und **Ordner verschieben** steckt ihn in einen anderen. Ein Ordner zeigt auch die Bilder seiner Unterordner, **Ohne Unterordner** nur die noch nicht einsortierten. Ein Doppelklick auf einen Ordner legt ihn als Start fest: Er wird blau, und **Meine Bilder** öffnet sich immer damit. Im geöffneten Bild geht es über die Auswahl neben **Favorit**. Die Ordner gibt es nur in Kopfkino, auf der Festplatte bleiben alle Bilder zusammen im Bilderordner. Wird ein Ordner gelöscht, bleiben seine Bilder erhalten, bei einem Unterordner liegen sie danach im Ordner darüber. Gespeichert ist die Zuordnung in `ComfyUI\user\default\picture-folders.json`, nicht in den Bildern.
- **Explorer für Meine Bilder:** Steht oben in der Leiste und zeigt zwei Spalten nebeneinander, jede mit Ordnerbaum und Bildern. Ein Klick markiert ein Bild, mit **Strg** kommen einzelne dazu, mit **Umschalt** alle bis dorthin. Markierte Bilder auf einen Ordner im Baum oder in die andere Spalte ziehen, ein Doppelklick zeigt eins groß. Ein Ordner lässt sich genauso in einen anderen ziehen, seine Bilder und Unterordner kommen mit, auf **Alle** gezogen liegt er wieder ganz oben. Anders als in der Übersicht zeigt und zählt ein Ordner hier nur die Bilder, die direkt in ihm liegen. **Rückgängig** nimmt Verschieben und Umbenennen Schritt für Schritt zurück, solange der Explorer offen ist, nach dem Löschen eines Ordners nur noch spätere Schritte.
- **Alle Bilder exportieren:** Im Explorer oben auf **Alle exportieren …** klicken und einen Ordner wählen, zum Beispiel auf einer externen Festplatte. Kopfkino legt dort die Ordner aus **Meine Bilder** als echte Windows-Ordner an und kopiert alle Bilder hinein, unverschlüsselt und mit Prompt in der Datei. Bilder ohne Ordner liegen direkt im gewählten Ordner, der Papierkorb bleibt draußen. Beim nächsten Mal in denselben Ordner kommen nur neue und geänderte Bilder dazu. Überschrieben oder gelöscht wird dort nichts: Ein geändertes Bild bekommt eine Nummer, ein inzwischen verschobenes liegt danach in beiden Ordnern. Direkt auf dem Desktop oder in „Dokumente“ erlaubt der Browser das nicht, in einem Unterordner dort schon. Zurück kommen die Bilder mit **Bilder hinzufügen**. Favoriten, Presets und Einstellungen gehören nicht dazu.
- **Trainingsbilder für eine eigene LoRA:** Unter **Meine Bilder** Bilder ankreuzen und **Als Trainingsbilder** wählen. Kopfkino legt Kopien und zu jedem Bild eine Textdatei unter `Training` im Bilderordner ab, ohne den gespeicherten Prompt in der Bilddatei. Daneben liegt alles als ZIP-Datei. Das Training selbst übernimmt ein anderes Programm oder ein Dienst im Internet, siehe [Aus einem Bild eine eigene LoRA](#aus-einem-bild-eine-eigene-lora).

Die Leiste oben bleibt beim Scrollen stehen und springt zu den Bereichen. Mit der Tastatur geht es auch:

| Taste | Wirkung |
|---|---|
| **Alt+1** | nach oben zum Prompt |
| **Alt+2** | Modell |
| **Alt+3** | Bildformat |
| **Alt+4** | LoRAs |
| **Alt+5** | Tools |
| **Alt+6** | Meine Bilder |
| **Alt+7** | Szenenkatalog |
| **Alt+8** | Charakter erschaffen |
| **Alt+9** | Explorer für **Meine Bilder** |
| **Strg+Enter** | Bild erstellen (im Formular) |
| **Alt+R** | Zurücksetzen, leert das ganze Formular |
| **←**, **→** | im geöffneten Bild: neueres, älteres |
| **Entf** | geöffnetes Bild oder angehakte Bilder in den Papierkorb von **Meine Bilder**, ohne Rückfrage |
| **Umschalt+Entf** | dieselben Bilder löschen (Papierkorb von Windows) |
| **Strg+Z** | zuletzt Weggelegtes zurückholen |
| **O**, **S**, **J**, **T**, **K**, **L** | geöffnetes Bild oder angehakte Bilder: Ordner, Senden, JPG, Tools, Kopieren, Link erstellen |
| **F**, **E**, **B**, **A** | im geöffneten Bild: Favorit, Einstellungen ins Formular, Bild bearbeiten, Bereich ändern |
| **P**, **G**, **H**, **C** | im geöffneten Bild: Person freistellen, Gesicht ausschneiden, Haltung übernehmen, Charakter anpassen |
| **2**, **4** | im geöffneten Bild: 2× oder 4× größer machen |
| **Strg+A**, **V**, **Esc** | bei angehakten Bildern: alle auswählen, zwei vergleichen, Auswahl aufheben |
| **F2**, **F6**, **F7** | im Explorer: Ordner umbenennen, Bilder in die andere Spalte verschieben, neuer Ordner |

Steht der Cursor in einem Textfeld, schreiben die Buchstaben ganz normal. Im Papierkorb von **Meine Bilder** löscht **Entf** nach einer Rückfrage. Welche Taste zu einem Knopf gehört, steht auch im Hinweis, wenn die Maus darauf zeigt.

Das Zahnrad oben rechts öffnet die Einstellungen: Ordner, Verschlüsselung und Passwort. Das Fragezeichen öffnet die Hilfe mit Version, Tastenkürzeln und Tipps. Daneben lässt sich zwischen heller und dunkler Ansicht wechseln. Ohne Auswahl gilt die Einstellung von Windows.

Unter dem Bild stehen Auslastung und Temperatur. Der CPU-Wert kommt von dem Sensor, den Windows ohne Administratorrechte liefert. Er sitzt in der Nähe der CPU, im Kern ist es wärmer. Fehlt der Sensor, fehlt die Angabe.

Die fertigen Bilder liegen im Installationsordner unter `Bilder` oder im Ordner aus `kopfkino.ini`. In jeder PNG-Datei stehen Prompt, Modell und LoRAs. Das ist beim Weitergeben zu bedenken.

### Aus einem Bild eine eigene LoRA

Mit einer LoRA erscheint eine erfundene Figur in jedem neuen Bild wieder gleich. Ein einziges Bild reicht als Ausgangspunkt, wenn es in Kopfkino aus Text entstanden ist. Freigestellt ist gut, aber nicht nötig. Tattoos vorher mit **Bild bearbeiten** entfernen, sie wandern sonst leicht an andere Stellen. Mit Fotos geht es nicht.

1. In **Meine Bilder** das Bild öffnen und auf **Trainingsbilder für LoRA machen** klicken. Kopfkino prüft, wie groß das Gesicht ist.
2. Ist es klein, etwa bei einer ganzen Figur: **Zuerst ein Porträt machen** wählen und die 4 Varianten erstellen. Das beste Porträt in **Meine Bilder** öffnen und dort wieder auf **Trainingsbilder für LoRA machen** klicken. So werden Augen und Gesicht scharf, und die Haltung wechselt von Bild zu Bild.
3. Gibt es von der Figur auch ein Bild, auf dem der ganze Körper zu sehen ist, dieses unter **Bild mit dem ganzen Körper** auswählen. Das Gesicht kommt dann vom Porträt und der Körper von diesem Bild. Auch dieses Bild muss in Kopfkino aus Text entstanden sein. Ohne ein solches Bild den **Körperbau** aus der Liste wählen. Dann ankreuzen, welche Bilder entstehen sollen. Was auf keinem Bild zu sehen ist, lernt die LoRA nicht:
   - **Alltag** (24): Gesicht, Oberkörper und ganze Figur mit wechselnder Kleidung und Umgebung
   - **Unterwäsche** (8): schlicht und einfarbig, nur für erwachsene Figuren
   - **Körper rundherum** (12): die ganze Figur von allen Seiten, dazu Brust, Bauch, Rücken und Beine von nahem. Geht nur mit einem Bild vom ganzen Körper, die Nahaufnahmen entstehen allein daraus.
   - **Kamera oben und unten** (4): leicht von oben und leicht von unten

   Dann auf **Trainingsbilder eintragen** klicken. Zeilen lassen sich danach noch ändern. Zum Schluss auf **24 Bilder erstellen** klicken, die Zahl richtet sich nach der Auswahl.
4. Ist ein Bild misslungen, es unten anklicken und **Durch neues ersetzen** wählen. Das alte kommt in den Papierkorb von **Meine Bilder** und lässt sich dort zurückholen. Dann unter den Bildern auf **Prüfen und als Trainingsbilder speichern** klicken. Mit ✕ alle Bilder weglassen, auf denen die Figur anders aussieht, oder sie dort durch neue ersetzen. Auch die Beschreibungen kurz mit den Bildern vergleichen: Steht dort etwas anderes, als zu sehen ist, lernt die LoRA es falsch. Das geht auch Tage später: In **Meine Bilder** beim Filter **Trainingsbilder** den Lauf auswählen und auf **Diesen Trainingslauf laden** klicken. Dann ist oben alles wieder wie direkt nach dem Erstellen: Vorlage, Szenen, Modell und alle Bilder. 15 gute sind besser als 24 gemischte. Wer mehr Auswahl will, stellt vor dem Erstellen 2 Varianten ein und behält von jeder Szene die bessere.
5. Name und Rufname eintragen, zum Beispiel „kinolook7 man“, und speichern. Der Ordner und die ZIP-Datei liegen unter `Training` im Bilderordner.
6. Die ZIP-Datei bei einem Trainingsdienst trainieren lassen, zum Beispiel bei [fal.ai](#lora-bei-falai-trainieren-krea-2). **Die Bilder verlassen dabei den eigenen Rechner.**

### LoRA bei fal.ai trainieren (Krea 2)

Kostenpflichtig: 1000 Schritte kosten etwa 3 $ (Stand Dezember 2026). Die LoRA funktioniert danach mit Krea 2, nicht mit anderen Modellen.

1. Den [Krea 2 Trainer von fal.ai](https://fal.ai/models/fal-ai/krea-2-trainer) öffnen, anmelden und Guthaben aufladen.
2. Die Felder ausfüllen. Einige stehen eventuell unter **Additional Settings**:

   | Feld | Eintragen |
   |---|---|
   | Images Data URL | die ZIP-Datei aus dem Ordner `Training` im Bilderordner hochladen |
   | Trigger Phrase | derselbe Rufname wie beim Speichern der Trainingsbilder, zum Beispiel `kinolook7 man` |
   | Auto Captioning | **Off**, die Beschreibungen sind schon in der ZIP-Datei |
   | Steps | **1000**, die voreingestellten 100 sind für eine Figur wohl zu wenig |
   | Learning Rate | so lassen |
   | Resolution | **1024**, für ein feineres Gesicht |

3. Das Training starten und warten, bis **Completed** erscheint. Dann auf **Show files** klicken und die Datei mit der Endung `.safetensors` herunterladen. Die `.json` wird nicht gebraucht.
4. **Umwandeln:** Im Installationsordner von Kopfkino die heruntergeladene Datei auf **LoRA umwandeln.cmd** ziehen und einen Namen eingeben. Die passende Kopie landet gleich im Ordner `loras`, das Original bleibt unverändert. Ohne diesen Schritt steht die LoRA zwar in der Liste, wirkt aber nicht, weil fal.ai die Teile in der Datei anders benennt als ComfyUI.
5. In Kopfkino auf **Zurücksetzen** klicken. Beim Stift neben der LoRA einen kurzen Namen und den Rufnamen aus dem Training eintragen. Im Prompt genügt dann der Name.
6. Zum Ausprobieren **Krea 2** wählen, die LoRA mit Stärke 1 ankreuzen und ohne Vorlage ein Bild erstellen.

LoRAs von anderen Diensten gehören ohne Umwandeln in den Ordner `loras`. Meldet das Textfenster „lora key not loaded“, passt die Datei nicht zum Modell.

### Länder, Merkmale und Szenen selbst bearbeiten (optional)

Was in **Charaktere** und **Szenen** zur Auswahl steht, lässt sich im **Listen-Editor** ändern. Das Original bleibt dabei immer unverändert.

1. Im Fenster **Charaktere** oder **Szenen** auf **Eigene Liste** klicken, dann auf **Editor öffnen**.
2. Links den **Bereich** wählen, zum Beispiel **Kleidung**, und auf **Neuer Eintrag** klicken. Oder einen vorhandenen Eintrag anklicken und ändern. **Als Vorlage kopieren** übernimmt seine Angaben für einen neuen.
3. Die Felder ausfüllen und **Speichern**. Beschreibungen auf Englisch, die Namen dürfen deutsch sein.
4. Zurück in Kopfkino auf **Änderungen übernehmen** klicken.

**Bademode:** Bereich **Kleidung → Neuer Eintrag → Bademode oder Unterwäsche, barfuß**. Die Felder sind schon mit einem Beispiel ausgefüllt, nur Farbe und Schnitt anpassen. Darunter steht, was in den Prompt kommt.

Ganz neue Merkmale, also zusätzliche Auswahlfelder, gehen damit nicht. Dafür eignen sich die **Besonderheiten zum Ankreuzen**. Namen aus dem Original bleiben fest, weil gespeicherte Charaktere danach suchen.

Kopfkino merkt sich die eigene Liste, auch nach einem Neustart und nach dem Aktualisieren. Sie ersetzt das Original ganz: Neue Einträge einer späteren Version stehen nur im Original. **Zurück zum Original** verwirft die eigene Liste.

**Mit Dateien:** **Meine Liste speichern** legt die Liste als Datei ab, zum Beispiel als Backup oder zum Weitergeben. **Eigene Liste laden** liest sie wieder ein. Fehlt in einer Datei etwas, hilft **Datei öffnen** im Editor: Er sagt, welcher Eintrag unvollständig ist, und dort lässt er sich ergänzen.

### Bilder verschlüsseln (optional)

Ausgeschaltet, bis man es einschaltet. Verschlüsselte Bilder kann nur Kopfkino öffnen, mit demselben Windows-Konto am selben PC. Zusätzliche Programme sind nicht nötig, verschlüsselt wird mit Windows (AES-256).

1. **Zahnrad → Einschalten**. Kopfkino zeigt den **Wiederherstellungsschlüssel**.
2. Den Schlüssel außerhalb des PCs aufbewahren, zum Beispiel im Passwort-Safe, und zur Bestätigung die letzten 4 Zeichen eingeben. Ab jetzt werden neue Bilder verschlüsselt.
3. Mit **Vorhandene Bilder verschlüsseln** kommen die alten dazu. **Alle Bilder entschlüsseln** macht alles rückgängig. Beides lässt sich abbrechen und später fortsetzen.

**Backup und neuer PC:** Die Bilder im Backup bleiben verschlüsselt. Auf einem anderen PC oder nach einer neuen Windows-Installation fragt Kopfkino nach dem Wiederherstellungsschlüssel. **Ohne ihn sind die Bilder verloren.** Ältere Backups enthalten die Bilder noch offen, also nach dem Verschlüsseln ein neues machen.

Das bleibt offen lesbar:

- Bilder, die Kopfkino verlassen: Downloads, **Kopieren nach …**, **Alle exportieren …**, **Als JPG speichern**, geteilte Kopien und Trainingsbilder
- Presets mit ihrem Prompt, Szenenlisten, eigene Szenen, gespeicherte Charaktere, geänderte Beschreibungen von Trainingsbildern, Favoriten, Ordnernamen und Dateinamen
- möglicherweise Reste früherer Dateien, etwa in der Miniaturansicht von Windows, im Zwischenspeicher des Browsers oder auf der SSD

Wer am angemeldeten PC sitzt, kann Kopfkino öffnen und alles sehen. Dagegen hilft das Passwort.

**Passwort beim Start:** Lässt sich im Zahnrad getrennt davon festlegen. Kopfkino fragt nach jedem Start danach und bleibt dann offen, bis das Programm beendet wird. Bei vergessenem Passwort öffnet der Wiederherstellungsschlüssel Kopfkino und entfernt es. Ohne Verschlüsselung schützt das Passwort nur die Seite, die Bilddateien im Ordner kann weiterhin jeder öffnen.

Schlüssel und Passwort stehen geschützt in `kopfkino-tresor.json` im Installationsordner. Die Datei nicht löschen, auf einem anderen PC ist sie wertlos.

### Bilder per Link teilen (optional)

Wer einen eigenen [SkySend](https://github.com/Skyfay/SkySend)-Server hat, kann Bilder aus **Meine Bilder** verschlüsselt per Link teilen. Ohne Adresse in den Einstellungen ist die Funktion aus und nicht zu sehen.

1. Das Programm SkySend installieren, in PowerShell: `irm https://skysend.app/install.ps1 | iex`
2. Im Zahnrad die Adresse eintragen, zum Beispiel `https://share.example.com`, speichern und Kopfkino neu starten.
3. In **Meine Bilder** ein Bild öffnen oder mehrere ankreuzen und auf **Link erstellen** klicken.

- Verlangt der Server eine Anmeldung, öffnet sich dafür der Browser. SkySend merkt sie sich, bis sie abläuft.
- Kopfkino schlägt ein Passwort vor. Link und Passwort am besten auf getrennten Wegen verschicken.
- Prompt, Modell und LoRAs werden vorher aus den Kopien entfernt, außer der Haken dafür ist gesetzt.
- Während des Hochladens können andere Programme desselben Windows-Benutzers das Passwort lesen, weil SkySend es als Startparameter bekommt.

### Fotos echter Personen

Bei hochgeladenen Fotos sind LoRAs, Rebalance und umgebaute Modelle gesperrt, weil die Person echt sein könnte. **Bereich ändern** und **Als Trainingsbilder** gehen nur bei Bildern, die nachweislich ganz aus Text entstanden sind. Werden solche Bilder in Kopfkino bearbeitet, bleiben sie frei (ab Version 0.6.12.0). Bearbeite Fotos anderer Menschen nur mit deren Einverständnis.

## Aktualisieren und entfernen

- **Nach neuer Version suchen:** Der Knopf in der Hilfe (Fragezeichen oben rechts) fragt bei GitHub nach neuen Versionen von Kopfkino und ComfyUI. Von allein sucht Kopfkino nicht, und installiert wird dabei nichts.
- **Aktualisieren:** Neue Version herunterladen, Kopfkino schließen, `Install.cmd` starten und denselben Ordner angeben. Bilder, Modelle, Listen, Favoriten, `kopfkino.ini`, der Schlüssel und eigene Listen bleiben erhalten.
- **Vorhandenes ComfyUI:** Wird der Ordner einer portablen ComfyUI-Installation angegeben (mit `ComfyUI` und `python_embeded` darin), benutzt der Installer sie weiter. Getestet ist ComfyUI 0.50.0.
- **Entfernen:** Verschlüsselte Bilder zuerst im Zahnrad entschlüsseln. Eigene Bilder aus `Bilder` sichern, dann den Installationsordner und das Desktop-Symbol löschen, dazu einen eigenen Modell- oder Bilderordner, falls eingestellt. Mehr legt der Installer nicht an.

## Hilfe

| Problem | Lösung |
|---|---|
| „ComfyUI konnte nicht entpackt werden“ | `winget install 7zip.7zip`, dann `Install.cmd` noch einmal starten |
| Fehlermeldung zu CUDA oder zum Treiber | NVIDIA-Treiber aktualisieren |
| „Speicher voll“ oder sehr langsam | Bildgröße „Normal“ oder „Klein“ wählen, andere Programme schließen, **Speicher freigeben** anklicken |
| „Der Modellordner aus kopfkino.ini fehlt“ | Laufwerk anschließen oder den Pfad in `kopfkino.ini` korrigieren |
| „Für deine verschlüsselten Bilder fehlt der Schlüssel“ | **Schlüssel eingeben** anklicken und den Wiederherstellungsschlüssel eintippen |
| Seite sieht nach einer Aktualisierung alt aus | Strg+Umschalt+R drücken |

Kopfkino ist nur auf dem eigenen Rechner erreichbar (`127.0.0.1`, Port 8188), nicht im Netzwerk.

## Bausteine und Lizenzen

Das Repo enthält nur die Seite und die Skripte. Alles andere lädt der Installer direkt von den Anbietern, und es gelten deren Lizenzen:

| Baustein | Lizenz |
|---|---|
| [ComfyUI](https://github.com/Comfy-Org/ComfyUI) | GPL-3.0 |
| [Krea 2 Turbo](https://huggingface.co/Comfy-Org/Krea-2) | Krea 2 Community License |
| [Krea 2 Identity Edit und General Edit](https://huggingface.co/conradlocke/krea2-identity-edit) | eigene Lizenz, nur privat kostenlos |
| [comfyui-krea2edit](https://github.com/lbouaraba/comfyui-krea2edit) | Apache-2.0 |
| [Z-Image-Turbo](https://huggingface.co/Comfy-Org/z_image_turbo) | Apache-2.0 |
| [Chroma1-HD](https://huggingface.co/Comfy-Org/Chroma1-HD) | Apache-2.0 |
| [T5-XXL](https://huggingface.co/comfyanonymous/flux_text_encoders) (Textmodell für Chroma) | Apache-2.0 |
| [SDXL 1.0](https://huggingface.co/stabilityai/stable-diffusion-xl-base-1.0) | OpenRAIL++ |
| [Real-ESRGAN](https://huggingface.co/Comfy-Org/Real-ESRGAN_repackaged) | BSD-3-Clause |
| [taehv](https://github.com/madebyollin/taehv) (Live-Vorschau) | MIT |
| [SeedVR2](https://huggingface.co/Comfy-Org/SeedVR2) (Fotos schärfen) | Apache-2.0 |
| [SAM 3.1](https://huggingface.co/Comfy-Org/sam3.1) (Stelle suchen) | SAM License |
| [SDPose](https://huggingface.co/Comfy-Org/SDPose) (Körperhaltung lesen) | MIT |
| [Krea-2-pose-controlnet](https://huggingface.co/thedeoxen/Krea-2-pose-controlnet) (Körperhaltung umsetzen) | Apache-2.0 |
| [BiRefNet](https://huggingface.co/Comfy-Org/BiRefNet) (Person freistellen) | MIT |
