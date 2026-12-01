# Printable modules

Printable (A4 PDF) versions of the learning modules, for students who work on paper. The layout follows the house style of the printed modules: study guide, prerequisite check with *Kotak Ingat* boxes, sub-chapters (Konsep, Rumus, Contoh, Contoh Bertahap, Jebakan, Latihan from Mudah to Sulit), mixed practice, *Soal Setara TKA*, Uji Kompetensi with confidence boxes, review schedule, formula summary, and a full answer key.

| File | What it is |
|---|---|
| `<id>/content.py` | The module's text and items. `check()` re-derives every numeric answer; the tests run it. |
| `<id>/render.py` | Lays the content out as print HTML (`<id>/modul.html`, not committed). |
| `print.mjs` | Prints that HTML to PDF with Chromium (Playwright). |
| `modlib.py` | Shared page builder: a module's `render.py` calls `modlib.build(content, path)`, and `content.META` holds the module-specific text (cover, study guide, summary page, teacher's note). Used by `gerak-vertikal` and later modules; older modules keep their own `render.py`. |
| `kit.py` | Content helpers: Indonesian number format, item builder, seeded noisy data, least-squares slope, and `balance_keys`. |
| `graphs.py` | Shared motion model and the fixed graph templates (GLB, GLBB, combined motion, tracking data). An item adds a motion, data points or a line to a template; graphs and keys come from the same model, and every segment corner must sit on a gridline. |
| `<id>.pdf` | The finished PDF. `scripts/build.py` copies it to `docs/modul-<id>.pdf`, and the module page links to it. |

Modules: `vektor-gerak` (Vektor dan Gerak, kelas X–XI), `gerak-lurus` (Gerak Lurus, kelas X), `gerak-vertikal` (Gerak Vertikal, kelas X), `gerak-parabola` (Gerak Parabola, kelas X–XI), `eksponen-logaritma` (Eksponen dan Logaritma, Matematika kelas X), `vektor` (Vektor dan Operasinya, Matematika kelas X), `trigonometri` (Trigonometri, Matematika kelas X) and `fungsi-linear` (Fungsi Linear dan Persamaan Garis, Matematika kelas X).

Teacher's guide: `vektor-gerak-guru` (Panduan Guru Vektor dan Gerak) pairs with `vektor-gerak`: eight meetings of 2 × 45 minutes (goals, materials, prompts with expected answers, timed activity table, misconceptions, support and challenge, exit tickets), a misconception catalogue, assessment (prerequisite tally sheet, Uji Kompetensi blueprint, rubric, distractor analysis) and a compact key. Its `content.py` imports the student content, applies the same `balance_keys` rotation so answer letters match the student PDF, and `check()` verifies every item reference and new number. `render.py` writes `panduan.html`; print it to `print/vektor-gerak-guru.pdf` with `print.mjs`. The build publishes it as `docs/modul-vektor-gerak-guru.pdf`.

Teacher's guide for a learning path: `jalur-gerak-guru` (Panduan Guru Jalur Gerak Lurus) reads `data/jalur/gerak.json` directly (units, misconceptions, exam, a key for all 111 variants) and adds four meeting plans, classroom activities per unit, how to read the teacher view, and a teacher's response to each of the 26 named mistakes. `check()` verifies that the meetings cover every unit in pack order, that every misconception has a response, and re-derives the new numbers. Print `panduan.html` to `print/jalur-gerak-guru.pdf`; the build publishes it as `docs/jalur-gerak-guru.pdf`.

Exam blueprint: `kisi-kisi-fisika-x` (Kisi-kisi Ujian Fisika Kelas X) lays out a 30-item test with 10 TKA-style items drawn from the four learning paths (Pengukuran 7, Vektor 6, Gerak Lurus 8, GLB dan GLBB 9): indicator, cognitive level (L1–L3), format, TKA type, source item and variant, and key for every number. Only selected-response formats are used (multiple choice, complex multiple choice, Tepat/Tidak Tepat). `content.py` reads the items from `data/jalur/*.json` and `check()` verifies the composition (counts per path, 10 TKA items, levels 8/15/7, formats). Print `kisi.html` to `print/kisi-kisi-fisika-x.pdf` (A4 landscape). It is not copied to `docs/`, because it carries the answer key. Its `susun()` gives every multiple-choice item five options (A–E) by adding the extra wrong options listed in `TAMBAHAN` (exam only; the path items are unchanged) and rotates single-answer items so the keys spread evenly over the letters; the paper below uses the same arrangement, so letters may differ from the path pages.

Exam paper: `naskah-fisika-x` turns that blueprint into a printable test (`print/naskah-fisika-x.pdf`: instructions, 30 items, answer sheet) and a teacher's key with worked solutions (`print/naskah-fisika-x-kunci.pdf`). Figures are drawn by the path pages' own code: `python print/naskah-fisika-x/content.py > print/naskah-fisika-x/need.json`, then `node print/naskah-fisika-x/figs.mjs print/naskah-fisika-x/need.json print/naskah-fisika-x/figs.json` stores them as SVG (committed). `check()` fails if `figs.json` is out of date. Neither PDF is copied to `docs/`. Word versions in the school's question-paper format (Letter, Calibri 11, red "Jawaban: …" after each question): `render.py` also writes `soal.json`, then `node print/naskah-fisika-x/docx.mjs` writes `print/naskah-fisika-x.docx` (with key) and `print/naskah-fisika-x-kunci-kosong.docx` (blank key), with the figures as PNG.

Draft among sequence (see the among generator spec, not yet in `specs/`): `jembatan-gerak-lurus` (Jembatan ke Gerak Lurus, Fisika kelas X), a bridge booklet for classes with weak prerequisites, Steps 0–3 plus a praxis card. It has its own `render.py` layout (codification, translation drill, three support levels, product before discussion) and reuses `modlib.CSS`.

Content files list each multiple-choice item with its key first; at render time `kit.balance_keys` rotates the options so keys spread evenly over A–E and relabels the "pilihan salah" notes to match. Write those notes as letter groups followed by a colon ("B, C: …"); a letter used as a name (mobil A) is left alone. Only modules with an interactive page in `data/modules/` are copied to `docs/`.

To rebuild after editing `content.py` (from the repository root):

```bash
python print/vektor-gerak/render.py
NODE_PATH="$(npm root -g)" node print/print.mjs print/vektor-gerak/modul.html print/vektor-gerak.pdf "Modul Vektor dan Gerak · Fisika SMA Kelas X–XI"
python scripts/build.py
```

Playwright with Chromium is needed only for the PDF step (it is preinstalled in the cloud environment). The fonts are Inter and DejaVu Serif. CI does not rebuild the PDF, so commit the regenerated `<id>.pdf` together with the `content.py` change.

The printable module and the interactive page (`data/modules/<id>.json`) have separate item sets: the PDF has more practice and an Uji Kompetensi, the page has instant answer checking.
