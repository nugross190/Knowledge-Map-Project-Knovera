# Test run: NUM-A-001 (Dec 22)

## Node spec (knowledge-node-spec)

```yaml
id: NUM-A-001
title_id: Menjumlahkan dua bilangan satu angka, hasil paling banyak 9
title_en: Add two single-digit numbers, sum up to 9
can_do: "Siswa dapat menghitung hasil penjumlahan dua bilangan satu angka dengan hasil paling banyak 9."
fase: A
cp_link: ""            # left empty: I did not check the CP wording
prerequisites: [NUM-A-000]   # assumed: counts and names numbers 0-10 (node not written yet)
placement_check:
  - "3 + 4 = ..."      # isian, no options
  - "Ani punya 2 kue, diberi 5 lagi. Berapa kue Ani?"   # read aloud
mastery_rule:
  in_session: 4 of 5 correct, no hints, on 2+ surface variants
  delayed: 1 check after >= 2 days, must pass to stay mastered
misconceptions:
  - tag: count-all-from-first
    looks_like: "4 + 3 = 6 (counts 4, 5, 6)"
  - tag: subtracts-instead
    looks_like: "4 + 3 = 1"
  - tag: copies-larger-addend
    looks_like: "4 + 3 = 4"
item_templates:
  - id: T1
    stem: "{a} + {b} = ..."
    constraints: "smaller addend 2-4; sum 6-9; no doubles; no sum of 10"
  - id: T2
    stem: "{nama} punya {a} {benda}. Ibu memberi {b} {benda} lagi. Berapa {benda} {nama} sekarang?"
    constraints: "same as T1; read aloud for Fase A"
  - id: T3
    stem: "{a} + {b} = ____"
    constraints: "same as T1; isian"
next: [NUM-A-002]
notes: "Sum of 10 moved out: it makes the key the only two-digit option. Candidate for its own node (pasangan bilangan 10)."
```

## Items (item-generator)

| No | Template | Soal | Pilihan | Kunci | Distractor tags | Check |
|---|---|---|---|---|---|---|
| 1 | T1 | 4 + 3 = ... | A. 6 / B. 7 / C. 1 / D. 4 | B | A=count-all-from-first, C=subtracts-instead, D=copies-larger-addend | lulus |
| 2 | T1 | 2 + 6 = ... | A. 7 / B. 4 / C. 6 / D. 8 | D | A=count-all-from-first, B=subtracts-instead, C=copies-larger-addend | lulus |
| 3 | T1 | 5 + 4 = ... | A. 9 / B. 8 / C. 1 / D. 5 | A | B=count-all-from-first, C=subtracts-instead, D=copies-larger-addend | lulus |
| 4 | T1 | 2 + 7 = ... | A. 8 / B. 5 / C. 9 / D. 7 | C | A=count-all-from-first, B=subtracts-instead, D=copies-larger-addend | lulus |
| 5 | T2 | Siti punya 5 jeruk. Ibu memberi 3 jeruk lagi. Berapa jeruk Siti sekarang? | A. 8 / B. 7 / C. 2 / D. 5 | A | B=count-all-from-first, C=subtracts-instead, D=copies-larger-addend | reading load: 3 sentences for Fase A; needs audio |
| 6 | T2 | Budi punya 2 kelereng. Ibu memberi 4 kelereng lagi. Berapa kelereng Budi sekarang? | A. 5 / B. 2 / C. 6 / D. 4 | C | A=count-all-from-first, B=subtracts-instead, D=copies-larger-addend | reading load: 3 sentences for Fase A; needs audio |
| 7 | T2 | Nining punya 6 bunga. Ibu memberi 3 bunga lagi. Berapa bunga Nining sekarang? | A. 8 / B. 3 / C. 6 / D. 9 | D | A=count-all-from-first, B=subtracts-instead, C=copies-larger-addend | reading load: 3 sentences for Fase A; needs audio |
| 8 | T3 | 4 + 2 = ____ | (isian) | 6 / enam | - | lulus |
| 9 | T3 | 3 + 5 = ____ | (isian) | 8 / delapan | - | lulus |
| 10 | T3 | 7 + 2 = ____ | (isian) | 9 / sembilan | - | lulus |

Key positions across 7 MCQ: {'A': 2, 'B': 1, 'C': 2, 'D': 2}. Blocking failures after fixes: 0.

## What the test showed is wrong in the skills

1. **Middle-value cue not covered.** The obvious distractors s-1 and s+1 put the key in the middle of a run (6, 7, 8). The generator rules don't forbid it. I avoided it by hand.
2. **Sum of 10 gives the key away.** The first draft of item 4 (3 + 7) had "10" as the only two-digit option. The check only warned. Any two-digit distractor (11) brings back the middle-value cue, so sum-10 items can't be fair MCQ here.
3. **Tag collision.** Item 6 (2 + 4): distractor "2" is both "subtracts-instead" and the first addend. A wrong answer there can't tell you which misconception it was.
4. **Template constraint too loose.** "a, b in 1-9, sum up to 10" mixes +1 (trivial) with 5 + 4. The node spec skill doesn't require difficulty bands.
5. **Reading load.** All three story items need audio for Fase A. The check flagged it correctly as a warning.
6. **Item stats review:** not tested, no student data yet.
