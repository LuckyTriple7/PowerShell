"""Runs all tests, or only the named ones: python test.py sperre haltung"""
import copy
import io
import json
import re
import struct
import subprocess
import sys
import tempfile
import time
import traceback
import zipfile
import zlib
from io import BytesIO
from multiprocessing import Pool
from pathlib import Path
from urllib.parse import unquote

from PIL import Image

from nachbau import ANIMA, APP, CHROMA, CODE, FLUX, KLEIN, KREA, OPTIONS, POSE_LORA, QWEN, REBUILT, SDXL, SITE, ZIMAGE, file, kopfkino, png

ROOT = APP.parents[1]


def kinds(graph):
    return {x["class_type"] for x in graph.values()}


def model_chain(graph):
    """What lies between the sampler and the model, nearest to the sampler first; LoRAs by name."""
    found, at = [], graph["sample"]["inputs"]["model"][0]
    while "model" in graph[at]["inputs"]:
        found.append(graph[at]["inputs"].get("lora_name", graph[at]["class_type"]))
        at = graph[at]["inputs"]["model"][0]
    return found


def tick(k, name, strength=None):
    row = k.page.locator(f'.lora[data-name="{name}"]')
    row.locator("[type=checkbox]").check()
    if strength:
        row.locator("[type=number]").fill(strength)


def is_locked(k, content):
    """Chooses a picture to edit and tells whether the page treats it as a possibly real person."""
    k.page.set_input_files("#photo", file("x.png", content))
    k.page.wait_for_selector("#origin:not([hidden])")
    locked = k.page.evaluate("document.querySelector('#loras').disabled")
    assert k.page.is_visible("#lorabox") != locked and not (locked and k.page.is_visible("#modebox"))
    assert k.page.evaluate("name => [...document.querySelector('#model').options].find(o => o.value === name).disabled", REBUILT) == locked
    return locked


def test_bild():
    with kopfkino() as k:
        tick(k, "stil.safetensors", "0.7")
        g, = k.create("Ein Baum")
        assert g["prompt"]["inputs"]["text"] == "Ein Baum" and g["unet"]["inputs"]["unet_name"] == KREA
        assert g["latent"]["inputs"] == {"width": 1024, "height": 1024, "batch_size": 1}
        assert g["lora0"]["inputs"]["strength_model"] == .7 and model_chain(g) == ["stil.safetensors"]
        # While something is loaded, its name is shown
        said = k.page.evaluate("graph => ['unet', 'clip', 'lora0', 'prompt', 'sample', 'decode'].map(node => phaseOf(node, graph))", g)
        name = k.page.evaluate("document.querySelector('#model').selectedOptions[0].text")
        assert said == [f"Modell wird geladen: {name}", f"Modell wird geladen: {g['clip']['inputs']['clip_name'][:-12]}", "LoRA wird geladen: stil", "Prompt wird ausgewertet",
                        f"Modell wird auf die Grafikkarte geladen: {name}", "Bild wird fertiggestellt"], said
        k.page.evaluate("graph => { progress.x = { node: 'sample', at: Date.now() }; showProgress({ id: 'x', graph }); }", g)
        assert k.text("#detail").endswith(name)
        assert k.page.is_visible("#result")
        k.page.click("#exact > summary")
        k.page.fill("#seed", "18446744073709551615")  # more than a JS number holds
        k.page.select_option("#format", "16:9")
        g, = k.create()
        assert g["sample"]["inputs"]["seed"] == 18446744073709551615, g["sample"]["inputs"]["seed"]
        assert g["latent"]["inputs"]["width"] > g["latent"]["inputs"]["height"]
        k.page.select_option("#size", "0.5")
        k.page.select_option("#format", "9:16")
        g, = k.create()
        assert g["latent"]["inputs"] == {"width": 544, "height": 960, "batch_size": 1}
        k.clear()
        assert k.value("#size") == "1"


def test_rufname():
    with kopfkino() as k:
        row = k.page.locator('.lora[data-name="stil.safetensors"]')
        row.locator(".tags button").click()
        k.page.fill("#nameNew", "Kim (neu)")
        k.page.fill("#wordNew", " k1m$& neu ")
        k.page.click("#tagClose")
        k.page.wait_for_selector("#tagEditor", state="hidden")
        assert k.stored["/userdata/lora-words.json"] == {"stil.safetensors": "k1m$& neu"}
        text = "kim (neu) und Kim (neu)s, k1m$& neu"
        g, = k.create(text)
        assert g["prompt"]["inputs"]["text"] == text, "not ticked"
        tick(k, "stil.safetensors")
        g, = k.create(text)
        assert g["prompt"]["inputs"]["text"] == "k1m$& neu und Kim (neu)s, k1m$& neu", g["prompt"]["inputs"]["text"]
        assert k.value("#scene") == text
        k.page.click("#catalogOpen")
        k.page.wait_for_selector(".sceneRow")
        assert k.value("#catalogWho") == "k1m$& neu", "the word of the training, not the shown name"
        k.page.click("#catalogClose")
        k.page.click("#modelName")
        assert k.page.is_hidden("#wordForm") and k.page.is_hidden("#triggerForm")


def test_trigger():
    with kopfkino() as k:
        page, button = k.page, '.lora[data-name="{}"] [title="Trigger Words anzeigen"]'
        stil, zweite = button.format("stil.safetensors"), button.format("zweite.safetensors")
        assert page.is_visible(zweite) and not page.locator(stil).count(), "only the file itself is known"
        known = {"url": "https://civitai.com/models/1", "title": "Stil", "sha256": "00", "words": ["st1l", "<b>rot</b>"]}
        k.source["stil.safetensors"] = ({**known, "words": None}, 200)
        page.click("#findWords")
        k.wait_text("#wordSearchInfo", "neu gestartet")
        k.source["stil.safetensors"] = (known, 200)
        page.click("#findWords")
        k.wait_text("#wordSearchInfo", "Bei 1 von 2 LoRAs")  # the first try already asked for one
        assert k.stored["/userdata/lora-triggers.json"] == {"stil.safetensors": known["words"], "zweite.safetensors": [], "alt.safetensors": []}
        assert page.is_hidden("#wordSearch"), "nothing left to ask"
        page.fill("#scene", "Ein Baum")
        page.click(stil)
        words = page.locator('.lora[data-name="stil.safetensors"] .words button')
        assert words.all_text_contents() == known["words"]
        words.first.click()
        words.first.click()
        assert k.value("#scene") == "st1l, Ein Baum"
        page.click(stil)
        assert page.is_hidden('.lora[data-name="stil.safetensors"] .words')


def test_eigene_trigger():
    """Own trigger words of a LoRA: several, beside its call name, and Civitai does not wipe them."""
    with kopfkino() as k:
        page, kept = k.page, lambda: k.stored.get("/userdata/lora-triggers.json", {})

        def edit(name):
            page.click(f'.lora[data-name="{name}"] .edit')
            page.wait_for_selector("#tagEditor[open]")

        def close():
            page.click("#tagClose")
            page.wait_for_selector("#tagEditor", state="hidden")
        edit("zweite.safetensors")
        assert "In der Datei steht schon" in k.text("#triggerHelp") and k.value("#triggerNew") == ""
        close()
        assert kept() == {}, "nothing typed: Civitai can still be asked"
        edit("stil.safetensors")
        page.fill("#wordNew", "mia")
        page.fill("#triggerNew", " film   grain,\n\nred dress, long sleeves\nfilm grain")
        page.click("#triggerForm button")
        k.wait_text("#triggerInfo", "Gespeichert")
        assert k.value("#triggerNew") == "film grain\nred dress, long sleeves" and kept() == {"stil.safetensors": ["film grain", "red dress, long sleeves"]}
        # What is found comes on top, also of something not saved yet
        page.fill("#triggerNew", "film grain\nred dress, long sleeves\nneu")
        k.source["stil.safetensors"] = ({"url": "https://civitai.com/models/1", "title": "Stil", "sha256": "00", "words": ["st1l", "film grain"]}, 200)
        page.click("#findSource")
        k.wait_text("#linkInfo", "Gefunden")
        assert k.value("#triggerNew").split("\n") == ["film grain", "red dress, long sleeves", "neu", "st1l"]
        close()
        assert kept()["stil.safetensors"] == ["film grain", "red dress, long sleeves", "neu", "st1l"]
        assert page.locator('.lora[data-name="stil.safetensors"] .words button').all_text_contents() == ["mia", "film grain", "red dress, long sleeves", "neu", "st1l"]
        # Both windows offer the call name and all trigger words
        tick(k, "stil.safetensors")
        page.click("#makerOpen")
        page.wait_for_selector("#maker[open]")
        assert page.locator("#maker .triggers button").all_text_contents() == ["+ mia", "+ film grain", "+ red dress, long sleeves", "+ neu", "+ st1l"]
        page.click("#maker .triggers button:has-text('red dress')")
        assert k.text("#makerText").startswith("red dress, long sleeves, Head")
        page.click("#makerClose")
        # Taken away for good
        edit("stil.safetensors")
        page.fill("#triggerNew", "")
        close()
        assert kept() == {"stil.safetensors": []}


def test_uebersicht():
    with kopfkino() as k:
        page = k.page
        k.create("Ein Baum")
        tick(k, "stil.safetensors")
        k.create("Ein Haus")
        tree, house = k.pictures

        def card(name, inside=""):
            return page.locator(f'#browser .card[data-name="{name}"] {inside}')
        page.click("#browserOpen")
        assert card("stil.safetensors", ".cover").get_attribute("aria-pressed") == "true"
        assert card(REBUILT).count() and not card("alt.safetensors").count(), "the LoRAs of the chosen model, and all models"
        card("stil.safetensors", "img").wait_for()
        assert house in unquote(card("stil.safetensors", "img").get_attribute("src")) and "Noch kein Bild" in card("zweite.safetensors").text_content()
        # An old picture that names a LoRA of another model is no example for it
        page.evaluate("house => { details.get(house).loras.push('alt.safetensors'); }", house)
        page.fill("#browserLoraText", "t")
        assert "Bei anderen Modellen gefunden (1)" in k.text("#browserLoras")
        assert not card("alt.safetensors", "img").count() and card("stil.safetensors", "img").count()
        page.evaluate("house => { details.get(house).model = 'sd_xl_base_1.0.safetensors'; showBrowser(); }", house)
        assert card("alt.safetensors", "img").count() and not card("stil.safetensors", "img").count()
        page.fill("#browserLoraText", "")
        # A model that is not the chosen one
        card(REBUILT, ".edit").click()
        assert page.input_value("#nameNew") == "" and "umbau_krea" in k.text("#tagLora")
        page.fill("#nameNew", "Mein Umbau")
        page.fill("#tagNew", "Foto")
        page.click("#tagForm button")
        page.wait_for_selector("#tagChoices [aria-pressed=true]")
        page.click("#tagClose")
        page.wait_for_function("document.querySelector('#browserModels').textContent.includes('Mein Umbau')")
        assert k.value("#model") == KREA and k.stored["/userdata/model-names.json"] == {REBUILT: "Mein Umbau"}
        assert page.evaluate("document.activeElement.closest('.card').dataset.name") == REBUILT, "the focus returns to the card"
        card(REBUILT, ".cover").click()
        assert k.value("#model") == REBUILT and "Mein Umbau" in k.text("#browserInfo")
        # The LoRA of another model brings its model along
        assert not card("alt.safetensors").count()
        page.fill("#browserLoraText", "alt")
        assert page.locator("#browserLoras .card").count() == 1
        card("alt.safetensors", ".cover").click()
        assert k.value("#model") == SDXL and page.is_checked('.lora[data-name="alt.safetensors"] [type=checkbox]')
        assert not page.is_checked('.lora[data-name="stil.safetensors"] [type=checkbox]')
        assert k.text("#browserPlace").startswith("LoRAs für SDXL") and "Bei anderen" not in k.text("#browserLoras")
        # The left one searches models only, also by what they are made for
        page.fill("#browserModelText", "krea")
        assert page.locator("#browserModels .card").count() == 2 and page.locator("#browserLoras .card").count() == 1
        page.locator("#browserModels .card .name").last.click()
        assert k.value("#model") == REBUILT, "the whole line, not only the picture"
        assert not page.locator("#browserLoras .card").count() or "Bei anderen Modellen" in k.text("#browserLoras")
        page.fill("#browserLoraText", "")
        assert page.eval_on_selector_all("#browserLoras .card", "all => all.map(x => x.dataset.name)")[0] == "stil.safetensors", "the ticked one first"
        page.fill("#browserModelText", "")
        card(SDXL, ".cover").click()
        # Only Civitai knows what an SDXL file is made for
        page.click("#findBases")
        k.wait_text("#browserInfo", "Civitai kennt 0 von 1")
        k.stored["/userdata/file-bases.json"] = {}
        page.evaluate("fileBases.load().then(showBrowser)")
        found = {"url": "https://civitai.com/models/1", "title": "Alt", "sha256": "00", "words": []}
        k.source["alt.safetensors"] = (found, 200)
        page.click("#findBases")
        k.wait_text("#browserInfo", "neu gestartet")
        k.source["alt.safetensors"] = ({**found, "base": "Illustrious"}, 200)
        page.click("#findBases")
        k.wait_text("#browserInfo", "Civitai kennt 1 von 1")
        assert "Für Illustrious gemacht" in page.text_content("#browserLoras h4") and not page.locator("#findBases").count()
        page.click("#browserClose")
        assert not page.is_visible("#browser") and page.evaluate("document.activeElement.id") == "scene"
        # A real photo locks LoRAs and rebuilt models here too
        page.select_option("#model", KREA)
        assert is_locked(k, png())
        page.click("#browserOpen")
        assert card("stil.safetensors", ".cover").is_disabled() and card(REBUILT, ".cover").is_disabled() and card(KREA, ".cover").is_enabled()


def test_datei_loeschen():
    with kopfkino() as k:
        page = k.page

        def bin_of(name):
            return page.locator(f'#browser .card[data-name="{name}"] .bin')
        page.evaluate("document.querySelector('.lora[data-name=\"zweite.safetensors\"]').dataset.family = 'FLUX 1'")
        page.click("#browserOpen")
        page.click("#browserPlaces button:has-text('Modell fehlt (1)')")
        card = page.locator("#browserLoras .card")
        assert card.count() == 1 and "FLUX 1" in card.text_content() and card.locator(".cover").is_disabled()
        k.file_status = 500
        bin_of("zweite.safetensors").click()
        k.wait_text("#browserInfo", "Nicht gelöscht")
        assert card.count() == 1 and page.locator(".lora[data-name='zweite.safetensors']").count()
        k.file_status = 200
        bin_of("zweite.safetensors").click()
        k.wait_text("#browserInfo", "liegt jetzt im Papierkorb")
        assert k.posts[-1] == ("delete-file", {"name": "zweite.safetensors", "model": False})
        assert not page.locator(".lora[data-name='zweite.safetensors']").count() and page.is_hidden("#browserMore") and k.text("#browserPlace").startswith("LoRAs für")
        # The chosen model: the page goes on with another one
        page.click(f'#browserModels .card[data-name="{KREA}"] .bin')
        k.wait_text("#browserInfo", "liegt jetzt im Papierkorb")
        assert k.posts[-1] == ("delete-file", {"name": KREA, "model": True})
        chosen = k.value("#model")
        assert chosen and chosen != KREA and not page.locator(f'#model option[value="{KREA}"]').count()
        # With a single model left there is nothing to delete
        page.evaluate("[...document.querySelector('#model').options].slice(1).forEach(o => o.remove()); showBrowser()")
        assert page.locator("#browserModels .card .bin").is_disabled()


def test_zwei_figuren():
    with kopfkino() as k:
        page = k.page
        page.click("#pairFold > summary")
        page.select_option("#pairOne", "stil.safetensors")
        page.fill("#scene", "stil und dat1 laufen durch den Wald")
        page.click("#go")
        assert not k.jobs, "one figure alone"
        page.select_option("#pairTwo", "zweite.safetensors")
        tick(k, "stil.safetensors")
        one, two, both = k.create(jobs=3)
        assert [model_chain(g) for g in (one, two)] == [["stil.safetensors"], ["zweite.safetensors"]] and "dat1, one adult person" in two["prompt"]["inputs"]["text"]
        assert not [x for x in both.values() if x["inputs"].get("lora_name") in ("stil.safetensors", "zweite.safetensors")], "no LoRA of a figure in the common picture"
        assert "the person from image 1 und the person from image 2 laufen" in both["prompt"]["inputs"]["prompt"] and "photo2" in both
        assert both["latent"]["inputs"]["width"] > both["latent"]["inputs"]["height"] and k.value("#scene").startswith("stil und dat1")
        assert k.uploads["eingabe.png"] and page.locator("#pairShown img").count() == 2
        page.select_option("#model", FLUX)
        both, = k.create()
        assert both["unet"]["inputs"]["unet_name"] == FLUX and "edit2" in both, "the single pictures are kept, any model may join them"
        page.click("#pairAgain")
        k.create(jobs=3)
        page.select_option("#model", SDXL)
        page.click("#go")
        assert "keine zwei Figuren" in page.evaluate("document.querySelector('#pairOne').validationMessage")
        page.select_option("#model", KREA)
        page.set_input_files("#photo", file("x.png", png()))
        page.wait_for_selector("#origin:not([hidden])")
        g, = k.create("Ein Hut")
        assert page.is_hidden("#pairFold") and "photo2" not in g, "not with a photo"

        def offered():
            return page.evaluate("[...document.querySelector('#pairOne').options].map(o => o.value)")
        k.stored["/userdata/lora-tags.json"] = {"zweite.safetensors": ["Figur"], "stil.safetensors": ["Malerei"]}
        k.clear()
        assert offered() == ["", "alt.safetensors", "stil.safetensors", "zweite.safetensors"], offered()
        page.click("#settingsOpen")
        page.select_option("#figureTag", "Figur")
        k.wait_text("#figureTagInfo", "Gespeichert")
        assert offered() == ["", "zweite.safetensors"]
        assert "FIGUR" in page.inner_text("#figureTag") and page.evaluate("[...document.querySelectorAll('.lora .tags span, #tagFilter button')].map(x => x.innerText).filter(x => x !== x.toUpperCase())") == []
        assert page.evaluate("[...document.querySelectorAll('.lora .tags span')].map(x => x.innerText)") == ["MALEREI", "FIGUR"]
        k.open()
        assert offered() == ["", "zweite.safetensors"], "kept"
        k.stored["/userdata/lora-tags.json"] = {"stil.safetensors": ["Malerei"]}
        k.clear()
        assert len(offered()) == 4, "a tag nobody has any more"


def test_modelle():
    with kopfkino() as k:
        for model, kind in [(FLUX, "EmptyFlux2LatentImage"), (KLEIN, "EmptyFlux2LatentImage"), (ANIMA, "EmptyLatentImage"), (ZIMAGE, "ModelSamplingAuraFlow"), (CHROMA, "ModelSamplingAuraFlow"), (SDXL, "CheckpointLoaderSimple"),
                            (QWEN, "TextEncodeQwenImage21"), (REBUILT, "EmptySD3LatentImage")]:
            k.page.select_option("#model", model)
            negative = k.page.is_visible("#negative")
            assert negative == (model in (CHROMA, SDXL, QWEN)), model
            if negative:
                k.page.fill("#negative", "unscharf")
            g, = k.create("Ein Baum")
            assert kind in kinds(g) and model in json.dumps(g), (model, kinds(g))
            assert ("unscharf" in json.dumps(g)) == negative, model
            links = [v[0] for x in g.values() for v in x["inputs"].values() if isinstance(v, list)]
            assert all(x in g for x in links), (model, links)
            assert k.page.is_visible("#photobox") == (model in (FLUX, KLEIN, QWEN, REBUILT)), model
            if model == KLEIN:
                assert g["sample"]["inputs"]["steps"] == 4 and g["clip"]["inputs"]["type"] == "flux2", g


def test_mehrere():
    with kopfkino() as k:
        k.page.click("#scenesFold summary")
        k.page.fill("#scenes", "am Strand\nim Wald")
        assert "2 eingetragen" in k.text("#scenesFold summary")
        k.page.select_option("#count", "2")
        assert k.text("#go") == "4 Bilder erstellen"
        made = k.create("Eine Frau, {Szene}, Foto", jobs=4)
        assert [g["prompt"]["inputs"]["text"] for g in made] == ["Eine Frau, am Strand, Foto"] * 2 + ["Eine Frau, im Wald, Foto"] * 2
        seeds = [g["sample"]["inputs"]["seed"] for g in made]
        assert seeds[:2] == seeds[2:] and seeds[1] == seeds[0] + 1, seeds
        k.page.fill("#scenes", "")
        k.page.select_option("#count", "1")
        tick(k, "stil.safetensors")
        k.page.select_option("#compare", "stil.safetensors")
        k.page.fill("#strengths", "0,5 1")
        made = k.create(jobs=2)
        assert [g["lora0"]["inputs"]["strength_model"] for g in made] == [.5, 1]


def test_zufall():
    with kopfkino() as k:
        assert k.page.is_hidden("#random") and k.page.is_hidden("#scenes"), "folded until wanted"
        k.page.click("#randomFold summary")
        k.page.click("#traits button:text-is('Haare')")
        k.wait_text("#randomFold summary", "1 eingetragen")
        assert k.value("#random").startswith("Haare: blond") and k.page.is_disabled("#traits button:text-is('Haare')")
        k.page.fill("#random", "Haare: blond, rot\nHut, Mütze")
        k.page.select_option("#count", "4")
        texts = [g["prompt"]["inputs"]["text"] for g in k.create("Eine Frau", jobs=4)]
        assert all(re.fullmatch(r"Eine Frau\W+Haare: (blond|rot), (Hut|Mütze)", x) for x in texts), texts
        assert sum("blond" in x for x in texts) == 2 and sum("Hut" in x for x in texts) == 2, texts


