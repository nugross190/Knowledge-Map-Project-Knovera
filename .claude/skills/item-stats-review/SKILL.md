---
name: item-stats-review
description: Reviews student response data for quiz or exam items using classical test theory (difficulty p, discrimination, distractor analysis, KR-20) and gives a keep/revise/drop verdict per item in plain language. Use when given a CSV, sheet or export of student answers, or asked for analisis butir soal, tingkat kesukaran, daya pembeda, analisis pengecoh, reliabilitas, or item quality from results.
---

# Item statistics review

Reply in the language of the request. Compute with code (pandas) when code execution is available; show the table, not the code, unless asked.

## Input

Rows = students, columns = items, cells = chosen option or 0/1. Need the key if options are raw. Ask once for the key if missing.

## Compute per item

- **p (tingkat kesukaran)** = share correct.
- **Discrimination (daya pembeda)**: point-biserial with the rest-score (total minus this item). Also upper-lower D using top and bottom 27% if n >= 30.
- **Distractors (pengecoh)**: share choosing each option, and whether high scorers pick it more than low scorers.
- **Test**: KR-20 for 0/1 items; mean, SD, n.

## Flags

- p < 0.20 or p > 0.90: too hard / too easy for this group.
- Discrimination < 0.20: weak; negative: likely wrong key or ambiguous item. Check the key first.
- Distractor chosen by < 5%: not working.
- Distractor picked more by the top group than the bottom: ambiguous or second correct answer.
- KR-20 < 0.70 on a summative test: scores not consistent enough to rank students.

## Context rules (apply before judging)

- n < 30: say the numbers are unstable; give tentative verdicts only.
- Mastery or post-practice checks in an Iqra-style path are SUPPOSED to have high p. Do not flag p > 0.90 there; flag p < 0.70 instead (the node may be too big or the prerequisite missing).
- Placement checks need discrimination more than mid p.
- If items carry `distractor_tags`, report which misconception tags were chosen most; that is the teaching signal.

## Output

1. One line: overall verdict and the 1-3 items that matter most.
2. Table: item, p, discrimination, worst distractor, verdict (keep / revise / drop), reason in a few words.
3. Misconception tag counts, if tags exist.
Never claim a cause you cannot see in the data; say "possible" and what to check.
