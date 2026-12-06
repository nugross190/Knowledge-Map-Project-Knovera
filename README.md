# Bank LCCM Sejarah

High-school study maps, starting with tools for a history competition in the Lomba Cerdas Cermat Museum (LCCM) style, with three areas: Sejarah Nasional Indonesia (40%), Kebudayaan (30%), and Permuseuman dan Cagar Budaya (30%).

| Page | What it is for |
|---|---|
| `docs/index.html` | Home page: "Mau belajar apa?" with tabs Umum, IPA, IPS, Bahasa and Tingkat Lanjut (from `data/subjects.json`). A subject card opens a grade chooser (Kelas X / XI / XII or all) and shows the progress saved in this browser; "Lanjutkan" reopens the last map. Phones come first: two cards per row, one-row tabs, and the grade chooser opens maps in story mode by default. Below: TKA practice, the history kit and modules. Every subject page links back to it. |
| `docs/peta-<id>.html` story mode | "Mode geser" (`?mode=geser`): the filtered topics as a full-screen feed, one topic per screen. Swipe up for the next topic; tap right or left to step through its summary, blocks and traps; mark it mastered from the side rail. On a wide screen it is a phone-sized column. |
| `docs/bank-<id>.html` swipe mode | "Mode geser" (`?mode=geser`) on every bank, the history bank included: one question per screen from the current filters, endless like a feed. Tap the card for the answer, mark Benar or Salah (saved to the same progress, wrong answers come back more often), swipe up to skip, or drill the current topic. The map's story mode and the home grade chooser link here in Geser view. |
| `docs/tka.html` swipe mode | "Mode geser" (`?mode=geser`): the chosen paper and format as a full-screen feed, one item per screen in paper order. Answer on the card, check it, and see the verdict, the proposed key with its confidence, and the reasoning; results are shared with the page's number grid. |
| `docs/peta.html` | Knowledge map: 23 topics ("simpul"), each with a code such as `SNI-04`, key facts, and commonly confused facts. |
| `docs/bank.html` | Question bank: practice (weighted 40/30/30, optional timer), full list, and per-topic progress. |
| `docs/simulasi.html` | Round simulator for a moderator: compulsory round (babak wajib) with passed-on questions, buzzer round (babak rebutan), 1–3 teams, scoreboard, and a list of missed questions. |
| `docs/peta-fisika.html` | Knowledge map for high-school physics (30 topics), the first of the general subject maps. |
| `docs/peta-matematika.html` | Knowledge map for high-school mathematics (28 topics), covering Matematika and Matematika Tingkat Lanjut (Tingkat Lanjut topics are tagged). |
| `docs/peta-kimia.html` | Knowledge map for high-school chemistry (26 topics), from atomic structure to macromolecules. |
| `docs/peta-biologi.html` | Knowledge map for high-school biology (28 topics), from biodiversity to biotechnology. |
| `docs/peta-ekonomi.html` | Knowledge map for high-school economics (28 topics), from scarcity to accounting. |
| `docs/peta-geografi.html` | Knowledge map for high-school geography (21 topics), from maps and remote sensing to regions and development. |
| `docs/peta-sosiologi.html` | Knowledge map for high-school sociology (20 topics), from sociology as a science to globalisation. |
| `docs/peta-ppkn.html` | Knowledge map for Pendidikan Pancasila (PPKn, 20 topics), organised by its four curriculum elements. |
| `docs/peta-bahasa-indonesia.html` | Knowledge map for Bahasa Indonesia (22 topics): reading, nonfiction and literary texts, language rules. |
| `docs/peta-bahasa-inggris.html` | Knowledge map for Bahasa Inggris (22 topics): reading skills, text types, grammar. |
| `docs/peta-sejarah.html` | Knowledge map for school and TKA history (24 topics), from historical method to Reformasi, plus world history. Separate from the LCCM kit (`peta.html`). |
| `docs/peta-pai.html` | Knowledge map for Pendidikan Agama Islam dan Budi Pekerti (26 topics), organised by its five curriculum elements. |
| `docs/peta-bahasa-sunda.html` | Knowledge map for Bahasa Sunda (20 topics): language, literature, nonliterary texts, and Sundanese culture. |
| `docs/peta-seni-musik.html` | Knowledge map for Seni Musik (20 topics): theory, instruments, Indonesian and world music, singing and creating. |
| `docs/peta-seni-tari.html` | Knowledge map for Seni Tari (20 topics): dance elements, Indonesian dances, dancers, choreography and staging. |
| `docs/peta-seni-rupa.html` | Knowledge map for Seni Rupa (20 topics): elements and principles, 2D and 3D techniques, movements and artists, exhibitions. |
| `docs/peta-bahasa-jepang.html` | Knowledge map for Bahasa dan Sastra Jepang (20 topics): kana and kanji, grammar, everyday topics, culture. |
| `docs/peta-bahasa-arab.html` | Knowledge map for Bahasa dan Sastra Arab (20 topics): letters and roots, qawaid, everyday topics, culture and literature. |
| `docs/peta-informatika.html` | Knowledge map for Informatika (25 topics), organised by its curriculum elements, from computational thinking to digital law. |
| `docs/peta-pkwu.html` | Knowledge map for Prakarya dan Kewirausahaan (21 topics): entrepreneurship core plus crafts, engineering, cultivation, and food processing. |
| `docs/peta-pjok.html` | Knowledge map for PJOK (21 topics): ball games, athletics, gymnastics, swimming, fitness, and health. |
| `docs/bank-fisika.html` | Short-answer question bank for Fisika (263 questions, about a fifth with everyday-context items). |
| `docs/bank-kimia.html` | Short-answer question bank for Kimia (213 questions, about a fifth with everyday-context items). |
| `docs/bank-biologi.html` | Short-answer question bank for Biologi (224 questions, about a fifth with everyday-context items). |
| `docs/bank-matematika.html` | Short-answer question bank for Matematika (266 questions, about a fifth with everyday-context items). |
| `docs/bank-pai.html` | Short-answer question bank for PAI dan Budi Pekerti (244 questions, about a fifth with everyday-context items). |
| `docs/bank-bahasa-sunda.html` | Short-answer question bank for Bahasa Sunda (201 questions, about a fifth with everyday-context items). |
| `docs/bank-seni-musik.html` | Short-answer question bank for Seni Musik (180 questions, about a fifth with everyday-context items). |
| `docs/bank-seni-tari.html` | Short-answer question bank for Seni Tari (151 questions, about a fifth with everyday-context items). |
| `docs/bank-seni-rupa.html` | Short-answer question bank for Seni Rupa (163 questions, about a fifth with everyday-context items). |
| `docs/bank-bahasa-jepang.html` | Short-answer question bank for Bahasa Jepang (230 questions, about a fifth with everyday-context items). |
| `docs/bank-bahasa-arab.html` | Short-answer question bank for Bahasa Arab (194 questions, about a fifth with everyday-context items). |
| `docs/bank-informatika.html` | Short-answer question bank for Informatika (211 questions, about a fifth with everyday-context items). |
| `docs/bank-pkwu.html` | Short-answer question bank for Prakarya dan Kewirausahaan (170 questions, about a fifth with everyday-context items). |
| `docs/bank-pjok.html` | Short-answer question bank for PJOK (229 questions, about a fifth with everyday-context items). |
| `docs/bank-ekonomi.html` | Short-answer question bank for Ekonomi (215 questions, about a fifth to a quarter with everyday-context items). |
| `docs/bank-geografi.html` | Short-answer question bank for Geografi (164 questions, about a fifth to a quarter with everyday-context items). |
| `docs/bank-sosiologi.html` | Short-answer question bank for Sosiologi (156 questions, about a fifth to a quarter with everyday-context items). |
| `docs/bank-ppkn.html` | Short-answer question bank for Pendidikan Pancasila (155 questions, about a fifth to a quarter with everyday-context items). |
| `docs/bank-sejarah.html` | Short-answer question bank for Sejarah (210 questions, about a fifth to a quarter with everyday-context items). |
| `docs/bank-bahasa-indonesia.html` | Short-answer question bank for Bahasa Indonesia (169 questions, about a fifth to a quarter with everyday-context items). |
| `docs/bank-bahasa-inggris.html` | Short-answer question bank for Bahasa Inggris (151 questions, about a fifth to a quarter with everyday-context items). |
| `docs/modul-vektor-gerak.html` | Learning module Vektor dan Gerak: 7 lessons linking vectors with displacement, speed, velocity and relative motion, then 42 exercises in 5 stages from easy to TKA level (14 TKA-style items), with answer checking, hints and worked solutions. |
| `docs/modul-vektor-gerak-guru.pdf` | Teacher's guide for the Vektor dan Gerak module (33 pages A4): eight lesson plans with timed activities, demonstrations, misconceptions, differentiation and exit tickets; Uji Kompetensi blueprint, rubric and distractor analysis; compact answer key. Source in `print/vektor-gerak-guru/`. |
| `docs/modul-vektor-gerak.pdf` | Printable version of the Vektor dan Gerak module (39 pages A4): 5 sub-chapters, 105 exercises from easy to TKA level including 13 TKA-style items, Uji Kompetensi, and an answer key. Source in `print/`. |
| `docs/jalur-pengukuran.html` | Learning path (pilot) Besaran dan Pengukuran, Fisika kelas X: self-paced short cards in 3 packs of 3 units with a break after each pack and a final exam. A prerequisite check with bridges, then units on measuring with non-standard units, everyday instruments, vernier caliper, micrometer, counting significant figures, significant figures in calculations, scientific notation, unit prefixes, and dimensional analysis. 58 item families with 136 variants, feedback keyed to 36 named mistakes, mastery on fresh numbers, spaced review, material cards in a pop-up, a shareable progress card (name, class, time per pack, exam score), and a teacher view for class codes. |
| `docs/jalur-gerak.html` | Learning path (draft, not yet tried with students) Gerak Lurus, Fisika kelas X: 3 packs (position and velocity, acceleration, motion graphs) of 8 units and a final exam. A prerequisite check (negative numbers, "per", unit conversion, reading a graph) with bridges, then units on motion and the reference point, distance and displacement, speed and velocity, converting between m/s and km/jam, the idea of acceleration (speeding up and slowing down), calculating acceleration, reading x–t graphs and reading v–t graphs. 58 item families with 126 variants (3 TKA-style: two cars on a v–t graph, stopping distance, an ojek timetable), feedback keyed to 28 named mistakes, number-line and graph figures with reading marks, and five widgets (reference point, trips on a line, km/jam and m/s conversion, one-second dot trail, graph segments). |
| `docs/jalur-gerak-guru.pdf` | Teacher's guide for Jalur Gerak Lurus (29 pages A4): four meeting plans with timed activities, a classroom activity per unit, how to collect progress codes and read the teacher view, the 28 named mistakes with a teacher's response, the final exam, and a key for all 126 variants. Linked from the path's home view. Source in `print/jalur-gerak-guru/`. |
| `docs/jalur-glbb.html` | Learning path (draft, not yet tried with students) GLB dan GLBB, Fisika kelas X, continuing Jalur Gerak Lurus: 3 packs (GLB; GLBB equations; graphs and free fall) of 7 units and a final exam. A prerequisite check (squares and roots, km/jam and minutes, linear equations, slope and area on a graph) with bridges, then units on uniform motion, meeting and overtaking, v = v₀ + at, s = v₀t + ½at², v² = v₀² + 2as and braking distance, telling GLB from GLBB on x–t, v–t and a–t graphs, and free fall. 51 item families with 103 variants (3 TKA-style: car A catching car B, braking within 30 m, two dropped balls), feedback keyed to 24 named mistakes, curved x–t and a–t graphs, and a two-object widget. |
| `docs/jalur-aljabar-x.html` | Learning path (draft, not yet tried with students) Eksponen, Logaritma, dan Program Linear, Matematika kelas X, built from a set of 30 teacher-supplied practice items: 3 packs (powers and roots; logarithms; lines and linear programming) of 8 units and a final exam. A prerequisite check (powers as repeated factors, square numbers, linear equations and substitution, coordinates) with bridges, then units on exponent laws, simplifying monomials, roots and rationalising, the meaning of a logarithm, logarithm laws, intercepts of a line, regions of linear inequalities, and linear programming models and optimum values. 58 item families with 192 variants (3 TKA-style), feedback keyed to 27 named mistakes, a region figure (shading, numbered regions, corner points), stacked fractions, and four widgets (powers as factors, simplifying roots, powers and logarithms, lines and regions). |
| `docs/jalur-barisan-fungsi.html` | Learning path (draft, not yet tried with students) Barisan, Deret, dan Fungsi, Matematika kelas XI, built from the 30 items of the school's ASAS Matematika Umum Ganjil 2026: 3 packs (arithmetic sequences and series; geometric sequences and series; operations, composition and inverse of functions) of 9 units and a final exam. A prerequisite check (negative numbers, powers and fractions, algebraic expressions and substitution, linear equations) with bridges, then units on the nth term, finding a and b from two terms, arithmetic series, geometric sequences, geometric series, operations on functions and range, composition, finding a function from a composition, and inverse functions. 57 item families with 180 variants (3 TKA-style), feedback keyed to 23 named mistakes, and two widgets (sequence terms with Uₙ and Sₙ, two function machines in both orders). |
| `docs/jalur-gaya-fluida.html` | Learning path (draft, not yet tried with students) Gerak, Gaya, dan Fluida Statis, Fisika kelas XI, built from the school's 30-item Fisika XI paper: 3 packs (vectors and straight-line motion; Newton's laws; static fluids) of 10 units and a final exam. A prerequisite check (Pythagoras, special-angle sine and cosine, unit conversion, one-step linear equations) with bridges, then units on scalars, vectors and resultants, resolving vectors, GLB, GLBB and free fall, Newton's first and second laws, weight, normal force and the incline, string tension and two-body systems, hydrostatic pressure, Pascal's law and Archimedes' law. 72 item families with 195 variants (4 TKA-style), feedback keyed to 33 named mistakes, and six new widgets (forces on a block, incline, two blocks, hydrostatic pressure, hydraulic press, Archimedes). |
| `docs/jalur-inggris-xi.html` | Learning path (draft, not yet tried with students) Simple Present, Simple Past, dan Narrative Text, Bahasa Inggris kelas XI, built from 40 teacher-made items: 3 packs (simple present; simple past; narrative text) of 8 units and a final exam. A prerequisite check (singular and plural subjects, time expressions, pronoun reference) with bridges, then units on verb-s, do/does questions and negatives, regular and irregular past forms, was/were/did, choosing present or past, what a narrative is, its structure, and answering reading questions. Five original short stories; 55 item families with 159 variants (3 TKA-style on one story), feedback keyed to 22 named mistakes, and stepped multiple-choice cards (`bertahap-pg`). |
| `docs/jalur-atom-periodik.html` | Learning path (draft, not yet tried with students) Materi, Struktur Atom, dan Sistem Periodik, Kimia kelas X, built from the school's 30-item PSAS Kimia X 2026/2027 paper: 4 packs (matter; atomic structure; electron configuration and quantum numbers; the periodic table) of 10 units and a final exam. A prerequisite check (subscripts and coefficients in formulas, positive and negative charge, squares and order of operations, Roman numerals) with bridges, then units on matter and what chemistry studies, elements, compounds and mixtures, physical and chemical change, the particles of the atom and their discoverers, atomic number, mass number and ions, electrons per shell, subshells and the Aufbau order, quantum numbers, golongan and periode from the configuration, and periodic trends. 72 item families with 182 variants (3 TKA-style: four unknown elements, ionisation-energy data, an ion's place in the table), feedback keyed to 33 named mistakes, and two widgets (build an atom or ion; electron configuration with orbital boxes). |
| `docs/jalur-vektor.html` | Learning path (draft, not yet tried with students) Vektor, Fisika kelas X, on the same page as the pilot: 2 packs of 3 units and a final exam. A prerequisite check (coordinates, negative numbers, Pythagoras, compass directions, rates) with bridges, then units on scalars and vectors, writing vectors with i and j, magnitude and direction, adding and subtracting on a grid and by components, and average speed against average velocity. 48 item families with 110 variants (3 TKA-style), feedback keyed to 17 named mistakes, grid figures that mark the i and j components and the resultant, and three widgets (move an arrow, add two vectors, compare routes). |
| `docs/tka.html` | TKA 2025 practice: transcribed exam items per subject, with figure descriptions, answer checking against proposed (unofficial) keys, and per-item notes. |
| `docs/404.html` | Shown by GitHub Pages for any missing address, with links back to the start page. |