def test_wildcards():
    """Lists from a text file and from a ZIP, which name each other and stay after a reload."""
    packed = io.BytesIO()
    with zipfile.ZipFile(packed, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("pack/orte.txt", "# Orte\r\nim {tiefen|dunklen} Wald, mit __wetter__\r\n\r\n<lora:x:1> am Strand, mit __wetter__\r\n")
        z.writestr("pack/wetter.txt", "Regen\nNebel", zipfile.ZIP_STORED)
        z.writestr("pack/kreis.txt", "x __kreis__ __kreis__")
        z.writestr("bild.png", b"x")

    def text(name, content):
        return {"name": name, "mimeType": "application/octet-stream", "buffer": content}
    with kopfkino() as k:
        page = k.page
        page.click("#randomFold summary")
        assert page.is_visible("#wildGo") and page.is_hidden("#wildList") and page.is_hidden("#wildBox")
        page.set_input_files("#wildFiles", [text("Hüte, alt.txt", "Zylinder\nMütze".encode("cp1252")), text("Welt.zip", packed.getvalue()), text("kaputt.zip", b"nichts")])
        k.wait_text("#wildInfo", "4 Listen geladen")
        assert "kaputt.zip“ lässt sich nicht lesen" in k.text("#wildInfo")
        names = page.evaluate("[...document.querySelector('#wildList').options].map(o => o.value)")
        assert sorted(names) == ["", "Hüte alt", "Welt/pack/kreis", "Welt/pack/orte", "Welt/pack/wetter"], names
        k.open()
        page.wait_for_selector("#wildList", state="visible")
        # A reset closes the list and forgets the ticks, the files stay
        page.select_option("#wildList", "Hüte alt")
        page.click("#wildAll")
        page.click("#clear")
        assert k.value("#wildList") == "" and not page.evaluate("document.querySelector('#randomFold').open")
        page.click("#randomFold summary")
        assert page.is_visible("#wildList") and page.is_hidden("#wildBox") and page.is_hidden("#wildDelete")
        page.select_option("#wildList", "Hüte alt")
        assert page.is_visible("#wildBox") and page.is_disabled("#wildUse")
        page.fill("#random", "Hut: __Hüte alt__")
        page.select_option("#wildList", "Welt/pack/orte")
        page.click("#wildAdd")
        assert k.value("#random") == "Hut: __Hüte alt__\n__Welt/pack/orte__"
        page.select_option("#count", "4")
        texts = [g["prompt"]["inputs"]["text"] for g in k.create("Eine Frau", jobs=4)]
        assert all(re.fullmatch(r"Eine Frau, Hut: (Zylinder|Mütze), (im (tiefen|dunklen) Wald|am Strand), mit (Regen|Nebel)", x) for x in texts), texts
        assert sum("Mütze" in x for x in texts) == 2 and sum("Strand" in x for x in texts) == 2, texts
        page.select_option("#count", "1")
        page.fill("#random", "__kreis__")
        assert "__" not in k.create("Eine Frau")[0]["prompt"]["inputs"]["text"]
        page.fill("#random", "__fehlt__")
        page.click("#randomFold summary")
        page.click("#go")
        k.wait_text("#status", "„fehlt“ gibt es hier nicht")
        assert page.is_visible("#random"), "opened to show the line"
        page.fill("#random", "Hut: __Hüte alt__\n__Welt/pack/orte__")
        for old, name, new in (("Hüte alt", " Kopf: / Bedeckung ", "Kopf - Bedeckung"), ("Welt/pack/orte", "Reise", "Reise/pack/orte")):
            page.select_option("#wildList", old)
            page.evaluate("name => { prompt = () => name; }", name)
            page.click("#wildRename")
            k.wait_text("#wildInfo", "Heißt jetzt")
            assert k.value("#wildList") == new, k.value("#wildList")
        assert k.value("#random") == "Hut: __Kopf - Bedeckung__\n__Reise/pack/orte__"
        page.evaluate("prompt = () => 'kopf - bedeckung'")
        page.click("#wildRename")
        k.wait_text("#wildInfo", "gibt es schon")
        k.open()
        page.wait_for_selector("#wildList option", state="attached")
        page.evaluate("document.querySelector('#randomFold').open = true")
        page.select_option("#wildList", "Reise/pack/orte")
        page.click("#wildDelete")
        k.wait_text("#wildInfo", "Gelöscht")
        assert k.stored["/userdata/wildcards.json"] == {"Kopf - Bedeckung": {"Kopf - Bedeckung": ["Zylinder", "Mütze"]}}


def test_wildcard_szenen():
    """Lines of a list become scenes; what they say about LoRAs counts for their picture only."""
    lines = ["(rusty:1.2) robot in a ((big:1.1) hall:1.3), 16:9 <lora:zweite:0.6> <model:Anderes XL>", "{red|red} car <lora:alt:1>, night", "blue boat <lora:gibtsnicht>", "<lora:stil:0.5>", "<model:nur das>", "__a__ hill"]
    with kopfkino() as k:
        page = k.page
        page.click("#randomFold summary")
        page.set_input_files("#wildFiles", {"name": "Welt.txt", "mimeType": "text/plain", "buffer": "\n".join(lines).encode()})
        k.wait_text("#wildInfo", "1 Liste geladen")
        shown = page.eval_on_selector_all("#wildLines label", "all => all.map(x => x.innerText.replace(/\\s*\\n\\s*/g, ' | '))")
        assert shown == ["rusty robot in a big hall, 16:9 | LoRA „zweite“ 0,6 · Modell laut Liste: Anderes XL", "{red|red} car, night | LoRA „alt“ passt nicht", "blue boat | LoRA „gibtsnicht“ fehlt",
                         "Kein Text, nur eine LoRA | LoRA „stil“ 0,5", "__a__ hill"], shown
        assert page.is_disabled("#wildUse")
        page.fill("#random", "__Welt__")
        page.click("#wildAll")
        page.locator("#wildLines input").last.uncheck()
        assert k.text("#wildUse") == "4 als Szenen eintragen"
        page.click("#wildUse")
        assert k.value("#random") == "" and "wer oder was" in k.text("#wildInfo")
        assert k.value("#scenes").split("\n") == ["rusty robot in a big hall, 16:9 <lora:zweite:0.6>", "red car <lora:alt:1>, night", "blue boat <lora:gibtsnicht>", "<lora:stil:0.5>"], k.value("#scenes")
        tick(k, "stil.safetensors", "0.9")
        made = k.create("Mia", jobs=4)
        assert [g["prompt"]["inputs"]["text"] for g in made] == ["Mia, rusty robot in a big hall, 16:9", "Mia, red car, night", "Mia, blue boat", "Mia"]
        assert [sorted(model_chain(g)) for g in made] == [["stil.safetensors", "zweite.safetensors"], ["stil.safetensors"], ["stil.safetensors"], ["stil.safetensors"]], "each for its own picture"
        strengths = {x["inputs"]["lora_name"]: x["inputs"]["strength_model"] for x in made[0].values() if "lora_name" in x["inputs"]}
        assert strengths == {"stil.safetensors": .9, "zweite.safetensors": .6} and made[3]["lora0"]["inputs"]["strength_model"] == .9, "a ticked one keeps its strength"
        # Never for what could be a photo
        assert is_locked(k, png())
        page.fill("#scenes", "at night <lora:zweite:0.6>")
        g, = k.create("Mia")
        assert not {"stil.safetensors", "zweite.safetensors"} & {x["inputs"].get("lora_name") for x in g.values()} and "<lora" not in json.dumps(g)
        assert not k.errors, k.errors


def test_vorschau():
    with kopfkino() as k:
        g, = k.create("Ein Baum", "#tryout")
        assert g["save"]["class_type"] == "PreviewImage" and g["latent"]["inputs"]["width"] == 512 and not k.pictures


def test_sperre():
    """LoRAs, Rebalance and rebuilt models never reach a photo that might show a real person."""
    with kopfkino() as k:
        own, = k.create("Ein Baum")
        tick(k, "stil.safetensors")
        k.page.select_option("#mode", "rebalance")
        assert "ConditioningKrea2Rebalance" in kinds(k.create()[0])
        k.page.select_option("#model", REBUILT)
        assert is_locked(k, png()), "without a graph"
        assert k.value("#model") == KREA
        g, = k.create("Mach den Himmel blau")
        assert "ConditioningKrea2Rebalance" not in kinds(g) and model_chain(g) == ["Krea2EditModelPatch", "krea2_identity_edit_v2_r128.safetensors"], model_chain(g)
        assert "_meta" not in g["photo"]
        assert is_locked(k, png(graph=g)), "a changed photo"
        assert not is_locked(k, png(graph=own)), "a picture made from text"
        g, = k.create()
        assert "stil.safetensors" in model_chain(g) and g["photo"]["_meta"], model_chain(g)
        assert not is_locked(k, png(graph=g)), "changed, but still nobody real"

        photo = {"class_type": "LoadImage", "inputs": {"image": "foto.png"}}
        assert is_locked(k, png(graph={**own, "photo": photo})), "a text graph with a photo in it"
        assert is_locked(k, png(graph={**own, "x": {"class_type": "Fremd", "inputs": {}}})), "an unknown node"
        assert is_locked(k, png(graph={"photo": photo, "save": own["save"]})), "without a sampler"
        # Even past the locks of the form the job itself is refused
        assert k.page.evaluate("""model => { try { graph("x", { width: 64, height: 64, name: "a" }, false, "normal", 1, {}, [], model, { seed: "1" }); return false; }
                                  catch (e) { return e.message.includes("gesperrt"); } }""", REBUILT)


def test_haltung():
    with kopfkino() as k:
        k.page.set_input_files("#pose", file("p.png", png(60, 90)))
        tick(k, "stil.safetensors")
        g, = k.create("Ein Ritter")
        assert g["bones"]["inputs"]["draw_face"] is False and model_chain(g) == [POSE_LORA, "stil.safetensors"], model_chain(g)
        readers = {x["class_type"] for x in g.values() if ["posePhoto", 0] in x["inputs"].values()}
        assert readers == {"RTDETR_detect", "SDPoseKeypointExtractor"}, readers
        assert g["latent"]["inputs"]["width"] < g["latent"]["inputs"]["height"]

        assert not is_locked(k, png(graph=g))
        assert k.page.is_disabled("#pose") and "SDPoseDrawKeypoints" not in kinds(k.create()[0])
        face, direct = copy.deepcopy(g), copy.deepcopy(g)
        face["bones"]["inputs"]["draw_face"] = True
        assert is_locked(k, png(graph=face)), "with a face it is a likeness"
        direct["source"]["inputs"]["pixels"] = ["posePhoto", 0]
        assert is_locked(k, png(graph=direct)), "the photo itself reaches the model"
        k.page.set_input_files("#photo", [])
        k.page.select_option("#model", FLUX)
        assert k.page.is_disabled("#pose")
        k.gallery(next(iter(k.pictures)))
        k.page.click("#toPose")
        k.page.wait_for_function("model => document.querySelector('#model').value === model", arg=KREA)
        assert k.page.is_enabled("#pose") and k.page.is_visible("#poseShown")


def test_zweites_bild():
    """Two figures meet in one picture, but only if both are proven to be invented."""
    with kopfkino() as k:
        own, = k.create("Eine Frau")
        k.create("Ein Mann")
        woman, man = k.pictures
        assert k.page.is_hidden("#secondBox")
        assert is_locked(k, png()) and k.page.is_disabled("#second"), "with a photo first"
        k.gallery(woman)
        assert k.page.is_hidden("#toSecond")
        k.page.click("#editWhole")
        k.page.wait_for_selector("#second:enabled")
        k.page.set_input_files("#second", file("foto.png", png()))
        k.wait_text("#secondInfo", "echte Person")
        assert k.page.evaluate("document.querySelector('#second').files.length") == 0
        k.gallery(man)
        k.page.click("#toSecond")
        k.page.wait_for_selector("#secondShown", state="visible")
        one, two = k.page.evaluate("['#preview', '#secondShown'].map(x => document.querySelector(x).getBoundingClientRect().toJSON())")  # at once, the page still scrolls
        assert one["y"] == two["y"] and one["x"] + one["width"] <= two["x"] and abs(two["width"] - two["height"]) < 1, (one, two)
        k.page.select_option("#format", "3:2")
        for model in (KREA, FLUX, KLEIN, QWEN):
            k.page.select_option("#model", model)
            g, = k.create("Beide gehen spazieren")
            readers = {x: {y["class_type"] for y in g.values() if [x, 0] in y["inputs"].values()} for x in ("photo", "photo2")}
            assert readers["photo"] == readers["photo2"] and readers["photo"], (model, readers)
            assert g["photo"]["inputs"]["image"] != g["photo2"]["inputs"]["image"]
            assert "image 2 together" in g["prompt"]["inputs"].get("text", g["prompt"]["inputs"].get("prompt"))
            links = [v[0] for x in g.values() for v in x["inputs"].values() if isinstance(v, list)]
            assert all(x in g for x in links) and set(g) - {"save"} <= set(links) | {"latent"}, (model, set(g) - set(links))
        k.gallery(list(k.pictures)[-1])
        assert "aus zwei Bildern" in k.text("#facts") and "image 1" not in k.text("#facts")
        k.page.click("#close")
        # Even past the locks of the form the job itself is refused
        assert k.page.evaluate("""async model => {
            const own = document.querySelector("#photo").files[0], photo = new File([await (await fetch("/api/view?type=temp&filename=a")).blob()], "foto.png");
            try { await create(own, "x", false, "normal", 1, {}, [], model, { seed: "1", second: photo }, {}); return false; } catch (e) { return e.message.includes("wenn beide hier"); }
        }""", KREA)
        # One checked and one unchecked picture prove nothing
        half = copy.deepcopy(g)
        del half["photo2"]["_meta"]
        assert not is_locked(k, png(graph=g))
        assert is_locked(k, png(graph=half))
        assert k.page.is_hidden("#secondShown"), "it does not count with a photo first"


def test_zwei_anhaken():
    with kopfkino() as k:
        k.page.select_option("#model", SDXL)  # cannot use pictures, so the page has to change it
        k.create("Eine Frau")
        k.create("Ein Mann")
        woman, man = k.pictures
        k.pictures["foto.png"] = png()

        def choose(*names):
            k.gallery()
            for name in names:
                k.page.hover(f'#thumbs > div[data-name="{name}"]')
                k.page.check(f'#thumbs > div[data-name="{name}"] [type=checkbox]')

        def files():
            return k.page.evaluate("['#photo', '#second'].map(x => document.querySelector(x).files[0]?.name)")
        choose(woman)
        assert k.page.is_hidden("#pairSelected"), "one is not enough"
        choose(woman, "foto.png")
        k.page.click("#pairSelected")
        k.wait_text("#deleteInfo", "nicht mit Fotos")
        assert files() == [None, None]
        for first, second in ((woman, man), (man, woman)):  # as ticked, not as shown
            choose(first, second)
            k.page.click("#pairSelected")
            k.page.wait_for_selector("#selection", state="hidden")
            assert files() == [first, second], files()
        assert k.value("#model") == KREA
        g, = k.create("Beide gehen spazieren")
        assert "photo2" in g

        def remove(field):
            k.page.click(f'.picked button[data-field="{field}"]')
        tick(k, "stil.safetensors")
        remove("photo")
        k.page.wait_for_selector("#second:enabled")
        assert files() == [woman, None] and k.page.is_visible("#preview") and k.page.is_hidden("#secondShown"), "the second one moves up"
        choose(man, woman)
        k.page.click("#pairSelected")
        k.page.wait_for_selector("#selection", state="hidden")
        remove("second")
        assert files() == [man, None]
        k.page.set_input_files("#pose", file("p.png", png()))
        remove("photo")
        assert files() == [None, None] and k.page.is_hidden("#preview") and k.page.is_hidden("#secondBox")
        assert k.page.is_visible("#poseShown") and k.value("#scene") == "Beide gehen spazieren", "everything else stays"
        assert k.page.is_checked('.lora[data-name="stil.safetensors"] [type=checkbox]')
        remove("pose")
        assert k.page.is_hidden("#poseShown") and "LoadImage" not in kinds(k.create()[0])


def test_uebernehmen():
    """The settings of a picture lead to exactly the same job again."""
    with kopfkino() as k:
        for model, lora in ((KREA, "stil.safetensors"), (SDXL, "alt.safetensors")):
            k.clear()
            k.page.select_option("#model", model)
            if model == KREA:
                k.page.select_option("#mode", "rebalance")
            tick(k, lora, "0.6")
            k.page.select_option("#format", "3:4")
            first, = k.create("Ein Haus")
            k.clear()
            assert k.value("#scene") == "" and not k.page.locator(".lora :checked").count()
            k.gallery(list(k.pictures)[-1])
            k.page.click("#reuse")
            k.page.wait_for_function("document.querySelector('#scene').value && document.querySelector('#seed').value")
            again, = k.create()
            for g in (first, again):
                del g["save"]["inputs"]["filename_prefix"]
            assert first == again, (first, again)


def test_unpassende_lora():
    with kopfkino() as k:
        tick(k, "stil.safetensors")
        clean, = k.create("Ein Haus")
        name, = k.pictures
        k.gallery(name)
        button = k.page.locator("#facts button")
        assert not button.count() and "ohne Wirkung" not in k.text("#facts")
        g = copy.deepcopy(clean)
        g["lora1"] = {"class_type": "LoraLoaderModelOnly", "inputs": {"model": g["sample"]["inputs"]["model"], "lora_name": "alt.safetensors", "strength_model": 1}}
        g["sample"]["inputs"]["model"] = ["lora1", 0]
        k.pictures[name], k.found = png(graph=g), png(graph=clean)
        k.page.click("#close")
        k.gallery(name)
        assert button.text_content() == "Unpassende LoRA entfernen" and k.text("#facts").count("ohne Wirkung") == 1
        k.file_status = 405
        button.click()
        k.wait_text("#viewerInfo", "neu gestartet")
        k.file_status = 200
        button.click()
        k.page.wait_for_function("!document.querySelector('#facts').textContent.includes('ohne Wirkung')")
        assert k.posts[-1] == ("drop-loras", {"name": name, "loras": ["alt.safetensors"]})
        k.page.wait_for_function("document.querySelector('#facts').textContent.includes('stil')")
        assert not button.count() and k.page.is_hidden("#viewerInfo")


def test_kommentar():
    """An own note in the picture: saved on leaving the field, found by the search, and Del only deletes letters there."""
    with kopfkino() as k:
        page = k.page
        k.create("Ein Baum")
        k.create("Ein Haus")
        tree, house = k.pictures
        k.pictures["foto.jpg"] = b"\xff\xd8\xff" + bytes(20)
        k.gallery(tree)
        page.wait_for_selector("#comment")
        page.fill("#comment", "Schönste Äste 🌳")
        page.press("#comment", "Home")
        page.keyboard.press("Delete")
        page.keyboard.press("ArrowRight")
        assert k.value("#comment") == "chönste Äste 🌳" and page.is_visible("#viewer") and not k.stored.get("/userdata/picture-trash.json")
        k.file_status = 405
        page.focus("#close")
        k.wait_text("#commentInfo", "neu gestartet")
        k.file_status = 200
        page.focus("#comment")
        page.keyboard.press("Escape")
        page.wait_for_function("!document.querySelector('#viewer').open")
        page.wait_for_timeout(200)
        assert k.posts[-1] == ("comment", {"name": tree, "text": "chönste Äste 🌳"})
        page.fill("#byText", "schönste")
        assert k.shown() == []
        page.fill("#byText", "chönste ä")
        assert k.shown() == [tree]
        page.fill("#byText", "")
        k.gallery(tree)
        page.wait_for_function("document.querySelector('#comment').value === 'chönste Äste 🌳'")
        count = len(k.posts)
        page.click("#newer")
        page.wait_for_function("document.querySelector('#comment').value === ''")
        page.click("#close")
        page.wait_for_timeout(100)
        assert len(k.posts) == count, "nothing was changed"
        assert not is_locked(k, k.pictures[tree]), "still known as made from text"


def test_bilder():
    with kopfkino() as k:
        k.create("Ein Baum")
        k.page.select_option("#model", FLUX)
        k.create("Ein Haus am Meer")
        tree, house = k.pictures
        k.gallery()
        assert k.shown() == [house, tree]
        k.page.fill("#byText", "meer")
        k.wait_text("#galleryInfo", "1 von 2")
        assert k.shown() == [house]
        k.page.fill("#byText", "")

        def click(name, what):
            k.page.hover(f'#thumbs > div[data-name="{name}"]')
            k.page.click(f'#thumbs > div[data-name="{name}"] {what}')
        click(tree, ".star")
        k.page.check("#byStar")
        k.wait_text("#galleryInfo", "1 von 2")
        assert k.shown() == [tree] and k.stored["/userdata/favorites.json"] == {tree: True}
        k.page.uncheck("#byStar")
        click(tree, ".bin")
        k.page.wait_for_function("document.querySelectorAll('#thumbs > div:not([hidden])').length === 1")
        assert k.shown() == [house] and not k.deleted, "the own bin deletes no file"
        k.page.click("#folders button:has-text('Papierkorb')")
        assert k.shown() == [tree]
        click(tree, ".bin")
        k.page.wait_for_function("document.querySelectorAll('#thumbs > div').length === 1")
        assert k.deleted == [tree]


def test_unterordner():
    with kopfkino() as k:
        page, stored = k.page, lambda: k.stored["/userdata/picture-folders.json"]
        for text in ("Ein Baum", "Ein Haus", "Ein See"):
            k.create(text)
        tree, house, lake = k.pictures
        k.stored["/userdata/picture-folders.json"] = {"Mia": [tree, house], "Mia 2": [], "Strand": [lake]}
        k.gallery()

        def tag(key):
            return f"#folders button[data-tag='{key}']"

        def texts():
            return [x.inner_text() for x in page.query_selector_all("#folders button")]
        page.click(tag("f:Strand"))
        page.dblclick(tag("f:Strand"))
        page.wait_for_selector(tag("f:Strand") + ".start")
        page.select_option("#folderInto", "f:Mia")
        page.wait_for_selector(tag("f:Mia/Strand") + ".start")
        assert stored() == {"Mia": [tree, house], "Mia 2": [], "Mia/Strand": [lake]}, stored()
        assert k.shown() == [lake] and page.get_attribute(tag("f:Mia"), "aria-pressed") == "true"
        page.click(tag("f:Mia"))
        assert k.shown() == [lake, house, tree], "with everything below it"
        assert texts() == ["Alle (3)", "Ohne Ordner (0)", "Mia (3)", "Mia 2 (0)", "Ohne Unterordner (2)", "Strand (1)"], texts()
        # A new one straight from the selection, a slash is no way to a deeper one
        page.click(tag("n:Mia"))
        assert k.shown() == [house, tree]
        page.check(f'#thumbs > div[data-name="{tree}"] input')
        page.evaluate("prompt = () => ' Wald / Wiese '")
        page.select_option("#moveSelected", "sub")
        page.wait_for_selector(tag("f:Mia/Wald - Wiese"))
        assert stored()["Mia/Wald - Wiese"] == [tree] and k.shown() == [house]
        # Renaming the upper one takes the others along, also the one it starts with
        page.click(tag("f:Mia"))
        page.evaluate("prompt = () => 'mia 2'")
        page.click("#folderRename")
        k.wait_text("#deleteInfo", "gibt es schon")
        page.evaluate("prompt = () => 'Kim'")
        page.click("#folderRename")
        page.wait_for_selector(tag("f:Kim/Strand") + ".start")
        assert sorted(stored()) == ["Kim", "Kim/Strand", "Kim/Wald - Wiese", "Mia 2"], stored()
        # Deeper still, then away with the middle one
        page.click(tag("f:Kim/Strand"))
        page.evaluate("prompt = () => 'Abend'")
        page.click("#folderSub")
        page.wait_for_selector(tag("f:Kim/Strand/Abend") + "[aria-pressed=true]")
        page.click(tag("f:Kim/Strand"))
        page.click("#folderDelete")
        page.wait_for_function("!document.querySelector('#folders').textContent.includes('Strand')")
        assert stored() == {"Kim": [house, lake], "Mia 2": [], "Kim/Wald - Wiese": [tree]}, stored()
        page.click("#folderDelete")
        page.wait_for_function("!document.querySelector('#folders').textContent.includes('Kim')")
        assert stored() == {"Mia 2": []} and len(k.shown()) == 3 and not k.deleted
        assert not k.errors, k.errors


def test_explorer():
    """Two panes to sort pictures and folders by dragging or with keys."""
    with kopfkino() as k:
        page, press, asked = k.page, k.page.keyboard.press, []
        page.on("dialog", lambda d: asked.append(d.message))
        for text in ("Eins", "Zwei", "Drei", "Vier"):
            k.create(text)
        one, two, three, four = k.pictures
        k.stored["/userdata/picture-folders.json"] = {"Mia": [one], "Mia/Strand": [], "Wald": []}
        k.gallery()
        page.click("#explorerOpen")
        left, right = page.locator(".pane").nth(0), page.locator(".pane").nth(1)

        def row(pane, place):
            return pane.locator(f'[data-place="{place}"]')

        def tile(pane, name):
            return pane.locator(f'[data-name="{name}"]')

        def names(pane, only=""):
            return [x.get_attribute("data-name") for x in pane.locator(f".paneList > div{only}").all()]

        def stored(**wanted):
            wanted = {x.replace("__", "/"): sorted(y) for x, y in wanted.items()}
            page.wait_for_function("wanted => JSON.stringify(Object.entries(folders.all).map(([x, y]) => [x, [...y].sort()]).sort()) === JSON.stringify(Object.entries(wanted).sort())", arg=wanted)
            assert {x: sorted(y) for x, y in k.stored["/userdata/picture-folders.json"].items()} == wanted

        def undo():
            page.click("#explorerUndo")
            k.wait_text("#explorerInfo", "Rückgängig gemacht")
        assert names(left) == [four, three, two, one] and names(right) == [one] and right.locator("h3").inner_text() == "Mia 1 Bild"
        # Marking as in Windows; dragging one of them takes all along, an unmarked one goes alone
        row(left, "none").click()
        tile(left, four).click()
        tile(left, two).click(modifiers=["Shift"])
        tile(left, three).click(modifiers=["Control"])
        assert names(left, "[aria-selected=true]") == [four, two]
        tile(left, four).drag_to(row(left, "f:Mia/Strand"))
        stored(Mia=[one], Mia__Strand=[four, two], Wald=[])
        k.wait_text("#explorerInfo", "2 Bilder verschoben: Mia › Strand")
        assert names(left) == [three]
        tile(left, three).drag_to(right.locator(".paneList"))
        stored(Mia=[one, three], Mia__Strand=[four, two], Wald=[])
        assert names(right) == [three, one], "only what lies directly in it"
        # Back again, step by step, each to where it was
        row(left, "all").click()
        left.locator(".every").click()
        left.locator(".move").click()
        stored(Mia=[one, two, three, four], Mia__Strand=[], Wald=[])
        undo()
        stored(Mia=[one, three], Mia__Strand=[four, two], Wald=[])
        undo()
        undo()
        stored(Mia=[one], Mia__Strand=[], Wald=[])
        assert page.is_disabled("#explorerUndo")
        # Nothing goes to "Alle", no folder into itself
        tile(right, one).drag_to(row(right, "all"))
        row(left, "f:Mia").drag_to(row(left, "f:Mia/Strand"))
        page.wait_for_timeout(100)
        stored(Mia=[one], Mia__Strand=[], Wald=[])
        # A folder takes its pictures and subfolders along, and the other pane stays in it
        row(left, "f:Mia").drag_to(row(left, "f:Wald"))
        stored(Wald=[], Wald__Mia=[one], Wald__Mia__Strand=[])
        assert right.locator("h3").inner_text() == "Wald › Mia 1 Bild, 1 markiert" and names(right) == [one]
        row(right, "f:Wald/Mia").drag_to(row(right, "all"))
        stored(Wald=[], Mia=[one], Mia__Strand=[])
        # Folding
        row(left, "f:Mia").locator(".twist").click()
        assert row(left, "f:Mia/Strand").count() == 0 and row(right, "f:Mia/Strand").count() == 1
        row(left, "f:Mia").click()
        press("ArrowRight")
        assert row(left, "f:Mia/Strand").count() == 1
        # New, renamed and deleted with keys; the pictures survive
        page.evaluate("prompt = () => 'Kim'")
        press("F2")
        stored(Wald=[], Kim=[one], Kim__Strand=[])
        assert left.locator("h3").inner_text() == "Kim 1 Bild" and right.locator("h3").inner_text().startswith("Kim ")
        page.evaluate("prompt = () => 'Wald'")
        press("F2")
        page.wait_for_timeout(100)
        assert page.evaluate("folderNames()") == ["Kim", "Kim/Strand", "Wald"]
        k.stored["/userdata/picture-folders.json"]["Wald"] = []
        page.evaluate("prompt = () => 'Abend'")
        press("F7")
        stored(Wald=[], Kim=[one], Kim__Strand=[], Kim__Abend=[])
        assert left.locator("h3").inner_text() == "Kim › Abend 0 Bilder"
        row(left, "f:Kim").focus()
        page.keyboard.press("Enter")
        press("Delete")
        stored(Wald=[])
        assert len(asked) == 1 and "mit allen Unterordnern" in asked[0] and left.locator("h3").inner_text().startswith("Alle")
        # Pictures with keys, the bin and back
        tile(left, four).focus()
        press("Space")
        press("Shift+ArrowRight")
        assert names(left, "[aria-selected=true]") == [four, three]
        press("Enter")
        page.wait_for_selector("#zoom[open]")
        press("Escape")
        page.wait_for_selector("#zoom", state="hidden")
        assert page.is_visible("#explorer")
        press("Delete")
        page.wait_for_function("Object.keys(trash.all).length === 2")
        assert names(left) == [two, one] and len(asked) == 1 and not k.deleted
        press("Control+z")
        page.wait_for_function("Object.keys(trash.all).length === 0")
        row(right, "f:Wald").click()
        tile(left, one).drag_to(row(left, "trash"))
        page.wait_for_function("Object.keys(trash.all).length === 1")
        row(left, "trash").click()
        tile(left, one).drag_to(right.locator(".paneList"))
        stored(Wald=[one])
        page.wait_for_function("Object.keys(trash.all).length === 0")
        # A failure is said here, not behind the window
        page.evaluate("folders.change = () => Promise.reject(), 0")
        tile(right, one).drag_to(row(right, "none"))
        k.wait_text("#explorerInfo", "nicht gespeichert")
        assert names(right) == [one]
        press("Escape")
        page.wait_for_selector("#explorer", state="hidden")
        assert page.evaluate("document.querySelector('#gallery').open")
        # Also while "Meine Bilder" is closed, which it is again afterwards; it starts with the chosen folder
        page.evaluate("document.querySelector('#gallery').open = false")
        page.reload()
        k.ready()
        k.stored["/userdata/page-settings.json"] = {"startFolder": "f:Wald"}
        page.click("#explorerOpen")
        page.wait_for_selector("#explorer[open]")
        assert left.locator("h3").inner_text() == "Wald 1 Bild" and names(left) == [one]
        page.click("#explorerClose")
        page.wait_for_function("!document.querySelector('#gallery').open && !document.querySelector('#thumbs').children.length")
        # Without the program the reason is shown instead of an empty window
        page.route("**/internal/files/output*", lambda route: route.abort())
        page.click("#explorerOpen")
        page.wait_for_function("document.activeElement.parentElement.id === 'gallery'")
        assert page.is_hidden("#explorer") and page.is_enabled("#explorerOpen") and "geladen" not in k.text("#galleryInfo")


def test_exportieren():
    """All pictures with their folders as real ones, readable; again into the same place only what is missing."""
    with kopfkino() as k:
        page = k.page
        for text in ("Eins", "Zwei", "Drei", "Vier"):
            k.create(text)
        one, two, three, four = k.pictures
        k.stored["/userdata/picture-folders.json"] = {"Mia: 1?": [one], "Mia: 1?/Strand": [two], "Leer.": []}
        k.stored["/userdata/picture-trash.json"] = {four: True}
        page.evaluate("() => { window.showDirectoryPicker = () => navigator.storage.getDirectory(); }")

        def files():
            found = page.evaluate("""async () => { const found = {}, walk = async (box, path) => { for await (const [name, x] of box) {
                if (x.kind === "directory") { found[path + name + "/"] = []; await walk(x, path + name + "/"); } else found[path + name] = [...new Uint8Array(await (await x.getFile()).arrayBuffer())]; } };
                await walk(await navigator.storage.getDirectory(), ""); return found; }""")
            return {x: bytes(y) for x, y in found.items()}

        def export(said):
            page.evaluate("document.querySelector('#explorerInfo').textContent = ''")
            page.click("#exportGo")
            k.wait_text("#explorerInfo", said)
            page.wait_for_function("!exporting")
        page.click("#explorerOpen")
        page.wait_for_selector("#explorer[open]")
        export("3 Bilder neu.")
        everything = {three: k.pictures[three], "Mia- 1-/": b"", "Mia- 1-/" + one: k.pictures[one], "Mia- 1-/Strand/": b"", "Mia- 1-/Strand/" + two: k.pictures[two], "Leer/": b""}
        assert files() == everything
        export("0 Bilder neu, 3 schon da.")
        assert files() == everything
        # Changed since then: both stay, and the third time nothing is added. An empty leftover is filled
        before, k.pictures[one] = k.pictures[one], k.pictures[one] + b"x"
        page.evaluate("async name => { const root = await navigator.storage.getDirectory(); await root.removeEntry(name); await root.getFileHandle(name, { create: true }); }", three)
        export("2 Bilder neu, 1 schon da.")
        everything |= {"Mia- 1-/" + one.replace(".png", " (2).png"): k.pictures[one]}
        assert files() == everything and before == everything["Mia- 1-/" + one]
        export("0 Bilder neu, 3 schon da.")
        # Stopped, with one that cannot be read, and with a full disk
        kept = k.pictures.pop(two)
        export("Nicht dabei: 1. 1×: Die Datei ist nicht mehr im Ordner.")
        k.pictures[two] = kept
        page.evaluate("full = FileSystemFileHandle.prototype.createWritable, FileSystemFileHandle.prototype.createWritable = async () => { throw new DOMException('', 'QuotaExceededError'); }, 0")
        page.evaluate("async name => (await navigator.storage.getDirectory()).removeEntry(name)", three)
        export("Export abgebrochen. Der Platz auf dem Laufwerk reicht nicht.")
        assert three not in files(), "no empty file that looks like a copy"
        page.evaluate("FileSystemFileHandle.prototype.createWritable = full, 0")
        page.evaluate("read = readPicture, readPicture = name => { document.querySelector('#exportGo').click(); return read(name); }, 0")
        export("Nicht dabei: 2.")
        assert k.text("#explorerInfo").startswith("Export abgebrochen. Unverschlüsselt")
        page.evaluate("readPicture = read, 0")
        assert k.text("#exportGo") == "Alle exportieren …"
        export("Export fertig.")
        assert files() == everything
        # Closed meanwhile, the result waits there
        page.click("#exportGo")
        page.evaluate("document.querySelector('#explorer').close()")
        page.wait_for_function("!exporting && !document.querySelector('#explorer').open")
        page.click("#explorerOpen")
        page.wait_for_selector("#explorer[open]")
        assert "3 schon da" in k.text("#explorerInfo") and page.is_visible("#explorerInfo")


def test_startordner():
    with kopfkino() as k:
        page, meer = k.page, "#folders button[data-tag='f:Meer']"
        k.create("Ein Baum")
        k.create("Ein Haus am Meer")
        tree, house = k.pictures
        k.stored["/userdata/picture-folders.json"] = {"Meer": [house]}
        k.gallery()
        assert k.shown() == [house, tree]
        page.dblclick(meer)
        page.wait_for_selector(meer + ".start")
        assert k.text(meer) == "Meer (1)" and "Startordner" in page.get_attribute(meer, "aria-label")
        page.click("#folders button[data-tag='all']")
        k.gallery()
        assert k.shown() == [house]
        page.reload()
        k.ready()
        page.wait_for_selector("#thumbs > div:not([hidden])")
        assert k.shown() == [house], "also after loading the page again"
        k.wait_text("#galleryInfo", "Neueste")
        page.evaluate("prompt = () => 'See'")
        page.click("#folderRename")
        page.wait_for_selector("#folders button[data-tag='f:See'].start")
        page.dblclick("#folders button[data-tag='all']")
        page.wait_for_function("!document.querySelector('#folders .start')")
        k.gallery()
        assert k.shown() == [house, tree]


def test_kopieren():
    with kopfkino() as k:
        k.create("Ein Baum")
        k.create("Ein Haus")
        one, two = k.pictures
        # The browser's own private folder stands in for the one a person would choose
        k.page.evaluate("() => { window.showDirectoryPicker = () => navigator.storage.getDirectory(); }")

        def files():
            return k.page.evaluate("""async () => { const found = {}; for await (const [name, x] of await navigator.storage.getDirectory()) found[name] = [...new Uint8Array(await (await x.getFile()).arrayBuffer())]; return found; }""")
        k.gallery()
        for name in (one, two):
            k.page.hover(f'#thumbs > div[data-name="{name}"]')
            k.page.check(f'#thumbs > div[data-name="{name}"] [type=checkbox]')
        k.page.click("#copySelected")
        k.wait_text("#deleteInfo", "2 Bilder sind unverschlüsselt")
        assert {x: bytes(y) for x, y in files().items()} == k.pictures
        k.gallery(one)
        k.page.click("#copyShown")
        k.wait_text("#viewerInfo", "1 Bild ist")
        assert set(files()) == {one, two, one.replace(".png", " (2).png")}, "nothing is overwritten"
        k.page.evaluate("() => { window.showDirectoryPicker = async () => { throw new DOMException('', 'AbortError'); }; }")
        k.page.evaluate("document.querySelector('#viewerInfo').hidden = true")
        k.page.click("#copyShown")
        assert k.page.is_hidden("#viewerInfo") and k.page.is_enabled("#copyShown")


def test_alle_auswaehlen():
    with kopfkino() as k:
        for text in ("Ein Baum", "Ein Haus am Meer", "Ein Boot am Meer"):
            k.create(text)
        tree, house, boat = k.pictures
        k.gallery()
        ticks = "[...document.querySelectorAll('#thumbs :checked')].map(x => x.closest('div').dataset.name)"
        k.page.fill("#byText", "meer")
        k.wait_text("#galleryInfo", "2 von 3")
        k.page.check(f'#thumbs > div[data-name="{boat}"] input')
        assert k.text("#selectAll") == "Alle 2"
        k.page.click("#selectAll")
        assert k.page.evaluate(ticks) == [boat, house] and k.text("#selected") == "2 ausgewählt" and k.page.is_hidden("#selectAll"), "nothing that is not shown"
        k.page.fill("#byText", "")
        k.wait_text("#galleryInfo", "3 Bilder")
        assert k.text("#selectAll") == "Alle 3"
        k.page.fill("#byText", "baum")
        k.wait_text("#galleryInfo", "1 von 3")
        assert k.page.evaluate(ticks) == [] and k.page.is_hidden("#selection")


def test_leiste():
    with kopfkino() as k:
        k.create("Ein Baum")
        k.create("Ein Haus")
        k.gallery()
        k.page.evaluate("() => { document.querySelector('#shareSelected').hidden = false; }")  # the longest it gets
        for name in k.pictures:
            k.page.hover(f'#thumbs > div[data-name="{name}"]')
            k.page.check(f'#thumbs > div[data-name="{name}"] [type=checkbox]')

        k.page.evaluate("() => { Object.assign(document.querySelector('#selectAll'), { hidden: false, textContent: 'Alle 494' }); }")

        def bar(width):
            k.page.set_viewport_size({"width": width, "height": 900})
            k.page.wait_for_function("width => innerWidth === width", arg=width)
            k.page.evaluate("new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r)))")  # the resize event comes with the next frame
            return k.page.evaluate("""() => { const bar = document.querySelector("#selection"), all = [...bar.children].filter(x => x.offsetParent), middle = all.map(x => { const r = x.getBoundingClientRect(); return Math.round((r.top + r.bottom) / 2); });
                return [Math.max(...middle) - Math.min(...middle) < 4, parseFloat(getComputedStyle(bar).fontSize), all.at(-1).getBoundingClientRect().right <= bar.getBoundingClientRect().right + 1, document.documentElement.scrollWidth <= innerWidth]; }""")
        sizes = []
        for width in (1900, 1517, 1300):
            row, size, inside, fits = bar(width)
            assert row and inside and fits, (width, size)
            sizes.append(size)
        assert sizes[0] >= 13 and sizes == sorted(sizes, reverse=True) and sizes[-1] < 14, sizes
        assert bar(390)[1:] == [14, True, True]
        assert bar(1900)[:2] == [True, sizes[0]], "grows again"


def test_trainingsbilder():
    """From one invented figure to pictures with captions; nothing of the kind for photos."""
    with kopfkino() as k:
        page = k.page
        k.create("Ein Mann in Badehose")
        name, = k.pictures
        k.pictures["foto.png"] = png()
        k.gallery("foto.png")
        page.click("#toSeries")
        k.wait_text("#viewerInfo", "nicht mit Fotos")
        assert not page.evaluate("document.querySelector('#photo').files.length")
        page.click("#close")
        page.select_option("#model", SDXL)  # cannot use pictures
        # A small head: first a portrait, made from the head and shoulders only
        name = "figur.png"
        k.pictures[name] = png(1080, 1920, k.jobs[0])
        k.found = png(1080, 1920, spot=(340, 190, 200, 260))
        k.gallery(name)
        page.click("#toSeries")
        k.wait_text("#seriesInfo", "Augen würden unscharf")
        assert k.jobs[-1]["words"]["inputs"]["text"] == "head:20"
        page.click("#seriesPortrait")
        k.wait_text("#notes", "nur der Ausschnitt")
        assert k.text("#go") == "4 Bilder erstellen" and page.evaluate("document.querySelector('#preview').decode().then(() => [document.querySelector('#preview').naturalWidth, document.querySelector('#preview').naturalHeight])") == [1024, 1024]
        crop = page.evaluate("crops.get(document.querySelector('#photo').files[0])")
        assert crop["width"] == crop["height"] == 546 and crop["x"] <= 340 and crop["x"] + 546 >= 540 and crop["y"] <= 190 and crop["y"] + 546 >= 450, crop
        portrait = k.create(jobs=4)[0]
        assert portrait["photo"]["_meta"] and struct.unpack(">II", k.uploads["eingabe.png"][16:24]) == (1024, 1024)
        assert page.is_hidden("#trainMade")

        # A large one, like on that portrait: the build has to be chosen, and no line asks for clothes nobody can see
        last = list(k.pictures)[-1]
        k.found = png(1024, 1024, spot=(300, 100, 400, 500))
        k.gallery(last)
        page.click("#toSeries")
        k.wait_text("#seriesInfo", "groß genug")
        page.click("#seriesGo")
        assert page.is_visible("#series"), "without a build"
        page.select_option("#body", label="Sportlich")
        assert page.is_hidden("#figure")
        assert page.is_disabled("#around") and k.text("#setsInfo") == "Zusammen: 24 Bilder"
        page.uncheck("#daily")
        assert "mindestens eine" in k.text("#setsInfo")
        page.click("#seriesGo")
        assert page.is_visible("#series"), "nothing chosen"
        page.check("#daily")
        page.check("#underwear")
        page.click("#seriesGo")
        assert page.is_visible("#series"), "underwear without man or woman"
        page.select_option("#figure", "woman")
        page.check("#angles")
        page.click("#seriesGo")
        k.wait_text("#notes", "Alles ist eingetragen")
        assert k.value("#like") == "strong" and "athletic" in k.value("#scene") and "original outfit" not in k.value("#scenes") and "athletic" not in k.value("#scenes")
        assert "an adult woman" in k.value("#scene") and k.value("#scenes").count("bra and matching briefs") == 8 and "no shirt" not in k.value("#scenes") and "[" not in k.value("#scenes") and k.value("#scenes").count("\n") == 35
        assert k.value("#scenes").count("from slightly above") == k.value("#scenes").count("from slightly below") == 2 and k.text("#go") == "36 Bilder erstellen"
        page.evaluate("() => { document.querySelector('#angles').checked = document.querySelector('#underwear').checked = false; }")
        k.clear()
        page.select_option("#model", SDXL)
        k.found = png(1080, 1920, spot=(340, 190, 200, 260))
        k.gallery(name)
        page.click("#toSeries")
        k.wait_text("#seriesInfo", "Augen würden unscharf")
        page.select_option("#body", "same")
        page.click("#seriesGo")
        page.wait_for_function("document.querySelector('#scenes').value.includes('original outfit')")
        assert page.evaluate("crops.get(document.querySelector('#photo').files[0])") is None
        scenes = k.value("#scenes").split("\n")
        assert len(scenes) == len(set(scenes)) == 24 and k.value("#like") == "normal" and k.text("#go") == "24 Bilder erstellen"
        page.evaluate("() => { const wait = setTimeout; window.setTimeout = (f, ms, ...x) => wait(f, Math.min(ms, 20), ...x); }")
        made = k.create(jobs=24)
        for g, scene in zip(made, scenes):
            assert g["photo"]["_meta"] and g["save"]["_meta"]["title"] == scene and scene in json.dumps(g["prompt"])
            assert g["latent"]["inputs"]["width"] == g["latent"]["inputs"]["height"], g["latent"]
        page.click("#trainMade")
        page.wait_for_selector("#trainer[open]")
        captions = "[...document.querySelectorAll('#trainRows textarea')].map(x => x.value)"
        assert page.evaluate(captions) == scenes
        page.click("#trainRows .picked button >> nth=1")
        assert k.text("#trainSave") == "23 Bilder speichern"
        page.click("#trainRows img >> nth=0")
        page.wait_for_selector("#zoom[open]")
        page.keyboard.press("ArrowRight")
        assert page.evaluate("document.querySelector('#zoomed').src === document.querySelectorAll('#trainRows img')[1].src")
        page.click("#zoomClose")
        page.fill("#trainName", "Figur")
        page.fill("#trainWord", "kinolook7 man")
        page.click("#trainSave")
        k.wait_text("#trainInfo", "23 Bilder mit Beschreibung gespeichert")
        sent = k.posts[-1][1]["pictures"]
        assert len(sent) == 23 and sent[0]["text"] == "kinolook7 man, " + scenes[0] and sent[1]["text"].endswith(scenes[2])
        page.click("#trainClose")
        k.open()  # the captions are in the pictures, not only in the page
        k.gallery()
        last = list(k.pictures)[-1]
        page.hover(f'#thumbs > div[data-name="{last}"]')
        page.check(f'#thumbs > div[data-name="{last}"] [type=checkbox]')
        page.click("#trainSelected")
        page.wait_for_selector("#trainer[open]")
        assert page.evaluate(captions) == scenes[-1:]


def test_tasten():
    """Keys for the buttons of the open picture and of the ticked ones; never while writing."""
    with kopfkino() as k:
        page, press, asked = k.page, k.page.keyboard.press, []
        page.on("dialog", lambda d: asked.append(d.message))
        for text in ("Eins", "Zwei", "Drei", "Vier"):
            k.create(text)
        one, two, three, four = k.pictures

        def shown():
            return page.evaluate("document.querySelector('#viewer').open ? document.querySelector('#shown').alt : null")

        def shows(name):
            page.wait_for_function("name => (document.querySelector('#viewer').open ? document.querySelector('#shown').alt : null) === name", arg=name)

        def bin_is(*names):
            page.wait_for_function("names => Object.keys(trash.all).sort().join() === names", arg=",".join(sorted(names)))
            assert sorted(k.stored.get("/userdata/picture-trash.json", {})) == sorted(names)
        k.gallery(three)
        page.wait_for_selector("#reuseBox", state="visible")
        assert page.get_attribute("#star", "title") == "Taste F" and page.get_attribute("#toJpg", "title").endswith("Taste J")
        press("f")
        page.wait_for_selector("#star[aria-pressed=true]")
        press("Shift+F")
        press("Control+f")
        page.wait_for_timeout(100)
        assert page.get_attribute("#star", "aria-pressed") == "true"
        # Writing stays writing
        page.fill("#comment", "")
        page.focus("#comment")
        page.keyboard.type("fsjt")
        press("Delete")
        press("Control+z")
        assert shown() == three and page.is_hidden("#painter") and page.get_attribute("#star", "aria-pressed") == "true"
        page.fill("#comment", "")
        page.focus("#close")
        press("o")
        assert page.evaluate("document.activeElement.id") == "moveShown"
        press("Escape")
        page.evaluate("document.activeElement.blur()")
        assert shown() == three
        press("a")
        page.wait_for_selector("#painter[open]")
        press("j")  # belongs to the window on top
        page.click("#paintClose")
        page.click(f"#thumbs > div[data-name='{three}'] .open")
        shows(three)
        # Away without a question, on to the older one, at the end back to a newer one
        press("Delete")
        bin_is(three)
        shows(two)
        press("Delete")
        bin_is(three, two)
        shows(one)
        press("Delete")
        bin_is(three, two, one)
        shows(four)
        assert not asked and not k.deleted
        press("Control+z")
        bin_is(three, two)
        shows(one)
        assert "1 Bild zurückgeholt" in k.text("#viewerInfo")
        press("Shift+Delete")
        shows(four)
        assert len(asked) == 1 and k.deleted == [one]
        press("Control+z")
        bin_is(three)
        shows(two)
        press("Escape")
        page.wait_for_function("!document.querySelector('#viewer').open")
        # The ticked ones
        press("Delete")
        press("s")
        page.wait_for_timeout(100)
        assert len(asked) == 1 and page.locator("dialog[open]").count() == 0, "nothing ticked"
        page.check(f"#thumbs > div[data-name='{four}'] input")
        press("Control+a")
        assert k.text("#selected") == "2 ausgewählt"
        press("v")
        page.wait_for_selector("#duo[open]")
        press("Escape")
        page.wait_for_selector("#duo", state="hidden")
        assert k.text("#selected") == "2 ausgewählt", "only the window on top"
        page.focus("#byText")
        press("Delete")
        press("Control+a")
        page.evaluate("document.activeElement.blur()")
        press("Escape")
        assert page.is_hidden("#selection")
        page.check(f"#thumbs > div[data-name='{four}'] input")
        press("Control+a")
        press("Delete")
        bin_is(four, three, two)
        press("Control+z")
        bin_is(three)
        assert k.text("#importInfo") == "2 Bilder zurückgeholt." and len(asked) == 1
        # In the bin Del really deletes
        page.click("#folders button:has-text('Papierkorb')")
        page.click(f"#thumbs > div[data-name='{three}'] .open")
        shows(three)
        assert k.text("#trashShown") == "Wiederherstellen"
        press("Delete")
        page.wait_for_function("!document.querySelector('#viewer').open")
        bin_is()
        assert len(asked) == 2 and k.deleted == [one, three]


def test_ganzer_koerper():
    """Training pictures from two pictures of one figure: the face from one, the body from the other."""
    with kopfkino() as k:
        page = k.page
        k.create("Ein Mann, Porträt")
        k.create("Derselbe Mann am Strand")
        face, whole = k.pictures
        k.pictures["foto.png"] = png()
        k.found = png(1024, 1024, spot=(300, 100, 400, 500))
        k.gallery(face)
        page.click("#toSeries")
        k.wait_text("#seriesInfo", "groß genug")
        page.click("#bodyPick")
        assert page.locator("#pickerList button").count() == 2, "without the open picture"
        page.keyboard.press("Delete")
        page.keyboard.press("ArrowRight")
        page.click("#pickerList [aria-label='foto.png']")
        k.wait_text("#pickerInfo", "echte Person")
        assert page.is_visible("#picker") and page.is_hidden("#bodyShown")
        page.click(f"#pickerList [aria-label='{whole}']")
        page.wait_for_selector("#bodyShown", state="visible")
        assert page.is_disabled("#body") and page.is_hidden("#body") and k.value("#body") == "same" and page.is_enabled("#around")
        page.check("#around")
        page.click("#bodyClear")
        assert page.is_disabled("#around") and not page.is_checked("#around")
        assert page.is_hidden("#bodyShown") and page.is_enabled("#body") and k.value("#body") == ""
        page.click("#bodyPick")
        page.click(f"#pickerList [aria-label='{whole}']")
        page.wait_for_selector("#bodyShown", state="visible")
        page.uncheck("#daily")
        page.check("#around")
        page.select_option("#figure", "man")
        assert k.text("#setsInfo") == "Zusammen: 12 Bilder"
        page.click("#seriesGo")
        k.wait_text("#notes", "der Körper vom zweiten")
        k.wait_text("#secondInfo", "derselben Figur")
        assert page.evaluate("['photo', 'second'].map(x => document.getElementById(x).files[0].name)") == [face, whole]
        lines = k.value("#scenes").split("\n")
        assert len(set(lines)) == 12 and sum("full body" in x for x in lines) == 7 and sum("head outside" in x for x in lines) == 3 and sum("only the legs" in x for x in lines) == 2
        assert sum("boxer briefs" in x for x in lines) == 10 and "bra " not in k.value("#scenes") and "[" not in k.value("#scenes") and "adult man" in k.value("#scene")
        page.fill("#scenes", lines[0])
        for model in (KREA, FLUX, KLEIN, QWEN):
            page.select_option("#model", model)
            g, = k.create()
            text = g["prompt"]["inputs"].get("text", g["prompt"]["inputs"].get("prompt"))
            assert g["photo"]["_meta"] and g["photo2"]["_meta"] and "same single person" in text and "together in one" not in text, (model, text)
        # Close views come from the body picture alone, also when one is made again, here and after loading the run
        page.evaluate("() => { const wait = setTimeout; window.setTimeout = (f, ms, ...x) => wait(f, Math.min(ms, 20), ...x); }")
        page.fill("#scenes", lines[-1] + "\n" + lines[0])
        words = lambda g: g["prompt"]["inputs"].get("text", g["prompt"]["inputs"].get("prompt"))

        def right(close, full, note):
            assert "photo2" not in close and close["photo"]["_meta"]["source"] == whole and close["save"]["_meta"]["title"] == lines[-1], (note, close)
            assert lines[-1] in words(close) and "adult man" in words(close) and "image 1" not in words(close) and "face" not in words(close), (note, words(close))
            assert full["photo"]["_meta"]["source"] == face and full["photo2"]["_meta"]["source"] == whole and "same single person" in words(full), (note, full)
        for model in (FLUX, KLEIN, QWEN, KREA):
            page.select_option("#model", model)
            close, full = k.create(jobs=2)
            right(close, full, model)
        assert close["edit"]["inputs"]["ref_position"].startswith("beside") and close["edit"]["inputs"]["ref_boost"] == 2 and k.value("#like") == "strong", close["edit"]
        page.click("#variants button >> nth=0")
        again, = k.create(button="#again")
        right(again, full, "again")
        k.open()
        page.evaluate("() => { const wait = setTimeout; window.setTimeout = (f, ms, ...x) => wait(f, Math.min(ms, 20), ...x); }")
        k.gallery()
        page.wait_for_function("document.querySelector('#byRun').options.length > 2")
        page.select_option("#byRun", index=2)
        page.click("#runOpen")
        k.wait_text("#notes", "Trainingslauf mit")
        assert page.evaluate("['photo', 'second'].map(x => document.getElementById(x).files[0].name)") == [face, whole] and "same single person" in k.value("#scene") and set(k.value("#scenes").split("\n")) == {lines[0], lines[-1]}
        page.click(f'#variants button[title="{lines[-1]}"]')
        again, = k.create(button="#again")
        right(again, full, "loaded")
        page.select_option("#byRun", "")
        # The next figure starts without the old body
        k.gallery(face)
        page.click("#toSeries")
        page.wait_for_selector("#series[open]")  # the text below is still the old one until then
        k.wait_text("#seriesInfo", "groß genug")
        assert page.is_hidden("#bodyShown") and page.is_enabled("#body") and k.value("#body") == ""


def test_hinweise():
    """The settings of the model stand together, the LoRAs last. The "i" explains samplers and schedulers for the chosen model."""
    with kopfkino() as k:
        page = k.page
        order = ["model", "exact", "keep", "mode", "format", "size", "count", "loraFold", "pairFold", "actions"]
        assert page.evaluate("ids => [...document.querySelectorAll(ids.map(x => '#' + x).join())].map(x => x.id)", order) == order
        page.keyboard.press("Alt+Digit3")
        assert page.evaluate("document.activeElement.id") == "format"
        page.keyboard.press("Alt+Digit4")
        assert page.evaluate("document.activeElement.parentElement.id") == "loraFold"
        page.evaluate("""() => {
          document.querySelector("#exact").open = true;
          for (const [id, names] of [["sampler", ["res_multistep_cfg_pp"]], ["scheduler", ["simple", "karras"]]])
            for (const name of names) if (!has(id, name)) $(id).add(new Option(name));
        }""")
        def rows(which):
            page.click(f"#{which}Hint")
            page.wait_for_selector("#hints:popover-open")
            text = page.inner_text("#hints")
            page.click("#hints button")
            page.wait_for_selector("#hints", state="hidden")
            return text
        good, bad = rows("sampler").split("Besser nicht")
        assert "Krea 2" in good and good.index("euler") < good.index("er_sde") and "Vorgabe. Schnell" in good and "alle mit cfg_pp" in bad and "bringt nichts" in bad
        assert "karras" in rows("scheduler").split("Besser nicht")[1]
        page.select_option("#mode", "rebalance")
        text = rows("sampler")
        assert "mit Rebalance" in text and text.index("er_sde") < text.index("euler")
        # Every family has its table, and its default stands in the first row, once
        assert page.evaluate("""() => Object.keys(FAMILIES).filter(f => GOOD_SAMPLERS[f]?.[0][0] !== FAMILIES[f].sampler
          || schedulerHints(f)[0][1][0][0] !== (FAMILIES[f].scheduler ?? "simple"))""") == []


def test_warteliste():
    """Orders survive a reload and a new start, with their photos, and only once; encrypted if the pictures are."""
    with kopfkino() as k:
        page = k.page
        label = lambda: k.text("#waiting") if page.is_visible("#waiting") else ""
        kept = lambda: page.evaluate("keepQueue.then(() => inDb(all => all.getAll())).then(all => all.map(x => [x.iv !== null, new TextDecoder().decode(x.data)]))")
        k.create("Eine Frau")
        k.gallery(next(iter(k.pictures)))
        page.click("#editWhole")
        page.wait_for_function("document.querySelector('#photo').files.length")
        k.running = True
        before = len(k.jobs)
        page.fill("#scene", "Am Strand")
        page.select_option("#count", "3")
        page.evaluate("document.querySelector('#keep').checked = true, document.querySelector('#seed').value = '18446744073709551615'")
        page.click("#go")
        page.wait_for_function("running?.saved.job")
        k.clear()
        page.fill("#scene", "Ein Baum")
        page.click("#go")
        page.wait_for_selector("#waiting li")
        assert page.is_hidden("#resume") and len(k.jobs) == before + 1
        assert [x[0] for x in kept()] == [False, False] and "Am Strand" in kept()[0][1] and "Ein Baum" in kept()[1][1]
        # The job that is being made is taken over, not sent again
        page.reload()
        k.ready()
        page.wait_for_function("running?.saved.job")
        k.wait_text("#waiting", "Ein Baum")
        assert "Am Strand" not in label() and len(k.jobs) == before + 1
        k.running = False
        page.wait_for_function("!working && document.querySelector('#status').textContent.startsWith('Fertig')")
        made = k.jobs[before:]
        assert [x["prompt"]["inputs"].get("text", x["prompt"]["inputs"].get("prompt")) for x in made] == ["Am Strand"] * 3 + ["Ein Baum"]
        assert [x["sample"]["inputs"]["seed"] for x in made[:3]] == [2 ** 64 - 1, 0, 1] and all(x["photo"]["_meta"] for x in made[:3])
        assert kept() == [] and page.locator("#variants button").count() == 4
        # Finished pictures of the order come back too
        page.evaluate("""() => { const real = create; let count = 0; create = async (...x) => { if (count++) { await new Promise(() => {}); } return real(...x); }; }""")
        page.fill("#scene", "Ein Haus")
        page.select_option("#count", "2")
        page.click("#go")
        page.wait_for_function("running?.saved.done === 1")
        page.evaluate("keepQueue")
        page.reload()
        k.ready()
        page.wait_for_function("!working && document.querySelector('#status').textContent.startsWith('Fertig, 2 von 2')")
        assert page.locator("#variants button").count() == 2 and len(k.jobs) == before + 6
        # A new start waits for a click; the encrypted list shows nothing
        k.vault.update(on=True, ready=True)
        k.running = True
        page.fill("#scene", "Ein Geheimnis")
        page.select_option("#count", "1")
        page.click("#go")
        page.wait_for_function("running?.saved.job")
        page.click("#go")
        page.wait_for_selector("#waiting li")
        assert [x[0] for x in kept()] == [True, True] and not any("Geheimnis" in x[1] for x in kept())
        other = page.context.new_page()  # a second window leaves them alone
        other.route("**/*", k.answer)
        other.route_web_socket("**/ws*", lambda ws: None)
        other.goto(page.url)
        other.wait_for_function("document.querySelectorAll('.lora').length")
        other.wait_for_timeout(500)
        assert other.evaluate("waiting.length") == 0 and other.is_hidden("#resume")
        other.evaluate("window.onbeforeunload = null")
        page.goto("about:blank")
        k.running = False
        other.goto(other.url)
        other.wait_for_selector("#resume", state="visible")
        assert other.locator("#waiting li").count() == 2 and "warten noch" in other.text_content("#status")
        before = len(k.jobs)
        other.locator("#waiting button").nth(1).click()
        other.click("#resume")
        other.wait_for_function("!working && document.querySelector('#status').textContent.startsWith('Fertig')")
        assert len(k.jobs) == before, "the job was finished meanwhile"
        assert other.evaluate("keepQueue.then(() => inDb(all => all.getAll()))") == []
        # Without the key nothing readable is kept
        k.vault["ready"] = False
        k.running = True
        other.fill("#scene", "Ein Geheimnis")
        other.click("#go")
        other.wait_for_function("running?.saved.job")
        assert other.evaluate("keepQueue.then(() => inDb(all => all.getAll()))") == [] and other.evaluate("running.kept") is False
        k.running = False
        other.wait_for_function("!working")
        other.close()
        k.open()


def test_absturz():
    """If the program ends in the middle, the order goes back to the list and goes on after a click."""
    with kopfkino() as k:
        k.failure = "gone"
        k.page.fill("#scene", "Ein Baum")
        k.page.select_option("#count", "2")
        k.page.click("#go")
        k.page.wait_for_selector("#resume", state="visible", timeout=20000)
        assert "2 Bilder, Ein Baum" in k.text("#waiting") and "Weitermachen" in k.text("#status")
        k.failure = None
        k.page.click("#resume")
        k.page.wait_for_function("!working && document.querySelector('#status').textContent.startsWith('Fertig')")
        assert len(k.jobs) == 2 and k.page.is_hidden("#waiting") and k.page.is_hidden("#resume")


def test_werte_vergleichen():
    """One picture per value, everything else alike; the best one becomes the default of the model."""
    with kopfkino() as k:
        page = k.page
        page.evaluate("document.querySelector('#exact').open = true")
        page.select_option("#trial", "sampler")
        names = page.eval_on_selector_all("#trialNames input", "all => all.map(x => x.value)")
        assert names == ["euler", "er_sde", "res_multistep", "dpmpp_2m"] and "4 Bilder" in k.text("#go")
        page.uncheck("#trialNames input[value=dpmpp_2m]")
        made = k.create("Ein Baum", jobs=3)
        assert [x["sample"]["inputs"]["sampler_name"] for x in made] == names[:3] and len({x["sample"]["inputs"]["seed"] for x in made}) == 1
        page.locator("#variants button").nth(1).click()
        k.wait_text("#caption", "er_sde")
        page.click("#keepValue")
        k.wait_text("#keepValue", "Gemerkt")
        assert k.stored["/userdata/model-defaults.json"] == {KREA: {"sampler": "er_sde"}} and k.value("#sampler") == "er_sde"
        # The same value once more
        page.click("#again")
        page.wait_for_function("!working && document.querySelectorAll('#variants button').length === 4")
        assert k.jobs[-1]["sample"]["inputs"]["sampler_name"] == "er_sde"
        page.select_option("#trial", "steps")
        assert k.value("#trialList") == "8 12 16"
        page.fill("#trialList", "8")
        assert not page.evaluate("document.querySelector('#trialList').checkValidity()")
        page.fill("#trialList", "8 20")
        page.select_option("#count", "2")
        assert [x["sample"]["inputs"]["steps"] for x in k.create("Ein Baum", jobs=4)] == [8, 20, 8, 20]
        assert "20 Schritte" in k.text("#caption")
        # Only one comparison at a time, and another model brings its own names
        page.check('.lora[data-name="stil.safetensors"] [type=checkbox]')
        page.select_option("#compare", "stil.safetensors")
        assert k.value("#trial") == "" and page.is_hidden("#trialSteps")
        page.select_option("#trial", "scheduler")
        assert k.value("#compare") == ""
        page.select_option("#model", CHROMA)
        assert page.eval_on_selector_all("#trialNames input", "all => all.map(x => x.value)") == ["beta", "simple"]
        k.clear()
        assert k.value("#trial") == "" and page.is_hidden("#trialNames") and "Bild erstellen" == k.text("#go")


def test_eigene_vorlagen():
    """Model, LoRAs, style, format and values under a name, with or without the prompt."""
    with kopfkino() as k:
        page = k.page
        page.evaluate("window.prompt = () => 'Porträt'")
        page.select_option("#mode", "rebalance")
        page.fill("#multiplier", "2")
        page.check('.lora[data-name="stil.safetensors"] [type=checkbox]')
        page.fill('.lora[data-name="stil.safetensors"] [type=number]', "0.7")
        page.select_option("#format", "3:4")
        page.select_option("#style", index=1)
        page.evaluate("document.querySelector('#exact').open = true")
        page.fill("#steps", "11")
        wanted, = k.create("Ein Mann")
        page.uncheck("#setupPrompt")
        page.click("#setupSave")
        k.wait_text("#setupInfo", "Gespeichert")
        assert list(k.stored["/userdata/setups.json"]) == ["Porträt"] and "Ein Mann" not in str(k.stored["/userdata/setups.json"])
        k.open()
        page.wait_for_function("document.querySelector('#setup').options.length === 2")
        page.select_option("#model", FLUX)
        page.fill("#scene", "Ein Mann")
        page.select_option("#setup", "Porträt")
        k.wait_text("#setupInfo", "Geladen")
        assert k.value("#scene") == "Ein Mann" and k.value("#model") == KREA
        g, = k.create()
        for x in (g, wanted):
            x["sample"]["inputs"].pop("seed")
            x["save"]["inputs"].pop("filename_prefix")
        assert g == wanted
        assert not page.is_checked("#setupPrompt")
        # With the prompt, its scenes and the start value
        page.fill("#scene", "Eine Frau")
        page.evaluate("for (const x of ['#scenesFold', '#randomFold', '#exact']) document.querySelector(x).open = true")
        page.fill("#scenes", "[9:16] im Wald\nam See")
        page.fill("#random", "Haare: blond, rot")
        page.check("#english")
        page.fill("#seed", "77")
        page.check("#setupPrompt")
        page.evaluate("window.prompt = () => 'Alles'")
        page.click("#setupSave")
        k.wait_text("#setupInfo", "Gespeichert")
        k.open()
        page.wait_for_function("document.querySelector('#setup').options.length === 3")
        page.fill("#scene", "Nicht gespeichert")
        page.evaluate("() => { window.confirm = () => false; }")
        page.select_option("#setup", "Alles")
        page.wait_for_function("document.querySelector('#setup').value === ''")
        assert k.value("#scene") == "Nicht gespeichert", "asked first"
        page.evaluate("() => { window.confirm = () => true; }")
        page.select_option("#setup", "Alles")
        k.wait_text("#setupInfo", "mit Prompt")
        assert [k.value(x) for x in ("#scene", "#scenes", "#random", "#seed", "#steps")] == ["Eine Frau", "[9:16] im Wald\nam See", "Haare: blond, rot", "77", "11"] and page.is_checked("#english") and page.is_checked("#keep") and page.is_checked("#setupPrompt")
        assert "2 Bilder" in k.text("#go")
        page.evaluate("() => { window.confirm = () => false; }")
        page.select_option("#setup", "Porträt")  # one without a prompt never asks
        k.wait_text("#setupInfo", "bleibt")
        assert k.value("#scene") == "Eine Frau"
        page.evaluate("() => { window.confirm = () => true; }")
        page.select_option("#setup", "Alles")
        page.click("#setupDelete")
        k.wait_text("#setupInfo", "Gelöscht")
        # Real photos keep their lock
        page.fill("#scenes", "")
        page.set_input_files("#photo", file("x.png", png()))
        page.wait_for_selector("#origin:not([hidden])")
        page.select_option("#setup", "")
        page.select_option("#setup", "Porträt")
        k.wait_text("#setupInfo", "gesperrt")
        assert not page.evaluate("chosenLoras().length || rebalanced()")
        page.click("#setupDelete")
        k.wait_text("#setupInfo", "Gelöscht")
        assert k.stored["/userdata/setups.json"] == {} and page.is_hidden("#setupDelete")


def test_nebeneinander():
    """Two ticked pictures large side by side; enlarged, both show the same spot."""
    with kopfkino() as k:
        page = k.page
        k.pictures.update({"a.png": png(3000, 3000), "b.png": png(3000, 3000, white=True)})
        k.gallery()
        for name in ("b.png", "a.png"):
            page.hover(f'#thumbs > div[data-name="{name}"]')
            page.check(f'#thumbs > div[data-name="{name}"] [type=checkbox]')
        # The double arrow shows a picture large and leaves the ticks alone; the arrow keys go on from there
        page.hover('#thumbs > div[data-name="b.png"]')
        page.click('#thumbs > div[data-name="b.png"] .enlarge')
        page.wait_for_selector("#zoom[open]")
        assert "b.png" in page.get_attribute("#zoomed", "src")
        page.keyboard.press("ArrowRight")
        assert "a.png" in page.get_attribute("#zoomed", "src")
        page.keyboard.press("ArrowRight")
        assert "a.png" in page.get_attribute("#zoomed", "src"), "the last one"
        page.click("#zoomClose")
        assert page.evaluate("ticked().length") == 2
        page.click("#duoSelected")
        page.wait_for_selector("#duo[open]")
        page.wait_for_function("[...document.querySelectorAll('#duo img')].every(x => x.naturalWidth)")
        assert ["b.png" in page.locator("#duo img").nth(0).get_attribute("src"), "a.png" in page.locator("#duo img").nth(1).get_attribute("src")] == [True, True]
        boxes = [page.locator("#duo img").nth(i).bounding_box() for i in (0, 1)]
        assert boxes[0]["x"] + boxes[0]["width"] <= boxes[1]["x"] and boxes[0]["y"] == boxes[1]["y"] and all(x["y"] >= 0 and x["y"] + x["height"] <= 900 for x in boxes)
        page.locator("#duo img").nth(0).click(position={"x": 100, "y": 100})
        assert page.locator("#duo img").nth(1).bounding_box()["width"] == 3000
        page.evaluate("document.querySelector('#duo div').scrollTo(900, 1200)")
        page.wait_for_function("(x => x.scrollLeft === 900 && x.scrollTop === 1200)(document.querySelectorAll('#duo div')[1])")
        page.click("#duoClose")
        page.click("#unselect")
        assert page.is_hidden("#duoSelected")


def test_empfehlung():
    with kopfkino() as k:
        page, saved = k.page, lambda: k.stored.get("/userdata/model-advice.json")
        page.click("#modelName")
        assert page.is_visible("#adviceForm") and page.is_hidden("#adviceCfg"), "Krea 2 has no CFG"
        page.click("#adviceUse")
        k.wait_text("#adviceInfo", "Trag zuerst Werte ein")
        k.source[KREA] = ({"url": "https://civitai.com/models/7?modelVersionId=2", "title": "Krea", "sha256": "00", "words": []}, 200)
        k.pages["https://civitai.com/models/7?modelVersionId=2"] = ["<p>Upscale: 3 steps, Euler</p><ul><li>Sampler: ER SDE</li><li>Scheduler: Beta</li><li>Steps: 8–12 (fast)</li><li>CFG scale: 1</li></ul><p>Steps: 50</p><img src=x onerror=alert(1)>", "<p>Euler, Karras, 40 steps</p>"]
        page.click("#adviceLoad")  # without a link it looks for the page first
        k.wait_text("#adviceInfo", "Eingetragen")
        assert [k.value("#advice" + x) for x in ("Sampler", "Scheduler", "Steps")] == ["er_sde", "beta", "10"] and "Sampler: ER SDE" in k.text("#adviceInfo")
        assert not saved() and k.value("#steps") == "8", "only looked up so far"
        page.click("#adviceUse")
        k.wait_text("#adviceInfo", "10 Schritte, er_sde, beta")
        assert saved() == {KREA: {"steps": "10", "sampler": "er_sde", "scheduler": "beta"}}
        assert [k.value("#" + x) for x in ("sampler", "scheduler", "steps")] == ["er_sde", "beta", "10"]
        page.fill("#adviceSteps", "0")
        page.click("#tagClose")
        assert page.is_visible("#adviceForm"), "a wrong value keeps the window open"
        page.fill("#adviceSteps", "9")
        page.click("#tagClose")
        page.wait_for_selector("#tagEditor", state="hidden")
        assert saved()[KREA]["steps"] == "9"
        page.click("#modelName")
        assert k.value("#adviceSteps") == "9"
        for link, says in [("https://huggingface.co/a/b/tree/main", "keine Werte"), ("https://huggingface.co/a/weg", "nicht mehr"), ("https://example.com/x", "nur mit Links"), ("https://civitai.com/models/8", "neu gestartet"), ("https://civitai.com/models/9", "antwortet gerade nicht")]:
            k.pages.update({"https://huggingface.co/a/b/tree/main": ["# Model\nA simple model with normal steps."], "https://example.com/x": 400, "https://civitai.com/models/8": 405, "https://civitai.com/models/9": 502})
            page.fill("#linkUrl", link)
            page.click("#adviceLoad")
            k.wait_text("#adviceInfo", says)
        page.fill("#adviceSteps", "")
        page.select_option("#adviceSampler", "")
        page.select_option("#adviceScheduler", "")
        page.click("#adviceForm .primary")
        k.wait_text("#adviceInfo", "Entfernt")
        assert saved() == {}
        page.click("#tagClose")
        page.wait_for_selector("#tagEditor", state="hidden")
        # Another model than the chosen one, with CFG
        sdxl = page.evaluate("[...document.querySelector('#model').options].map(o => o.value).find(x => familyOf(x) === 'SDXL')")
        page.evaluate("file => openEditor(file, true)", sdxl)
        page.fill("#adviceCfg", "5.5")
        page.click("#adviceUse")
        k.wait_text("#adviceInfo", "CFG 5.5")
        assert k.value("#model") == sdxl and k.value("#cfg") == "5.5"


def test_standard():
    """The star beside a value makes it the default of the chosen model only, also after a reload."""
    with kopfkino() as k:
        page = k.page
        page.evaluate("document.querySelector('#exact').open = true")
        values = lambda: [k.value("#" + x) for x in ("steps", "sampler", "scheduler")]
        on = lambda: [x for x in ("steps", "cfg", "sampler", "scheduler") if page.get_attribute(f"#{x}Star", "aria-pressed") == "true"]
        assert values() == ["8", "euler", "simple"] and on() == []
        # The die: another number each time, and the next picture really uses it
        page.click("#roll")
        rolled = k.value("#seed")
        page.click("#roll")
        assert rolled.isdigit() and k.value("#seed").isdigit() and k.value("#seed") != rolled and page.is_checked("#keep")
        rolled = k.value("#seed")
        g, = k.create("A tree")
        assert str(g["sample"]["inputs"]["seed"]) == rolled == k.value("#seed")
        page.fill("#steps", "12")
        page.click("#stepsStar")
        k.wait_text("#defaultInfo", "mit 12")
        page.select_option("#sampler", "res_multistep")
        page.click("#samplerStar")
        k.wait_text("#defaultInfo", "res_multistep")
        assert k.stored["/userdata/model-defaults.json"] == {KREA: {"steps": "12", "sampler": "res_multistep"}} and on() == ["steps", "sampler"]
        page.select_option("#model", FLUX)
        assert values() == ["16", "euler", "simple"] and on() == []
        page.select_option("#model", KREA)
        assert values() == ["12", "res_multistep", "simple"] and on() == ["steps", "sampler"]
        # Rebalance has a sampler of its own, and another shape
        shape = lambda: page.evaluate("document.querySelector('#format').options[0].text")
        assert shape() == "Automatisch: quadratisch"
        page.select_option("#mode", "rebalance")
        assert shape() == "Automatisch: Hochformat"
        assert values()[1] == "er_sde" and on() == ["steps"]
        page.select_option("#mode", "normal")
        assert values()[1] == "res_multistep"
        k.open()
        assert values() == ["12", "res_multistep", "simple"] and on() == ["steps", "sampler"]
        g, = k.create("A tree")
        assert g["sample"]["inputs"]["steps"] == 12 and g["sample"]["inputs"]["sampler_name"] == "res_multistep"
        # Trying another value changes nothing until its star is clicked
        page.evaluate("document.querySelector('#exact').open = true")
        page.fill("#steps", "20")
        assert on() == ["sampler"] and "bisher 12" in page.get_attribute("#stepsStar", "title")
        k.clear()
        assert values() == ["12", "res_multistep", "simple"]
        page.evaluate("document.querySelector('#exact').open = true")
        for x in ("steps", "sampler"):
            page.click(f"#{x}Star")
            k.wait_text("#defaultInfo", "wieder mit " + {"steps": "8", "sampler": "euler"}[x])
        assert k.stored["/userdata/model-defaults.json"] == {} and on() == []
        # A picture brings its own values, a sampler that is gone is not used
        k.stored["/userdata/model-defaults.json"] = {KREA: {"sampler": "gone", "steps": "9"}}
        k.open()
        assert values() == ["9", "euler", "simple"]
        k.gallery(list(k.pictures)[1])
        page.click("#reuse")
        page.wait_for_function("document.querySelector('#steps').value === '12'")
        assert values()[1] == "res_multistep" and on() == []


def test_nochmal():
    """One picture again: the same order with a new seed, next to the first one, the others stay."""
    with kopfkino() as k:
        page = k.page
        page.evaluate("document.querySelector('#scenesFold').open = true")
        page.fill("#scenes", "\n".join(f"scene {i}" for i in range(10)))
        page.evaluate("() => { const wait = setTimeout; window.setTimeout = (f, ms, ...x) => wait(f, Math.min(ms, 20), ...x); }")
        made = k.create("A person", jobs=10)
        # When all pictures will be done: nothing before the first one, which counts less as soon as there are others
        end = lambda minutes, count, now: page.evaluate("([times, count, now]) => { const day = +new Date(2026, 0, 1, 12); return orderEnd(times.map(x => day + x * 60000), count, day + now * 60000); }", [minutes, count, now])
        for minutes, count, now, said in [([0], 48, 5, "das dauert ein paar Minuten"), ([0, 5], 3, 5, "alle fertig in etwa 10 min, gegen 12:15 Uhr"), ([0, 5, 6, 7], 48, 7.5, "alle fertig in etwa 45 min, gegen 12:52 Uhr"),
                                         ([0, 1, 3], 63, 3, "alle fertig in etwa 2 Std. 2 min, gegen 14:05 Uhr"), ([0, 1, 2], 4, 9, "alle fertig in etwa 1 min, gegen 12:10 Uhr"), ([0, 1, 2], 3, 9, "alle fertig in etwa 1 min, gegen 12:09 Uhr")]:
            assert end(minutes, count, now) == said, (minutes, count, now, end(minutes, count, now))
        # The arrow keys go through the strip, but not while typing or with Alt, which is the browser's way back
        shown = lambda: page.evaluate("[...document.querySelectorAll('#variants button')].findIndex(x => x.ariaPressed === 'true')")
        page.click("#variants button >> nth=1")
        for key, at in (("ArrowLeft", 0), ("ArrowLeft", 0), ("ArrowRight", 1), ("ArrowRight", 2), ("Shift+ArrowRight", 2)):
            page.keyboard.press(key)
            assert shown() == at, (key, shown())
        page.focus("#scene")
        page.keyboard.press("ArrowLeft")
        assert shown() == 2, "the cursor moves in the text"
        page.click("#variants button >> nth=9")
        page.keyboard.press("ArrowRight")
        assert shown() == 9
        page.evaluate("document.querySelector('#link').hidden = true")  # as while the preview is on
        page.keyboard.press("ArrowLeft")
        page.wait_for_selector("#link", state="visible")
        assert shown() == 9
        # The same in the large view: the page below follows, and a picture wider than the window is moved instead
        names, large = list(k.pictures), lambda: page.evaluate("new URL(document.querySelector('#zoomed').src).searchParams.get('filename')")
        page.click("#link")
        for key, at in (("ArrowRight", 9), ("ArrowLeft", 8), ("ArrowLeft", 7), ("ArrowRight", 8)):
            page.keyboard.press(key)
            assert large() == names[at] and shown() == at, (key, large(), shown())
        wide = page.add_style_tag(content="#zoomed { max-width: none !important; width: 5000px; }")
        page.keyboard.press("ArrowLeft")
        assert large() == names[8]
        wide.evaluate("x => x.remove()")
        page.click("#zoomClose")
        k.gallery(names[1])  # there the newest is on the left
        page.click("#bigView")
        for key, at in (("ArrowRight", 0), ("ArrowRight", 0), ("ArrowLeft", 1), ("ArrowLeft", 2)):
            page.keyboard.press(key)
            assert large() == names[at] and page.get_attribute("#shown", "alt") == names[at], (key, large())
        page.click("#zoomClose")
        page.click("#close")
        page.click("#variants button >> nth=2")
        page.fill("#scene", "something else")
        page.fill("#scenes", "")
        for old in (2, 3):  # also one that was made again itself
            again, = k.create(button="#again")
            assert again["prompt"] == made[2]["prompt"] and again["sample"]["inputs"]["seed"] != made[2]["sample"]["inputs"]["seed"]
            names = page.evaluate("[...document.querySelectorAll('#variants img')].map(x => new URL(x.src).searchParams.get('filename'))")
            assert names.index(list(k.pictures)[-1]) == old + 1 and len(names) == old + 9 == len(set(names)), names
            assert page.get_attribute(f"#variants button >> nth={old + 1}", "aria-pressed") == "true"
        assert page.is_visible("#trainMade") and "scene 2" in k.text("#caption")
        k.create("Something new")
        assert page.locator("#variants button").count() == 1, "a new order starts afresh"
        k.create("A preview", button="#tryout")
        page.wait_for_selector("#again", state="visible")
        assert k.create(button="#again")[0]["save"]["class_type"] == "PreviewImage"


def test_trainingslauf():
    """A run of training pictures comes back to the page as it was right after it was made, and bad ones are replaced."""
    with kopfkino() as k:
        page = k.page
        k.create("Eine Figur")
        face, = k.pictures
        k.gallery(face)
        page.click("#editWhole")
        page.wait_for_selector("#second:enabled")
        faster = "() => { document.querySelector('#scenesFold').open = true; const wait = setTimeout; window.setTimeout = (f, ms, ...x) => wait(f, Math.min(ms, 20), ...x); }"
        page.evaluate(faster)
        page.fill("#scenes", "in a park\nin a cafe\non a street")
        page.select_option("#model", FLUX)
        page.select_option("#format", "1:1")
        base = "The same person {Szene}, alone"
        made = k.create(base, jobs=3)
        assert {g["photo"]["_meta"]["source"] for g in made} == {face} and len({g["save"]["_meta"]["run"] for g in made}) == 1
        assert k.text("#again") == "Durch neues ersetzen"
        # An older run, made without those notes
        for i, g in enumerate(made):
            g = copy.deepcopy(g)
            g["photo"]["_meta"] = {"title": g["photo"]["_meta"]["title"]}
            del g["save"]["_meta"]["run"]
            k.pictures[f"bild_2026-12-20_10-0{i}-00_00001_.png"] = png(graph=g)
        k.open()
        page.evaluate(faster)
        k.gallery()
        page.wait_for_function("document.querySelector('#byRun').options.length === 4")
        runs = page.evaluate("[...document.querySelector('#byRun').options].map(o => o.text)")
        assert runs[0] == "Egal" and runs[3].startswith("20.12.2026, 10:00 · flux3"), runs
        shown = "[...document.querySelectorAll('#thumbs > div:not([hidden])')].map(x => x.dataset.name)"
        assert page.is_hidden("#runOpen")
        page.select_option("#byRun", "all")
        assert len(page.evaluate(shown)) == 6 and face not in page.evaluate(shown) and page.is_hidden("#runOpen")
        page.select_option("#byRun", index=3)
        old = sorted(page.evaluate(shown))
        assert len(old) == 3 and all("2026-12-20" in x for x in old)

        # Back to the page: the original has to be named once
        page.click("#runOpen")
        page.wait_for_selector("#picker[open]")
        page.click("#pickerClose")
        k.wait_text("#deleteInfo", "Ohne die Vorlage")
        page.click("#runOpen")
        page.click(f"#pickerList [aria-label='{face}']")
        k.wait_text("#notes", "3 Bildern geladen")
        strip = "[...document.querySelectorAll('#variants img')].map(x => new URL(x.src).searchParams.get('filename'))"
        assert page.evaluate(strip) == old and page.is_visible("#trainMade") and page.is_visible("#result")
        assert k.value("#scene") == base and k.value("#scenes") == "in a park\nin a cafe\non a street" and k.value("#model") == FLUX and k.value("#format") == "1:1"
        assert page.evaluate("document.querySelector('#photo').files[0].name") == face and k.text("#go") == "3 Bilder erstellen"
        # Once is enough, also after a reload; the text of the run is not kept readable
        k.wait_text("#notes", face)
        page.wait_for_timeout(200)
        assert "same person" not in json.dumps(k.stored["/userdata/training-pictures.json"])
        k.open()
        page.evaluate(faster)
        k.gallery()
        page.wait_for_function("document.querySelector('#byRun').options.length === 4")
        page.select_option("#byRun", index=3)
        page.click("#runOpen")
        k.wait_text("#notes", "3 Bildern geladen")
        page.click("#notes button")
        page.click(f"#pickerList [aria-label='{old[0]}']")
        k.wait_text("#notes", old[0])
        assert page.evaluate("document.querySelector('#photo').files[0].name") == old[0] and k.value("#format") == "1:1"
        page.click("#notes button")
        page.click(f"#pickerList [aria-label='{face}']")
        k.wait_text("#notes", face)

        # Two bad ones in a row; the picture being looked at stays
        before = len(k.jobs)
        page.click("#variants button >> nth=0")
        page.click("#again")
        assert page.is_disabled("#again") and page.locator("#variants [data-waiting]").count() == 1
        page.click("#variants button >> nth=1")
        k.wait_text("#caption", "in a cafe")  # comes once the picture is decoded
        assert page.is_enabled("#again")
        page.click("#again")
        page.click("#variants button >> nth=2")
        page.wait_for_function("!working")
        now = page.evaluate(strip)
        assert len(k.jobs) == before + 2 and now[2] == old[2] and not {*now[:2]} & {*old} and len(now) == 3, now
        assert "on a street" in k.text("#caption") and page.is_visible("#result") and page.is_visible("#trainMade") and not page.locator("#variants [data-waiting]").count()
        for g, was in zip(k.jobs[before:], made):
            assert g["prompt"] == was["prompt"] and g["latent"] == was["latent"] and g["save"]["_meta"]["title"] == was["save"]["_meta"]["title"] and g["photo"]["_meta"]["source"] == face
            assert g["sample"]["inputs"]["seed"] != was["sample"]["inputs"]["seed"]
        page.wait_for_function(f"{shown}.length === 3", timeout=12000)  # the overview looks for new files every 3 seconds
        assert sorted(page.evaluate(shown)) == sorted(now), "the old ones are in the bin, the new ones belong to the run"

        # The window for checking: left out, reworded and replaced there
        page.click("#trainMade")
        page.wait_for_selector("#trainer[open]")
        captions = "[...document.querySelectorAll('#trainRows textarea')].map(x => x.value)"
        assert page.evaluate(captions) == ["in a park", "in a cafe", "on a street"]
        page.click("#trainRows .picked button >> nth=0")
        page.fill("#trainRows textarea >> nth=1", "in a library")
        page.click("#trainRows .side button >> nth=1")
        page.wait_for_function(f"!working && document.querySelectorAll('#trainRows > div')[1].dataset.name !== '{now[1]}'")
        g = k.jobs[-1]
        assert g["prompt"]["inputs"]["text"] == "The same person in a library, alone" and g["save"]["_meta"]["title"] == "in a library"
        assert page.evaluate(captions) == ["in a park", "in a library", "on a street"] and k.text("#trainSave") == "2 Bilder speichern"
        page.fill("#trainRows textarea >> nth=2", "on a bridge")
        page.keyboard.press("Escape")
        page.wait_for_function("!document.querySelector('#trainer').open")
        page.wait_for_timeout(200)

        # All of that is still there later, without naming the original again
        k.open()
        k.gallery()
        page.wait_for_function("document.querySelector('#byRun').options.length === 4")
        page.select_option("#byRun", index=3)
        page.click("#runOpen")
        k.wait_text("#notes", "3 Bildern geladen")
        page.click("#trainMade")
        page.wait_for_selector("#trainer[open]")
        assert sorted(page.evaluate(captions)) == ["in a library", "in a park", "on a bridge"] and k.text("#trainSave") == "2 Bilder speichern"
        page.fill("#trainName", "Figur")
        page.click("#trainSave")
        k.wait_text("#trainInfo", "2 Bilder mit Beschreibung gespeichert")
        assert "in a park" not in [x["text"] for x in k.posts[-1][1]["pictures"]]


def test_bereich():
    with kopfkino() as k:
        k.create("Ein Mann im Park")
        name, = k.pictures
        k.gallery(name)
        k.page.click("#cutOut")
        k.wait_text("#caption", "Freigestellt")
        assert "RemoveBackground" in kinds(k.jobs[-1]) and k.jobs[-1]["photo"]["_meta"]
        cut = list(k.pictures)[-1]
        k.pictures["fremd.png"] = png()
        k.gallery("fremd.png")
        assert k.page.is_hidden("#repaint")
        k.page.click("#close")
        k.gallery(cut)
        assert k.page.is_visible("#repaint")
        k.page.click("#close")
        k.gallery(name)
        k.page.click("#repaint")
        k.page.wait_for_selector("#painter[open]")
        k.page.evaluate("translate = async text => text")  # would be a job of its own for the text model
        k.page.fill("#findText", "Jacke")
        k.page.click("#findGo")
        k.wait_text("#painterInfo", "Markiert")
        assert k.jobs[-1]["words"]["inputs"]["text"] == "Jacke:20"
        k.page.fill("#paintText", "rote Jacke")
        k.page.evaluate("document.querySelector('#paintForm').requestSubmit()")
        k.wait_text("#caption", "Bereich geändert")
        g = k.jobs[-1]
        assert g["photo"]["inputs"]["image"] == f"{name} [output]" and g["whole"]["inputs"]["destination"] == ["photo", 0] and "maske.png" in k.uploads


def test_gesicht():
    """Only the head, cut out of the original and never drawn anew; a photo stays a photo."""
    with kopfkino() as k:
        page = k.page
        k.create("Eine Frau im Park")
        name, = k.pictures
        k.pictures[name] = png(1024, 1024, k.jobs[0])
        # Two heads: the larger one counts, although the other one comes first
        k.found = png(1024, 1024, spot=(600, 300, 200, 240))
        both = Image.open(io.BytesIO(k.found)).convert("RGB")
        both.paste((255, 255, 255), (100, 50, 180, 140))
        stream = io.BytesIO()
        both.save(stream, "PNG")
        k.found = stream.getvalue()
        k.gallery(name)
        page.click("#cutFace")
        k.wait_text("#caption", "Gesicht ausgeschnitten")
        search, g = k.jobs[-2:]
        assert search["words"]["inputs"]["text"] == "head:20" and "KSampler" not in kinds(g), kinds(g)
        crop = g["crop"]["inputs"]["crop_region"]
        assert crop["width"] == crop["height"] == 352 and 0 <= crop["x"] <= 600 and crop["x"] + 352 >= 800 and crop["y"] <= 300 and 540 <= crop["y"] + 352, crop
        assert g["ground"]["inputs"]["width"] == g["ground"]["inputs"]["height"] == 352
        assert g["mask"]["inputs"]["image"] == g["whole"]["inputs"]["source"] == ["crop", 0] and g["photo"]["inputs"]["image"] == f"{name} [output]"
        face = list(k.pictures)[-1]
        assert face.startswith("gesicht_") and page.evaluate("name => inventedPicture(name)", face)
        k.gallery(face)
        assert f"Gesicht aus {name}" in k.text("#facts") and page.is_visible("#repaint")
        page.click("#editWhole")
        page.wait_for_selector("#origin:not([hidden])")
        assert not page.evaluate("locked"), "usable like the picture it comes from"
        k.clear()
        # From a photo it stays locked
        k.pictures["foto.png"] = png(1024, 1024)
        k.gallery("foto.png")
        page.focus("#close")
        page.keyboard.press("g")
        k.wait_text("#caption", "Gesicht ausgeschnitten")
        assert not page.evaluate("name => inventedPicture(name)", list(k.pictures)[-1])
        # Nobody there
        k.found = png(1024, 1024, spot=(0, 0, 0, 0))
        before = len(k.jobs)
        k.gallery(name)
        page.click("#cutFace")
        k.wait_text("#status", "kein Gesicht gefunden")
        assert len(k.jobs) == before + 1
    with kopfkino(missing={"sam3.1_multiplex_fp16.safetensors"}) as k:
        k.create("Eine Frau")
        k.gallery(list(k.pictures)[0])
        assert k.page.is_hidden("#cutFace") and k.page.is_visible("#cutOut")


def test_groesser():
    with kopfkino() as k:
        assert k.page.is_hidden("#toolFiles"), "folded at first"
        k.page.keyboard.press("Alt+Digit5")
        k.page.wait_for_selector("#toolFiles", state="visible")
        assert k.page.evaluate("document.activeElement.parentElement.id") == "toolsFold"
        assert k.value("#factor") == "2" and k.value("#size") == "1"
        w, h = k.page.evaluate("Object.values(fit(1, 1, Number(document.querySelector('#size').options[2].value)))")
        assert abs(w * h / 2 ** 20 - 1.5) < .05 and w % 16 == h % 16 == 0, (w, h)
        for way, factor, kind in [("fast", "2", "ImageScaleBy"), ("fast", "4", "ImageUpscaleWithModel"), ("fast", "1.5", "ImageScaleBy"), ("good", "2", "SeedVR2Conditioning")]:
            before = len(k.jobs)
            k.page.set_input_files("#toolFiles", file("foto.png", png()))
            k.page.select_option("#way", way)
            k.page.select_option("#factor", factor)
            k.page.click("#toolGo")
            k.wait_text("#toolInfo", "Fertig")
            assert len(k.jobs) == before + 1 and kind in kinds(k.jobs[-1]), kinds(k.jobs[-1])
        assert "werkzeug.png" in k.uploads and "eingabe.png" not in k.uploads, "an order of the form may still need its own file"
        k.page.click("#toolShown button")
        assert not k.page.locator("#toolShown img").count() and k.page.evaluate("document.querySelector('#toolFiles').files.length") == 0
        assert k.page.is_visible("#bigResult") and k.value("#way") == "good", "the result and the choices stay"
        k.create("Ein Baum")
        k.gallery(list(k.pictures)[-1])
        k.page.click("#enlarge button >> nth=0")
        k.page.wait_for_selector("#toolShown img")
        k.wait_text("#toolInfo", "Fertig")
        before = len(k.jobs)
        k.page.set_input_files("#toolFiles", [file("a.png", png()), file("gross.png", png(2400, 2000)), file("c.png", png())])
        k.page.click("#toolGo")
        k.wait_text("#toolInfo", "2 Bilder liegen in „Meine Bilder“")
        assert "„gross.png“: Das Bild ist mit 2400" in k.text("#toolInfo") and len(k.jobs) == before + 2 and k.page.is_hidden("#bigLink")
        k.running = True
        k.page.click("#toolGo")
        k.page.wait_for_function(f"document.querySelector('#toolInfo').textContent.startsWith('1 von')")
        while len(k.jobs) < before + 3:
            k.page.wait_for_timeout(20)
        k.page.click("#toolCancel")
        k.wait_text("#toolInfo", "Abgebrochen")
        assert len(k.jobs) == before + 3 and k.page.is_hidden("#toolCancel"), "the others are not started"
        k.running = False
        k.clear()
        assert not k.page.locator("#toolShown img").count()


def test_verschoenern():
    """Changes the face of any photo and puts it back; what is locked for photos stays locked."""
    def pick(field, choice):
        page.locator("#toolForm label", has_text=re.compile(f"^{field}$")).locator("xpath=following-sibling::select").select_option(label=choice)

    def go(words="Fertig"):
        before = len(k.jobs)
        page.click("#toolGo")
        k.wait_text("#toolInfo", words)
        return k.jobs[before:]
    with kopfkino() as k:
        page = k.page
        page.keyboard.press("Alt+Digit5")
        page.click("#toolChoice [data-tool=face]")
        page.set_input_files("#toolFiles", file("selfie.png", png(1200, 900)))
        page.wait_for_function("name => [...document.querySelector('#faceModel').options].find(o => o.value === name)?.disabled", arg=REBUILT)
        models = page.evaluate("Object.fromEntries([...document.querySelector('#faceModel').options].map(o => [o.value, o.disabled]))")
        assert models == {KREA: False, FLUX: False, KLEIN: False, QWEN: True, REBUILT: True} and k.value("#faceModel") == KREA, models
        assert go("Wähle zuerst aus") == [] and page.is_hidden("#bigLink")
        ages = page.evaluate("[...document.querySelectorAll('#faceField1 option')].map(o => o.text)")
        assert ages[1:4] == ["5 Jahre jünger", "10 Jahre jünger", "15 Jahre jünger"] and ages[-1] == "40 Jahre älter" and len(ages) == 15, ages
        assert all("at least 20" in x for x in page.evaluate("[...document.querySelectorAll('#faceField1 option')].filter(o => o.text.endsWith('jünger')).map(o => o.value)"))

        smiles = page.evaluate("[...document.querySelectorAll('#faceField2 option')].map(o => o.text)")
        assert smiles == ["Unverändert", "Leichtes Lächeln", "Lächeln, Zähne leicht sichtbar", "Breites Lächeln mit Zähnen", "Ernst"], smiles

        # Only the face: found in the uploaded file, changed on its own and put back where it was
        tick(k, "stil.safetensors")
        k.found = png(1200, 900, spot=(500, 0, 200, 240))
        page.click("text=Haut glätten")
        pick("Alter", "15 Jahre jünger")
        pick("Bart", "Weg")
        search, g = go()
        assert search["photo"]["inputs"]["image"] == g["base"]["inputs"]["image"] == "werkzeug.png" and g["photo"]["inputs"]["image"] == "werkzeug2.png"
        text = g["prompt"]["inputs"]["prompt"]
        assert "about 15 years younger" in text and "Remove the beard" in text and "Smooth the skin" in text and "background" in text, text
        assert g["lora"]["inputs"]["lora_name"] == "krea2_general_edit_v2_r128.safetensors" and model_chain(g) == ["Krea2EditModelPatch", g["lora"]["inputs"]["lora_name"]], "no other LoRA on a photo"
        assert g["edit"]["inputs"]["ref_boost"] == 4 and g["edit"]["inputs"]["ref_position"] == "aligned (trained)"
        at, side = g["whole"]["inputs"], g["back"]["inputs"]["width"]
        assert side == g["back"]["inputs"]["height"] == 504 and (at["x"], at["y"]) == (348, 0) and g["save"]["inputs"]["images"] == ["whole", 0], at
        soft = g["soft"]["inputs"]
        assert soft["top"] == 0 and soft["left"] == soft["right"] == soft["bottom"] == 42, "no soft edge at the border of the photo"
        with Image.open(io.BytesIO(k.uploads["werkzeug.png"])) as whole, Image.open(io.BytesIO(k.uploads["werkzeug2.png"])) as part:
            assert whole.size == (1200, 900) and part.size == (1024, 1024)
        name = list(k.pictures)[-1]
        assert name.startswith("verschoenert_") and not page.evaluate("name => inventedPicture(name)", name), "still a photo"
        assert page.is_visible("#toolBefore") and page.is_hidden("#toolPicks")
        page.locator("#toolSlide").fill("20")
        assert page.evaluate("['halfBefore', 'halfAfter'].map(id => document.getElementById(id).style.clipPath)") == ["inset(0px 80% 0px 0px)", "inset(0px 0px 0px 20%)"], "each half carries its own name"

        # Light needs the whole photo, and the area is free again afterwards
        pick("Licht", "Weiches Licht")
        assert page.is_disabled("#faceArea") and k.value("#faceArea") == "whole" and "ganze Foto" in k.text("#faceInfo")
        page.select_option("#faceModel", FLUX)
        page.select_option("#faceCount", "3")
        jobs = go()
        assert len(jobs) == 3 and all(x["unet"]["inputs"]["unet_name"] == FLUX and "whole" not in x and "lighting," not in x["prompt"]["inputs"]["text"] for x in jobs)
        assert len({x["sample"]["inputs"]["seed"] for x in jobs}) == 3 and "3 Bilder liegen" in k.text("#toolInfo")
        page.click("#toolPicks button >> nth=1")
        shown = page.get_attribute("#bigLink", "href")
        page.click("#bigDiscard")
        page.wait_for_function("document.querySelectorAll('#toolPicks button').length === 2")
        assert page.is_visible("#bigLink") and page.get_attribute("#bigLink", "href") != shown
        pick("Licht", "Unverändert")
        assert page.is_enabled("#faceArea") and k.value("#faceArea") == "face"

        # Smooth and structured skin contradict each other; only FLUX 3 has a LoRA for the structure
        page.select_option("#faceCount", "1")
        page.click("text=Natürliche Hautstruktur")
        assert page.get_attribute("#faceSwitches >> text=Haut glätten", "aria-pressed") == "false" and "fehlt noch eine LoRA" in k.text("#faceInfo")
        assert "skin" not in go()[-1]
        page.evaluate("skinLora = 'Flux3 image klein Natural facial skin texture_000005000.safetensors'")
        g = go()[-1]
        assert model_chain(g) == [page.evaluate("skinLora")] and g["skin"]["inputs"]["strength_model"] == 1 and "micro-texture" in g["prompt"]["inputs"]["text"]
        page.select_option("#faceModel", KREA)
        assert "am besten mit FLUX 3" in k.text("#faceInfo") and "skin" not in go()[-1], "made for FLUX 3 only"

        # A hat needs more room around the head than the 504 pixels above
        page.click("text=Alles zurücksetzen")
        pick("Kopfbedeckung", "Sonnenhut")
        g = go()[-1]
        assert g["back"]["inputs"]["width"] == 720 and "sun hat" in g["prompt"]["inputs"]["prompt"], g["back"]["inputs"]
        pick("Kopfbedeckung", "Weg")
        assert "Remove the headwear" in page.evaluate("faceText()")

        # A look replaces what was chosen
        page.click("#faceLooks >> text=Bewerbungsfoto")
        assert page.evaluate("faceChanges().length") == 4 and "15 years" not in page.evaluate("faceText()") and "subtle" in page.evaluate("faceText()")
        page.click("text=Alles zurücksetzen")
        assert page.evaluate("faceChanges().length") == 0 and k.value("#faceStrength") == ""

        # Nobody there, and a head that fills the picture
        pick("Brille", "Hornbrille")
        page.select_option("#faceCount", "1")
        k.found = png(1200, 900, spot=(0, 0, 0, 0))
        assert len(go("Kein Gesicht gefunden")) == 1
        k.found = png(1200, 900, spot=(300, 20, 600, 860))
        assert "whole" not in go()[-1], "a cut off head would not fit back"

        # Cancelling keeps the variants that are done
        k.running = True
        page.select_option("#faceArea", "whole")
        page.select_option("#faceCount", "3")
        before = len(k.jobs)
        page.click("#toolGo")
        k.wait_text("#toolTime", "Läuft seit")
        assert page.is_hidden("#progress") and "alle fertig" not in k.text("#toolTime"), "nothing measured yet"
        page.evaluate("id => { progress[id] = { node: 'sample', value: 4, max: 8, at: Date.now(), first: { value: 1, at: Date.now() - 9000 } }; }", str(before))
        k.wait_text("#toolProgress", "Schritt 4 von 8 · 3,0 s pro Schritt · noch etwa")
        history = k.history

        def first_only(number):
            k.running = int(number) != before
            return history(number)
        k.history = first_only
        k.wait_text("#toolInfo", "Variante 2 von 3")
        k.wait_text("#toolTime", "alle fertig in etwa 1 min")
        page.click("#toolCancel")
        k.wait_text("#toolInfo", "Abgebrochen")
        assert "Fertig" in k.text("#toolInfo") and page.is_visible("#bigLink") and page.is_hidden("#toolProgress")
        k.history, k.running = history, False
        page.select_option("#faceCount", "1")

        # A picture made here from text stays free, also with the face put back
        page.select_option("#faceArea", "face")
        k.found = png(1024, 1024, spot=(400, 300, 200, 240))
        own = png(1024, 1024, k.create("Ein Mann")[0])
        page.set_input_files("#toolFiles", file("eigen.png", own))
        page.wait_for_function("name => !document.querySelector(`#faceModel option[value='${name}']`).disabled", arg=REBUILT)
        page.select_option("#faceModel", REBUILT)
        assert "whole" in go()[-1] and page.evaluate("name => inventedPicture(name)", list(k.pictures)[-1])
        page.set_input_files("#toolFiles", [file("eigen.png", own), file("selfie.png", png(1200, 900))])
        page.wait_for_function("name => document.querySelector(`#faceModel option[value='${name}']`).disabled", arg=REBUILT)
        assert k.value("#faceModel") == KREA
    with kopfkino(missing={"sam3.1_multiplex_fp16.safetensors", "krea2_general_edit_v2_r128.safetensors"}) as k:
        page = k.page
        page.keyboard.press("Alt+Digit5")
        page.click("#toolChoice [data-tool=face]")
        k.wait_text("#faceInfo", "Install.cmd")
        page.set_input_files("#toolFiles", file("selfie.png", png(1200, 900)))
        page.click("text=Augenringe weg")
        assert page.is_disabled("#faceArea")
        g, = go()
        assert g["lora"]["inputs"]["lora_name"] == "krea2_identity_edit_v2_r128.safetensors" and g["edit"]["inputs"]["ref_boost"] == 2


def test_hautstruktur():
    names = OPTIONS["LoraLoaderModelOnly"][1]
    for name in ("Flux3 image klein Natural facial skin texture_000005000.safetensors", "FLUX\\Flux3 image klein Natural facial skin texture step 5000.safetensors"):
        names.append(name)
        try:
            with kopfkino() as k:
                k.page.wait_for_function("name => skinLora === name", arg=name)
        finally:
            names.remove(name)


def test_umwandeln():
    with kopfkino() as k:
        k.page.click("#jump [data-to=toolsTitle]")
        k.page.click("#toolChoice [data-tool=convert]")
        k.page.set_input_files("#toolFiles", file("a.png", png(graph={"geheim": {}})))
        assert k.value("#convertTo") == "image/jpeg"
        assert k.page.evaluate("[...document.querySelector('#convertTo').options].map(o => o.disabled)") == [False, False, True]
        with k.page.expect_download() as got:
            k.page.click("#toolGo")
        data = Path(got.value.path()).read_bytes()
        assert got.value.suggested_filename == "a.jpg" and data[:2] == b"\xff\xd8" and b"geheim" not in data
        k.page.select_option("#convertTo", "image/webp")
        with k.page.expect_download() as got:
            k.page.click("#toolGo")
        data = Path(got.value.path()).read_bytes()
        assert got.value.suggested_filename == "a.webp" and data[:4] == b"RIFF" and data[8:12] == b"WEBP" and b"geheim" not in data

        def files():
            return k.page.evaluate("[...document.querySelector('#toolFiles').files].map(x => x.name)")
        k.page.set_input_files("#toolFiles", [file(x, png()) for x in ("a.png", "b.png", "c.png")])
        assert k.page.locator("#toolShown img").count() == 3
        k.page.click("#toolShown button[title='b.png entfernen']")
        assert files() == ["a.png", "c.png"] and k.page.locator("#toolShown img").count() == 2
        k.page.click("#toolShown button >> nth=0")
        k.page.click("#toolShown button >> nth=0")
        assert files() == [] and k.page.evaluate("[...document.querySelector('#convertTo').options].some(o => o.disabled)") is False
        k.page.set_input_files("#toolFiles", file("a.png", png()))
        k.clear()
        assert not k.page.locator("#toolShown img").count()


def saved(k):
    """What a click on the button of the tool gives as a download: name and picture."""
    with k.page.expect_download() as got:
        k.page.click("#toolGo")
    k.wait_text("#toolInfo", "„Downloads“ (")
    return got.value.suggested_filename, Image.open(got.value.path())


def drag(k, *spots):
    box = k.page.locator("#cropBox").bounding_box()
    places = [(box["x"] + x * box["width"], box["y"] + y * box["height"]) for x, y in spots]
    k.page.mouse.move(*places[0])
    k.page.mouse.down()
    k.page.mouse.move(*places[1], steps=3)
    k.page.mouse.up()


def test_zuschneiden():
    with kopfkino() as k:
        k.page.click("#jump [data-to=toolsTitle]")
        k.page.click("#toolChoice [data-tool=crop]")
        assert k.page.is_hidden("#cropBox") and k.page.is_hidden("#factor")
        k.page.set_input_files("#toolFiles", file("a.png", png(400, 200, spot=(300, 0, 100, 200))))  # white on the right
        k.wait_text("#cropInfo", "400 × 200")
        assert k.page.is_hidden("#cropFrame") and k.page.is_hidden("#cropZoom")
        k.page.select_option("#cropShape", "1:1")
        k.page.select_option("#cropTo", "image/png")
        name, picture = saved(k)
        assert name == "a_ausschnitt.png" and picture.size == (200, 200) and picture.convert("L").getextrema() == (0, 0), "the middle"
        drag(k, (.5, .5), (.99, .5))
        picture = saved(k)[1].convert("L")
        assert picture.size == (200, 200) and picture.getpixel((50, 100)) == 0 and picture.getpixel((150, 100)) == 255, "stops at the border"
        k.page.focus("#cropFrame")
        for _ in range(25):
            k.page.keyboard.press("ArrowLeft")
        assert saved(k)[1].convert("L").getextrema() == (0, 0)
        k.page.fill("#cropZoom", "50")
        assert saved(k)[1].size == (100, 100)
        k.page.select_option("#cropShape", "free")
        drag(k, (.75, .5), (1, 1))
        picture = saved(k)[1].convert("L")
        assert abs(picture.width - 100) < 3 and abs(picture.height - 100) < 3 and picture.getpixel((50, 50)) == 255, picture.size
        k.page.select_option("#cropShape", "")
        k.page.select_option("#cropLong", "640")
        k.page.select_option("#cropTo", "image/jpeg")
        assert saved(k)[1].size == (400, 200), "never larger"
        k.page.set_input_files("#toolFiles", file("b.png", png(1280, 960)))
        name, picture = saved(k)
        assert name == "b_klein.jpg" and picture.size == (640, 480) and picture.format == "JPEG"
        k.page.select_option("#cropShape", "9:16")
        k.page.click("#toolChoice [data-tool=big]")
        k.page.click("#toolGo")
        k.wait_text("#toolInfo", "Fertig")
        assert struct.unpack(">II", k.uploads["werkzeug.png"][16:24]) == (1280, 960), "the frame belongs to its own tool"


def test_hintergrund():
    with kopfkino() as k:
        k.page.click("#jump [data-to=toolsTitle]")
        k.page.click("#toolChoice [data-tool=clear]")
        k.page.set_input_files("#toolFiles", file("foto.jpg", png()))
        assert saved(k)[0] == "foto_frei.png"
        g = k.jobs[-1]
        assert g["outside"]["inputs"]["mask"] == ["mask", 0] and g["whole"]["class_type"] == "JoinImageWithAlpha" and g["save"]["class_type"] == "PreviewImage"
        k.open()
        assert k.page.get_attribute("#toolChoice [data-tool=clear]", "aria-pressed") == "true", "the tool is remembered"
    with kopfkino(missing={"birefnet.safetensors"}) as k:
        k.page.evaluate("document.querySelector('#toolsFold').open = true")
        k.page.wait_for_selector("#toolChoice [data-tool=clear]", state="hidden")


def test_collage():
    with kopfkino() as k:
        for sampler in ("euler", "dpmpp_2m"):
            k.page.evaluate("document.querySelector('#exact').open = true")
            k.page.select_option("#sampler", sampler)
            k.page.fill("#seed", "5")
            k.create("Ein Baum")
        k.gallery()
        for box in k.page.query_selector_all("#thumbs input[type=checkbox]"):
            box.check()
        k.page.click("#toolsSelected")
        k.page.wait_for_function("document.querySelectorAll('#toolShown img').length === 2")
        assert k.page.is_hidden("#selection")
        k.page.click("#toolChoice [data-tool=collage]")
        k.page.click("#captionFill")
        k.page.wait_for_function("document.querySelector('#captions').value")
        assert sorted(k.value("#captions").split("\n")) == ["dpmpp_2m", "euler"], k.value("#captions")
        k.page.click("#toolGo")
        k.wait_text("#toolInfo", "liegt in „Meine Bilder“")
        made = [x for x in k.pictures if x.startswith("collage_")]
        k.page.wait_for_selector("#bigResult")
        assert len(made) == 1
        picture = Image.open(BytesIO(k.pictures[made[0]]))
        assert picture.format == "JPEG" and picture.width > 2 * 1000 and picture.height > 1024
        rest = k.value("#captions").split("\n")[1]
        k.page.click("#toolShown button >> nth=0")
        assert k.value("#captions") == rest, "the captions stay with their pictures"
        k.page.set_input_files("#toolFiles", [file("a.png", png(100, 100)), file("b.png", png(100, 200)), file("c.png", png(50, 50))])
        assert k.value("#captions") == ""
        assert saved(k)[1].size == (2 * 100 + 3 * 3, 200 + 100 + 3 * 3)
        k.page.click("#captionFill")
        k.wait_text("#toolInfo", "nichts, worin")


def test_eigene_bilder():
    """Own pictures for the tools, chosen inside the page, as the files on the disk may be encrypted."""
    with kopfkino() as k:
        k.create("Ein Baum")
        k.create("Ein Haus")
        k.pictures["foto.png"] = png(90, 90)
        k.pictures["weg.png"] = png()
        k.stored["/userdata/picture-trash.json"] = {"weg.png": True}
        first, second = list(k.pictures)[:2]
        k.page.click("#jump [data-to=toolsTitle]")

        def pick(*names):
            k.page.click("#toolPick")
            for name in names:
                k.page.click(f"#pickerList [aria-label='{name}']")

        def files():
            return k.page.evaluate("[...document.querySelector('#toolFiles').files].map(x => x.name)")
        k.page.click("#toolPick")
        k.page.wait_for_selector("#pickerList button")
        assert k.page.locator("#pickerList button").count() == 3 and k.page.is_disabled("#pickerTake"), "nothing from the bin"
        k.page.click("#pickerClose")
        assert files() == []
        pick(second, "foto.png")
        assert k.text("#pickerTake") == "2 Bilder übernehmen"
        k.page.select_option("#pickerFolder", "none")
        assert k.page.locator("#pickerList [aria-pressed=true]").count() == 2, "stays when the folder changes"
        k.page.click("#pickerTake")
        k.page.wait_for_function("document.querySelectorAll('#toolShown img').length === 2")
        assert files() == [second, "foto.png"]
        pick(second, first)  # the first one is taken off again
        k.page.click("#pickerTake")
        k.page.wait_for_function("document.querySelector('#toolFiles').files[1]?.name.startsWith('bild_')")
        assert files() == ["foto.png", first]
        k.page.click("#toolGo")
        k.wait_text("#toolInfo", "2 Bilder liegen in „Meine Bilder“")


def test_eigene_ergebnisse():
    """What is made from own pictures stays in "Meine Bilder", next to the original, without a download."""
    with kopfkino() as k:
        k.create("Ein Baum")
        tree = list(k.pictures)[0]
        k.stored["/userdata/picture-folders.json"] = {"Wald": [tree]}
        k.pictures["foto.png"] = png(90, 90)
        k.page.on("download", lambda x: k.errors.append("download: " + x.suggested_filename))
        k.page.click("#jump [data-to=toolsTitle]")

        def make(tool, *names):
            before = set(k.pictures)
            k.page.click(f"#toolChoice [data-tool={tool}]")
            k.page.click("#toolGo")
            k.wait_text("#toolInfo", "in „Meine Bilder“. " if len(names) > 1 else "Fertig, liegt")
            return [x for x in k.pictures if x not in before]

        def pick(*names):
            k.page.evaluate("document.querySelector('#clear').click()")
            k.ready()
            k.page.click("#toolPick")
            k.page.select_option("#pickerFolder", "all")
            for name in names:
                k.page.click(f"#pickerList [aria-label='{name}']")
            k.page.click("#pickerTake")
            k.page.wait_for_function(f"document.querySelectorAll('#toolShown img').length === {len(names)}")

        def invented(name):
            return k.page.evaluate("name => inventedPicture(name)", name)
        pick(tree)
        free, = make("clear", tree)
        g = k.jobs[-1]
        assert g["photo"]["inputs"]["image"] == f"{tree} [output]" and g["save"]["class_type"] == "SaveImage" and g["outside"]["inputs"]["mask"] == ["mask", 0]
        assert invented(free) and free in k.stored["/userdata/picture-folders.json"]["Wald"], "in the folder of the original"
        k.page.click("#toolChoice [data-tool=crop]")
        assert k.page.is_hidden("#cropTo")
        k.page.select_option("#cropShape", "9:16")
        part, = make("crop", tree)
        assert part == tree.replace(".png", "_ausschnitt.png") and Image.open(BytesIO(k.pictures[part])).info["prompt"] == Image.open(BytesIO(k.pictures[tree])).info["prompt"]
        assert invented(part) and Image.open(BytesIO(k.pictures[part])).size == (576, 1024)
        assert make("convert", tree) == [tree.replace(".png", ".jpg")]
        pick("foto.png")
        free, = make("clear", "foto.png")
        k.page.click("#toolChoice [data-tool=crop]")
        k.page.select_option("#cropShape", "1:1")
        part, = make("crop", "foto.png")
        assert not invented(free) and not invented(part), "a photo stays a photo"
        k.page.set_input_files("#toolFiles", file("platte.png", png()))
        assert "„Downloads“" in k.text("#toolInfo") and k.page.is_visible("#cropTo")
        assert not k.errors, k.errors
        saved(k)
        k.errors.clear()


def test_eigene_listen():
    """A changed copy of the scenes or the features is loaded, the original stays."""
    with kopfkino() as k:
        page = k.page
        windows = {"szenen.json": "catalog", "charaktere.json": "maker"}
        text = {name: (APP / "web" / name).read_text(encoding="utf-8") for name in windows}

        def button(name, words):
            return page.locator(f"[data-list='{name}'] button:text-is('{words}')")

        def load(name, content, works):
            """Loads it in the window and returns what the page says."""
            if not page.is_visible(f"#{windows[name]}"):
                page.keyboard.press("Escape")
                page.click(f"#{windows[name]}Open")
            if not button(name, "Eigene Liste laden").is_visible():
                page.click(f"[data-list='{name}'] summary")
            page.evaluate("window.before = true")
            page.set_input_files(f"[data-list='{name}'] input", {"name": "a.json", "mimeType": "application/json", "buffer": content.encode()})
            if not works:
                k.wait_text(f"[data-list='{name}'] [role=status]", "nichts geändert")
                return k.text(f"[data-list='{name}'] [role=status]")
            page.wait_for_function("!window.before && document.readyState === 'complete'")
            k.ready()
            assert page.is_visible(f"#{windows[name]}") and "geladen" in k.text(f"[data-list='{name}'] summary"), "back in the window"
        scene, land = '{ "Titel": "Straßencafé", ', '{ "Name": "Albanien", '
        new = '{ "Titel": "Mein Garten", "Format": "3:2", "Text": "sitting in a garden" },\n    '
        malta = '{ "Name": "Malta", "Englisch": "Maltese", "Aussehen": "Südeuropa", "Hautton": "Oliv" },\n        '
        assert scene in text["szenen.json"] and land in text["charaktere.json"]
        page.click("#catalogOpen")
        page.click("[data-list='szenen.json'] summary")
        assert button("szenen.json", "Zurück zum Original").is_hidden()
        with page.expect_download() as got:
            button("szenen.json", "Kopie des Originals speichern").click()
        assert got.value.suggested_filename == "meine-szenen.json" and Path(got.value.path()).read_text(encoding="utf-8") == text["szenen.json"]
        # A mistake: the page says where, and nothing is stored
        line = text["szenen.json"][:text["szenen.json"].index(scene)].count("\n") + 1
        for name, old, changed, said in (
                ("szenen.json", scene, '{ "Titel": "Straßencafé" ', f"in Zeile {line}."), ("szenen.json", 'é", ', 'é, ', "Schreibfehler"), ("szenen.json", None, "[1, 2,]", "Schreibfehler"),
                ("szenen.json", scene, new + new + scene, "„Mein Garten“ gibt es zweimal"), ("szenen.json", scene, new.replace("3:2", "5:2") + scene, "Format „5:2“"),
                ("szenen.json", None, text["charaktere.json"], "Aufbau"), ("szenen.json", None, "{}", "keine Szene"),
                ("charaktere.json", land, malta.replace("Südeuropa", "Mond") + land, "Aussehen „Mond“"), ("charaktere.json", land, malta.replace("Oliv", "Lila") + land, "„Lila“ gibt es bei Hautton nicht"),
                ("charaktere.json", '"Nase"', '"Nasen"', "„Nase“ fehlt"), ("charaktere.json", None, text["szenen.json"], "Aufbau")):
            found = load(name, text[name].replace(old, changed, 1) if old else changed, False)
            assert found.startswith("a.json: ") and said in found, (said, found)
        assert not [x for x in k.stored if "eigene-" in x]
        # Without one it is there at once, and stays
        load("szenen.json", "\ufeff" + text["szenen.json"].replace(scene, new + scene), True)
        load("charaktere.json", text["charaktere.json"].replace(land, malta + land), True)
        k.open()
        assert page.is_hidden("#dataHint") and page.evaluate("CATALOG['Mein Garten'].text") == "sitting in a garden" and page.evaluate("Object.keys(CATALOG).length") == 98
        page.click("#makerOpen")
        page.select_option("#maker-origin", "Malta")
        assert "Maltese" in k.text("#makerText") and k.value("#maker-skin") == "Oliv" and k.value("#maker-hair") == ""
        # One that no longer fits a later version: the page still works
        k.stored["/userdata/eigene-szenen.json"] = {"Porträt": [{"Titel": "x"}]}
        k.open()
        assert "eigene Liste für Szenen" in k.text("#dataHint") and page.evaluate("Object.keys(CATALOG).length") == 97
        page.click("#makerOpen")
        page.click("[data-list='charaktere.json'] summary")
        page.evaluate("window.before = true")
        button("charaktere.json", "Zurück zum Original").click()
        page.wait_for_function("!window.before && document.readyState === 'complete'")
        k.ready()
        assert "/userdata/eigene-charaktere.json" not in k.stored and page.evaluate("ORIGINS['Europäisch'].length") == 33
        assert not k.errors, k.errors


def test_listen_editor():
    """Entries are added, changed and deleted in a form, without touching a file."""
    with kopfkino() as k:
        page = k.page
        assert page.evaluate("[...document.querySelector('#format').options].map(x => x.value).filter(Boolean).sort().join()") == page.evaluate("[...SHAPES].sort().join()")
        page.click("#makerOpen")
        page.click("[data-list='charaktere.json'] summary")
        page.context.route("**/*", k.answer)
        page.context.route_web_socket("**/ws*", lambda ws: None)
        with page.expect_popup() as popup:
            page.click("[data-list='charaktere.json'] button:text-is('Editor öffnen')")
        editor = popup.value
        editor.set_default_timeout(8000)
        editor.on("pageerror", lambda e: k.errors.append(str(e)))
        own = lambda name="charaktere": k.stored.get(f"/userdata/eigene-{name}.json")

        def said(words):
            editor.wait_for_function("words => document.querySelector('#status').textContent.includes(words)", arg=words)

        def area(label):
            editor.select_option("#area", label=label)

        def entry(name):
            editor.locator("#entries button", has=editor.locator(f"span:text-is('{name}')")).click()

        def save():
            editor.click("#form .primary")
        editor.wait_for_selector("main:not([hidden])")
        # Swimwear: the examples are filled in, only the words have to be changed
        assert editor.locator("#area option:checked").text_content() == "Kleidung"
        editor.fill("#name", "Bademode")
        save()
        assert own() is None, "the empty fields are asked for"
        editor.check("[name=kind][value=bare]")
        editor.fill("#man1", "only red swim shorts, bare-chested and barefoot, ")
        assert "He wears only red swim shorts, bare-chested and barefoot, and stands" in editor.text_content("#preview")
        save()
        said("„Bademode“ ist gespeichert")
        assert own()["Merkmale"]["Kleidung"]["Bademode"] == ["", "rare", {"man": ["no shirt", "only red swim shorts, bare-chested and barefoot,"], "woman": ["a plain navy blue one-piece swimsuit", "only a plain navy blue one-piece swimsuit, barefoot,"]}]
        # Kopfkino hears of it, and the text is complete
        k.wait_text("[data-list='charaktere.json'] [role=status]", "im Editor geändert")
        page.evaluate("window.before = true")
        page.click("[data-list='charaktere.json'] button:text-is('Änderungen übernehmen')")
        page.wait_for_function("!window.before && document.readyState === 'complete'")
        k.ready()
        page.select_option("#maker-sex", "Mann")
        page.select_option("#maker-dress", "Bademode")
        assert k.value("#maker-shot") == "Ganze Figur" and "He wears only red swim shorts, bare-chested and barefoot, and stands upright" in k.text("#makerText"), k.text("#makerText")
        for shot in ("Porträt", "Oberkörper"):
            page.select_option("#maker-shot", shot)
            assert "He wears no shirt and looks" in k.text("#makerText")
        # The rest in the front window, as clicks behind it take a second each
        editor.close()
        editor = page
        page.goto(f"{SITE}/extensions/einfache-seite/editor.html")
        editor.wait_for_selector("main:not([hidden])")
        editor.evaluate("window.prompt = () => 'Garten'")
        # What is opened again is the same; originals keep their name and cannot be deleted
        kept = copy.deepcopy(own())
        for name in ("Bademode", "Unterwäsche", "Hemd, dunkle Hose"):
            entry(name)
            save()
            said(f"„{name}“ ist gespeichert")
            assert own() == kept, name
        assert not editor.is_editable("#name") and editor.is_hidden("#remove")
        same = """() => allAreas(data).flatMap(x => { area = x; return entriesOf(data, x).filter(([name, value]) => { showEntry(name); return JSON.stringify(formValue(value)) !== JSON.stringify(value); }).map(y => x.label + ': ' + y[0]); })"""
        assert editor.evaluate(same) == [], "saving without a change changes nothing"
        editor.evaluate("showAreas()")
        # A haircut with only its words works with every hair structure
        area("Frisur")
        editor.click("#new")
        editor.fill("#name", "Test")
        editor.fill("#words", "wild {hair}")
        save()
        said("„Test“ ist gespeichert")
        assert own()["Merkmale"]["Frisur"]["Test"] == "wild {hair}"
        # A country in a new group; a name exists only once; what is in use stays
        area("Haarfarbe")
        editor.click("#new")
        editor.fill("#name", "Grün")
        editor.fill("#words", "green")
        save()
        said("„Grün“ ist gespeichert")
        area("Neue Ländergruppe …")
        said("sobald du den ersten Eintrag")
        editor.fill("#name", "Albanien")
        editor.fill("#words", "Atlantean")
        editor.select_option("#typical-Haarfarbe", "Grün")
        save()
        said("gibt es schon")
        editor.fill("#name", "Atlantis")
        save()
        said("„Atlantis“ ist gespeichert")
        assert own()["Herkunft"]["Garten"] == {"Länder": [{"Name": "Atlantis", "Englisch": "Atlantean", "Aussehen": "Nordeuropa", "Haarfarbe": "Grün"}]}
        area("Haarfarbe")
        entry("Grün")
        editor.click("#remove")
        said("Das geht nicht: Atlantis: „Grün“ gibt es bei Haarfarbe nicht")
        assert "Grün" in own()["Merkmale"]["Haarfarbe"]
        area("Länder: Garten")
        entry("Atlantis")
        editor.click("#remove")
        said("„Atlantis“ ist gelöscht")
        assert "Garten" not in own()["Herkunft"]
        k.open()
        page.click("#makerOpen")
        page.select_option("#maker-curl", "Kraus")
        for _ in range(20):
            page.click("#makerRoll")
        assert "undefined" not in k.text("#makerText")
        page.goto(f"{SITE}/extensions/einfache-seite/editor.html")
        editor.wait_for_selector("main:not([hidden])")
        # A file with incomplete clothes, written by hand: Kopfkino refuses it, the editor helps to repair it
        for broken in ("swim shorts", ["", "swim shorts"], ["swim shorts", ""], ["swim shorts", "barefoot", "man"], ["", "rare", {"man": ["no shirt", "only swim shorts,"]}]):
            bad = copy.deepcopy(kept)
            bad["Merkmale"]["Kleidung"]["Bademode"] = broken
            assert "Bademode" in editor.evaluate("x => { try { readFeatures(x); return ''; } catch (err) { return err.message; } }", bad), broken
            editor.set_input_files("#file", {"name": "b.json", "mimeType": "application/json", "buffer": json.dumps(bad).encode()})
            said("Noch nicht gespeichert: Bei Kleidung fehlt für „Bademode“")
            entry("Bademode")
        assert "Bademode" in own()["Merkmale"]["Kleidung"] and own()["Merkmale"]["Frisur"]["Test"], "the stored list is still the old one"
        editor.fill("#woman1", "only a swimsuit, barefoot")
        editor.fill("#woman0", "a swimsuit")
        save()
        said("„Bademode“ ist gespeichert")
        assert own()["Merkmale"]["Kleidung"]["Bademode"][2]["woman"] == ["a swimsuit", "only a swimsuit, barefoot,"]
        editor.click("#original")
        editor.wait_for_selector("#original", state="hidden")
        assert own() is None
        # Scenes
        editor.click("nav a:text-is('Szenen')")
        editor.wait_for_function("document.querySelector('nav [aria-current]')?.textContent === 'Szenen' && !document.querySelector('main').hidden")
        assert editor.evaluate(same) == []
        editor.evaluate("showAreas()")
        area("Sport")
        entry("Laufen am Fluss")
        editor.click("#copy")
        editor.fill("#name", "Laufen am Meer")
        save()
        said("„Laufen am Meer“ ist gespeichert")
        first, last = own("szenen")["Sport"][0], own("szenen")["Sport"][-1]
        assert last == {**first, "Titel": "Laufen am Meer"}
        # The program is gone: nothing is lost here
        page.route("**/eigene-szenen.json*", lambda route: route.abort())
        editor.fill("#info", "neu")
        save()
        said("Nicht gespeichert")
        assert editor.input_value("#info") == "neu"
        page.unroute("**/eigene-szenen.json*")
        save()
        said("„Laufen am Meer“ ist gespeichert")
        assert own("szenen")["Sport"][-1]["Kurz"] == "neu"


def test_katalog():
    with kopfkino() as k:
        known = k.page.evaluate("Object.values(CATALOG)")
        shapes = k.page.evaluate("[...document.querySelector('#format').options].map(o => o.value)")
        assert len(known) == 97 and all(x["shape"] in shapes and x["shape"] and x["text"] and x["info"] for x in known), len(known)
        assert not [x["title"] for x in known if x["group"] != "In Gesellschaft" and re.search(r"\b(he|his|him|she|her|man|woman)\b", x["text"])], "for everybody"
        assert not [x["title"] for x in known if "full body" in x["text"] and not ("complete head" in x["text"] and re.search("look|smil|laugh|eyes on|expression", x["text"]))], "nobody without a head"
        k.page.click("#catalogOpen")
        k.page.wait_for_selector(".sceneRow")
        assert k.page.is_disabled("#catalogGo") and k.page.locator(".sceneRow").count() == 97

        def tick(title):
            k.page.check(f".sceneRow:has(b:text-is('{title}')) input")
        tick("Kletterhalle")
        k.page.fill("#catalogFind", "strand joggen")
        assert k.page.locator(".sceneRow").count() == 1
        tick("Joggen am Strand")
        assert k.text("#catalogGo") == "2 Bilder erstellen"
        k.page.click("#catalogGo")
        assert "wer zu sehen" in k.text("#catalogInfo")
        k.page.fill("#catalogWho", "Mia")
        k.page.click("#catalogGo")
        k.page.wait_for_function("!working && document.querySelector('#status').textContent.startsWith('Fertig')")
        sizes = [(g["latent"]["inputs"]["width"], g["latent"]["inputs"]["height"]) for g in k.jobs]
        text = json.dumps(k.jobs[0])
        assert len(sizes) == 2 and 0.6 < sizes[0][0] / sizes[0][1] < 0.72 and sizes[1][0] / sizes[1][1] < 0.6, sizes
        assert "Mia, full body photo, the complete head" in text and "jogging along the beach" in text and "[2:3]" not in text
        # A scene of the user's own
        k.page.click("#catalogOpen")
        k.page.click("#catalogNone")
        k.page.click("#catalogNew")
        k.page.fill("#sceneName", "Auf dem Mond")
        k.page.fill("#sceneGroup", "Weltall")
        k.page.select_option("#sceneShape", "16:9")
        k.page.fill("#sceneText", "steht auf dem Mond,\nim Raumanzug")
        k.page.click("#sceneForm .primary")
        k.page.wait_for_selector("#sceneEdit", state="hidden")
        saved_scenes = k.stored["/userdata/scene-catalog.json"]
        assert [(x["group"], x["shape"], x["text"]) for x in saved_scenes.values()] == [("Weltall", "16:9", "steht auf dem Mond, im Raumanzug")]
        assert k.text("#catalogGo") == "1 Bild erstellen", "a new scene is ticked"
        k.page.click("#catalogUse")
        assert k.value("#scenes") == "[16:9] steht auf dem Mond, im Raumanzug" and "eigenem Bildformat" in k.text("#scenesUsed")
        made = k.create()[0]["latent"]["inputs"]
        assert made["width"] > 1.7 * made["height"]
        # Changing a given one and getting it back
        k.open()
        k.page.click("#catalogOpen")
        k.page.wait_for_selector(".sceneRow")
        assert k.page.locator(".sceneRow").count() == 98
        k.page.click("[aria-label='„Barista“ ändern']")
        assert k.page.is_hidden("#sceneDelete")
        k.page.fill("#sceneName", "Kaffeebar")
        k.page.click("#sceneForm .primary")
        k.page.click("[aria-label='„Kaffeebar“ ändern']")
        assert k.text("#sceneDelete") == "Original wiederherstellen"
        k.page.click("#sceneDelete")
        k.page.wait_for_selector("[aria-label='„Barista“ ändern']")
        k.page.click("[aria-label='„Auf dem Mond“ ändern']")
        k.page.click("#sceneDelete")
        k.page.wait_for_function("document.querySelectorAll('.sceneRow').length === 97")
        assert k.stored["/userdata/scene-catalog.json"] == {}


def test_katalog_bild():
    with kopfkino() as k:
        own, = k.create("Ein Baum")

        def opened():
            k.page.click("#catalogOpen")
            k.page.wait_for_selector(".sceneRow")
            return k.value("#catalogWho")
        assert is_locked(k, png()) and opened() == "" and k.text("#catalogInfo") == "", "nothing for a photo"
        k.page.click("#catalogClose")
        assert not is_locked(k, png(graph=own))
        k.page.select_option("#like", "normal")
        assert opened().startswith("Exactly the same person as in the picture") and "ausgewählten Bild" in k.text("#catalogInfo")
        k.page.check(".sceneRow:has(b:text-is('Studio hell')) input")
        k.page.click("#catalogUse")
        assert k.value("#like") == "strong"
        g, = k.create()
        text, size = json.dumps(g), next(x["inputs"] for x in g.values() if "Latent" in x["class_type"] and "width" in x["inputs"])
        assert "New picture: studio portrait photo" in text and "[3:4]" not in text and size["width"] < size["height"], size
        k.page.set_input_files("#photo", [])
        assert opened() == "", "gone with the picture"
        k.page.click("#catalogClose")


def test_katalog_bild_waehlen():
    """The picture of a figure is chosen in the window of the scenes; a photo is refused."""
    with kopfkino() as k:
        page = k.page
        k.create("Ein Mann")
        name = list(k.pictures)[0]
        k.pictures["foto.png"] = png(90, 90)
        k.stored["/userdata/picture-trash.json"] = {"weg.png": True}
        k.pictures["weg.png"] = k.pictures[name]
        k.open()  # "Meine Bilder" was not open yet
        page.select_option("#model", ZIMAGE)  # cannot edit pictures
        page.click("#catalogOpen")
        page.wait_for_selector(".sceneRow")
        assert page.is_hidden("#catalogShown") and page.is_hidden("#catalogDrop")
        page.fill("#catalogFind", "studio hell")
        page.fill("#catalogWho", "Mia")
        page.click("#catalogPick")
        page.click("#pickerList [aria-label='foto.png']")
        assert page.locator("#pickerList button").count() == 2, "nothing from the bin"
        k.wait_text("#pickerInfo", "echte Person")
        page.click("#pickerClose")
        assert page.evaluate("document.querySelector('#photo').files.length") == 0 and k.value("#catalogWho") == "Mia"
        page.click("#catalogPick")
        page.click(f"#pickerList [aria-label='{name}']")
        page.wait_for_selector("#catalogShown:not([hidden])")
        assert k.value("#catalogWho").startswith("Exactly the same person as in the picture") and k.value("#catalogModel") == k.value("#model") != ZIMAGE
        assert "ausgewählten Bild" in k.text("#catalogInfo") and "keine Bilder bearbeiten" in k.text("#catalogInfo") and k.text("#catalogPick") == "Ändern"
        # Ticking a LoRA leaves the search alone
        page.click("#catalog .pick summary")
        page.check("#catalog .pickRow[data-name='stil.safetensors'] [type=checkbox]")
        page.uncheck("#catalog .pickRow[data-name='stil.safetensors'] [type=checkbox]")
        assert k.value("#catalogFind") == "studio hell"
        page.click("#catalogTitle")
        page.check(".sceneRow:has(b:text-is('Studio hell')) input")
        before = len(k.jobs)
        page.click("#catalogGo")
        page.wait_for_function("!working && document.querySelector('#status').textContent.startsWith('Fertig')")
        text = json.dumps(k.jobs[-1])
        assert len(k.jobs) == before + 1 and "New picture: studio portrait photo" in text and "LoadImage" in kinds(k.jobs[-1])
        page.click("#catalogOpen")
        page.click("#catalogDrop")
        page.wait_for_selector("#catalogShown", state="hidden")
        assert k.value("#catalogWho") == "" and page.evaluate("document.querySelector('#photo').files.length") == 0


def test_baukasten():
    with kopfkino() as k:
        page = k.page
        page.evaluate("loraWords.all['stil.safetensors'] = 'mia'")
        tick(k, "stil.safetensors")

        def drawn(count=400):
            return page.evaluate("n => Array.from({ length: n / 50 }, () => drawPeople(50)).flat()", count)

        def pick(**values):
            for name, value in values.items():
                page.select_option("#maker-" + name, value)
        page.click("#makerOpen")
        page.wait_for_selector("#maker[open]")
        assert "Das Gesicht kommt von „stil“" in k.text("#makerInfo") and k.text("#makerGo") == "6 Charaktere erstellen"
        # Everything by chance: complete sentences, nothing that does not go together
        for x in drawn():
            text, note = x["text"], x["note"]
            words, age = len(text.replace("{extra} ", "").split()), int(re.search(r"(\d+)-year-old", text)[1])
            assert not re.search(r"undefined|null|false|\{(?!extra\})|  |\.\.", text + note) and 90 <= words <= 152, (words, text)
            assert 20 <= age <= 69 and (age < 60 or re.search("salt-and-pepper|gray|white|bald", text.split("She has" if "Frau" in note else "He has")[1])), text
            assert ("Frau" in note) == (" woman " in text) == ("She wears" in text and not re.search("beard|goatee|mustache|clean-shaven face", text)), text
            assert "Japan" not in note and "Nigeria" not in note or re.search("dark brown|black|gray|salt|white", text.split(" has ")[1]), text
        assert len({x["text"] for x in drawn(50)}) == 50
        # What is chosen counts in every picture
        pick(sex="Mann", beard="Kein Bart")
        assert all("completely clean-shaven face" in x["text"] and not re.search("full beard|stubble|goatee|mustache", x["text"]) for x in drawn(100))
        pick(sex="Frau", origin="Afrikanisch", hair="Rot", cut="Bob", height="Groß")
        assert k.value("#maker-shot") == "Ganze Figur" and "Ganze Figur" in k.text("#makerInfo"), "a portrait does not show the height"
        assert page.is_disabled("#maker-beard") and "Glatze" in k.text("#maker-cut") and "Raspelkurz" not in k.text("#maker-cut")
        page.fill("#maker-age", "80")
        page.check("#makerMarks label:has-text('Brille') input")
        people = drawn(50)
        assert all("photo from head to feet of an 80-year-old" in x["text"] and "bob of" in x["text"] and "copper red" in x["text"] and "tall with long legs" in x["text"] and "glasses" in x["text"] and "both shoes" in x["text"] for x in people), people[0]
        assert {x["note"].split(" · ")[2] for x in people} == {"Nigeria", "Senegal", "Kenia", "Äthiopien", "Afroamerikanisch"}
        # Adults only
        page.fill("#maker-age", "17")
        page.click("#makerGo")
        assert page.is_visible("#maker") and not k.jobs
        page.fill("#maker-age", "33")
        page.fill("#makerExtra", "eine silberne Halskette")
        page.fill("#makerCount", "3")
        first = k.text("#makerText")
        assert "Also visible: eine silberne Halskette. She wears" in first
        page.click("#makerGo")
        page.wait_for_function("!working && document.querySelector('#status').textContent.startsWith('Fertig')")
        assert len(k.jobs) == 3 and k.jobs[0]["prompt"]["inputs"]["text"] == first
        assert len({g["prompt"]["inputs"]["text"] for g in k.jobs}) == 3 == len({g["sample"]["inputs"]["seed"] for g in k.jobs})
        assert all("stil.safetensors" in model_chain(g) for g in k.jobs), "the ticked person counts"
        size = k.jobs[0]["latent"]["inputs"]
        assert size["width"] < 0.72 * size["height"] and "Frau · 33 Jahre" in k.text("#caption") and k.value("#scene") == ""
        page.click("#again")
        page.wait_for_function("!working && document.querySelectorAll('#variants button').length === 4")
        assert k.jobs[3]["prompt"]["inputs"]["text"] in [g["prompt"]["inputs"]["text"] for g in k.jobs[:3]] and k.jobs[3]["sample"]["inputs"]["seed"] not in [g["sample"]["inputs"]["seed"] for g in k.jobs[:3]]
        # The choice is still there after a reload, the text can be taken over
        k.open()
        page.click("#makerOpen")
        page.wait_for_selector("#maker[open]")
        assert (k.value("#maker-cut"), k.value("#maker-age"), k.value("#makerCount")) == ("Bob", "33", "3")
        page.fill("#makerCount", "10")
        page.click("#makerGo")
        page.wait_for_function("!working && document.querySelectorAll('#variants button').length === 10")
        assert page.is_hidden("#trainMade"), "ten different persons are no training"
        page.click("#makerOpen")
        page.wait_for_selector("#maker[open]")
        text = k.text("#makerText")
        page.click("#makerUse")
        assert k.value("#scene") == text and k.value("#format") == "2:3" and page.is_hidden("#maker")
        page.click("#makerOpen")
        page.wait_for_selector("#maker[open]")
        page.click("#makerReset")
        assert k.value("#maker-cut") == "" and k.value("#maker-shot") == "Porträt" and not page.is_checked("#makerMarks input >> nth=4")
        # Plain underwear, for whom it fits, and never by chance
        pick(dress="")
        assert not any("briefs" in x["text"] or "no shirt" in x["text"] for x in drawn())
        pick(dress="Unterwäsche")
        assert k.value("#maker-shot") == "Ganze Figur"
        for x in drawn(100):
            assert ("bra and matching briefs" in x["text"]) == ("Frau" in x["note"]) != ("boxer briefs" in x["text"]) and "both bare feet" in x["text"] and "shoes" not in x["text"], x["text"]
        # Saved with a name, together with the model
        pick(sex="Mann", beard="Kein Bart")
        page.fill("#makerExtra", "eine Kette")
        page.fill("#makerCount", "4")
        page.select_option("#makerModel", REBUILT)
        assert k.value("#model") == REBUILT
        page.evaluate("prompt = () => ' Held  1 '")
        page.click("#makerSave")
        k.wait_text("#makerInfo", "gespeichert")
        kept = k.stored["/userdata/characters.json"]["Held 1"]
        assert (kept["model"], kept["beard"], kept["dress"], kept["extra"], kept["count"]) == (REBUILT, "Kein Bart", "Unterwäsche", "eine Kette", "4")
        page.click("#makerReset")
        page.select_option("#makerModel", KREA)
        k.open()
        page.click("#makerOpen")
        page.wait_for_selector("#maker[open]")
        page.select_option("#makerSaved", "Held 1")
        assert (k.value("#maker-sex"), k.value("#maker-beard"), k.value("#maker-dress"), k.value("#makerExtra"), k.value("#makerCount"), k.value("#model")) == ("Mann", "Kein Bart", "Unterwäsche", "eine Kette", "4", REBUILT)
        assert "boxer briefs" in k.text("#makerText") and "4 Charaktere" in k.text("#makerGo")
        page.click("#makerDelete")
        k.wait_text("#makerInfo", "Gelöscht")
        assert k.stored["/userdata/characters.json"] == {} and k.value("#maker-sex") == "Mann"


def test_kopfleiste():
    with kopfkino() as k:
        page = k.page
        assert page.eval_on_selector_all("#jump button", "all => all.map(x => x.textContent)")[-4:] == ["Meine Bilder", "Explorer", "Szenen", "Charaktere"]
        for number, window in ((7, "catalog"), (8, "maker"), (9, "explorer")):
            page.keyboard.press(f"Alt+Digit{number}")
            page.wait_for_selector(f"#{window}[open]")
            page.click(f"#{window}Close")
        page.keyboard.press("Alt+Digit6")
        assert page.evaluate("document.querySelector('#gallery').open"), "the others still jump"
        # Started far down, the new picture comes into view
        page.set_viewport_size({"width": 1300, "height": 700})
        page.evaluate("() => { document.body.style.minHeight = '4000px'; scrollTo({ top: 3000, behavior: 'instant' }); }")
        page.click("#makerOpen")
        page.wait_for_selector("#maker[open]")
        page.fill("#makerCount", "1")
        page.click("#makerGo")
        page.wait_for_function("() => { const r = document.querySelector('#view').getBoundingClientRect(); return r.bottom > 200 && r.top < innerHeight - 200; }")
        page.wait_for_function("!working")
        for width in (1300, 390):
            page.set_viewport_size({"width": width, "height": 800})
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"), width
        assert not k.errors, k.errors


def test_herkunft():
    with kopfkino() as k:
        page = k.page
        # Every origin has typical features, and only ones that exist
        assert page.evaluate("""() => { const known = Object.entries(ORIGINS).flatMap(([group, all]) => [...group === 'Weitere' ? [] : [group], ...all.map(x => x[0])]);
            return known.filter(x => !TYPICAL[x]).concat(Object.keys(TYPICAL).filter(x => !known.includes(x)), Object.values(TYPICAL).flatMap(all => all.filter((x, i) => x && !MAKER_FIELDS[TYPICAL_FIELDS[i]][1].some(y => y[0] === x)))); }""") == []
        page.click("#makerOpen")
        page.wait_for_selector("#maker[open]")

        def pick(name, value):
            page.fill("#maker-age", value) if name == "age" else page.select_option("#maker-" + name, value)

        def now(*names):
            return [k.value("#maker-" + x) for x in names]
        look = "skin", "hair", "curl", "eyes", "lids"
        pick("origin", "Finnland")
        assert now(*look) == ["Sehr hell", "Blond", "Glatt", "Blau", ""] and "Haarfarbe blond" in k.text("#makerInfo")
        assert "Finnish" in k.text("#makerText") and "golden blond" in k.text("#makerText")
        pick("origin", "Rumänien")
        assert now(*look) == ["Hell", "Dunkelbraun", "Glatt", "Braun", ""] and "Romanian" in k.text("#makerText")
        pick("origin", "USA")
        assert now(*look) == ["Hell", "", "", "", ""] and "-year-old American " in k.text("#makerText")
        pick("origin", "Nordamerikanisch")
        assert now(*look) == [""] * 5
        pick("origin", "Asiatisch")
        assert now(*look) == ["", "Schwarz", "Glatt", "Dunkelbraun", "Mandelförmig"]
        # Chosen by hand it stays, until it is given free again; what was filled in looks different, also after opening it again
        def filled():
            return page.eval_on_selector_all("#maker .filled", "all => all.map(x => x.id.slice(6))")
        assert filled() == ["hair", "curl", "eyes", "lids"]
        pick("hair", "Rosa")
        assert filled() == ["curl", "eyes", "lids"]
        k.open()
        page.click("#makerOpen")
        page.wait_for_selector("#maker[open]")
        assert filled() == ["curl", "eyes", "lids"] and now("hair") == ["Rosa"]
        pick("origin", "Italien")
        assert filled() == ["skin", "curl", "eyes"]
        assert now("hair", "eyes", "lids") == ["Rosa", "Braun", ""] and "eigene Wahl bleibt: Haarfarbe rosa" in k.text("#makerInfo")
        pick("hair", "")
        pick("origin", "Japan")
        assert now("hair") == ["Schwarz"]
        # Age and hair
        pick("age", "66")
        assert now("hair") == ["Grau"]
        pick("origin", "Finnland")
        assert now("hair", "eyes") == ["Grau", "Blau"]
        pick("age", "80")
        assert now("hair") == ["Grau"]
        pick("age", "30")
        assert now("hair") == ["Blond"]
        # Haircut, face and sex
        pick("sex", "Frau")
        pick("cut", "Großer Afro")
        assert now("curl") == ["Kraus"]
        # Curls and structure belong together, the last choice counts
        pick("curl", "Glatt")
        assert now("cut") == [""]
        pick("cut", "Lange Locken")
        assert now("curl") == ["Lockig"] and "curly" in k.text("#makerText") and "bouncy curls" in k.text("#makerText")
        pick("origin", "Japan")
        assert now("cut", "curl", "hair") == ["Lange Locken", "Lockig", "Schwarz"]
        pick("curl", "")
        assert page.evaluate("drawPeople(50).every(x => x.chosen.curl === 'Lockig')")
        page.click("#makerReset")
        pick("sex", "Mann")
        pick("beard", "Kinnbart")
        pick("sex", "Frau")
        assert now("beard", "hair") == ["", ""]
        # The person of a picture gets a new origin: nothing there was chosen by hand
        page.evaluate("openMaker({ sex: 'Mann', age: '28', origin: 'Kuba', skin: 'Oliv', hair: 'Rot', curl: 'Lockig', cut: 'Seitenscheitel', face: 'Rund', chin: 'Weich, rund', nose: 'Breit' }, '5')")
        k.wait_text("#makerText", "Cuban")
        pick("age", "31")
        assert now("hair", "cut") == ["Rot", "Seitenscheitel"], "a few years change nothing"
        pick("origin", "Nigeria")
        assert now("skin", "hair", "curl", "cut", "nose") == ["Dunkelbraun", "Schwarz", "Kraus", "", "Breit"]
        pick("face", "Eckig")
        assert now("chin") == [""]
        assert not k.errors, k.errors


def test_tag_filter():
    """One of the chosen tags is enough, for LoRAs and models; the search narrows it down."""
    with kopfkino() as k:
        page = k.page
        k.stored["/userdata/lora-tags.json"] = {"stil.safetensors": ["Malerei", "Alt"], "zweite.safetensors": ["Figur"]}
        k.stored["/userdata/model-tags.json"] = {KREA: ["Foto"], FLUX: ["Schnell", "Foto"], ZIMAGE: ["Klein"]}
        k.open()
        page.wait_for_selector("#tagFilter button")

        def loras():
            return page.evaluate("loraRows().filter(x => !x.hidden && !x.classList.contains('filtered')).map(x => x.dataset.name)")

        def models():
            return set(page.evaluate("[...document.querySelector('#model').options].filter(x => !x.hidden).map(x => x.value)"))
        everything = models()
        assert len(loras()) == 2
        page.click("#tagFilter [data-tag=Figur]")
        assert loras() == ["zweite.safetensors"]
        page.click("#tagFilter [data-tag=Malerei]")
        assert loras() == ["stil.safetensors", "zweite.safetensors"] and k.text("#filterInfo").startswith("2 von 2")
        page.fill("#loraText", "stil")
        assert loras() == ["stil.safetensors"]
        page.fill("#loraText", "")
        page.click("#tagFilter [data-tag=Figur]")
        assert loras() == ["stil.safetensors"]
        page.click("#tagFilter [data-tag=Malerei]")
        assert len(loras()) == 2 and page.is_hidden("#filterInfo")
        # The same in the windows, each with a filter of its own; what is ticked stays
        for window in ("maker", "catalog"):
            page.click(f"#{window}Open")
            page.click(f"#{window} .pick summary")

            def shown():
                return sorted(x.get_attribute("data-name") for x in page.query_selector_all(f"#{window} .pickRow") if x.is_visible())
            assert len(shown()) == 2 and page.locator(f"#{window} .pickTags button").count() == 3
            page.click(f"#{window} [data-tag=Figur]")
            assert shown() == ["zweite.safetensors"]
            page.click(f"#{window} [data-tag=Alt]")
            assert len(shown()) == 2
            page.click(f"#{window} [data-tag=Figur]")
            assert shown() == ["stil.safetensors"]
            page.check(f"#{window} .pickRow[data-name='stil.safetensors'] [type=checkbox]")
            page.click(f"#{window} [data-tag=Alt]")
            page.click(f"#{window} [data-tag=Figur]")
            assert len(shown()) == 2, "the ticked one"
            page.uncheck(f"#{window} .pickRow[data-name='stil.safetensors'] [type=checkbox]")
            page.click(f"#{window}Close")
            assert len(loras()) == 2, "the form is not filtered"
        # And in the overview
        page.click("#browserOpen")
        page.click("#browserTags [data-tag=Figur]")
        assert page.eval_on_selector_all("#browserLoras .card", "all => all.map(x => x.dataset.name)") == ["zweite.safetensors"]
        page.click(f"#browserModels .card[data-name='{SDXL}'] .cover")
        assert page.is_hidden("#browserTags") and page.locator("#browserLoras .card").count() == 1, "no tag left to filter by"
        page.click(f"#browserModels .card[data-name='{KREA}'] .cover")
        page.click("#browserClose")
        page.click("#modelFilter [data-tag=Klein]")
        assert models() == {ZIMAGE}
        page.click("#modelFilter [data-tag=Schnell]")
        assert models() == {ZIMAGE, FLUX}
        page.click("#modelFilter [data-tag=Klein]")
        page.click("#modelFilter [data-tag=Schnell]")
        assert models() == everything


def test_loras_im_fenster():
    """Model and LoRAs can be chosen in both windows and are the same as in the form."""
    with kopfkino() as k:
        page = k.page
        page.evaluate("loraWords.all['zweite.safetensors'] = 'mia'")

        def pick(window, name):
            return page.locator(f"#{window} .pickRow", has=page.locator(f"label:has-text('{name}')"))

        def summary(window):
            return k.text(f"#{window} .pick summary")
        page.click("#makerOpen")
        page.wait_for_selector("#maker[open]")
        assert summary("maker") == "Keine ausgewählt"
        page.click("#maker .pick summary")
        # The person of a LoRA can be ticked too, is kept with the character and comes back
        pick("maker", "zweite").locator("[type=checkbox]").check()
        assert summary("maker") == "zweite (1)" and "Das Gesicht kommt von „zweite“" in k.text("#makerInfo")
        page.evaluate("prompt = () => 'Mit Person'")
        page.click("#makerSave")
        k.wait_text("#makerInfo", "gespeichert")
        assert k.stored["/userdata/characters.json"]["Mit Person"]["loras"] == [{"name": "zweite.safetensors", "strength": 1}]
        page.click("#maker .pick summary")
        pick("maker", "zweite").locator("[type=checkbox]").uncheck()
        assert summary("maker") == "Keine ausgewählt" and k.text("#makerInfo") == ""
        page.select_option("#makerSaved", "")
        page.select_option("#makerSaved", "Mit Person")
        assert summary("maker") == "zweite (1)" and "Das Gesicht kommt von „zweite“" in k.text("#makerInfo")
        assert page.is_visible("#maker .pickRow")
        pick("maker", "zweite").locator("[type=checkbox]").uncheck()
        assert pick("maker", "alt").count() == 0, "another model"
        pick("maker", "stil").locator("[type=checkbox]").check()
        pick("maker", "stil").locator("[type=number]").fill("0.7")
        pick("maker", "stil").locator("[type=number]").press("Tab")
        assert summary("maker") == "stil (0,7)" and page.evaluate("chosenLoras()") == [{"name": "stil.safetensors", "strength": 0.7}]
        pick("maker", "stil").locator("[type=number]").fill("9")
        page.keyboard.press("Tab")
        assert summary("maker") == "stil (0,7)", "too strong"
        # Escape closes the list first, a click beside it too
        page.keyboard.press("Escape")
        assert page.is_visible("#maker") and not page.is_visible("#maker .pickRow")
        page.click("#maker .pick summary")
        page.click("#makerTitle")
        assert not page.is_visible("#maker .pickRow")
        page.evaluate("prompt = () => 'Mit Stil'")
        page.click("#makerSave")
        k.wait_text("#makerInfo", "gespeichert")
        assert k.stored["/userdata/characters.json"]["Mit Stil"]["loras"] == [{"name": "stil.safetensors", "strength": 0.7}]
        page.fill("#makerCount", "1")
        page.click("#makerGo")
        page.wait_for_function("!working && document.querySelector('#status').textContent.startsWith('Fertig')")
        assert model_chain(k.jobs[-1])[:1] == ["stil.safetensors"], model_chain(k.jobs[-1])
        # The scenes: a person that is ticked is the one to be seen
        page.click("#catalogOpen")
        page.wait_for_selector(".sceneRow")
        assert summary("catalog") == "stil (0,7)" and k.value("#catalogWho") == "" and k.value("#catalogModel") == KREA
        page.click("#catalog .pick summary")
        pick("catalog", "stil").locator("[type=checkbox]").uncheck()
        pick("catalog", "zweite").locator("[type=checkbox]").check()
        assert k.value("#catalogWho") == "mia" and summary("catalog") == "zweite (1)"
        page.click("#catalogTitle")
        page.check(".sceneRow:has(b:text-is('Kletterhalle')) input")
        page.click("#catalogGo")
        page.wait_for_function("!working && document.querySelector('#status').textContent.startsWith('Fertig')")
        assert "zweite.safetensors" in model_chain(k.jobs[-1]) and "stil.safetensors" not in model_chain(k.jobs[-1])
        # Another model has other LoRAs
        page.click("#catalogOpen")
        page.select_option("#catalogModel", SDXL)
        assert k.value("#model") == SDXL and summary("catalog") == "Keine ausgewählt" and k.value("#catalogWho") == ""
        page.click("#catalog .pick summary")
        assert page.locator("#catalog .pickRow").count() == 1 and pick("catalog", "alt").count() == 1
        page.click("#catalogClose")
        # The kept character brings its LoRAs back
        page.click("#makerOpen")
        page.select_option("#makerSaved", "Mit Stil")
        assert summary("maker") == "stil (0,7)" and k.value("#model") == KREA
        page.click("#makerClose")
        # A photo that may show a real person: no LoRAs here either
        assert is_locked(k, png())
        for window in ("catalog", "maker"):
            page.click(f"#{window}Open")
            page.click(f"#{window} .pick summary")
            assert page.locator(f"#{window} .pickRow").count() == 0 and "gesperrt" in k.text(f"#{window} .pickRows")
            if window == "catalog":
                page.click("#catalogClose")
        # So none is used in secret either, although one is still ticked in the form
        assert page.evaluate("chosenLoras().length") and not k.text("#makerInfo").startswith("Das Gesicht")
        jobs = len(k.jobs)
        page.fill("#makerCount", "1")
        page.click("#makerGo")
        page.wait_for_function("!working && document.querySelector('#status').textContent.startsWith('Fertig')")
        assert len(k.jobs) == jobs + 1 and not {"stil.safetensors", "zweite.safetensors"} & set(model_chain(k.jobs[-1]))


def test_trigger_words():
    """Both windows put the trigger words before the prompt and offer those of the ticked LoRAs."""
    with kopfkino() as k:
        page = k.page
        page.evaluate("loraTriggers.all['stil.safetensors'] = ['kinolook7', 'film grain']")

        def offered(window):
            return page.eval_on_selector_all(f"#{window} .triggers button", "all => all.map(x => x.textContent)")

        def done():
            page.wait_for_function("!working && document.querySelector('#status').textContent.startsWith('Fertig')")
        page.click("#makerOpen")
        page.wait_for_selector("#maker[open]")
        plain = k.text("#makerText")
        assert offered("maker") == [] and page.is_hidden("#maker .triggers .choices")
        page.click("#maker .pick summary")
        page.check("#maker .pickRow:has(label:has-text('stil')) [type=checkbox]")
        assert offered("maker") == ["+ kinolook7", "+ film grain"] and k.text("#makerText") == plain, "nothing by itself"
        page.click("#makerTitle")
        page.click("#maker .triggers button")
        assert k.value("#makerTriggers") == "kinolook7" and offered("maker") == ["+ film grain"] and k.text("#makerText") == "kinolook7, " + plain
        page.fill("#makerTriggers", " mein  Wort , kinolook7, ")
        assert k.text("#makerText") == "mein Wort, kinolook7, " + plain
        page.fill("#makerCount", "2")
        page.evaluate("prompt = () => 'Mit Wort'")
        page.click("#makerSave")
        k.wait_text("#makerInfo", "gespeichert")
        page.click("#makerGo")
        done()
        texts = [g["prompt"]["inputs"]["text"] for g in k.jobs]
        assert len(set(texts)) == 2 and all(x.startswith("mein Wort, kinolook7, Head-and-shoulders photo") for x in texts), texts
        assert k.jobs[0]["save"]["_meta"]["person"]["triggers"] == "mein Wort, kinolook7"
        # Still there after a reload, gone with a reset, back with the kept character
        k.open()
        page.click("#makerOpen")
        page.wait_for_selector("#maker[open]")
        assert k.text("#makerText").startswith("mein Wort, kinolook7, Head")
        page.click("#makerReset")
        assert k.value("#makerTriggers") == "" and k.text("#makerText").startswith("Head")
        page.select_option("#makerSaved", "Mit Wort")
        assert k.text("#makerText").startswith("mein Wort, kinolook7, Head")
        page.click("#makerClose")
        # The scenes: before the one to be seen; a word that is there already is not offered again
        page.evaluate("loraTriggers.all['stil.safetensors'] = ['kinolook7', 'film grain']")
        page.click("#catalogOpen")
        page.wait_for_selector(".sceneRow")
        assert offered("catalog") == ["+ kinolook7", "+ film grain"]
        page.fill("#catalogWho", "kinolook7 man")
        assert offered("catalog") == ["+ film grain"]
        page.click("#catalog .triggers button")
        page.check(".sceneRow:has(b:text-is('Kletterhalle')) input")
        page.click("#catalogGo")
        done()
        assert k.value("#scene") == "film grain, kinolook7 man" and k.jobs[-1]["prompt"]["inputs"]["text"].startswith("film grain, kinolook7 man")


def test_charakter_anpassen():
    with kopfkino() as k:
        page = k.page
        # The features can be read back from every text, for pictures made before they were stored
        wrong = page.evaluate("""() => { const all = []; for (const shot of ['Porträt', 'Oberkörper', 'Ganze Figur']) for (const dress of ['', 'Unterwäsche']) {
            setMaker({ shot, dress, marks: ['Brille', 'Narbe'] }); all.push(...drawPeople(150)); }
            setMaker();
            return all.flatMap(({ text, chosen }, i) => { const triggers = i % 2 ? 'kinolook7, film grain' : '', read = readPerson(withTriggers(triggers, withExtra(text, 'eine Kette')));
                return Object.entries({ ...chosen, extra: 'eine Kette', triggers }).filter(([id, x]) => String(read[id]) !== String(x) && !(id === 'curl' && !/(straight|wavy|curly|coiled) [a-z -]+ hair/.test(text)) && !(id === 'hair' && chosen.cut === 'Glatze')).map(x => [x, read[x[0]], text]); }); }""")
        assert not wrong, wrong[:3]
        odd = page.evaluate("""() => Array.from({ length: 20 }, () => drawPeople(50)).flat().filter(({ chosen: x }) => ![x.curl, ""].includes(curlOf(x.cut)) || x.curl === "Kraus" && MAKER_FIELDS.cut[1].find(y => y[0] === x.cut)[2].includes("loose")).map(x => x.note)""")
        assert not odd, odd[:3]
        assert page.evaluate("[readPerson('Ein Baum'), readPerson(undefined)]") == [None, None]
        page.click("#makerOpen")
        page.wait_for_selector("#maker[open]")
        page.select_option("#maker-sex", "Frau")
        page.select_option("#maker-cut", "Bob")
        page.fill("#makerExtra", "eine Kette")
        page.fill("#makerCount", "2")
        page.click("#makerGo")
        page.wait_for_function("!working && document.querySelector('#status').textContent.startsWith('Fertig')")
        made, text = k.jobs[-1], k.jobs[-1]["prompt"]["inputs"]["text"]
        person = made["save"]["_meta"]["person"]
        assert person["cut"] == "Bob" and person["nose"] and person["extra"] == "eine Kette", person

        def view(name):
            page.evaluate("async name => { if (!pictures.includes(name)) pictures.unshift(name); await showPicture(pictures.indexOf(name)); }", name)
        plain, = k.create("Ein Baum")
        k.pictures["baum.png"], k.pictures["neu.png"] = png(64, 64, plain), png(832, 1248, made)
        old = copy.deepcopy(made)
        del old["save"]["_meta"]
        k.pictures["alt.png"] = png(832, 1248, old)
        view("baum.png")
        assert page.is_hidden("#toMaker") and "Charakter" not in k.text("#facts")
        for name in ("neu.png", "alt.png"):
            page.evaluate("document.querySelector('#viewer').open || document.querySelector('#viewer').showModal()")
            view(name)
            assert f"Nase: {person['nose']}" in k.text("#facts") and "Frisur: Bob" in k.text("#facts")
            page.click("#toMaker")
            page.wait_for_selector("#maker[open]")
            assert k.text("#makerText") == text and k.value("#makerCount") == "1" and page.is_checked("#makerSame"), "exactly this person"
            page.select_option("#maker-cut", "Dutt")
            count = len(k.jobs)
            page.click("#makerGo")
            page.wait_for_function("!working && document.querySelector('#status').textContent.startsWith('Fertig')")
            new, = k.jobs[count:]
            assert "neat bun" in new["prompt"]["inputs"]["text"] and " bob " not in new["prompt"]["inputs"]["text"]
            assert new["sample"]["inputs"]["seed"] == made["sample"]["inputs"]["seed"] and new["prompt"]["inputs"]["text"].split("She has")[0] == text.split("She has")[0]
        page.click("#makerOpen")
        page.wait_for_selector("#maker[open]")
        assert page.is_hidden("#makerSameBox"), "only for the person of a picture"


def test_auslesen():
    words = "Ein Bär im Schnee\nNegative prompt: Text\nSteps: 9, Sampler: DPM++ 2M, Seed: 77, Size: 512x768"

    def jpg(code, tiff=None):
        exif, out = Image.Exif(), BytesIO()
        exif.get_ifd(0x8769)[0x9286] = code
        Image.new("RGB", (8, 8)).save(out, tiff or "JPEG", exif=exif)
        return out.getvalue()

    def written(kind, data):
        whole = png()
        return whole[:33] + struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data)) + whole[33:]
    with kopfkino() as k:
        k.page.click("#jump [data-to=toolsTitle]")
        k.page.click("#toolChoice [data-tool=read]")

        def read(content):
            k.page.set_input_files("#toolFiles", file("bild.png", content))
            k.page.click("#toolGo")
            k.page.wait_for_function("!document.querySelector('#toolGo').disabled")
            return k.text("#toolFacts") if k.page.is_visible("#toolFound") else k.text("#toolInfo")
        for content in (jpg(b"UNICODE\0" + words.encode("utf-16be")), jpg(b"UNICODE\0" + words.encode("utf-16le")), jpg(b"ASCII\0\0\0" + words.encode()), jpg(b"UNICODE\0" + words.encode("utf-16be"), "WEBP"),
                        written(b"tEXt", b"parameters\0" + words.encode("latin1")), written(b"iTXt", b"parameters\0\0\0de\0Werte\0" + words.encode())):
            assert words in read(content), read(content)
        k.page.click("#toolUse")
        k.page.wait_for_function("document.querySelector('#seed').value === '77'")
        assert k.value("#scene") == "Ein Bär im Schnee" and k.value("#steps") == "9" and k.value("#sampler") == "dpmpp_2m"
        k.create("Ein Baum")
        own = k.jobs[-1]
        k.page.fill("#scene", "")
        assert "Ein Baum" in read(png(graph=own))
        k.page.click("#toolUse")
        k.page.wait_for_function("document.querySelector('#scene').value === 'Ein Baum'")
        foreign = {"1": {"class_type": "CLIPTextEncode", "inputs": {"text": "a red fox"}}, "2": {"class_type": "SamplerCustomAdvanced", "inputs": {}}}
        assert "a red fox" in read(png(graph=foreign))
        assert "a red fox" in read(png(graph={**foreign, "3": {"class_type": "KSampler", "inputs": {"positive": 5}}})), "a graph this page does not understand"
        assert "kein Prompt" in read(png()) and "kein Prompt" in read(jpg(b"")) and "kein Prompt" in read(b"\xff\xd8Exif\0\0II*\0\xff\xff\xff\xff")


