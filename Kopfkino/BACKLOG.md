# Backlog

Ideen für Kopfkino, die noch nicht umgesetzt sind.

## AMD-Grafikkarten unterstützen

**Stand 25.12.2026:** ComfyUI läuft auch mit AMD unter Windows (ROCm). Der Installer bricht ohne NVIDIA-Karte ab.

**Zuerst prüfen:** Auf einem Rechner mit AMD-Karte (zum Beispiel RX 7900 XTX, 24 GB) nur `ComfyUI_windows_portable_amd.7z` testen, siehe [ComfyUI 0.49.0](https://github.com/Comfy-Org/ComfyUI/releases/tag/v0.49.0). Entsteht dort ein Bild, lohnt sich der Umbau.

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

## Installer auf ComfyUI 0.50.0 umstellen

**Stand 25.12.2026:** Der Installer lädt ComfyUI 0.49.0. Mit 0.50.0 geprüft sind Start, Seite, Bausteine aller Modelle, Vergrößern ohne Grafikkarte und Neustart nach einem Absturz.

- [ ] Bilder auf der Grafikkarte mit 0.50.0 prüfen.
- [ ] `Install-Kopfkino.ps1`: Adresse, Größe und Prüfsumme anpassen, README nachziehen.
