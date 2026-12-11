# pybtc

> **Project closed — snapshot as of 2026-12-03.** Chapters 1-4 of the book are
> implemented and tested; chapters 5-13 are not planned. See the
> [write-up](#write-up) below.

A Bitcoin library written from scratch in Python, chapter by chapter, following
*Programming Bitcoin* by Jimmy Song (O'Reilly, 2019).

The goal was understanding the protocol, not shipping a library: finite-field
arithmetic, elliptic curves, ECDSA and serialization, implemented with the
Python standard library only.

> **Educational code. Do not use it with real private keys or mainnet funds.**
> It is not constant-time, not hardened against side channels, and its
> deterministic nonce follows the book's simplified RFC 6979.

## Status

| Chapter | Topic | Status |
|---|---|---|
| 1 | Finite fields | Done |
| 2 | Elliptic curves | Done |
| 3 | Elliptic curve cryptography (secp256k1, ECDSA) | Done |
| 4 | Serialization (SEC, DER, Base58, addresses, WIF) | Done |
| 5-13 | Transactions, Script, blocks, networking, SegWit | Not implemented (project closed) |

The test suite runs 27,142 tests, all green.

## How it is built

The project is also an exercise in spec-driven development with an AI coding
agent ([Claude Code](https://claude.com/claude-code)). The rules the agent works
under are in [`CLAUDE.md`](CLAUDE.md).

- **Spec first.** Every chapter starts with a written spec in
  [`specs/`](specs/): public interface, invariants, test vectors from the book,
  explicit deviations from the book, and what is out of scope. Reading notes and
  open questions live in [`notes/`](notes/).
- **Roles, enforced by tooling.** I wrote all the production code; the agent
  wrote the tests from the spec and reviewed my code, without being able to edit
  `src/`. Permission rules and a git hook made the split mechanical, not a
  matter of discipline. The switch planned for chapters 5-13 (I write the spec
  and the acceptance tests, the agent implements, I review the pull request) is
  configured in the repo but was never used.
- **Red tests before code.** Tests were committed on their own, failing, before
  the implementation.
- **Tests that do not grade themselves.** Expected values come from the spec,
  never from running the code under test. Besides the book's vectors, tests
  cover exhaustive small domains (every element of small prime fields, every
  point of small curves) and use independent test-local oracles, written from
  the spec's rules and themselves checked against hand-derived values.
- **One review round.** Code review by the agent, against the spec, in a single
  round per chapter.
- **Independent cross-check.** At the end of each chapter the book's own unit
  tests are run against this library. The library was written without looking
  at the book's companion code, so that check stays independent. (A small
  local script, not included here, swaps the book's classes for this library's
  and runs the book's tests.)
- **Every change through a pull request**, each one stating which spec items it
  covers, the test results and any deviation from the spec.

## Deviations from the book

Where the book is silent or permissive, the specs choose stricter behaviour and
say so. Examples: dividing by zero in a finite field raises `ZeroDivisionError`;
parsing a malformed SEC public key raises `ValueError` instead of returning a
point; comparing a point with a non-point returns `False`. Each chapter's spec
lists its deviations.

## Running it

Requires [uv](https://docs.astral.sh/uv/). The project uses a uv-managed Python
3.12, which bundles a recent OpenSSL (RIPEMD-160, needed by `hash160`, has been
in OpenSSL's default provider since 3.0.7).

```bash
git clone https://github.com/DMDeGiorgio/pybtc.git
cd pybtc
uv sync
uv run pytest -q
```

```python
from pybtc.ecc import PrivateKey

key = PrivateKey(5002)  # a toy secret: never do this with real funds
print(key.point.address(compressed=False, testnet=True))
```

## Layout

```
src/pybtc/        library code, one module per book module (ecc, helper)
tests/            one test file per chapter and module
specs/            chapter specs
notes/            reading notes, spec checklists, open questions
docs/timelog.csv  time log of the project (frozen snapshot)
CLAUDE.md         rules for the coding agent
```

## Write-up

### Scope

Chapters 1-4 of the book: finite fields, elliptic curves over the reals and
over finite fields, secp256k1 and ECDSA signatures (with RFC 6979 nonces), and
serialization: SEC public keys in both directions, DER signatures, Base58 and
Base58Check, `hash160`, addresses, WIF and little-endian helpers.

I stopped after chapter 4 by choice. At the pace measured below, the remaining
nine chapters would have taken about 125 more hours, and I decided to spend
that time on another project.

### Method

Each chapter followed the same loop:

1. **Read** the chapter, with a 3-hour timebox from chapter 3 on, and take notes.
2. **Checklist**: before seeing any draft, 5-8 lines on what the spec must
   cover (from chapter 4).
3. **Spec**: written by me in chapters 1-3, drafted by the agent from my notes
   in chapter 4, then reviewed against the checklist.
4. **Test plan** by the agent in read-only mode, with a traceability table
   spec → test and questions on every ambiguity; each answer became a spec fix.
5. **Red tests first**, committed on their own.
6. **Code**, written by me until green.
7. **Review**: one round by the agent, then the book's tests as a cross-check,
   then a pull request.

### Time spent

Every session was logged by phase, in decimal hours; the raw log is in
[`docs/timelog.csv`](docs/timelog.csv). Only my time is counted, not the agent's.

| Phase | Ch. 1 | Ch. 2 | Ch. 3 | Ch. 4 | Total |
|---|---:|---:|---:|---:|---:|
| Reading | 7.50 | – | 4.35 | 3.50 | 15.35 |
| Reading + spec (not split) | – | 5.00 | – | – | 5.00 |
| Spec | 1.50 | – | 5.89 | – | 7.39 |
| Spec checklist | – | – | – | 0.25 | 0.25 |
| Spec review | 1.50 | 2.00 | 1.00 | 1.33 | 5.83 |
| Tests | 3.00 | 1.00 | 0.30 | 2.00 | 6.30 |
| Test review | 1.00 | – | – | 0.12 | 1.12 |
| Coding | 1.50 | 1.50 | 3.41 | 2.46 | 8.87 |
| Code review | 1.00 | 0.50 | 0.46 | 1.00 | 2.96 |
| Cross-check | 0.50 | – | – | – | 0.50 |
| Pull request | – | – | 0.41 | 0.08 | 0.49 |
| Method and tooling | – | 0.50 | – | 1.17 | 1.67 |
| **Total** | **17.50** | **10.50** | **15.82** | **11.91** | **55.73** |

Notes on the numbers:

- Cross-check time is logged as a separate phase only in chapter 1; later it
  falls inside other phases (in chapter 4, code review).
- Chapter 4 includes 0.93 h of repository housekeeping and closing work (moving
  the time log out of the repo, this README, the role-switch configuration).
- Understanding and specifying the chapters (reading, spec, checklist, spec
  review) took 61% of the time; writing the library code took 16%.

### What I would do differently

- **Let the agent draft the spec from chapter 1**, with my checklist as the
  acceptance criterion. Writing the chapter 3 spec myself took 5.89 h plus 1 h of
  review; in chapter 4, with the draft-and-checklist workflow, spec work took
  1.58 h including the checklist.
- **Timebox reading from the first chapter.** Chapter 1 reading took 7.5 h.
- **Measure before planning a role switch.** In chapter 4 I wrote the tests for
  the simplest section of the spec myself: 1.62 h including fixes, for two
  functions. The agent's tests for the rest of the chapter cost me 0.5 h, and
  its test plan found 11 gaps in the spec. Planning chapters 5-13 around
  writing all acceptance tests myself would not have fit the time budget.
- **Pin a uv-managed Python from day one.** The first virtualenv used a pyenv
  build linked to Homebrew's OpenSSL; a `brew upgrade` removed that library and
  `hashlib` lost RIPEMD-160 overnight.
- **Decide the scope earlier.** After chapter 3 the data already showed about
  13 h per chapter against the 9 h planned.

### What I learned

- **The protocol, from the bottom up**: finite-field arithmetic (values live
  mod p, exponents mod p - 1), the elliptic-curve group law, ECDSA and why
  reusing or predicting a nonce leaks the private key, and the serialization
  formats with their edge cases: y parity in compressed SEC, minimal DER
  integers, leading zeros in Base58, rejecting x ≥ P instead of reducing it.
- **Specs need numbers.** A default test domain and explicit test values for
  every rule removed most of the agent's questions. Rules stated without values
  were where ambiguities hid.
- **Oracles beat round trips.** A round-trip test passes when encoder and
  decoder share a mistake; an oracle written independently from the spec, and
  itself checked on hand-derived values, does not.
- **The agent is most useful as a reviewer of the spec.** Planning the tests in
  read-only mode surfaced more problems than code review did.
- **Tooling makes roles real, within limits.** Permission rules and a git hook
  enforced who writes what, but rules on file edits do not cover writes from
  the shell: the diff still has to be read.
- **Coding was the smallest part.** Most of the time went into understanding
  and specifying.

### How it could continue

- **Chapter 5 (transactions) is the next step.** The repo is already configured
  for the planned role switch: the agent cannot edit `tests/` or `specs/`, and
  the git hook lets it commit only on `ch-NN/<topic>` branches.
- **First open items**: `Signature.parse` (DER parsing), which the book's
  chapter 4 tests already call and Script needs later; and extending the
  cross-check script to the book's helper tests, which it does not collect
  today.
- **Budget**: at the measured average of about 14 h per chapter, chapters 5-13
  would take about 125 h.

## Credits

Based on *Programming Bitcoin* by Jimmy Song. This repository contains no code
from the book's companion repository; names and signatures of public classes
and methods match the book's so that its tests can be used as a cross-check.
This project is not affiliated with the author or the publisher.
