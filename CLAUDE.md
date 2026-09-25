# CLAUDE.md — Programming Bitcoin library

## Mission
Implement the library from *Programming Bitcoin* (Jimmy Song), chapter by chapter.
Primary goal: that I understand the protocol — not a production-ready library.
Priorities: correctness > clarity > performance.

## Safety
Educational code. Never use it with real private keys or mainnet funds.

## Language
- Everything in the repo is in English: code, comments, docstrings, specs, notes, commit messages, PR descriptions.
- Talk to me in Italian.

## Stack and constraints
- Python 3.12+, standard library + pytest only.
- No external crypto/math dependencies: we implement the arithmetic ourselves — that is the point.
- No optimizations the book does not require.
- Never reproduce code from the book's companion repository or from other Bitcoin libraries.

## Layout and commands
- `src/pybtc/` — production code, one module per book module (`ecc.py`, `helper.py`, `tx.py`, …)
- `tests/` — tests
- `specs/ch-NN.md` — chapter specs
- `notes/ch-NN.md` — open questions and things I didn't understand
- `PROGRESS.md` — current chapter and status
- Run tests: `pytest -q`

## Roles — non-negotiable

### Chapters 1–4 (finite fields, elliptic curves, secp256k1, signatures)
- I write all production code. You write tests, review my code, and explain.
- Never write production code — not in files, not as snippets in chat, not even if I ask while stuck.
- When I'm stuck, use this hint ladder and never go past step 3:
  1. a Socratic question
  2. point me to the concept or the book section
  3. pseudocode in plain words

### Chapters 5–13
- I write the spec and the acceptance tests; you implement; I review.
- Never modify, delete, skip, or weaken my tests. If you think a test is wrong, stop and explain why.

## Definition of done (per chapter)
Spec written, all tests green, my review passed, PR merged, open questions logged in `notes/ch-NN.md`.

## Session protocol
1. I read the chapter.
2. I write `specs/ch-NN.md` before any code.
3. Acceptance tests derived from the book's exercises.
4. Implementation, according to the roles above.
5. Review; what I didn't understand goes into `notes/ch-NN.md`.

## Spec format
Scope · public classes and signatures · invariants · test vectors from the book · explicitly out of scope.

## Git and pull requests
- Never commit or merge on `main`. All changes land through pull requests.
  A local PreToolUse hook enforces this; GitHub does not (private repo, no branch protection).
- You never push and never open PRs. You have no GitHub credentials on this machine, by design.
- Chapters 1–4: you never commit. I commit.
- Chapters 5–13: you may commit only on a feature branch named `ch-NN/<short-topic>`.
  After committing, stop and draft the PR description in chat. I push, open the PR, review and merge.
- Never merge, force-push, or rewrite history.
- Small commits, imperative messages (e.g. "Add FieldElement.__pow__ with negative exponents").
- Every PR description states: spec items covered, test results, and any deviation from the spec with the reason.
