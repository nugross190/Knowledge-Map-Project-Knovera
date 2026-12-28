---
name: knowledge-node-spec
description: Writes or reviews one knowledge-map node or learning-path unit for this repo (Iqra-style literacy and numeracy steps, Knovera paths) - can-do statement, CP citation, prerequisites with checks and bridge, misconceptions, item families. Use when asked to define, split, check or link a node, simpul, unit, langkah, prasyarat or step in a learning path, in English or Bahasa Indonesia.
---

# Knowledge node spec

One node = one small thing a student can DO, checkable in under 2 minutes.
Reply in the language of the request; node content is in Indonesian (CLAUDE.md).

## Read first

`CLAUDE.md`, `specs/jalur-spec.md` (§1 structure, §4 support rules), `specs/diagnostic-spec.md` §2 and §5 (CP ids, fase placement). This skill only adds rules for sizing and checking a node; where it and a spec differ, the spec wins.

## Output (YAML, mapped to the path file)

```yaml
unit: U1                  # jalur unit id; permanent once merged (CLAUDE.md rule 5)
judul: Menjumlahkan dua bilangan satu angka
can_do: "Siswa dapat ..."   # one observable verb, no "memahami"/"understand"
cp: MAT.A.BIL               # capaian id from data/cp/<subject>.json
butir: [MAT.A.BIL.3]        # butir ids it serves, copied from the file
simpul: []                  # map topic codes, if the subject has a map
butuh: [P1]                 # prasyarat ids
prasyarat:                  # one entry per prerequisite skill
  - id: P1
    judul: ...
    kenapa: ...
    cek: [<kode>-001, <kode>-002]   # two families: variant a first check, variant b re-check
    jembatan: "short bridge content + one item"
miskonsepsi:                # become the path's miskonsepsi {M01: {judul, teks}}
  - id: M01
    judul: ...
    teks: ...
    contoh_salah: "4 + 3 = 6 (menghitung 4, 5, 6)"
keluarga:                   # practice families for `sendiri`; each needs a generator
  - id: <kode>-010
    format: pilihan-ganda
    gen: g_<name>           # generator in scripts/jalur.py that computes keys and distractors
    batasan: "smaller addend 2-4; sum 6-9; no doubles"
lanjut: "the open question the next unit answers"
```

Mastery, help and review are the path's own rules (jalur-spec §4: two correct in a row on fresh variants without help; spaced review by `ulang_hari`). Do not set a different mastery rule in a node.

## Rules

1. Too big? Split it. A node needing two different procedures is two nodes.
2. Prerequisites only for what the student must already DO, not "related" topics. No cycles.
3. `can_do` uses a verb you could watch: membaca, menulis, menghitung, membandingkan, menunjuk. Never memahami, mengetahui, understand, know.
4. Prerequisite checks must be answerable fast and must not be teachable by the item itself.
5. Every misconception has a concrete wrong answer example. If you can't give one, drop it.
6. Each family's `batasan` sets a difficulty band (size of numbers, carrying, word length), so every variant is about as hard as the others.
7. `cp` and `butir` are looked up in `data/cp/`, never written from memory. Place the node in the lowest fase whose CP text covers it (diagnostic-spec §5, P1-P3). If no capaian fits, say so and leave both empty.
8. Ids are permanent. Use the path's own `<kode>`; never reuse the `NUM-`/`LIT-` prefixes, which diagnostic items and units own.

## Review mode

When given an existing node or path, return a table: node or unit id, problem, fix. Check rules 1-8, then the graph: missing prerequisites, cycles, orphan nodes, nodes with no path to an end goal.