Every question carries the code of the topic it tests, so a weak result links straight back to the map. Pages are static HTML; practice progress is stored in the viewer's own browser.

## Plan

Where the project goes next, step by step: [`PLAN.md`](PLAN.md).

## Rules and specs

The rules for content, questions, and the agent workflow are in [`specs/`](specs/README.md). AI agents start from [`CLAUDE.md`](CLAUDE.md). A Claude Code skill, `.claude/skills/new-subject/`, runs the full pipeline for adding a subject map.

## Layout

```
data/topics.json        domains, weights, topic codes and titles
data/questions.csv      the question bank (source of truth; edit this)
data/maps/<id>.json     one knowledge map per subject; becomes docs/peta-<id>.html
data/subjects.json      roster of all school subjects and the home page tabs; build.py prints each one's status
data/modules/<id>.json  one learning module per file; becomes docs/modul-<id>.html (specs/module-spec.md)
data/jalur/<id>.json    one learning path per file (pilot); becomes docs/jalur-<id>.html (specs/jalur-spec.md)
print/                  printable PDF modules and their sources; print/<id>.pdf becomes docs/modul-<id>.pdf (print/README.md)
data/tka/<id>.json      one transcribed TKA exam paper per file; all feed docs/tka.html (specs/tka-spec.md)
templates/*.html        page sources; each becomes docs/<same name>
templates/_map.html     shared page for every subject map (files starting with _ are not built directly)
templates/_theme.css    shared light theme, added to every page by build.py
templates/_feed.css     swipe feed ("Mode geser") shared by the map, bank and TKA pages: styles
templates/_feed.js      swipe feed: script (a template pulls shared files in with /*@include _name*/)
templates/_icons.json   subject icons for the home page and map headers
specs/                  rules for content, questions, workflow, and quality checks
scripts/build.py        checks the data, then builds docs/ (rewrites only changed files, removes pages no longer built)
scripts/jalur.py        learning paths: answer generators and validation, used by build.py
tests/test_build.py     tests for the checks and the build (they build into temporary folders, never into docs/)
docs/                   the built site (GitHub Pages serves this folder); generated, never edited by hand
.github/workflows/      CI: validate, test, and confirm docs/ matches a fresh build (including added or removed pages)
```

