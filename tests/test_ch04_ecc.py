"""Chapter 4 tests: S256Field.sqrt, SEC, DER, S256Point.hash160, addresses and
WIF, derived from specs/ch-04.md only.

Default domain (spec): K = [1..16] + [N-1..N-16], P_k = k * G; tests over K are
parametrized by k. Domain, vectors and oracles are in ch04_support.py.

Chapter 4 names are accessed as `ecc.<Name>` / `helper.<name>` inside the tests:
a missing name makes each test fail on its own instead of breaking collection.
Every return value of a chapter 4 function is checked against its declared type
(`typed`); exceptions are checked by type only.
"""

import itertools

import pytest
from ch04_support import (
    EX5,
    EX6,
    be_bytes,
    decode_base58,
    parametrize_k,
    parse_der,
    point,
    private_key,
    typed,
    vector_id,
)

from pybtc import ecc, helper

FLAGS = list(itertools.product((False, True), repeat=2))  # (compressed, testnet)


# --- S256Field.sqrt --------------------------------------------------------------


@parametrize_k
def test_sqrt_of_square(k):
    y = point(k).y
    root = typed((y**2).sqrt(), ecc.S256Field)
    assert root == y or root == ecc.S256Field(ecc.P - y.num)


def test_sqrt_non_square():
    v = ecc.S256Field(132)
    w = typed(v.sqrt(), ecc.S256Field)
    assert w**2 != v


# --- S256Point.sec -----------------------------------------------------------------


@parametrize_k
def test_sec_layout(k):
    P = point(k)
    for compressed in (True, False):
        sec = typed(P.sec(compressed=compressed), bytes)
        msg = f"compressed={compressed}: {sec.hex()}"
        assert sec[1:33] == be_bytes(P.x.num, 32), msg
        if compressed:
            assert len(sec) == 33, msg
            assert sec[0] == (2 if P.y.num % 2 == 0 else 3), msg
        else:
            assert len(sec) == 65, msg
            assert sec[0] == 4, msg
            assert sec[33:65] == be_bytes(P.y.num, 32), msg


EX1 = [
    (
        5000,
        (
            "04ffe558e388852f0120e46af2d1b370f85854a8eb0841811ece0e3e03d282d57c"
            "315dc72890a4f10a1481c031b03b351b0dc79901ca18a00cf009dbdb157a1d10"
        ),
    ),
    (
        2018**5,
        (
            "04027f3da1918455e03c46f659266a1bb5204e959db7364d2f473bdf8f0a13cc9d"
            "ff87647fd023c13b4a4994f17691895806e1b40b57f4fd22581a4f46851f3b06"
        ),
    ),
    (
        0xDEADBEEF12345,
        (
            "04d90cd625ee87dd38656dd95cf79f65f60f7273b67d3096e68bd81e4f5342691f"
            "842efa762fd59961d0e99803c61edba8b3e3f7dc3a341836f97733aebf987121"
        ),
    ),
]
EX2 = [
    (5001, "0357a4f368868a8a6d572991e484e664810ff14c05c0fa023275251151fe0e53d1"),
    (2019**5, "02933ec2d2b111b92737ec12f1c5d20f3233a0ad21cd8b36d0bca7a0cfa5cb8701"),
    (
        0xDEADBEEF54321,
        "0296be5b1292f6c856b3c5654e886fc13511462059089cdf9c479623bfcbe77690",
    ),
]


@pytest.mark.parametrize("secret, expected", EX1, ids=[f"{s:#x}" for s, _ in EX1])
def test_sec_exercise_1(secret, expected):
    sec = typed(ecc.PrivateKey(secret).point.sec(compressed=False), bytes)
    assert sec.hex() == expected


@pytest.mark.parametrize("secret, expected", EX2, ids=[f"{s:#x}" for s, _ in EX2])
def test_sec_exercise_2(secret, expected):
    sec = typed(ecc.PrivateKey(secret).point.sec(compressed=True), bytes)
    assert sec.hex() == expected


# --- S256Point.parse ---------------------------------------------------------------


@parametrize_k
def test_parse_round_trip(k):
    P = point(k)
    for compressed in (True, False):
        sec = typed(P.sec(compressed=compressed), bytes)
        parsed = typed(ecc.S256Point.parse(sec), ecc.S256Point)
        assert parsed == P, f"compressed={compressed}: {sec.hex()}"


def test_parse_y_off_curve_raises():
    sec = typed(point(1).sec(compressed=False), bytes)
    with pytest.raises(ValueError):
        ecc.S256Point.parse(sec[:-1] + bytes([sec[-1] + 1]))


def test_parse_x_not_reduced_raises():
    with pytest.raises(ValueError):
        ecc.S256Point.parse(b"\x02" + be_bytes(ecc.P + 1, 32))


def test_parse_x5_raises():
    with pytest.raises(ValueError):
        ecc.S256Point.parse(b"\x02" + be_bytes(5, 32))


def test_parse_empty_raises():
    with pytest.raises(ValueError):
        ecc.S256Point.parse(b"")


def test_parse_unknown_prefix_raises():
    sec = typed(point(1).sec(), bytes)
    with pytest.raises(ValueError):
        ecc.S256Point.parse(b"\x05" + sec[1:])


