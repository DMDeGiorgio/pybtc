# PROGRESS

## Current
- Chapter: 1 — Finite fields
- Branch: ch-01/finite-fields
- Status: spec in progress

## Chapters
| Ch | Topic | Spec | Tests | Impl | Review | PR | Song cross-check |
|----|-------|------|-------|------|--------|----|------------------|
| 01 | Finite fields | done | done | done | done | done | 6/6 green |
| 02 | Elliptic curves | done | done | done | done | done | 16/16 green |

## Phase switch (after chapter 4 is done)
- [ ] Remove `deny Edit(./src/pybtc/**)`; add `deny Edit(./tests/**)`
- [ ] Keep permanent denies: `src/pybtc/vendor/**`, `specs/**`
- [ ] Update git-guard: allow Claude commits on `ch-NN/*` branches
- [ ] Make repo public, then enable protection on `main`
- [ ] Remove `deny Bash(git commit:*)` (git-guard still blocks main)

## Time log (reading, specs, review specs, test, code, method, checklist)
| Date | Ch | Phase | Hours |
|------|----|-------|-------|
|29/09/2026|1|reading|2|
|30/09/2026|1|reading|2|
|01/10/2026|1|reading|2|
|03/10/2026|1|reading|1.5|
|06/10/2026|1|specs|1.5|
|07/10/2026|1|review specs|1.5|
|08/10/2026|1|test|2.5|
|09/10/2026|1|test|0.5|
|10/10/2026|1|test review|1|
|10/10/2026|1|coding|0.5|
|11/10/2026|1|coding|0.5|
|12/10/2026|1|coding|0.5|
|14/10/2026|1|code review|1|
|14/10/2026 |1|cross-check|0.5|
|20/10/2026|2|reading and specs|5|
|20/10/2026|2|review specs|2|
|21/10/2026|2|test|1|
|21/10/2026|2|coding|1.5|
|21/10/2026|2|method|0.5|
|21/10/2026|2|code review|0.5|
|22/10/2026|3|reading block A|0.62|
|22/10/2026|3|reading block B|0.99|
|22/10/2026|3|reading block C|0.15|
|22/10/2026|3|reading block D|2.59|
|22/10/2026|3|specs|1|
|23/10/2026|3|specs|3.16|
|24/10/2026|3|specs|1.73|
|27/10/2026|3|specs review|1|
|27/10/2026|3|tests|0.3|
|28/10/2026|3|coding|1.5|
|30/10/2026|3|coding|1.91|
|30/10/2026|3|code review|0.16|
|31/10/2026|3|code review|0.30|
|31/10/2026|3|PR|0.41|

## Chapter 3
- Timebox: reading 3 h, spec 2 h, spec review 1 h.
- If the chapter exceeds 10 h: revise the P1 target (not the roles).

## Chapter 4
- Experiment: I write the tests for one spec section myself (1 h timebox)
  before Claude does; log it as `test`, compare time and coverage.
- Use the result to decide the acceptance-test format for chapters 5-13.