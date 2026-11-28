"""Chapter 4 shared test code, derived from specs/ch-04.md only.

Default domain K, cached points and keys, and the test-local oracles (Base58
decoder, DER parser). The oracles convert between bytes and integers with
explicit loops, never with int.from_bytes or int.to_bytes (spec header).

Points and keys are computed lazily inside the tests, never at collection, and
once per session (scalar multiplication by N - k is the slow part).
"""

import functools

import pytest

from pybtc import ecc

# --- default domain --------------------------------------------------------------

K = list(range(1, 17)) + [ecc.N - i for i in range(1, 17)]


def k_id(k):
    return f"k={k}" if k <= 16 else f"k=N-{ecc.N - k}"


parametrize_k = pytest.mark.parametrize("k", K, ids=k_id)


@functools.cache
def point(k):
    """P_k = k * G."""
    return k * ecc.G


@functools.cache
def private_key(k):
    return ecc.PrivateKey(k)


# --- book vectors shared by both files (spec, Test vectors) ----------------------

# (secret, compressed, testnet, expected)
EX5 = [
    (5002, False, True, "mmTPbXQFxboEtNRkwfh6K51jvdtHLxGeMA"),
    (2020**5, True, True, "mopVkxp8UhXqRYbCYJsbeE1h1fiF64jcoH"),
    (0x12345DEADBEEF, True, False, "1F1Pn2y6pDb68E5nYJJeba4TLg2U7B6KF1"),
]
EX6 = [
    (5003, True, True, "cMahea7zqjxrtgAbB7LSGbcQUr1uX1ojuat9jZodMN8rFTv2sfUK"),
    (2021**5, False, True, "91avARGdfge8E4tZfYLoxeJ5sGBdNJQH4kvjpWAxgzczjbCwxic"),
    (
        0x54321DEADBEEF,
        True,
        False,
        "KwDiBf89QgGbjEhKnhXJuH7LrciVrZi3qYjgiuQJv1h8Ytr2S53a",
    ),
]


def vector_id(v):
    secret, compressed, testnet, _ = v
    return f"{secret:#x}-compressed={compressed}-testnet={testnet}"


# --- helpers -----------------------------------------------------------------------


def typed(value, cls):
    """Check the return type declared in the signature (spec header), pass it on."""
    assert isinstance(value, cls), (
        f"expected {cls.__name__}, got {type(value).__name__}"
    )
    return value


def be_bytes(n, length):
    """n as exactly `length` bytes, big endian, by an explicit loop over 256 ** i."""
    return bytes((n // 256 ** (length - 1 - i)) % 256 for i in range(length))


# --- Base58 decoder (spec, encode_base58 rules) ------------------------------------

ALPHABET = "123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz"


def decode_base58(text):
    """Inverse of encode_base58, from its rules.

    Each leading '1' is one leading zero byte; the rest is a base-58 number, most
    significant digit first, whose minimal big-endian bytes follow the zeros. The
    value 0 has no digits, so it adds no bytes.
    """
    zeros = 0
    while zeros < len(text) and text[zeros] == "1":
        zeros += 1
    n = 0
    for ch in text[zeros:]:
        n = n * 58 + ALPHABET.index(
            ch
        )  # ValueError on a character outside the alphabet
    body = []
    while n:
        n, byte = divmod(n, 256)
        body.append(byte)
    return bytes(zeros) + bytes(reversed(body))


# --- DER parser (spec, Signature.der rules) ----------------------------------------


def parse_der(der):
    """Return (r, s) from a DER signature, asserting every rule of the spec."""
    assert len(der) >= 2, f"DER too short: {der.hex()}"
    assert der[0] == 0x30, f"byte 0 is {der[0]:#04x}, not 0x30"
    assert der[1] == len(der) - 2, f"byte 1 is {der[1]}, rest is {len(der) - 2} bytes"
    pos = 2
    values = []
    for name in ("r", "s"):
        where = f"{name} at offset {pos}"
        assert pos + 2 <= len(der), f"{where}: missing marker and length"
        assert der[pos] == 0x02, f"{where}: marker {der[pos]:#04x}, not 0x02"
        length = der[pos + 1]
        body = der[pos + 2 : pos + 2 + length]
        assert length >= 1, f"{where}: length 0"
        assert len(body) == length, f"{where}: length {length}, {len(body)} bytes left"
        assert body[0] < 0x80, f"{where}: first byte {body[0]:#04x} >= 0x80"
        assert body[0] != 0x00 or (length >= 2 and body[1] >= 0x80), (
            f"{where}: leading 0x00 not needed"
        )
        n = 0
        for byte in body:
            n = n * 256 + byte
        values.append(n)
        pos += 2 + length
    assert pos == len(der), f"{len(der) - pos} bytes left over after s"
    return tuple(values)