## Adding or fixing questions

1. Open `data/questions.csv` in a spreadsheet app (Google Sheets, Excel, LibreOffice) or a text editor.
2. Add a row. Columns:
   - `id`: the topic code plus a number, unique, never reused. Example: `SNI-04-027`.
   - `simpul`: the topic code from `data/topics.json`. Example: `SNI-04`.
   - `tingkat`: difficulty, `1` (mudah), `2` (sedang), or `3` (sulit).
   - `soal`: the question.
   - `jawaban`: the answer.
   - `catatan`: optional note shown after the answer.
3. Save as CSV (UTF-8).
4. Run `python scripts/build.py`. It refuses to build if an id is duplicated or does not start with its topic code, a topic code is unknown, a difficulty is not 1–3, a question or answer is empty, or a question appears twice. It prints how many questions each topic has.
5. Commit the CSV and the rebuilt `docs/` together. CI fails if `docs/` is out of date.

Keep ids stable. Practice results are stored per id, so renumbering would scramble saved progress. To retire a question, delete its row and do not reuse its id.

To check everything locally: `python scripts/build.py && python -m unittest discover -s tests`.

## Adding a subject map

The history map (`templates/peta.html`) predates this format and still has its content inside the page. New subjects use data files:

1. Copy `data/maps/fisika.json` to `data/maps/<id>.json` (for example `kimia.json`) and set `"id"` to the same name.
2. Fill in `domains` and `topics` following [`specs/map-spec.md`](specs/map-spec.md), which defines every field and the writing rules.
3. Run `python scripts/build.py`. It stops on structural errors (missing fields, duplicate codes, codes outside their domain, bad tiers, malformed tables, broken path steps) and prints warnings for the soft rules (sizes, tier mix, word limits, traps on core topics).
4. The home page gets a card for the new map automatically (from its `subject`, `blurb` and domains).

