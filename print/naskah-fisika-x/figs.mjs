// Draw the figures of the exam items with the path pages' own code (docs/jalur-<id>.html) and store them as SVG markup.
// Usage: NODE_PATH="$(npm root -g)" node print/naskah-fisika-x/figs.mjs <need.json> <figs.json>
// need.json comes from `python print/naskah-fisika-x/content.py`: [{id, page, varian}].
import { createRequire } from "module";
import { readFileSync, writeFileSync } from "fs";
import { resolve } from "path";
const require = createRequire(import.meta.url);
const { chromium } = require("playwright");
const [, , needFile, outFile] = process.argv;
const need = JSON.parse(readFileSync(needFile, "utf8"));
const browser = await chromium.launch();
const out = {};
for (const page of [...new Set(need.map(n => n.page))]) {
  const p = await browser.newPage();
  await p.goto("file://" + resolve("docs/" + page));
  const got = await p.evaluate(list => Object.fromEntries(list.map(n => {
    const it = ITEM[n.id], v = it.varian[n.varian];
    return [n.id, {varian: n.varian, soal: figsHTML(it, v), bahas: figsHTML(it, v, {marks: 9})}];
  })), need.filter(n => n.page === page));
  Object.assign(out, got);
  await p.close();
}
await browser.close();
writeFileSync(outFile, JSON.stringify(out, null, 1) + "\n");
console.log("figures:", Object.keys(out).length);
