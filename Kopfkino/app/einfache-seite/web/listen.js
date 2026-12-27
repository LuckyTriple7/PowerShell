// What index.html and editor.html both need to know about szenen.json and charaktere.json
const wrong = text => { throw new Error(text); };
function listTrouble(err) {
  const line = /line (\d+)/.exec(err.message)?.[1], near = /"([^]*)"(?:\.\.\.)? is not valid/.exec(err.message)?.[1];
  return err instanceof SyntaxError ? `Schreibfehler${line ? ` in Zeile ${line}` : near ? ` bei „${near.trim()}“` : ""}. Oft fehlt dort ein Komma oder Anführungszeichen, oder es ist eins zu viel.` : err instanceof TypeError ? "Der Aufbau stimmt nicht." : err.message;
}
const filled = words => typeof words === "string" && !!words.trim();
const SHAPES = ["1:1", "3:4", "2:3", "9:16", "4:3", "3:2", "16:9"]; // the same as in the form
const readScenes = ({ Hinweis, ...groups }) => {
  const all = {};
  for (const [group, scenes] of Object.entries(groups)) for (const { Titel: title, Format: shape, Kurz: info, Text: text } of scenes) {
    if (!title || !text) wrong(`In der Gruppe „${group}“ fehlt bei „${title || text}“ der Titel oder der Text.`);
    if (Object.hasOwn(all, title)) wrong(`Den Titel „${title}“ gibt es zweimal.`);
    if (!SHAPES.includes(shape)) wrong(`Bei „${title}“ gibt es das Format „${shape ?? ""}“ nicht.`);
    all[title] = { group, title, shape, info, text };
  }
  if (!Object.keys(all).length) wrong("Es steht keine Szene darin.");
  return all;
};
const readFeatures = data => {
  const features = Object.fromEntries(Object.entries(data.Merkmale).map(([name, all]) => [name, Object.entries(all).map(([x, words]) => [x, ...[words].flat()])]));
  for (const name of ["Hautton", "Körperbau", "Größe", "Haarfarbe", "Haarstruktur", "Frisur", "Bart", "Augenfarbe", "Augenform", "Augenbrauen", "Gesichtsform", "Nase", "Mund", "Kinn", "Ausdruck", "Kleidung", "Hintergrund"]) {
    if (!features[name]?.length) wrong(`Das Merkmal „${name}“ fehlt.`);
    for (const [x, ...words] of features[name]) if (name !== "Kleidung" && !filled(words[0])) wrong(`Bei ${name} fehlen für „${x}“ die englischen Wörter.`);
  }
  for (const [x, , , portrait] of features.Körperbau) if (!filled(portrait)) wrong(`Bei Körperbau fehlen für „${x}“ die Wörter für ein Porträt.`);
  for (const [x, top, below, bare] of features.Kleidung) {
    if (bare === undefined && !(filled(top) && filled(below))) wrong(`Bei Kleidung fehlt für „${x}“ das Oberteil oder alles darunter.`);
    if (bare !== undefined && !["man", "woman"].every(sex => Array.isArray(bare?.[sex]) && filled(bare[sex][0]) && filled(bare[sex][1]))) wrong(`Bei Kleidung fehlt für „${x}“ ein Text für Mann oder Frau.`);
  }
  const known = (where, name, x) => features[name].some(y => y[0] === x) ? x : wrong(`${where}: „${x}“ gibt es bei ${name} nicht.`), looks = { skin: "Hautton", hair: "Haarfarbe", curl: "Haarstruktur", eyes: "Augenfarbe", lids: "Augenform" };
  const typical = (where, x) => Object.values(looks).map(name => x[name] ? known(where, name, x[name]) : "");
  const NATURE = Object.fromEntries(Object.entries(data.Aussehen).map(([look, x]) => [look, Object.fromEntries(Object.entries(looks).filter(([, name]) => x[name]?.length).map(([id, name]) => [id, x[name].map(y => known(look, name, y))]))]));
  for (const look in NATURE) if (!NATURE[look].hair) wrong(`Aussehen „${look}“: Die Haarfarbe fehlt.`);
  const TYPICAL = {}, ORIGINS = Object.fromEntries(Object.entries(data.Herkunft).map(([group, x]) => {
    if (x["egal woher"]) TYPICAL[group] = typical(group, x["egal woher"]);
    if (!x.Länder.length) wrong(`In der Gruppe „${group}“ steht kein Land.`);
    return [group, x.Länder.map(land => {
      if (!land.Name || !land.Englisch) wrong(`In der Gruppe „${group}“ fehlt bei „${land.Name || land.Englisch}“ der Name oder das englische Wort.`);
      if (!NATURE[land.Aussehen]) wrong(`${land.Name}: Das Aussehen „${land.Aussehen ?? ""}“ gibt es nicht.`);
      TYPICAL[land.Name] = typical(land.Name, land);
      return [land.Name, land.Englisch, land.Aussehen];
    })];
  }));
  if (!Object.keys(ORIGINS).length) wrong("Es steht keine Herkunft darin.");
  for (const [face, all] of Object.entries(data["Kinn passend zur Gesichtsform"])) all.forEach(x => known(face, "Kinn", x));
  return { features, ORIGINS, TYPICAL, NATURE, CHINS: data["Kinn passend zur Gesichtsform"], MARKS: Object.entries(data.Besonderheiten) };
};
// After "wears". Clothes without shoes have words for each sex: [portrait, whole figure]
const dressWords = ([, top, below, bare], sex, whole) => bare ? bare[sex][whole ? 1 : 0] : top + (whole ? `, ${below}` : "");