def test_fehler():
    with kopfkino() as k:
        k.failure = "CUDA out of memory"
        k.create("Ein Baum")
        assert "Speicher der Grafikkarte reicht nicht" in k.text("#status")
        k.failure = "gone"
        k.create()
        assert "mittendrin beendet" in k.text("#status")
        k.page.click("#waiting button")  # it would go on first
        assert k.page.is_hidden("#resume")
        k.failure, k.running = None, True
        k.page.click("#go")
        k.wait_text("#go", "einreihen")
        for _ in range(200):
            if len(k.jobs) < 3:
                k.page.wait_for_timeout(20)
        assert len(k.jobs) == 3
        k.page.wait_for_timeout(100)
        k.page.click("#cancel")
        k.wait_text("#status", "Abgebrochen")
        assert ("/interrupt", {"prompt_id": "2"}) in k.posts, k.posts
        k.running = False
        k.create()
        assert k.text("#status").startswith("Fertig")


def test_fehlende_modelle():
    with kopfkino() as k:
        k.page.evaluate("document.querySelector('#toolsFold').open = true")
        assert k.page.is_visible("#poseBox") and k.page.is_visible("#way")
    with kopfkino(missing={POSE_LORA, "seedvr2_ema_vae_fp16.safetensors", "birefnet.safetensors", KREA}) as k:
        k.page.evaluate("document.querySelector('#toolsFold').open = true")
        assert k.page.is_hidden("#poseBox") and k.page.is_hidden("#way") and k.page.is_visible("#toolFiles")
        assert KREA not in k.page.locator("#model option").evaluate_all("x => x.map(o => o.value)")
        k.create("Ein Baum")
        k.gallery(next(iter(k.pictures)))
        assert k.page.is_hidden("#cutOut")


