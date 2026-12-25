# Tests

Prüfen die Seite, ohne ein Bild zu berechnen. ComfyUI wird dabei nachgebaut, es muss also nicht laufen, und eigene Bilder werden nicht angefasst.

```
pip install playwright
python Kopfkino/tests/test.py
```

Nötig sind Windows und Microsoft Edge. Einzelne Tests laufen mit ihrem Namen, zum Beispiel `python Kopfkino/tests/test.py sperre haltung`.
