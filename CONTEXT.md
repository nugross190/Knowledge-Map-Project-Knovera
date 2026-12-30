# Context: grade X science app

Design context for extending this repository's grade X physics paths into a teacher-led science app. Design only, no app code. Last updated 2026-12-30.

**Provisional:** the owner confirms the final direction on 2027-01-04.

## How we work

- The owner builds the app with their own agent workflow.
- Claude's work on the app is specs and reviews, not finished implementations, unless the owner asks for more.
- `CLAUDE.md` and `specs/` still set the rules for all work in this repository. If this file conflicts with them, they win; tell the owner.

## Product

- **What:** a teacher-led science learning app. The teacher assigns the work and uses the class results in the next lesson.
- **First test:** the owner's own grade X physics classes.

## Starting point

As of 2026-12-30:

- **Paths to extend:** `data/jalur/pengukuran.json`, `vektor.json`, `gerak.json` and `glbb.json`. The rules are in `specs/jalur-spec.md`.
- **Already built:** prerequisite checks with bridges, a prediction question per unit, confidence taps, feedback on named mistakes, spaced review, and a teacher view that reads pasted progress codes.
- **Missing:** a path for Energi Terbarukan (only the map topic `TER-01` and some bank questions), a physics CP file in `data/cp/`, and the school's ATP (the teacher's sequence of learning goals).
- **Status to confirm:** `CLAUDE.md` says Pengukuran is in a classroom pilot, but the path's own notes say it has not been tested in class.

This repository is public. Never add student data, school details or the ATP file here.

## Presentation idea: "almost knowing" puzzles

Each new term in a chapter is introduced by a puzzle that students can almost answer.

- The guess is never graded.
- The answer comes right after the guess.

Proposed card shape: situation, then a guess with a confidence rating, then the reveal (the name, a one-line definition, and why the guess was close or off).

## Design rules

Set by the owner on 2026-12-30.

1. **Check prerequisites before open problems.** Many grade X students lack the writing and numeracy prerequisites, and adolescents lose most from unguided discovery (Alfieri). Each open problem starts with a short prerequisite check plus a scaffold.
2. **Test demo-first and demo-later.** For the same concept, run each order in different classes and compare the results.
3. **Score written justifications by rubric, manually for now.** This covers claim-evidence justifications. Students submit in one fixed format (photo or typed) from the start, so an OCR agent can analyse them once enough data exists.
4. **Give puzzles local context.** Use coastal fishing and agriculture, such as boat acceleration, or torque vs speed in farm equipment. `data/maps/fisika.json` puts straight-line motion in grade X and torque in grade XI, but check the ATP before using either in grade X.

## Still open

For the owner to decide or supply. Don't settle these by assumption in a spec.

- The ATP check for Pengukuran, Energi Terbarukan, kinematics and torque.
- The pilot chapter, and which numbers count as success.
- Rule 2: which concept to test, which classes get each order, and what is compared.
- Rule 3: photo or typed, and the rubric itself.
- Puzzle format: multiple choice plus a confidence tap, or an open guess.
- Where try-first problems happen: in class with the app only collecting attempts, or inside the app alone.
- Where student data and any server code will live. Student data must not go in this public repository.
