// Build the Word version of the exam in the school's question-paper format (the format of the ASAS Kimia XI 2026 paper):
// Letter page, Calibri 11, numbered questions, options "A. …", complex multiple choice as "□ …", Tepat/Tidak Tepat
// tables left empty, and in the keyed version a red "Jawaban: …" line after each question.
// Usage (after render.py has written soal.json):
//   NODE_PATH="$(npm root -g)" node print/naskah-fisika-x/docx.mjs
// Writes print/naskah-fisika-x.docx (with key) and print/naskah-fisika-x-kunci-kosong.docx (blank key).
import { createRequire } from "module";
import { readFileSync, writeFileSync } from "fs";
const require = createRequire(import.meta.url);
const { chromium } = require("playwright");
const D = require("docx");
const { Document, Packer, Paragraph, TextRun, ImageRun, Table, TableRow, TableCell, WidthType, AlignmentType, BorderStyle, TabStopType, LevelFormat, LineRuleType } = D;

const DIR = "print/naskah-fisika-x/";
const soal = JSON.parse(readFileSync(DIR + "soal.json", "utf8"));
const figs = JSON.parse(readFileSync(DIR + "figs.json", "utf8"));

// ---- figures: render each <figure> of the stored SVG markup to PNG
const CSS = `body{margin:0;background:#fff;font-family:Lato,"DejaVu Sans",sans-serif;--ink:#1A1F33;--muted:#585E73;--line:#D6DAE3;--accent:#0A64A8;--sunk:#E9EBF1;color:#1A1F33}
figure{margin:0 0 30px;padding:6px;width:560px;display:block;text-align:center}figure svg{display:block;width:100%;height:auto;color:#1A1F33}
figcaption{font-size:13px;color:#585E73;margin-top:4px}`;
const browser = await chromium.launch();
const page = await browser.newPage({ deviceScaleFactor: 2, viewport: { width: 700, height: 900 } });
const png = {};
for (const s of soal.filter(x => x.fig)) {
  await page.setContent(`<!doctype html><html><head><meta charset="utf-8"><style>${CSS}</style></head><body>${figs[s.id].soal}</body></html>`);
  const els = await page.$$("figure");
  png[s.id] = [];
  for (const el of els) {
    const box = await el.boundingBox();
    png[s.id].push({ data: await el.screenshot({ type: "png" }), w: box.width, h: box.height });
  }
}
await browser.close();

// ---- document parts
const FONT = "Calibri", RED = "FF0000", IND = 394, HANG = 360;
const sp = { line: 240, lineRule: LineRuleType.AUTO, before: 0, after: 40 };
const run = (text, o = {}) => new TextRun({ text, font: FONT, size: 22, ...o });
const para = (children, o = {}) => new Paragraph({ children, spacing: sp, ...o });
const thin = { style: BorderStyle.SINGLE, size: 4, color: "000000" };
const borders = { top: thin, bottom: thin, left: thin, right: thin };

function figure(id) {
  return png[id].map(f => {
    const maxW = 400, k = Math.min(1, maxW / f.w);  // at most ~4,2 in wide
    return para([new ImageRun({ type: "png", data: f.data, transformation: { width: Math.round(f.w * k), height: Math.round(f.h * k) } })], { alignment: AlignmentType.CENTER, spacing: { before: 60, after: 60 }, keepNext: true });
  });
}

function bsTable(s) {
  const W = [6600, 1280, 1480];
  const cell = (children, w, o = {}) => new TableCell({ children, width: { size: w, type: WidthType.DXA }, borders, margins: { top: 40, bottom: 40, left: 100, right: 100 }, ...o });
  const head = new TableRow({ tableHeader: true, children: ["Pernyataan", ...s.kolom].map((h, i) => cell([para([run(h, { bold: true })], { alignment: AlignmentType.CENTER, spacing: { before: 0, after: 0 } })], W[i])) });
  const rows = s.opsi.map(o => new TableRow({ children: [cell([para([run(o)], { spacing: { before: 0, after: 0 } })], W[0]), cell([para([run("")])], W[1]), cell([para([run("")])], W[2])] }));
  return new Table({ width: { size: W.reduce((a, b) => a + b), type: WidthType.DXA }, columnWidths: W, rows: [head, ...rows] });
}

function question(s, withKey) {
  const out = [];
  const tabs = [{ type: TabStopType.LEFT, position: IND }];
  s.soal.forEach((t, i) => out.push(i === 0
    ? para([run(`${s.no}.\t${t}`)], { indent: { left: IND, hanging: HANG }, tabStops: tabs, keepNext: true, keepLines: true })
    : para([run(t)], { indent: { left: IND }, keepNext: true, keepLines: true })));
  if (s.fig) out.push(...figure(s.id));
  if (s.format === "pilihan-ganda") s.opsi.forEach((o, k) => out.push(para([run(`${"ABCDE"[k]}.\t${o}`)], { indent: { left: IND + HANG, hanging: HANG }, tabStops: [{ type: TabStopType.LEFT, position: IND + HANG }] })));
  else if (s.format === "pilihan-ganda-kompleks") s.opsi.forEach(o => out.push(para([run(`□ ${o}`)], { indent: { left: IND } })));
  else out.push(bsTable(s));
  if (withKey) {
    if (s.format === "pilihan-ganda") out.push(para([run(`Jawaban: ${s.jawab[0]}`, { color: RED })], { indent: { left: IND } }));
    else {
      out.push(para([run("Jawaban:", { color: RED })], { indent: { left: IND } }));
      s.jawab.forEach(j => out.push(s.format === "pilihan-ganda-kompleks"
        ? new Paragraph({ children: [run(j, { color: RED })], numbering: { reference: "jawab", level: 0 }, spacing: sp })
        : para([run(j, { color: RED })], { indent: { left: IND } })));
    }
  }
  out.push(para([run("")], { spacing: { before: 0, after: 80 } }));
  return out;
}

function build(withKey) {
  const children = [];
  for (const s of soal) {
    if (s.no === 21) children.push(para([run("Soal nomor 21 sampai 30 berikut adalah soal setara TKA.", { bold: true, italics: true })], { spacing: { before: 120, after: 80 }, keepNext: true }));
    children.push(...question(s, withKey));
  }
  return new Document({
    creator: "Knowledge Map Project",
    title: "Ujian Fisika Kelas X",
    styles: { default: { document: { run: { font: FONT, size: 22 } } } },
    numbering: { config: [{ reference: "jawab", levels: [{ level: 0, format: LevelFormat.BULLET, text: "•", alignment: AlignmentType.LEFT, style: { paragraph: { indent: { left: IND + HANG, hanging: 260 } }, run: { color: RED } } }] }] },
    sections: [{ properties: { page: { size: { width: 12240, height: 15840 }, margin: { top: 1440, right: 1440, bottom: 1440, left: 1440 } } }, children }],
  });
}

writeFileSync("print/naskah-fisika-x.docx", await Packer.toBuffer(build(true)));
writeFileSync("print/naskah-fisika-x-kunci-kosong.docx", await Packer.toBuffer(build(false)));
console.log("docx: 2 files, figures:", Object.values(png).reduce((a, b) => a + b.length, 0));