WRONG_LENGTH = {
    "prefix4-64-bytes": lambda P: P.sec(compressed=False)[:-1],
    "prefix2-34-bytes": lambda P: P.sec() + b"\x00",
    "prefix4-33-bytes": lambda P: b"\x04" + P.sec()[1:],
    "prefix2-65-bytes": lambda P: P.sec()[:1] + P.sec(compressed=False)[1:],
}


@pytest.mark.parametrize("case", WRONG_LENGTH)
def test_parse_wrong_length_raises(case):
    sec_bin = WRONG_LENGTH[case](point(1))
    with pytest.raises(ValueError):
        ecc.S256Point.parse(sec_bin)


# --- Signature.der -----------------------------------------------------------------

R = {
    "1": 1,
    "0x7f": 0x7F,
    "0x80": 0x80,
    "0xff": 0xFF,
    "0x100": 0x100,
    "2**255-1": 2**255 - 1,
    "2**255": 2**255,
    "N-1": ecc.N - 1,
}
R_PAIRS = list(itertools.product(R.items(), repeat=2))


@pytest.mark.parametrize(
    "r_item, s_item", R_PAIRS, ids=[f"r={r[0]}-s={s[0]}" for r, s in R_PAIRS]
)
def test_der_invariants(r_item, s_item):
    r, s = r_item[1], s_item[1]
    der = typed(ecc.Signature(r, s).der(), bytes)
    assert parse_der(der) == (r, s), der.hex()
    assert len(der) <= 72, der.hex()


def test_der_r1_s80():
    der = typed(ecc.Signature(1, 0x80).der(), bytes)
    assert der.hex() == "300702010102020080"


def test_der_max_length_72():
    der = typed(ecc.Signature(ecc.N - 1, ecc.N - 1).der(), bytes)
    assert len(der) == 72


EX3_R = 0x37206A0610995C58074999CB9767B87AF4C4978DB68C06E8E6E81D282047A7C6
EX3_S = 0x8CA63759C1157EBEAEC0D03CECCA119FC9A75BF8E6D0FA65C841C8E2738CDAEC
EX3_DER = (
    "3045022037206a0610995c58074999cb9767b87af4c4978db68c06e8e6e81d282047a7c6"
    "0221008ca63759c1157ebeaec0d03cecca119fc9a75bf8e6d0fa65c841c8e2738cdaec"
)


def test_der_exercise_3():
    der = typed(ecc.Signature(EX3_R, EX3_S).der(), bytes)
    assert der.hex() == EX3_DER


@pytest.mark.parametrize(
    "hex_der, expected",
    [("300702010102020080", (1, 0x80)), (EX3_DER, (EX3_R, EX3_S))],
    ids=["literal", "exercise-3"],
)
def test_parse_der_oracle(hex_der, expected):
    """The test-local parser on hand-written values; no library call."""
    assert parse_der(bytes.fromhex(hex_der)) == expected


# --- S256Point.hash160 -------------------------------------------------------------


@parametrize_k
def test_point_hash160(k):
    P = point(k)
    for compressed in (True, False):
        h = typed(P.hash160(compressed=compressed), bytes)
        sec = typed(P.sec(compressed), bytes)
        assert h == typed(helper.hash160(sec), bytes), f"compressed={compressed}"


# --- S256Point.address -------------------------------------------------------------


@parametrize_k
def test_address_layout(k):
    P = point(k)
    for compressed, testnet in FLAGS:
        address = typed(P.address(compressed=compressed, testnet=testnet), str)
        msg = f"compressed={compressed}, testnet={testnet}: {address}"
        if testnet:
            assert address[0] in "mn", msg
        else:
            assert address[0] == "1", msg
        prefix = b"\x6f" if testnet else b"\x00"
        payload = prefix + typed(P.hash160(compressed), bytes)
        raw = decode_base58(address)
        assert len(raw) == 25, msg
        assert raw == payload + helper.hash256(payload)[:4], msg


@pytest.mark.parametrize(
    "secret, compressed, testnet, expected", EX5, ids=[vector_id(v) for v in EX5]
)
def test_address_exercise_5(secret, compressed, testnet, expected):
    P = ecc.PrivateKey(secret).point
    assert typed(P.address(compressed, testnet), str) == expected


# --- PrivateKey.wif ----------------------------------------------------------------

# (compressed, testnet) -> (allowed first characters, length)
WIF_SHAPE = {
    (False, False): ("5", 51),
    (True, False): ("KL", 52),
    (False, True): ("9", 51),
    (True, True): ("c", 52),
}


@parametrize_k
def test_wif_layout(k):
    key = private_key(k)
    for compressed, testnet in FLAGS:
        wif = typed(key.wif(compressed=compressed, testnet=testnet), str)
        msg = f"compressed={compressed}, testnet={testnet}: {wif}"
        first, length = WIF_SHAPE[compressed, testnet]
        assert wif[0] in first, msg
        assert len(wif) == length, msg
        prefix = b"\xef" if testnet else b"\x80"
        suffix = b"\x01" if compressed else b""
        payload = prefix + be_bytes(k, 32) + suffix
        raw = decode_base58(wif)
        assert len(raw) == (38 if compressed else 37), msg
        assert raw == payload + helper.hash256(payload)[:4], msg


@pytest.mark.parametrize(
    "secret, compressed, testnet, expected", EX6, ids=[vector_id(v) for v in EX6]
)
def test_wif_exercise_6(secret, compressed, testnet, expected):
    key = ecc.PrivateKey(secret)
    assert typed(key.wif(compressed, testnet), str) == expected
