# Learning path spec (pilot)

Status: pilot, 2026-11. Paths: `data/jalur/pengukuran.json` (Fisika kelas X, Besaran dan Pengukuran; pilot) `data/jalur/vektor.json` (Fisika kelas X, Vektor; draft) `data/jalur/gerak.json` (Fisika kelas X, Gerak Lurus; draft) `data/jalur/glbb.json` (Fisika kelas X, GLB dan GLBB; draft) `data/jalur/aljabar-x.json` (Matematika kelas X, Eksponen, Logaritma, dan Program Linear; draft) `data/jalur/barisan-fungsi.json` (Matematika kelas XI, Barisan, Deret, dan Fungsi; draft), `data/jalur/gaya-fluida.json` (Fisika kelas XI, Gerak, Gaya, dan Fluida Statis; draft) `data/jalur/inggris-xi.json` (Bahasa Inggris kelas XI, Simple Present, Simple Past, dan Narrative Text; draft) and `data/jalur/atom-periodik.json` (Kimia kelas X, Materi, Struktur Atom, dan Sistem Periodik; draft). Expect the format to change after classroom use.

A learning path (*jalur belajar*) is one JSON file, `data/jalur/<id>.json`, rendered by `templates/_jalur.html` into `docs/jalur-<id>.html`. A module (`specs/module-spec.md`) is a lesson list plus staged exercises the student browses freely. A path is a self-paced sequence of short cards with support built in: a prerequisite check that routes to bridges, worked examples that fade into practice, a help ladder, feedback keyed to named mistakes, mastery on fresh numbers, and spaced review. The design follows the research summary that led to it: short units only work when they end in retrieval, return later, and keep a teacher in the loop.

## 1. Structure

```
path
├── id, kode, subject, map, src, title, lead, blurb
├── status                   "pilot" (in a classroom trial, the default) or "draf" (written, not yet tried); shown in the page header
├── sesi_menit               target minutes per pack, shown to the student (default 15)
├── ulang_hari[]             review intervals in days for boxes 1, 2, 3, ... (default [1, 3, 7, 21])
├── prasyarat[]              prerequisite skills
│   ├── id (P1, P2, ...), judul, kenapa, untuk[] (unit ids)
│   ├── cek[]                two item ids; variant a is the first check, variant b the re-check after the bridge
│   └── jembatan             {isi[] blocks, soal: item id}
├── paket[]                  packs: {id (K1, K2, ...), judul, unit[] unit ids}; one pack = one sitting, then a break
├── unit[]                   units in teaching order (the order of the packs)
│   ├── id (U1, U2, ...), judul, simpul[], butuh[] (prerequisite ids)
│   ├── kait                 {teks, soal: item id}: a scene and a prediction question
│   ├── media                {judul, alat[] widget names, data, isi[] blocks}
│   ├── lihat                {soal, langkah[], fig?, p?}: a worked example, revealed one step at a time
│   ├── bersama              item id of a stepped item ("bertahap" or "bertahap-pg"): the same task split into steps
│   ├── sendiri[]            item ids of practice families, each mastered on fresh variants
│   ├── ringkas[]            the unit's main points
│   └── lanjut               the open question the next unit answers
├── akhir                    {judul, teks, soal[] item ids}: the final exam, mixed items including TKA-style ones
├── miskonsepsi              {M01: {judul, teks}, ...}: named mistakes, shown when a wrong answer matches
├── soal[]                   every item (family); see 3
└── catatan[]                teacher notes: judul + items[]
```

Blocks (`isi`) are the module blocks: each exactly one of `p`, `li`, `tabel`, `contoh`, `jebakan`.

The **material cards** (*kartu materi*) are built from this data, not written separately: one card per bridge (`jembatan.isi`) and one per unit (`media.isi` plus the `lihat` worked example with its figure). Keep `media.isi` short and complete enough to work from.

## 2. Widgets

`media.alat` names widgets drawn by the page. `media.data` holds the content-specific values a widget needs, so no subject text lives in the template.

