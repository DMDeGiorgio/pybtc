"""Chapter 3 tests: hash256, derived from specs/ch-03.md only.

`hash256` is imported inside each test (spec, Expected state): while
`pybtc.helper` does not exist, each test fails on its own instead of breaking
collection.
"""

EX7_MESSAGE = b"Programming Bitcoin!"
EX7_Z = 0x969F6056AA26F7D2795FD013FE88868D09C9F6AED96965016E1936AE47060D48


def test_hash256_exercise_7():
    from pybtc.helper import hash256

    assert int.from_bytes(hash256(EX7_MESSAGE), "big") == EX7_Z


def test_hash256_returns_32_bytes():
    from pybtc.helper import hash256

    h = hash256(EX7_MESSAGE)
    assert isinstance(h, bytes)
    assert len(h) == 32
