# CLAUDE.md

Instructions for AI agents working in this repository. Humans can read it as the short version of `specs/`.

## What this project is

A growing set of study tools for Indonesian high-school (SMA) subjects, published as static HTML:

- **Subject knowledge maps**: one per subject, each a set of coded topics with key facts, formulas, and commonly confused points. Physics is the first (`data/maps/fisika.json`).
- **The LCCM history kit**: a history map, a 457-question bank, and a quiz-round simulator, built for a history competition.
- **Learning modules**: one skill taught in lessons and drilled in staged exercises, from easy to TKA level (`data/modules/`). The first is Vektor dan Gerak.
- **Learning paths (pilot)**: self-paced sequences of short cards with a prerequisite check, worked examples that fade into practice, a help ladder, feedback keyed to named mistakes, mastery on fresh numbers and spaced review (`data/jalur/`). Besaran dan Pengukuran is in a classroom pilot; Vektor, Gerak Lurus, GLB dan GLBB, Eksponen, Logaritma, dan Program Linear (Matematika X), Barisan, Deret, dan Fungsi (Matematika XI), Gerak, Gaya, dan Fluida Statis (Fisika XI), Simple Present, Simple Past, dan Narrative Text (Bahasa Inggris XI) and Materi, Struktur Atom, dan Sistem Periodik (Kimia X) are drafts.
- **TKA practice**: transcribed TKA 2025 exam papers (`data/tka/`) with proposed, unofficial answer keys, on one practice page.

Content is in Indonesian. Code, specs, commits and pull requests are in English.

## Read before working

| Task | Read |
|---|---|
| Any content work | `specs/agent-workflow.md`, then `specs/quality-checklist.md` |
| Maps (`data/maps/`) | `specs/map-spec.md` |
| Modules (`data/modules/`, `print/`) | `specs/module-spec.md`, `print/README.md` |
| Learning paths (`data/jalur/`) | `specs/jalur-spec.md` |
| The grade X science app (extends the physics paths) | `CONTEXT.md`, then `specs/jalur-spec.md` |
| Questions (`data/questions.csv`, `data/questions/`) | `specs/question-spec.md` |
| TKA banks (`data/tka/`) | `specs/tka-spec.md` |
| Generating TKA items (`data/tka-generated/`) | `specs/tka-generation.md`, `specs/tka-item-types.md`, `specs/tka-templates/<subject>.md` |
| Diagnostic literacy and numeracy items, CP text (`data/cp/`) | `specs/diagnostic-spec.md` |

For a new subject map, the `new-subject` skill (`.claude/skills/new-subject/SKILL.md`) runs the whole pipeline.

## Commands

```bash
python scripts/build.py                   # validate data, print lint warnings and the subject status table, rebuild docs/
python -m unittest discover -s tests      # tests
python scripts/build.py --artifact        # also write build/*.fragment.html for claude.ai copies
```

Python 3 standard library only; no dependencies to install.

## Progress

`data/subjects.json` lists every subject in the school's roster (grades X–XII) with its map id, Tingkat Lanjut parent, and TKA papers. `build.py` prints a status line per subject: map size, bank size and konteks share, tags, TKA papers, or "belum ada peta". Add a subject to the roster before building its map (the build fails on a map that is not listed). **After every subject added (map or bank), report the full status table to the owner and put it in the pull request.** Do not skip this even when several subjects are added in one session.

## Hard rules

1. **Never commit to `main`.** Work on a `claude/...` branch and open a pull request. Merge only when the owner asks in the current conversation.
2. **Build and test before every commit.** `build.py` must exit cleanly, tests must pass, and the rebuilt `docs/` goes in the same commit. CI fails otherwise.
3. **Fix lint warnings** from `build.py` in new or edited maps, or explain in the pull request why one stays.
4. **No invented facts.** Every number, date and name must be checked; date-sensitive facts state their year; conflicting sources are marked, not silently resolved. A shorter correct map beats a longer one with errors.
5. **Codes and ids are permanent.** Never renumber or reuse a topic code (`MEK-03`), question id (`SNI-04-027`) or module item id (`VKG-012`); saved progress depends on them.
6. **Report honestly.** If a step was skipped, a check failed, or something is unverified, the pull request says so.
7. **Stay in scope.** Do not touch files the task does not need. In particular, do not edit `docs/` by hand; it is generated.

## Layout

```
data/maps/<id>.json      subject maps (source of truth)
data/subjects.json       roster of all subjects; drives the status table build.py prints
data/cp/<id>.json        CP 2025 text per subject (fase x elemen, verbatim) that diagnostic items cite
data/topics.json         history kit: domains, weights, topic codes
data/questions.csv       history kit: question bank
data/questions/<id>.csv  subject question banks, one per map (feeds docs/bank-<id>.html)
data/modules/<id>.json   learning modules: lessons and staged exercises
data/jalur/<id>.json     learning paths (pilot): prerequisite check, unit cards, item families with variants
print/                   printable PDF modules (content.py, render.py, print.mjs, <id>.pdf); see print/README.md
data/tka/<id>.json       TKA exam banks (transcribed papers, proposed keys)
data/tka-types.json      TKA item types; every transcribed item mapped to one
data/tka-generated/      agent-generated TKA items (checked by scripts/check_generated.py, not built)
templates/_map.html      shared page for all subject maps
templates/_modul.html    shared page for all learning modules
templates/_jalur.html    shared page for all learning paths (card player, widgets, teacher view)
templates/_theme.css     shared light theme, added by build.py to every page
templates/_feed.css, .js the swipe feed ("Mode geser") of the map, bank and TKA pages; pulled in with /*@include _name*/
templates/_icons.json    subject icons (SVG markup keyed by map id) for the home page and map headers
templates/*.html         other pages (history map, bank, simulator, start page)
scripts/build.py         validation, lint, build
scripts/jalur.py         learning paths: answer generators (keys recomputed from parameters) and validation
tests/test_build.py      tests
docs/                    generated site, served by GitHub Pages (includes .nojekyll and 404.html)
index.html               root safety net: forwards to docs/ if Pages is set to the repo root
specs/                   rules: map, questions, workflow, checklist
```

## Gotchas

- The history map (`templates/peta.html`) predates the JSON format and has its content inside the page. Do not copy that pattern; new subjects use `data/maps/`.
- Template files whose names start with `_` are not built directly.
- The site is light-only: page styles set their own tokens and `_theme.css` overrides them. Do not add dark-mode blocks back.
- The build owns `docs/`: it rewrites only changed files and deletes any `.html`, `.pdf` or `.json` there that it no longer makes. Tests build into temporary folders; one of them fails while the committed `docs/` differs from a fresh build.
- `PAGES_URL` in `scripts/build.py` must match the repository name: GitHub does not redirect a project site after a rename, and the 404 page and the claude.ai copies link through it.
- The home page tabs come from `groups` in `data/subjects.json`; a subject's grades (X/XI/XII) come from each topic's `src`.
- Pages are built twice: `docs/` links pages by file name; `--artifact` fragments link by claude.ai URL (`ARTIFACT_URLS`) or to the GitHub Pages site (`PAGES_URL`). Add a page's URL to `ARTIFACT_URLS` only after publishing it.
- The page fonts lack Unicode superscript digits; the map page converts `10⁻¹⁹`-style text to `<sup>` on load. Write formulas with Unicode freely.
- The cloud environment's network proxy blocks some sites (including the Kemendikbud textbook PDF host). Use web search, or record the gap in the pull request.
