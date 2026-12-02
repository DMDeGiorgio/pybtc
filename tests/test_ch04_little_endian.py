import pytest

from pybtc import helper


@pytest.mark.parametrize(
    "b, expected",
    [
        (bytes.fromhex("01"), 1),
        (bytes.fromhex("01 00"), 1),
        (bytes.fromhex("00 01"), 256),
        (bytes.fromhex("01 00 00"), 1),
        (bytes.fromhex("ff"), 255),
        (bytes.fromhex("ffff"), 65535),
        (bytes.fromhex("ffffffff"), 256**4 - 1),
        (bytes.fromhex("ffffffffffffffff"), 256**8 - 1),
    ],
)
def test_little_endian_to_int_hand_vectors(b, expected):
    assert helper.little_endian_to_int(b) == expected


@pytest.mark.parametrize(
    "n, length, expected",
    [
        (1, 1, bytes.fromhex("01")),
        (1, 2, bytes.fromhex("01 00")),
        (256, 2, bytes.fromhex("00 01")),
        (1, 3, bytes.fromhex("01 00 00")),
        (255, 1, bytes.fromhex("ff")),
        (65535, 2, bytes.fromhex("ff ff")),
        (256**4 - 1, 4, bytes.fromhex("ff ff ff ff")),
        (256**8 - 1, 8, bytes.fromhex("ff ff ff ff ff ff ff ff")),
    ],
)
def test_int_to_little_endian_hand_vectors(n, length, expected):
    assert helper.int_to_little_endian(n, length) == expected


@pytest.mark.parametrize(
    "b, expected",
    [
        (b"", 0),
    ],
)
def test_little_endian_to_int_empty_byte(b, expected):
    assert helper.little_endian_to_int(b) == expected


@pytest.mark.parametrize(
    "n, length, expected",
    [
        (0, 0, b""),
    ],
)
def test_int_to_little_endian_empty_byte(n, length, expected):
    assert helper.int_to_little_endian(n, length) == expected


@pytest.mark.parametrize(
    "n, length, error",
    [
        (256, 1, OverflowError),
        (-1, 1, OverflowError),
        (65536, 2, OverflowError),
        (256**4, 4, OverflowError),
        (256**8, 8, OverflowError),
        (1, 0, OverflowError),
    ],
)
def test_int_to_little_endian_overflow(n, length, error):
    with pytest.raises(error):
        helper.int_to_little_endian(n, length)


@pytest.mark.parametrize("n", range(256))
def test_int_byte_int_round_trip(n):
    assert helper.little_endian_to_int(helper.int_to_little_endian(n, 1)) == n


DOMAIN = [b""] + [bytes([a]) for a in range(256)]


@pytest.mark.parametrize("b", DOMAIN)
def test_bytes_int_bytes_round_trip(b):
    assert helper.int_to_little_endian(helper.little_endian_to_int(b), len(b)) == b