def test_aufteilung():
    with kopfkino(width=1900) as k:
        page = k.page

        def widths():
            return page.evaluate("[document.querySelector('#form').offsetWidth, document.querySelector('#view').offsetWidth]")

        def drag(by):
            x = page.locator("#divider").bounding_box()["x"] + 8
            page.mouse.move(x, 400)
            page.mouse.down()
            page.mouse.move(x + by, 400, steps=4)
            page.mouse.up()

        def fits():
            return page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        left, right = widths()
        drag(200)
        assert widths() == [left + 200, right - 200] and fits()
        k.open()
        assert widths()[0] == left + 200, "kept after a reload"
        k.clear()
        assert widths()[0] == left + 200, "kept after clearing the form"
        drag(3000)
        assert widths()[1] == 400
        drag(-3000)
        assert widths()[0] == 340 and fits()
        page.focus("#divider")
        page.keyboard.press("ArrowRight")
        assert widths()[0] == 360
        page.dblclick("#divider", position={"x": 8, "y": 300})
        assert widths() == [left, right]
        for width in (1010, 390):
            page.set_viewport_size({"width": width, "height": 800})
            assert fits() and page.is_visible("#divider") == (width > 1000), width


def test_zahnrad():
    with kopfkino() as k:
        page = k.page
        assert page.is_hidden("#keyHint")
        page.click("#settingsOpen")
        page.wait_for_function("document.querySelector('#iniBilder').value")
        assert k.value("#iniBranch") == "main" and page.is_hidden("#restart")
        page.fill("#iniBilder", "falsch")
        page.click("#iniSave")
        k.wait_text("#iniInfo", "gibt es nicht")
        assert page.is_hidden("#restart")
        page.fill("#iniBilder", " E:\\Neu ")
        page.click("#iniSave")
        k.wait_text("#iniInfo", "Gespeichert")
        assert k.settings == {"Bilder": "E:\\Neu", "Modelle": "D:\\Modelle", "SkySend": "", "Branch": "main"}, k.settings
        with page.expect_navigation():
            page.click("#restart")
        k.ready()
        assert ("restart", {}) in k.posts


