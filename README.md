# pybtc

A Bitcoin library written from scratch in Python, chapter by chapter, following
*Programming Bitcoin* by Jimmy Song (O'Reilly, 2019).

The goal is understanding the protocol, not shipping a library: finite-field
arithmetic, elliptic curves, ECDSA, serialization and, later, transactions,
Script and blocks, all implemented with the Python standard library only.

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
| 5-13 | Transactions, Script, blocks, networking, SegWit | In progress |

The full test suite currently runs about 27,000 tests.

## How it is built

The project is also an exercise in spec-driven development with an AI coding
agent ([Claude Code](https://claude.com/claude-code)). The rules the agent works
under are in [`CLAUDE.md`](CLAUDE.md).

- **Spec first.** Every chapter starts with a written spec in
  [`specs/`](specs/): public interface, invariants, test vectors from the book,
  explicit deviations from the book, and what is out of scope. Reading notes and
  open questions live in [`notes/`](notes/).
- **Roles, enforced by tooling.** In chapters 1-4 I wrote all the production
  code; the agent wrote the tests from the spec and reviewed my code, without
  being able to edit `src/`. From chapter 5 the roles flip: I write the spec and
  the acceptance tests, the agent implements on a feature branch, and I review
  the pull request. Permission rules and a git hook make the split mechanical,
  not a matter of discipline.
- **Tests that do not grade themselves.** Expected values come from the spec,
  never from running the code under test. Besides the book's vectors, tests
  cover exhaustive small domains (every element of small prime fields, every
  point of small curves) and use independent test-local oracles, written from
  the spec's rules and themselves checked against hand-derived values.
- **Independent cross-check.** At the end of each chapter the book's own unit
  tests are run against this library. The library was written without looking
  at the book's companion code, so that check stays independent.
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
src/pybtc/   library code, one module per book module (ecc, helper, ...)
tests/       one test file per chapter and module
specs/       chapter specs
notes/       reading notes, spec checklists, open questions
CLAUDE.md    rules for the coding agent
```

## Credits

Based on *Programming Bitcoin* by Jimmy Song. This repository contains no code
from the book's companion repository; names and signatures of public classes
and methods match the book's so that its tests can be used as a cross-check.
This project is not affiliated with the author or the publisher.
