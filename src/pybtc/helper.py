"""Helper functions shared across the library."""

from hashlib import sha256


def hash256(s):
    """Return SHA-256 applied twice to s (32 bytes)."""
    return sha256(sha256(s).digest()).digest()
