"""Helper functions shared across the library."""

import hashlib
from hashlib import sha256


def hash256(s):
    """Return SHA-256 applied twice to s (32 bytes)."""
    return sha256(sha256(s).digest()).digest()


def little_endian_to_int(b):
    return int.from_bytes(b, byteorder="little")


def int_to_little_endian(n, length):
    return n.to_bytes(length, byteorder="little")


def encode_base58(s):
    BASE58_ALPHABET = "123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz"
    leading_zeros = len(s) - len(s.lstrip(b"\x00"))
    prefix = "1" * leading_zeros

    num = int.from_bytes(s, "big")

    result = ""
    while num > 0:
        num, mod = divmod(num, 58)
        result = BASE58_ALPHABET[mod] + result

    return prefix + result


def encode_base58_checksum(b):
    return encode_base58(b + hash256(b)[:4])


def hash160(s):
    return hashlib.new("ripemd160", sha256(s).digest()).digest()