| Widget | Shows | `data` keys |
|---|---|---|
| `satuan` | One desk measured in different non-standard units | `panjang_cm`, `satuan[]` ({nama, cm}) |
| `mistar` | A ruler, an object with movable ends, and a parallax toggle | none |
| `jangka-sorong` | Vernier caliper scales (main scale and 10-division vernier) at any opening | none |
| `mikrometer` | Micrometer sleeve and thimble at any reading | none |
| `angka-penting` | A number with each digit marked significant, not significant, or ambiguous | `contoh[]` |
| `hitung-ap` | Two measurements and an operation: the significant-figure or decimal-place rule applied to the result | `contoh[]` ([a, op, b]) |
| `geser-koma` | A number whose decimal comma moves while the power of ten keeps the value | `contoh[]` |
| `awalan` | A value with a unit prefix rewritten as a power of ten and in standard form | `contoh[]` |
| `dimensi` | Candidate formulas and the dimensions of each side | `set[]` ({tanya, calon[]: {rumus, uraian, cocok}}) |
| `panah` | One arrow from the origin on a coordinate grid; the student moves its head (buttons or a tap) and reads A in i and j, its magnitude and its quadrant | `batas` ([x0, x1, y0, y1], optional) |
| `jumlah-vektor` | A and B tip to tail with steppers for each component, A + B or A − B, and the resultant | `a`, `b` (starting components) |
| `rute` | Named routes on a grid: distance against displacement, average speed against average velocity | `rute[]` ({nama, legs[], kotak, satuan, t, st}) |
| `acuan` | Landmarks on a straight road; the student picks the reference point and reads every position, while the displacement between two landmarks stays the same | `titik[]` ({di, label}), `acuan` (index), `min`, `max`, `langkah`, `satuan`, `pasangan` ([label, label]) |
| `lintasan` | Named trips on a number line: distance against displacement and, with a time, average speed against average velocity (with sign) | `perjalanan[]` ({nama, mulai, legs[], t, st, satuan, min, max, langkah}) |
| `jejak` | Positions every second for a chosen v₀ and a (presets and steppers), a velocity table, and whether the motion speeds up, slows down or turns back | `kasus[]` ({nama, v0, a}), `n` (seconds) |
| `konversi` | One speed shown in km/jam and m/s as two bars, with the conversion written out from 1 km = 1.000 m and 1 jam = 3.600 s, in either direction | `kmjam[]` (speeds in km/jam to choose from) |
| `dua-benda` | Two objects in uniform motion on a line and their x–t graphs; the student steps the time and sees positions, the gap, and when and where they meet | `kasus[]` ({nama, tmax, satuan, langkah, benda: [{nama, x0, v}, {nama, x0, v}]}) |
| `pangkat` | A power written as repeated factors: aᵐ × aⁿ, aᵐ : aⁿ (cancelled factors struck out, down to a⁰ and negative powers) or (aᵐ)ⁿ, with steppers for m and n and the value for a numeric base | `basis[]` (e.g. "a", "2") |
| `akar` | A square root simplified by its largest square factor, with the square numbers that divide it marked | `bilangan[]` |
| `logaritma` | Powers of a chosen base as a row, with the current one written both as aᶜ = b and as ᵃlog b = c | `basis[]` |
| `daerah` | Lines a·x + b·y = c on a grid with their intercepts; for inequalities the test with (0, 0) and the shaded region, and the student can flip each sign | `kasus[]` ({nama, pt, batas}), `ganti` (false: signs fixed) |
| `barisan` | The first eight terms of an arithmetic or geometric sequence with the +b or ×r between them (exact fractions); the student steps n and reads Uₙ and Sₙ from the formula | `kasus[]` ({nama, jenis "aritmetika" or "geometri", a, d}; a fraction as [p, q]) |
| `komposisi` | Two function machines in both orders (f ∘ g and g ∘ f) for an input x the student steps, compared with f · g | `kasus[]` ({nama, f, g}; a polynomial as coefficients from the constant up, [3, 2] = 2x + 3) |
| `newton` | Block on a floor with pulling force F (student steps it), friction f, resultant and acceleration; zero resultant explained with Hukum I | `kasus[]` ({nama, m, F, f}) |
| `bidang-miring` | Smooth incline: weight split into w sin θ and w cos θ, normal force, a = g sin θ | `sudut[]` (30, 37, 45, 53 or 60), `m[]` |
| `dua-balok` | Two blocks joined by a string on a smooth floor; F pulls block m1, the string pulls m2; system acceleration and tension | `kasus[]` ({nama, m1, m2, F}) |
| `hidrostatis` | Three containers of different shape at the same depth; ρgh and absolute pressure for a chosen liquid and depth | `zat[]` ({nama, rho}), `hmax` (m) |
| `hidrolik` | Hydraulic press with chosen piston areas (cm²) and input force; F₂ = F₁ × A₂ : A₁ | `a1[]`, `a2[]`, `F1[]` |
| `archimedes` | Object in a liquid: weight, buoyant force, apparent weight when it sinks, submerged fraction when it floats | `benda[]` ({nama, rho, V in liter}), `zat[]` ({nama, rho}) |
| `atom` | An atom or ion built from steppers for protons, neutrons and electrons: nucleus, electrons drawn on shells K, L, M, …, the notation with A, Z and charge, and the electrons per shell | `kasus[]` ({Z, A, q}), `lambang[]`, `nama[]` (by Z − 1) |
| `konfigurasi` | An atomic number the student steps: subshell configuration in Aufbau order, orbital boxes (m from −l to +l, ↑ = +½ first) with the last electron marked, electrons per shell, the last electron's n, l, m, s, golongan, periode and blok | `lambang[]`, `nama[]`, `mulai` (Z), `kecuali` ({Z: note}, for Cr and Cu) |
| `grafik` | An x–t or v–t graph; the student picks a segment and sees Δt, Δy and the slope (velocity or acceleration), and on a v–t graph the area (displacement) | `grafik[]` ({nama, jenis, titik}) |

