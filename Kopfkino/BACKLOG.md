# Backlog

Ideen für Kopfkino, die noch nicht umgesetzt sind.

## AMD-Grafikkarten unterstützen

**Stand 25.12.2026:** ComfyUI läuft auch mit AMD unter Windows (ROCm). Der Installer bricht ohne NVIDIA-Karte ab.

**Zuerst prüfen:** Auf einem Rechner mit AMD-Karte (zum Beispiel RX 7900 XTX, 24 GB) nur `ComfyUI_windows_portable_amd.7z` testen, siehe [ComfyUI 0.50.0](https://github.com/Comfy-Org/ComfyUI/releases/tag/v0.50.0). Entsteht dort ein Bild, lohnt sich der Umbau.

**Zu tun:**
- [ ] `Install-Kopfkino.ps1`: AMD-Karte und ihren Speicher erkennen. Bisher fragt der Installer nur `nvidia-smi`.
- [ ] `Install-Kopfkino.ps1`: für AMD das AMD-Paket von ComfyUI laden, mit eigener Größe und Prüfsumme.
- [ ] FP8-Modelle statt nvfp4 laden. ComfyUI beschleunigt nvfp4 nur auf NVIDIA. Auf der Seite FP8 vorauswählen, wenn nvfp4 fehlt.
- [ ] `app/einfache-seite/__init__.py`: Auslastung, Speicher und Temperatur der AMD-Karte anzeigen. Ohne diesen Punkt fehlt nur die Anzeige.
- [ ] Neustart nach vollem Grafikspeicher mit AMD prüfen.
- [ ] README: Voraussetzungen und Fehlerhilfe ergänzen.

**Offen:** Tempo und Stabilität sind unbekannt. Getestet werden kann nur auf einem Rechner mit AMD-Karte.

## Adressen auf `/api` umstellen

**Stand 25.12.2026:** ComfyUI 0.50.0 warnt im Textfenster, dass Aufrufe ohne `/api` davor veraltet sind und irgendwann entfernt werden. Kopfkino läuft damit noch ohne Einschränkung.

- [ ] `app/einfache-seite/web/index.html`: alle Aufrufe wie `/queue`, `/prompt`, `/userdata/…` und `/einfache-seite/…` auf `/api/…` umstellen.
- [ ] Prüfen, dass das auch mit ComfyUI 0.49.0 geht.

## LoRA-Dateien von fal.ai passend machen

**Stand 26.12.2026:** Der Krea 2 Trainer von fal.ai schreibt `base_model.model.` vor die Namen der Teile in der `.safetensors`-Datei. ComfyUI erwartet `diffusion_model.`. Die LoRA lässt sich auswählen, wirkt aber nicht, und im Textfenster steht „lora key not loaded“. Mit umbenannten Teilen funktioniert sie, von Hand geprüft.

**Zu tun:**
- [ ] Solche Dateien im Ordner `loras` erkennen und bei der LoRA darauf hinweisen.
- [ ] Knopf, der eine passende Kopie macht: nur die Namen im Kopf der Datei ändern, die Daten bleiben gleich. Das Original und vorhandene Dateien nie überschreiben.
- [ ] README: den Schritt nach dem Training ergänzen.

## Kurze Videos aus Bildern (Wan 2.2 5B)

**Stand 26.12.2026:** ComfyUI kann Wan 2.2 von Haus aus. Aus einem Bild und einem Text entsteht ein kurzes Video. Geplant ist die kleine Version Wan 2.2 5B (Text und Bild zu Video, 720p, 24 Bilder pro Sekunde, etwa 5 Sekunden). Die Modelldatei hat rund 10 GB (fp16), dazu kommen Textmodell und VAE. Laut ComfyUI-Anleitung passt sie mit Auslagern auf 8 GB Grafikspeicher. Die große Version 14B besteht aus zwei Dateien mit je 14,3 GB (FP8) und kommt nur infrage, wenn die Qualität von 5B nicht reicht.

**Zuerst prüfen:** Ein einzelnes Testvideo mit 5B direkt in ComfyUI machen, auf 8 GB Grafikspeicher und 32 GB Arbeitsspeicher. Wie lange dauert es, reicht die Qualität, und bleibt das Gesicht aus dem Startbild gleich? Erst danach einbauen.

**Zu tun:**
- [ ] Knopf „Video daraus machen“ im geöffneten Bild unter „Meine Bilder“, dazu Länge und Größe.
- [ ] Videos in „Meine Bilder“ anzeigen, löschen und senden. Bisher kennt die Liste nur Bilder.
- [ ] Festlegen, was bei hochgeladenen Fotos erlaubt ist. Die Sperre für echte Personen muss auch hier gelten.
- [ ] Installer: Modelle als eigene Auswahl anbieten.
