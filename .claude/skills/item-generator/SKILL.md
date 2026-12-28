---
name: item-generator
description: Generates practice and assessment items in Bahasa Indonesia or English for one knowledge-map node, including per-student variants of equal difficulty, then runs a quality check and fixes failures before output. Use when asked to make soal, butir soal, latihan, kuis, variasi soal, item bank, or questions for a node, skill, CP or learning objective.
---

# Item generator with quality check

Input: a node spec (see knowledge-node-spec) or at least a can-do statement, grade/fase, item type and count. Ask for the node spec once if missing; otherwise state assumptions in one line and go on.

## Steps

1. **Generate.** Write items from the node's templates. Each item tests only that node. Language: the request's language; for Indonesian use KBBI/EYD spelling and words a child in that fase knows.
2. **Vary.** For per-student variants, change surface only (numbers, names, objects, word order). Keep the same steps, the same misconceptions available, the same reading load. Use local, neutral contexts (pasar, sawah, sekolah), mixed names, no brands.
3. **Check** every item against the list below. Fix and re-check. Never output an item that fails a blocking rule.
4. **Output** JSON, then a one-line summary: count, any warnings left.

## Quality check

Blocking:
- Exactly one correct answer; recompute it yourself.
- Distractors are plausible and each maps to a named misconception tag from the node (no random wrong answers).
- Each distractor value fits exactly one misconception. If it could come from two (e.g. in 2 + 4, "2" is both subtracting and copying the first number), change the numbers.
- Numeric options: the key is not the middle of a run of consecutive values (6, 7, 8 with key 7). Use at most one of key-1 / key+1.
- Numeric options: the key is not the only option with a different digit count (10 among 7, 8, 9). If no fair distractor fixes it, use isian or move the case to another node.
- No "semua benar", "semua salah", "A dan B benar", "all/none of the above".
- No giveaway words in true/false: selalu, tidak pernah, semua, hanya, pasti; always, never, all, only.
- Correct option is not visibly longer or more detailed than the others.
- Item does not need a skill outside the node or its prerequisites (e.g. heavy reading in a numeracy item for Fase A).
- Variants: same answer procedure and constraint set as the template.

Warnings:
- Answer positions unbalanced across the set.
- Stem negative ("BUKAN", "kecuali") without bold/caps.
- Cultural or gender stereotype in context.

## Output format

```json
{"node_id": "NUM-B-012", "variant_seed": "s03", "type": "mcq",
 "stem": "...", "options": {"A": "...", "B": "...", "C": "...", "D": "..."},
 "key": "C",
 "distractor_tags": {"A": "adds-tens-to-ones", "B": "...", "D": "..."},
 "explanation_id": "...", "check": {"blocking": [], "warnings": []}}
```

Item types other than MCQ (isian, benar-salah, menjodohkan, uraian singkat) use the same fields; isian lists accepted answers in `key` as an array.