def test_schliessen():
    with kopfkino() as k:
        page, asked = k.page, []
        page.on("dialog", lambda d: asked.append(d.type))
        # Playwright does not see beacons, so they are counted
        page.add_init_script("navigator.sendBeacon = address => { localStorage.sent = (localStorage.sent ?? '') + address + ' '; return true; }")
        page.reload()
        k.ready()
        page.evaluate("localStorage.removeItem('sent')")
        page.fill("#scene", "x")  # a browser only asks after something was done

        def leave():
            asked.clear()
            page.reload()
            k.ready()
            page.fill("#scene", "x")
            sent = page.evaluate("localStorage.sent ?? ''").split()
            page.evaluate("localStorage.removeItem('sent')")
            return len(asked), sent
        assert leave() == (1, ["/api/einfache-seite/closed"]), asked
        page.click("#settingsOpen")
        assert page.is_checked("#askClose") and page.is_checked("#endToo")
        page.uncheck("#askClose")
        k.wait_text("#closeInfo", "Gespeichert")
        page.uncheck("#endToo")
        page.wait_for_function("pageSettings.all.keepRunning")
        page.click("#settingsClose")
        assert leave() == (0, []), asked
        page.click("#settingsOpen")
        assert not page.is_checked("#askClose") and not page.is_checked("#endToo")
        page.check("#askClose")
        page.wait_for_function("!pageSettings.all.closeAtOnce")
        page.evaluate("dispatchEvent(new KeyboardEvent('keydown', { key: 'F5' }))")
        assert leave() == (0, []), "loading again on purpose needs no question"


