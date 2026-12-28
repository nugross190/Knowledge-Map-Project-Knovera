---
name: item-generator
description: Writes practice or diagnostic items in Bahasa Indonesia or English for one node, unit or capaian of this repo, with variants of equal difficulty and a blocking quality check. Use when asked to make soal, butir soal, latihan, kuis, variasi soal, keluarga soal, item bank, or questions for a node, unit, CP or learning objective.
---

# Item generator with quality check

## Read first

`CLAUDE.md`, `specs/module-spec.md` §3, then the spec for the target:
- **Practice items in a learning path** (`data/jalur/`): `specs/jalur-spec.md` §3 and §5.
- **Diagnostic literacy and numeracy items**: `specs/diagnostic-spec.md` §4, §7, §8 and §13. These files live in the private HADIR repository (`content/diagnostik/`), never in this public repo, because they carry answer keys.

Where this skill and a spec differ, the spec wins. Ask which target if the request doesn't say.

## Steps

1. **Generate.** Write items for one node or capaian only. Language: the request's language; Indonesian content uses KBBI/EYD spelling, decimal commas and dot thousands, and words a student in that fase knows.
2. **Compute in a script.** Every numeric key and numeric distractor comes from a generator (`g_<name>` in `scripts/jalur.py` for paths), not from the model. The build recomputes generated variants and stops on any difference.
3. **Vary.** Variants change surface only (numbers, names, objects, word order) inside the family's difficulty band. A practice family needs at least two variants. Add new variants at the end; never renumber.
4. **Check** every item against the list below. Fix and re-check. Never output an item that fails a blocking rule, and never add an item whose key you are not sure of.
5. **Build.** Run `python scripts/build.py` and the tests before committing (CLAUDE.md rule 2).

## Quality check

Blocking:
- Exactly one correct answer, matching the generator's output.
- Each distractor comes from a named misconception: `salah: {"<option index>": "M01"}` with an entry in `miskonsepsi` (paths), or `pengecoh: {"<index>": "<misconception>"}` (diagnostic).
- Each distractor value fits exactly one misconception. If it could come from two (e.g. in 2 + 4, "2" is both subtracting and copying the first number), change the numbers.
- Numeric options: the key is not the middle of a run of consecutive values (6, 7, 8 with key 7). Use at most one of key-1 / key+1.
- Numeric options: the key is not the only option with a different digit count (10 among 7, 8, 9). If no fair distractor fixes it, use `isian` or move the case to another node.
- No "semua benar", "semua salah", "A dan B benar", "all/none of the above".
- No giveaway words in benar-salah statements: selalu, tidak pernah, semua, hanya, pasti; always, never, all, only.
- Options are parallel and similar in length; the key is not visibly longer or more detailed.
- The item tests its own node or butir, not one next to it, and needs nothing outside it or its prerequisites (e.g. heavy reading in a numeracy item for Fase A).
- Variants: same answer procedure and difficulty band as the family.

Warnings:
- Keys unevenly spread over positions across the set.
- Negative stem without *BUKAN* or *TIDAK* in capitals.
- Context breaks question-spec §6 K3-K5 (family hardship, moral verdict as key, unfamiliar setting).

## Output

Write items in the target file's own format: a path family (`id` `<kode>-NNN`, `format`, `bantuan`, `gen`, `varian[]` with `soal`, `p`, `opsi`, `kunci`, `salah`, `pembahasan`) or a diagnostic item (`id` `NUM-0001`, `cp`, `butir`, `proses`, `konteks_akm`, `bentuk`, `tingkat`, `soal`, `opsi`, `kunci`, `pengecoh`, `pembahasan`). Then one line: count, warnings left, and which keys came from which generator.
