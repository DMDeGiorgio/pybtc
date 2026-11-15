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
- Python 3.12+. The environment is managed by uv (`pyproject.toml` + `uv.lock`).
- **Runtime: standard library only.** Everything imported by `src/pybtc/` must come
  from the standard library. No external crypto or math dependencies: we implement
  the arithmetic ourselves — that is the point.
- **Dev dependencies**, never imported by `src/pybtc/`: `pytest` (tests), `ruff`
  (lint and formatting), `ipykernel` (notebook kernel). They are tooling, not part
  of the library.
- Never add a dependency on your own. If you think one is needed, stop and explain
  why. If I agree, it goes in with `uv add --dev <pkg>` — never `pip install`.
- No optimizations the book does not require.
- Never reproduce code from the book's companion repository or from other Bitcoin
  libraries.

## Reference material outside this repo
`../song-ref` is a clone of the book's companion repository. It is **mine, not
yours**.

- Never read it, list it, grep it, or open any file in it. Not to check an
  interface, not to resolve a doubt, not if I mention it in passing.
- I run its tests myself, at the end of a chapter, as an independent cross-check
  of a library you and I built without looking at it. If you read it, that second
  opinion stops existing.
- Consequence to carry into the specs: our public class names, method names and
  signatures must match the book's, so that his tests can run against our code.
  That is an interface constraint, not an implementation one.

## `src/pybtc/vendor/` — vendored, outside the learning perimeter
Code we did not write and are not trying to learn. Currently one item:
`vendor/ripemd160.py`.

Why it exists: OpenSSL 3 dropped RIPEMD-160, so `hashlib.new('ripemd160')` raises
`ValueError: unsupported hash type ripemd160`. `hash160` (chapter 4) needs it. The
book assumes `hashlib` provides it; that assumption no longer holds.

Rules:
- I vendor the file myself, with its original licence header and a comment saying
  where it came from. You never write it and never modify it.
- It is exempt from "no code from other Bitcoin libraries": that rule protects the
  learning, and this is explicitly outside the learning.
- Everything that uses it is still mine: `hash160` lives in `helper.py` and I write
  it, per the chapter 1–4 roles.
- `vendor/` is a closed list. Nothing else goes in without me saying so. If you
  think something belongs there, stop and ask.
- Tests for vendored code check the official RIPEMD-160 test vectors only. They
  belong in `tests/test_vendor_ripemd160.py`, separate from chapter tests.

## Layout and commands
- `src/pybtc/` — production code, one module per book module (`ecc.py`, `helper.py`, `tx.py`, …)
- `src/pybtc/vendor/` — vendored third-party code, outside the learning perimeter (see above)
- `tests/` — tests
- `tests/test_chNN_<module>.py` — one test file per chapter and module
  (e.g. `test_ch01_ecc.py`). Vendored-code tests stay separate (`test_vendor_*.py`).
- `specs/ch-NN.md` — chapter specs
- `notes/ch-NN.md` — open questions and things I didn't understand
- `notebooks/` — **mine, outside your perimeter** (see below)
- Run tests: **`uv run pytest -q`**. Always through `uv run` — never bare `pytest`,
  never `python -m pytest`, never activate the venv by hand. `uv run` syncs the
  environment before executing, so a stale or wrong interpreter is not a possible
  state. The same rule applies to any other tool: `uv run ruff check`, and so on.

## `notebooks/`
Scratch space where I play with the maths while reading. Not versioned, not a
deliverable, not part of the library.

- Do not read it. Do not treat anything in it as a source of truth, a spec, or an
  indication of how something should be implemented. Code in there is throwaway
  and often wrong on purpose.
- Do not edit it and do not create files in it.
- The one exception: if I explicitly point you at a specific notebook in a message,
  read that one, for that request only.
- Anything worth keeping leaves the notebook and lands in `src/` with a test.

## Roles — non-negotiable

### Chapters 1–4 (finite fields, elliptic curves, secp256k1, signatures)
- I write all production code. You write tests, review my code, and explain.
- Never write production code — not in files, not as snippets in chat, not even if I ask while stuck.
- When I'm stuck, use this hint ladder and never go past step 3:
  1. a Socratic question
  2. point me to the concept or the book section
  3. pseudocode in plain words
- Tests are derived from `specs/ch-NN.md` only. Numeric test vectors are the ones
  listed in the spec — do not add vectors from memory of the book or its repository.
- Besides the listed vectors, write exhaustive property tests over a small prime
  field (every element, via `pytest.mark.parametrize`), covering the invariants
  stated in the spec.

### Chapters 5–13
- I write the spec and the acceptance tests; you implement; I review.
- Never modify, delete, skip, or weaken my tests. If you think a test is wrong, stop and explain why.

## Spec workflow (from chapter 4)
1. I read the chapter (timebox 3 h) and write reading notes in `notes/ch-NN.md`.
2. I write a 5-8 line checklist of what the spec must cover in `notes/ch-NN.md` BEFORE seeing any draft.
3. You draft `specs/ch-NN.md` from the chapter and the reading notes: functions, signatures, edge cases, test vectors from the book.
4. I review the draft against my checklist; you apply the requested changes. Target: specs + review ≤ 2 h.
5. Coding, tests and PR follow the existing workflow.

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

### Phase switch
The `deny` rule on `src/pybtc/**` in `.claude/settings.json` enforces the chapters
1–4 role. It is lifted when chapter 4 is done, not before. Until then, if a task
seems to require you to write production code, that is a signal the task is
misframed — stop and say so.
Checklist for the switch. I do it, after the chapter 4 PR is merged:
- [ ] Remove `deny Edit(./src/pybtc/**)`; add `deny Edit(./tests/**)`
- [ ] Keep permanent denies: `src/pybtc/vendor/**`, `specs/**`
- [ ] Update git-guard: allow Claude commits on `ch-NN/*` branches
- [ ] Make repo public, then enable protection on `main`
- [ ] Remove `deny Bash(git commit:*)` (git-guard still blocks main)