def test_verschluesseln():
    """Encryption only starts after the key was shown and its end typed in."""
    with kopfkino() as k:
        page = k.page

        def buttons():
            return page.evaluate("[...document.querySelectorAll('#vaultButtons button')].filter(x => x.offsetParent).map(x => x.id)")

        def actions():
            return [x[1]["action"] for x in k.posts if x[0] == "vault"]
        page.click("#settingsOpen")
        k.wait_text("#vaultState", "0 von 3")
        assert buttons() == ["vaultOn"]
        page.click("#vaultOn")
        page.wait_for_selector("#codeBox", state="visible")
        assert k.text("#code") == CODE and not k.vault["on"]
        page.fill("#codeEnd", "2346")
        page.click("#confirmForm button")
        k.wait_text("#vaultInfo", "nicht die letzten")
        assert actions() == ["create"]
        page.fill("#codeEnd", "2345")
        page.click("#confirmForm button")
        k.wait_text("#vaultInfo", "Eingeschaltet")
        assert k.vault["on"] and k.text("#code") == "" and buttons() == ["vaultAll", "vaultOff", "codeShow"], buttons()

        # Progress, stopping and going on
        k.vault["total"] = 500
        page.click("#vaultAll")
        k.wait_text("#vaultCount", "von 500")
        assert not buttons() and page.is_visible("#vaultBar")
        page.click("#vaultStop")
        k.wait_text("#vaultInfo", "Abgebrochen")
        k.vault["total"] = 2
        page.click("#vaultAll")
        k.wait_text("#vaultInfo", "alle Bilder sind verschlüsselt")
        assert buttons() == ["vaultNone", "vaultOff", "codeShow"], buttons()
        k.vault["total"] = 500
        page.click("#vaultNone")
        k.wait_text("#vaultCount", "Entschlüsselt")
        k.open()  # goes on without the page, which picks it up again
        k.vault["job"]["total"] = 2
        page.click("#settingsOpen")
        k.wait_text("#vaultState", "aus. 0 von")
        assert buttons() == ["vaultOn", "codeShow"]