Item figures use the same drawings: an item with `fig` (`mistar`, `jangka-sorong`, `mikrometer`, `vektor`) is drawn from its variant's `p`.

**Vector figure** (`vektor`). A grid with a compass (U up, T right); i points east and j north. `p` picks one layout: `legs` (a route of steps from `mulai`, default the origin), `rute1` + `rute2` (two routes from one start, solid and dashed), `a` + `b` with `op` (`+` or `−`) and `susun` (`ujung` tip to tail, `pangkal` from a common tail), `dari` + `ke` (one arrow; `tanpa_panah` shows only the two points), `panah[]` (labelled arrows `{dari, ke, label}`), or `titik[]` (points `{di, label}`). Shared keys: `kotak` (real units per square), `satuan`, `sumbu` (draw numbered axes), `batas`, `nama_dari` / `nama_ke`, `label`, `besar: false` (leave out the magnitude). Marks: blue = i component, orange = j component, green = the resultant with its i, j form and, unless `besar` is false, its magnitude by Pythagoras. A worked example's `langkah` follow that order.

**Number line** (`garis`). A horizontal line, east (positive) to the right. `p`: `min`, `max`, `langkah` (tick step), `satuan`, `nol` (the coordinate labelled 0; default `acuan`, else 0), `titik[]` ({di, label}), `acuan` (an orange flag), `legs[]` (signed legs drawn as stacked arrows from `mulai`), `ukur` ([from, to], with `ukur_nama`), `arah` ([negative, positive] words). Marks: legs → 1 leg lengths and the distance (blue), 2 the displacement arrow and its signed value (green); `ukur` → 1 a green arrow with the signed position.

**Graph** (`grafik`). A piecewise linear graph: `p.jenis` `x-t`, `v-t` or `a-t`; `halus: true` draws a dense list of points as a smooth curve (no point dots or segment letters), for x–t graphs of GLBB; `titik` ([[t, y], ...]), optional `titik2` and `nama` (a second, dashed series), `tstep`, `ystep`. Segments are labelled Ruas A, B, C, ... Marks in order: `baca` (a time: read lines, then the value), `ruas` (a segment: Δt blue, Δy orange, then the slope in green), `luas` ([first, last] segment: the shaded area and the displacement). Generators for graph items read the same keys (`titik`, `ruas`, `baca`, `luas`).

