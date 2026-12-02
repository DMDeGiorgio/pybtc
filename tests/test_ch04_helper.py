"""Chapter 4 tests: hash160, encode_base58 and encode_base58_checksum, derived
from specs/ch-04.md only. The little-endian helpers are tested in
test_ch04_little_endian.py (Dorian).

Chapter 4 names are accessed as `helper.<name>` inside the tests: a missing name
makes each test fail on its own instead of breaking collection. Every return value
of a chapter 4 function is checked against its declared type (`typed`).
"""

import hashlib

import pytest
from ch04_support import (
    ALPHABET,
    EX5,
    EX6,
    be_bytes,
    decode_base58,
    parametrize_k,
    point,
    typed,
    vector_id,
)

from pybtc import ecc, helper

# --- hash160 -----------------------------------------------------------------------


@pytest.mark.parametrize(
    "data, digest",
    [
        (b"", "9c1185a5c5e9fc54612808977ee8f548b2258d31"),
        (b"abc", "8eb208f7e05d987a9b044a8e98c6b087f15a0bfc"),
    ],
    ids=["empty", "abc"],
)
def test_ripemd160_available(data, digest):
    """Environment check (decision 1): official RIPEMD-160 vectors, not hash160."""
    assert hashlib.new("ripemd160", data).hexdigest() == digest


def test_hash160_empty_length():
    assert len(typed(helper.hash160(b""), bytes)) == 20


@parametrize_k
def test_hash160_sec_length(k):
    sec = typed(point(k).sec(), bytes)
    assert len(typed(helper.hash160(sec), bytes)) == 20


# --- encode_base58 -----------------------------------------------------------------

BASE58_LITERALS = [
    (b"", ""),
    (b"\x00", "1"),
    (b"\x00\x00", "11"),
    (b"\x00\x01", "12"),
    (b"\x39", "z"),
    (b"\x3a", "21"),
]
BASE58_LITERAL_IDS = [s.hex() or "empty" for s, _ in BASE58_LITERALS]


@pytest.mark.parametrize("s, expected", BASE58_LITERALS, ids=BASE58_LITERAL_IDS)
def test_encode_base58_literals(s, expected):
    assert typed(helper.encode_base58(s), str) == expected


# Every byte string of length 0, 1 and 2: (length, first byte), second byte inside.
SHORT_STRINGS = [(0, None)] + [(n, b) for n in (1, 2) for b in range(256)]


def short_id(case):
    length, first = case
    return "len0" if length == 0 else f"len{length}-{first:#04x}"


def leading_count(seq, item):
    count = 0
    while count < len(seq) and seq[count] == item:
        count += 1
    return count


@pytest.mark.parametrize("case", SHORT_STRINGS, ids=short_id)
def test_encode_base58_invariants(case):
    length, first = case
    if length == 0:
        strings = [b""]
    elif length == 1:
        strings = [bytes([first])]
    else:
        strings = [bytes([first, second]) for second in range(256)]
    for s in strings:
        encoded = typed(helper.encode_base58(s), str)
        msg = f"{s.hex()} -> {encoded!r}"
        assert all(ch in ALPHABET for ch in encoded), msg
        assert leading_count(encoded, "1") == leading_count(s, 0), msg
        assert decode_base58(encoded) == s, msg


EX4 = [
    (
        "7c076ff316692a3d7eb3c3bb0f8b1488cf72e1afcd929e29307032997a838a3d",
        "9MA8fRQrT4u8Zj8ZRd6MAiiyaxb2Y1CMpvVkHQu5hVM6",
    ),
    (
        "eff69ef2b1bd93a66ed5219add4fb51e11a840f404876325a1e8ffe0529a2c",
        "4fE3H2E6XMp4SsxtwinF7w9a34ooUrwWe4WsW1458Pd",
    ),
    (
        "c7207fee197d27c618aea621406f6bf5ef6fca38681d82b2f06fddbdce6feab6",
        "EQJsjkd6JaGwxrjEhfeqPenqHwrBmPQZjJGNSCHBkcF7",
    ),
]


@pytest.mark.parametrize("h, expected", EX4, ids=[h[:8] for h, _ in EX4])
def test_encode_base58_exercise_4(h, expected):
    assert typed(helper.encode_base58(bytes.fromhex(h)), str) == expected


@pytest.mark.parametrize("expected, text", BASE58_LITERALS, ids=BASE58_LITERAL_IDS)
def test_decode_oracle_literals(expected, text):
    """The test-local decoder on the spec literals, string -> bytes; no library call."""
    assert decode_base58(text) == expected


# --- encode_base58_checksum --------------------------------------------------------


def ex5_payload(secret, compressed, testnet):
    prefix = b"\x6f" if testnet else b"\x00"
    P = ecc.PrivateKey(secret).point
    return prefix + typed(P.hash160(compressed), bytes)


def ex6_payload(secret, compressed, testnet):
    prefix = b"\xef" if testnet else b"\x80"
    suffix = b"\x01" if compressed else b""
    return prefix + be_bytes(secret, 32) + suffix


CHECKSUM_CASES = (
    [("empty", None)]
    + [(f"ex5-{vector_id(v)}", (ex5_payload, v)) for v in EX5]
    + [(f"ex6-{vector_id(v)}", (ex6_payload, v)) for v in EX6]
)


@pytest.mark.parametrize(
    "case", [c for _, c in CHECKSUM_CASES], ids=[i for i, _ in CHECKSUM_CASES]
)
def test_encode_base58_checksum(case):
    if case is None:
        payload = b""
    else:
        build, (secret, compressed, testnet, _) = case
        payload = build(secret, compressed, testnet)
    encoded = typed(helper.encode_base58_checksum(payload), str)
    assert decode_base58(encoded) == payload + helper.hash256(payload)[:4], encoded
