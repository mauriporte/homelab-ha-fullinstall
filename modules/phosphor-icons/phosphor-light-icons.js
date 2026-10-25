// Phosphor Light icons (MIT, phosphoricons.com) as the "phl:" icon set: icon: phl:lightbulb, phl:plug, phl:house...
// Each SVG is fetched once from /local/phosphor-light/ (put there by setup.sh) and cached.
const BASE = "/local/phosphor-light/";
const cache = new Map();

async function getIcon(name) {
  if (!cache.has(name)) {
    cache.set(name, fetch(`${BASE}${name}-light.svg`)
      .then((r) => (r.ok ? r.text() : ""))
      .then((svg) => ({
        path: [...svg.matchAll(/\sd="([^"]+)"/g)].map((m) => m[1]).join(" "),
        viewBox: "0 0 256 256",
      })));
  }
  return cache.get(name);
}

async function getIconList() {
  const r = await fetch(`${BASE}icons.json`);
  return r.ok ? (await r.json()).map((name) => ({ name })) : [];
}

window.customIcons = window.customIcons || {};
window.customIcons.phl = { getIcon, getIconList };