**Region** (`daerah`). A coordinate grid for linear equations and inequalities. `p`: `pt` ([[a, b, op, c], ...] meaning a·x + b·y op c, op one of ≤ ≥ < > =; x ≥ 0 and y ≥ 0 are the axes and are not drawn again), `batas` ([x0, x1, y0, y1]), `arsir` (shade the region from the start), `potong` (mark the intercepts from the start), `label[]` ({di: [x, y], teks}: numbered regions), `titik[]` ({di, label}), `pojok[]` (corner points), `tulis` (write each equation). Strict inequalities are drawn dashed. Marks in order: 1 the intercepts (blue), 2 the shaded region (green), 3 the corner points (orange).

**Math text.** `[[top|bottom]]` in any text is drawn as a stacked fraction; Unicode superscripts (including ⁺ ⁻ ⁿ ᵐ ᵃ ᵇ ᶜ ˣ ʸ) become `<sup>` and subscripts (digits, ₖ, ₙ) `<sub>`, so ᵃlog b and aᵐ⁺ⁿ can be typed directly. Write `<` and `>` with a space after them. Money in fill-in answers is asked in *ribu rupiah*, because a typed 1.700 reads as 1,7.

**Reading marks.** A figure can be drawn with marks that show how the reading is built, in three colours: blue for the whole units from the numbered line (cm on the ruler and caliper, mm on the micrometer), orange for the small lines (0,1 cm each) or the half-millimetre line, green for the vernier line (0,01 cm) or the thimble line (0,01 mm), then the sum, for example 2 cm + 0,1 cm + 0,08 cm = 2,18 cm. The worked example (`lihat`) adds one mark per revealed step, so its `langkah` follow the same order: ruler left end, right end, length; caliper cm, small lines, vernier line, sum; micrometer mm line, half-millimetre line, thimble line, sum. Solutions, twins, material cards and the widgets' shown result carry the full marks. Ruler and caliper readings are in cm; micrometer readings in mm.

## 3. Items

An item is a family of one or more variants that test the same thing with different numbers or contexts. Saved progress is keyed by the family id, so the family id is **permanent** (`<kode>-NNN`, never renumbered or reused). Variants are listed in order and keyed by position; add new variants at the end.

| Field | Required | Rule |
|---|---|---|
| `id` | MUST | `<kode>-NNN`, unique. |
| `format` | MUST | `isian`, `bertahap`, `bertahap-pg`, `pilihan-ganda`, `pilihan-ganda-kompleks`, or `benar-salah`. |
| `simpul` | SHOULD | Map topic the item practises. |
| `bantuan` | MUST | One or two hints, from a nudge to the first step done. The third rung of the ladder is the worked solution of a sibling variant ("contoh kembar"), so a practice family needs at least two variants. |
| `gen` | MAY | Name of the generator in `scripts/jalur.py` that produced the variants. The build recomputes each variant from its `p` and stops on any difference in `kunci`, `opsi`, `langkah` keys or `salah` values. |
| `fig` | MAY | Figure drawn from each variant's `p`. |
| `tka` | MAY | As in the module spec: `{"tipe", "acuan"}`. |
| `varian[]` | MUST | At least one variant. |

Variant fields: `soal` (stem), `p` (generator parameters, with `gen` or `fig`), `pembahasan` (list of steps), and per format:

| Format | Fields |
|---|---|
| `isian` | `kunci` (number), `satuan`, optional `toleransi`, optional `cek_ap` (the answer must also have that many significant figures), optional `salah`: [{nilai, m}] |
| `bertahap` | `langkah`: [{teks, kunci, satuan?, toleransi?, salah?}], one numeric blank per step |
| `bertahap-pg` | `langkah`: [{teks, opsi, kunci (index), salah?: {"<option index>": "<misconception id>"}}], one small choice per step; for subjects whose steps are not numbers (languages) |
| `pilihan-ganda` | `opsi`, `kunci` (index), optional `salah`: {"<option index>": "<misconception id>"} |
| `pilihan-ganda-kompleks` | `opsi`, `kunci` (sorted index list), optional `salah` as above |
| `benar-salah` | `opsi` (statements), `kunci` (true/false per statement), `kolom` |

Default tolerance for a numeric key is 0,4 of its last decimal place (23,7 accepts 23,66 to 23,74), so readings must be exact to the instrument's precision. Answers may be typed with a comma or a point, and as a fraction (`1/2`).

