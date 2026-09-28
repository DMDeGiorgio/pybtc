# PROGRESS

## Current
- Chapter: 1 — Finite fields
- Branch: ch-01/finite-fields
- Status: spec in progress

## Chapters
| Ch | Topic | Spec | Tests | Impl | Review | PR | Song cross-check |
|----|-------|------|-------|------|--------|----|------------------|
| 01 | Finite fields | … | | | | | |

## Phase switch (after chapter 4 is done)
- [ ] Remove `deny Edit(./src/pybtc/**)`; add `deny Edit(./tests/**)`
- [ ] Keep permanent denies: `src/pybtc/vendor/**`, `specs/**`
- [ ] Update git-guard: allow Claude commits on `ch-NN/*` branches
- [ ] Make repo public, then enable protection on `main`
- [ ] Remove `deny Bash(git commit:*)` (git-guard still blocks main)

## Time log
| Date | Ch | Phase | Hours |
|------|----|-------|-------|