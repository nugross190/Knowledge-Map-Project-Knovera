---
name: knowledge-node-spec
description: Writes or reviews one node of a literacy/numeracy knowledge map (Iqra-style, Knovera) as a structured spec - can-do statement, prerequisites, placement check, mastery rule, misconceptions, item templates. Use when asked to define, split, check or link a skill node, a "node", "jilid", "langkah", "capaian", or a step in a learning path, in English or Bahasa Indonesia.
---

# Knowledge node spec

One node = one small thing a student can DO, checkable in under 2 minutes.
Reply in the language of the request. Node fields keep English keys so code can read them.

## Output (YAML)

```yaml
id: NUM-B-012            # DOMAIN-FASE-number; LIT for literacy, NUM for numeracy
title_id: Menjumlahkan dua bilangan dua angka tanpa menyimpan
title_en: Add two 2-digit numbers without regrouping
can_do: "Siswa dapat ..."   # one observable verb, no "memahami"/"understand"
fase: B                   # Kurikulum Merdeka Fase (A = kelas 1-2, B = 3-4, C = 5-6)
cp_link: ""               # CP sentence it serves; leave empty if unsure, never invent
prerequisites: [NUM-A-020, NUM-A-024]
placement_check:          # 2-3 items; pass all = skip this node
  - ...
mastery_rule:
  in_session: 4 of 5 correct, no hints, on 2+ surface variants
  delayed: 1 check after >= 2 days, must pass to stay mastered
misconceptions:           # what a wrong answer means; each becomes a distractor tag
  - tag: adds-tens-to-ones
    looks_like: "23 + 14 = 307"
item_templates:           # surface varies, skill does not
  - stem: "{a} + {b} = ..."
    constraints: "a,b in 10..89; ones digits sum <= 9"
next: [NUM-B-013]
notes: ""
```

## Rules

1. Too big? Split it. A node needing two different procedures is two nodes.
2. Prerequisites only for what the student must already DO, not "related" topics. No cycles.
3. `can_do` uses a verb you could watch: membaca, menulis, menghitung, membandingkan, menunjuk. Never memahami, mengetahui, understand, know.
4. Placement items must be answerable fast and must not be teachable by the item itself.
5. Every misconception has a concrete wrong answer example. If you can't give one, drop it.
6. Templates state constraints that keep difficulty equal across variants (no carrying, word length, familiar words for young readers).
7. Do not invent CP wording, AKM levels or research figures. Leave the field empty and say so.

## Review mode

When given an existing node or map, return a table: node id, problem, fix. Check rules 1-7, then check the graph: missing prerequisites, cycles, orphan nodes, nodes with no path to an end goal.