## 4. Support rules (what the page does)

- **Name and class first.** The student enters a name and class before any card opens. Both are locked (changing them means deleting the progress), and the page draws a random four-character device ID that goes with them.
- **Packs and breaks.** Units run in the order of `paket`. After the last unit of a pack comes a break card: a summary, the share button and an optional five-minute timer. After the last pack comes the final exam (`akhir`): one try per item, no help ladder.
- **Prerequisite check.** Variant a of both check items per prerequisite. A prerequisite with a wrong answer gets its bridge as the first card of the first unit that needs it, followed by the re-check (variant b). The result is shown to the teacher; the path never locks.
- **Cards per unit:** kait → media → lihat → bersama → one card per practice family → ringkas.
- **Confidence before checking.** Yakin, ragu or nebak. A confident wrong answer is counted and reported.
- **Help ladder.** Bantuan 1, bantuan 2, then contoh kembar. The worked solution of the item itself opens after a correct answer or after two wrong tries; opening the twin or the solution marks the attempt as helped.
- **Keyed feedback.** A wrong answer that matches a `salah` entry shows that misconception's card and counts it.
- **Mastery.** Two correct answers in a row on fresh variants, without help, mark a family *bisa*. After three attempts the student may skip (*dibantu*); the family returns in review.
- **Spaced review.** A mastered family enters box 1 and returns after `ulang_hari[0]` days; a correct review moves it up a box, a wrong one sends it back. Box 3 or higher is *kuat*. Each session opens with up to three due reviews.
- **Material cards.** A *Kartu materi* button on every card and on the home page opens the cards in a pop-up, at the current unit. Using them is allowed everywhere, the exam included, and does not count as help: the aim is applying, not memorising. Each opening is counted per pack and for the exam.
- **Time.** Active time is summed per pack and for the exam: the gap since the last interaction, capped at three minutes.
- **Share card.** At each break, after the exam and on the home page, the student can open a progress card (name, class, device ID, date and time, prerequisite results, mastery per unit, minutes per pack, exam score, material-card openings) and share it as an image, save the image, copy it as text, or take a screenshot.
- **Teacher code.** One line of text, also at the end of the shared text: `<kode>2|name|class|device ID|status per family|prerequisite results|top misconceptions|confident-wrong count|exam correct/answered|minutes per pack and exam|card openings|checksum`. The teacher pastes the lines of a class into the page's teacher view (`#guru`) and sees a table per pack, the most common mistakes, and a warning when one device ID appears under two names. Version-1 lines (without class) still decode. Neither the card nor the code is secure; they are monitoring aids, not exam records.

Progress lives in the student's browser (`localStorage`), like the other pages.

**Teacher's guide.** A path MAY have a printable teacher's guide, `print/jalur-<id>-guru.pdf`, made from `print/jalur-<id>-guru/` (meeting plans, classroom activities, how to read the teacher view, a response to every named mistake, the exam, and a key for every variant). It reads units, misconceptions and keys from the path file; its `content.check()` checks its references and new numbers. The build copies it to `docs/jalur-<id>-guru.pdf`, and the home view links it next to *Tampilan guru*.

## 5. Writing rules

- Module-spec §3 applies: compute every key and numerical distractor in a script, state every quantity the solution needs, Indonesian with decimal commas, Unicode formulas.
- Every `salah` value or option names a real, common mistake, written in `miskonsepsi`.
- Avoid numbers whose rounding depends on the rule for a dropped digit of exactly 5 (textbooks disagree); the generators refuse them.
- Avoid integers with trailing zeros where significant figures matter; their count is ambiguous without scientific notation.

## 6. What the build checks

`validate_jalur` in `scripts/jalur.py` stops the build on: missing fields, an id that does not match the file name, item ids not `<kode>-NNN` or duplicated, references to unknown items, units, prerequisites, misconceptions or map topics, packs that do not list every unit exactly once in unit order, a practice family with fewer than two variants, keys that do not fit the format, an unknown `status`, unknown widgets or figures, a TKA type or `acuan` that does not exist, and any generated variant that differs from its generator's output.