Text may contain simple HTML (`<b>`, `<i>`, `<sub>`, `<sup>`). Unicode superscripts and subscripts such as `10⁻¹⁹` or `H₂O` are converted to `<sup>`/`<sub>` when the page loads, because the page fonts lack those glyphs.

## Publishing

In the repository settings, under Pages, choose "Deploy from a branch", branch `main`, folder `/docs`. The site will be at `https://<user>.github.io/<repo>/`, now https://nugross190.github.io/Knowledge-Map-Project-Knovera/. GitHub Pages on a free account requires a public repository; nothing here is personal data. The address follows the repository name, and GitHub does not redirect it after a rename, so a rename also needs `PAGES_URL` in `scripts/build.py` updated (the 404 page and the claude.ai copies link through it).

The build also writes `docs/.nojekyll`, so GitHub publishes the folder as-is instead of running it through Jekyll, and `docs/404.html`, shown for any missing address. A root `index.html` forwards visitors to `docs/`, so even if Pages is accidentally set to the repository root, the start page appears instead of this README. After changing the Pages setting, wait for the "pages build and deployment" run in the Actions tab to finish, then hard-refresh (Ctrl+Shift+R); browsers cache the previous version.

Private copies of the history map, bank, simulator, and physics map are also hosted on claude.ai. `python scripts/build.py --artifact` writes those versions to `build/` (git-ignored); they link to each other by URL instead of by file name, and to the GitHub Pages site for pages without a hosted copy. The URLs are listed in `ARTIFACT_URLS` and `PAGES_URL` in `scripts/build.py`.

## Assumptions to confirm

- **Scoring.** The official rules were not available. The simulator defaults to: compulsory round, 5 questions per team, +100 correct; passed-on question +50 correct, 0 wrong; buzzer round, 15 questions, +100 correct, −50 wrong, 10 seconds. All values can be changed on the setup screen; update the defaults in `templates/simulasi.html` once the organisers publish their rules (juknis).
- **"Warisan Bersama Budaya Tak Benda"** is read as intangible heritage recognised by UNESCO through joint nominations with other countries (Pantun, Kebaya, Kolintang).
- **Textbook edition.** Topics follow the Kurikulum Merdeka history textbooks for grades X–XII.
- **Dates.** Facts are current to October 2026. Yearly figures (national heritage designations, UNESCO lists) change; check them again before the competition. Items marked "cek" in the map have conflicting sources; prefer the school textbook's version.