def test_passwort():
    with kopfkino() as k:
        page = k.page
        k.vault.update(on=True, has_key=True, ready=True)
        page.click("#settingsOpen")
        k.wait_text("#vaultState", "0 von 3")
        assert page.is_hidden("#oldPassword") and page.is_hidden("#passwordRemove")
        page.fill("#newPassword", "abc")
        page.keyboard.press("End")
        page.keyboard.type("d")
        page.click("#passwordSave")
        k.wait_text("#passwordInfo", "Gespeichert")
        assert k.password == "abcd" and k.value("#newPassword") == ""
        page.click("#codeShow")
        page.fill("#askPassword", "falsch")
        page.click("#askForm button")
        k.wait_text("#vaultInfo", "stimmt nicht")
        assert page.is_hidden("#codeBox")
        page.fill("#askPassword", "abcd")
        page.click("#askForm button")
        page.wait_for_selector("#codeBox", state="visible")
        assert page.is_hidden("#confirmForm")
        page.click("#settingsClose")
        page.wait_for_function("!document.querySelector('#code').textContent")  # not left in a closed window; the browser reports closing a moment later
        page.click("#settingsOpen")
        page.click("#passwordRemove")
        k.wait_text("#passwordInfo", "stimmt nicht")
        page.fill("#oldPassword", "abcd")
        page.click("#passwordRemove")
        k.wait_text("#passwordInfo", "entfernt")
        assert k.password == "" and page.is_hidden("#oldPassword")

        # On another computer
        k.vault["missing"] = True
        k.open()
        page.click("#keyHintOpen")
        page.wait_for_selector("#recoverCode", state="visible")
        page.fill("#recoverCode", "x")
        page.click("#recoverForm button")
        k.wait_text("#vaultInfo", "Tippfehler")
        page.fill("#recoverCode", CODE)
        page.click("#recoverForm button")
        k.wait_text("#vaultInfo", "Der Schlüssel passt")
        assert page.is_hidden("#keyHint") and page.is_hidden("#recoverForm")


