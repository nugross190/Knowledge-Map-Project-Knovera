---
name: item-stats-review
description: Reviews student response data for quiz or exam items using classical test theory (difficulty p, discrimination, distractor analysis, KR-20) and gives a keep/revise/drop verdict per item in plain language. Use when given a CSV, sheet or export of student answers, or asked for analisis butir soal, tingkat kesukaran, daya pembeda, analisis pengecoh, reliabilitas, or item quality from results.
---

# Item statistics review

Reply in the language of the request. Compute with a script (Python standard library is enough; this repo has no dependencies), and show the table, not the code, unless asked.

The review rules for diagnostic items are in `specs/diagnostic-spec.md` §11; where this skill and the spec differ, the spec wins. Learning-path teacher codes (jalur-spec §4) report status per family, not answers per item, so they can't feed this analysis; use exam answers or HADIR results.

## Input

Rows = students, columns = items, cells = chosen option or 0/1. Need the key if options are raw. Ask once for the key if missing.

## Compute per item

- **p (tingkat kesukaran)** = share correct.
- **Discrimination (daya pembeda)**: point-biserial with the total score, as the spec uses. On a short test (under 20 items) also give it against the rest-score (total minus this item), because an item inflates its own total. Add upper-lower D using top and bottom 27% if n >= 30.
- **Distractors (pengecoh)**: share choosing each option, and whether high scorers pick it more than low scorers.
- **Test**: KR-20 for 0/1 items; mean, SD, n.

## Flags

- p < 0.20 or p > 0.95: too hard / too easy for this group (diagnostic-spec §11). Measured p replaces the author's `tingkat`.
- Discrimination < 0.20: weak; negative: likely wrong key or ambiguous item. Check the key first.
- Distractor chosen by < 5%: not working.
- Distractor picked more by the top group than the bottom: ambiguous or second correct answer.
- KR-20 < 0.70 on a summative test: scores not consistent enough to rank students.

## Context rules (apply before judging)

- n < 30: say the numbers are unstable; give tentative verdicts only.
- Mastery or post-practice checks in an Iqra-style path are SUPPOSED to have high p. Do not flag p > 0.95 there; flag p < 0.70 instead (the node may be too big or the prerequisite missing).
- Placement checks need discrimination more than mid p.
- If items carry `salah` or `pengecoh` tags, report which misconceptions were chosen most; that is the teaching signal.

## Output

1. One line: overall verdict and the 1-3 items that matter most.
2. Table: item, p, discrimination, worst distractor, verdict (keep / revise / drop), reason in a few words.
3. Misconception tag counts, if tags exist.
Never claim a cause you cannot see in the data; say "possible" and what to check.