def test_tresor():
    from tresor_test import check
    check()


def test_dateien():
    """Without a browser: model detection, equal version numbers, scripts Windows PowerShell can read."""
    sys.path.insert(0, str(APP))
    from family import detect, trigger
    for key, found in [("txt_fusion.a.lora_A.weight", ("krea2", True)), ("distilled_guidance_layer.x", ("chroma", False)), ("conditioner.embedders.1.model.x", ("SDXL", False)),
                       ("noise_refiner.0.x", ("zimage", False)), ("lora_unet_blocks_3_cross_attn_q_proj.lora_down.weight", ("anima", True)),
                       ("diffusion_model.blocks.0.self_attn.q.lora_A.weight", ("unbekannt", True)), ("irgendwas", ("unbekannt", False))]:
        assert detect({key: {}}) == found, (key, detect({key: {}}))
    for key, shape, found in [("double_blocks.0.img_mlp.0.lora_B.weight", [18432, 32], "flux2klein"), ("single_blocks.0.linear1.lora_B.weight", [27648, 16], "flux2klein"),
                              ("transformer.single_transformer_blocks.0.attn.to_qkv_mlp_proj.lora_B.weight", [27648, 16], "flux2klein"),
                              ("double_blocks.0.img_mod.lin.lora_B.weight", [18432, 16], "FLUX 1 oder 2"), ("double_blocks.0.img_mlp.0.lora_B.weight", [24576, 32], "FLUX 1 oder 2")]:
        assert detect({key: {"shape": shape}}) == (found, True), (key, shape)
    for tags, word in [('{"1_x": {" haru7 ": 1}}', "haru7"), ('{"x": {"rot": 3, "blau": 2}}', ""), ('{"x": {"": 1}}', ""), ("kaputt", ""), ("[]", ""), ('{"x": 1}', "")]:
        assert trigger({"__metadata__": {"ss_tag_frequency": tags}}) == word, tags
    assert trigger({}) == ""

    # A LoRA from fal.ai: other names, the same data, and nothing is overwritten
    from convert import Problem, convert, lora_folder

    def lora(*names, cut=0):
        head = json.dumps({"__metadata__": {"steps": "1000"}, **{x: {"dtype": "U8", "shape": [4], "data_offsets": [i * 4, i * 4 + 4]} for i, x in enumerate(names)}}).encode()
        return (struct.pack("<Q", len(head)) + head + bytes(range(len(names) * 4)))[:-cut or None]
    with tempfile.TemporaryDirectory() as folder:
        source, target = Path(folder, "fal.safetensors"), Path(folder, "neu.safetensors")
        good = ["base_model.model.blocks.0.attn.wk.lora_A.weight", "base_model.model.txtmlp.1.lora_B.weight"]
        source.write_bytes(lora(*good))
        convert(source, target)
        made = target.read_bytes()
        size = struct.unpack("<Q", made[:8])[0]
        head = json.loads(made[8:8 + size])
        assert size % 8 == 0 and made[8 + size:] == bytes(range(8)) and head.pop("__metadata__") == {"steps": "1000"}
        assert [(x, y["data_offsets"]) for x, y in head.items()] == [("diffusion_model.blocks.0.attn.wk.lora_A.weight", [0, 4]), ("diffusion_model.txtmlp.1.lora_B.weight", [4, 8])]
        for content, said in [(lora(*good), "gibt es"), (made, "passt schon"), (lora(*good, cut=1), "unvollständig"), (b"{}", "keine lesbare"), (lora("base_model.model.double_blocks.0.x.lora_A.weight"), "keine Krea-2-LoRA")]:
            source.write_bytes(content)
            if said != "gibt es":
                target = Path(folder, "zwei.safetensors")
            try:
                convert(source, target)
            except Problem as e:
                assert said in str(e), (said, e)
            else:
                assert False, said
        assert sorted(x.name for x in Path(folder).iterdir()) == ["fal.safetensors", "neu.safetensors"] and Path(folder, "neu.safetensors").read_bytes() == made
        assert lora_folder(Path(folder)) == Path(folder, "ComfyUI/models/loras")
        Path(folder, "kopfkino.ini").write_text("; Modelle=X:\\alt\nModelle = D:\\Größe 1\nBranch=dev\n", encoding="utf-8-sig")
        assert lora_folder(Path(folder)) == Path("D:/Größe 1/loras")

    def read(name):
        return (ROOT / name).read_text(encoding="utf-8-sig")
    versions = [re.search(pattern, read(name))[1] for name, pattern in [
        ("Install-Kopfkino.ps1", r"(?m)^\$version = '([\d.]+)'"), ("README.md", r"\*\*([\d.]+)\*\*"), ("CHANGELOG.md", r"## \[([\d.]+)\]"),
        ("app/einfache-seite/web/index.html", r'id="version">([\d.]+)<'), ("../README.md", r"(?s)Kopfkino.*?\(v([\d.]+)\)")]]
    assert len(set(versions)) == 1, versions
    assert (ROOT / "app/start.ps1").read_bytes().isascii()
    for name in ("Install-Kopfkino.ps1", "app/einstellungen.ps1"):
        assert (ROOT / name).read_bytes().startswith(b"\xef\xbb\xbf"), name + " needs a BOM for its umlauts"
    for name in ("Install-Kopfkino.ps1", "app/einstellungen.ps1", "app/start.ps1"):
        script = f"$e = $null; [void][Management.Automation.Language.Parser]::ParseFile('{ROOT / name}', [ref]$null, [ref]$e); $e.Count"
        assert subprocess.run(["powershell", "-NoProfile", "-Command", script], capture_output=True, text=True, check=True).stdout.strip() == "0", name


def run(name):
    start, problem = time.time(), ""
    try:
        globals()["test_" + name]()
    except Exception:
        problem = traceback.format_exc()
    return name, problem, time.time() - start


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    names = sys.argv[1:] or [x[5:] for x in globals() if x.startswith("test_")]
    failed = 0
    with Pool(min(6, len(names))) as pool:
        for name, problem, seconds in pool.imap_unordered(run, names):
            failed += bool(problem)
            print("FEHLER" if problem else "ok    ", name, f"{seconds:.0f} s", problem and "\n" + problem)
    print(f"{len(names) - failed} von {len(names)} Tests ok")
    sys.exit(bool(failed))
