"""Elliptic-curve cryptography primitives (Programming Bitcoin, chapters 1-3).

Classes: FieldElement (chapter 1), Point (chapter 2), Elliptic Curve
Cryptography (chapter 3).

Educational code: not constant-time, not hardened. Never use it with real keys.
"""

import hashlib
import hmac

from pybtc import helper

# secp256k1 field prime.
P = 2**256 - 2**32 - 977

# Curve coefficients: y**2 == x**3 + A*x + B.
A = 0
B = 7

# Order of the generator G (a prime).
N = 0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFEBAAEDCE6AF48A03BBFD25E8CD0364141


class FieldElement:
    """An element of the finite field F_p, with p = prime."""

    def __init__(self, num, prime):
        """Create the element `num` of F_prime. Raise ValueError if num is not in [0, prime)."""
        if not 0 <= num < prime:
            error = f"Num {num} not in the field range 0 to {prime - 1}"
            raise ValueError(error)
        self.num = num
        self.prime = prime

    def __repr__(self):
        """Return 'FieldElement_{prime}({num})'."""
        return f"FieldElement_{self.prime}({self.num})"

    def __eq__(self, other):
        """Equal iff `other` is a FieldElement with the same num and prime."""
        if not isinstance(other, FieldElement):
            return NotImplemented
        return self.num == other.num and self.prime == other.prime

    def _is_compatible(self, other):
        """Check whether `other` can be combined with `self` in a binary operation.

        Return True if `other` is a FieldElement of the same field, False if it is
        not a FieldElement (the caller then returns NotImplemented). Raise TypeError
        if `other` is a FieldElement of a different field.
        """
        if not isinstance(other, FieldElement):
            return False
        if other.prime != self.prime:
            raise TypeError(
                f"cannot operate on elements of different fields:"
                f" F_{self.prime} and F_{other.prime}"
            )
        return True

    def __add__(self, other):
        """Field addition: (a + b) mod p."""
        if not self._is_compatible(other):
            return NotImplemented
        num = (self.num + other.num) % self.prime
        return type(self)(num, self.prime)

    def __sub__(self, other):
        """Field subtraction: (a - b) mod p."""
        if not self._is_compatible(other):
            return NotImplemented
        num = (self.num - other.num) % self.prime
        return type(self)(num, self.prime)

    def __mul__(self, other):
        """Field multiplication: (a * b) mod p."""
        if not self._is_compatible(other):
            return NotImplemented
        num = (self.num * other.num) % self.prime
        return type(self)(num, self.prime)

    def __rmul__(self, coefficient):
        """Return coefficient * self as a new element of the same field;
        non-int coefficients raise TypeError."""
        if not isinstance(coefficient, int):
            return NotImplemented
        num = (coefficient * self.num) % self.prime
        return type(self)(num, self.prime)

    def __pow__(self, exponent):
        """Raise to an integer power, negative exponents included.

        The exponent is reduced mod (p - 1) by Fermat's little theorem. Zero is handled
        separately: 0**n is 0 for n > 0, 1 for n = 0, ZeroDivisionError for n < 0.
        """
        if not isinstance(exponent, int):
            return NotImplemented
        if self.num == 0:
            if exponent < 0:
                raise ZeroDivisionError(
                    f"0 cannot be raised to a negative power in F_{self.prime}"
                )
            if exponent == 0:
                return type(self)(1, self.prime)
            return type(self)(0, self.prime)
        reduced_exponent = exponent % (self.prime - 1)
        num = pow(self.num, reduced_exponent, self.prime)
        return type(self)(num, self.prime)

    def __truediv__(self, other):
        """Field division: a * b^(p-2). Raise ZeroDivisionError if b is zero."""
        if not self._is_compatible(other):
            return NotImplemented
        if other.num == 0:
            raise ZeroDivisionError(f"division by zero in F_{self.prime}")
        # Fermat: b^(p-1) = 1 for b != 0, so b^(p-2) is the inverse of b
        return self * other ** (self.prime - 2)


class Point:
    """A point on the elliptic curve y**2 == x**3 + a*x + b.

    The point at infinity has x and y both None.
    """

    def __init__(self, x, y, a, b):
        """Create the point (x, y) on y**2 == x**3 + a*x + b.

        x = y = None is the point at infinity. Raise ValueError if (x, y) is not on the curve.
        """
        if not (x is None and y is None) and y**2 != x**3 + a * x + b:
            raise ValueError(
                f"({x}, {y}) is not on the curve y**2 = x**3 + {a}*x + {b}"
            )
        self.x = x
        self.y = y
        self.a = a
        self.b = b

    def __eq__(self, other):
        """Equal if same coordinates and same curve; X == v is False for non-Points."""
        if not isinstance(other, Point):
            return NotImplemented
        return (
            self.x == other.x
            and self.y == other.y
            and self.a == other.a
            and self.b == other.b
        )

    def __add__(self, other):
        """Point addition on the curve; always returns a new object of type(self).

        Raise TypeError if other is not a Point or is on a different curve.
        """
        if not isinstance(other, Point):
            return NotImplemented
        if self.a != other.a or self.b != other.b:
            raise TypeError(
                "points are not on the same curve: "
                f"(a={self.a}, b={self.b}) and (a={other.a}, b={other.b})"
            )
        a = self.a
        b = self.b
        if self.x is None:
            x = other.x
            y = other.y
        elif other.x is None:
            x = self.x
            y = self.y
        elif self.x == other.x and self.y + other.y == 0 * self.x:
            x = None
            y = None
        elif self.x != other.x:
            s = (other.y - self.y) / (other.x - self.x)
            x = s**2 - self.x - other.x
            y = s * (self.x - x) - self.y
        else:  # self == other
            s = (3 * self.x**2 + a) / (2 * self.y)
            x = s**2 - 2 * self.x
            y = s * (self.x - x) - self.y
        return type(self)(x, y, a, b)

    def __rmul__(self, coefficient):
        """Return coefficient * self as a new point on the same curve;
        coefficient must be an int >= 0 (negative values never terminate)."""
        result = type(self)(None, None, self.a, self.b)
        current = self

        while coefficient != 0:
            if coefficient & 1 != 0:
                result = result + current
            current = current + current
            coefficient = coefficient >> 1

        return result


class S256Field(FieldElement):
    """Element of the secp256k1 base field F_P; the prime is always P."""

    def __init__(self, num, prime=None):
        """Create an element of F_P; the prime argument is ignored."""
        super().__init__(num, prime=P)

    def sqrt(self):
        """Square root in the field via self**((P+1)//4); not checked, wrong on non-squares."""
        return self ** ((P + 1) // 4)


class S256Point(Point):
    """Point on the secp256k1 curve y**2 == x**3 + 7 over F_P."""

    def __init__(self, x, y, a=None, b=None):
        """Create a secp256k1 point; if x is an int, x and y are wrapped in
        S256Field in S256Field, a and b are ignored."""
        if isinstance(x, int):
            x = S256Field(x)
            y = S256Field(y)
        super().__init__(x, y, a=S256Field(A), b=S256Field(B))

    def __rmul__(self, coefficient):
        """Return coefficient * self, with the coefficient reduced mod N first."""
        return super().__rmul__(coefficient % N)

    def verify(self, z, sig):
        """Return True if sig is a valid ECDSA signature of z for this public key."""
        s_inv = pow(sig.s, N - 2, N)
        u = z * s_inv % N
        v = sig.r * s_inv % N
        total = u * G + v * self
        if total.x is None:
            return False
        return total.x.num == sig.r

    def sec(self, compressed=True):
        """SEC encoding: 02/03 + x if compressed (prefix by y parity), else 04 + x + y."""
        if not compressed:
            prefix = b"\x04"
            value = self.x.num.to_bytes(32, byteorder="big") + self.y.num.to_bytes(
                32, byteorder="big"
            )
        else:
            if self.y.num % 2 == 0:
                prefix = b"\x02"
            else:
                prefix = b"\x03"
            value = self.x.num.to_bytes(32, byteorder="big")
        return prefix + value

    @classmethod
    def parse(cls, sec_bin):
        """Parse SEC bytes into an S256Point; ValueError if malformed or not on the curve."""
        if sec_bin == b"":
            raise ValueError("empty SEC: expected a prefix byte (2, 3 or 4)")
        if sec_bin[0] == 4:
            if len(sec_bin) != 65:
                raise ValueError(
                    f"SEC with prefix 0x04 must be 65 bytes, got {len(sec_bin)}"
                )
            x = S256Field(int.from_bytes(sec_bin[1:33], byteorder="big"))
            y = S256Field(int.from_bytes(sec_bin[33:65], byteorder="big"))
        elif sec_bin[0] == 2 or sec_bin[0] == 3:
            if len(sec_bin) != 33:
                raise ValueError(
                    f"SEC with prefix {sec_bin[0]} must be 33 bytes, got {len(sec_bin)}"
                )
            x = S256Field(int.from_bytes(sec_bin[1:33], byteorder="big"))
            beta = (x**3 + S256Field(7)).sqrt()
            beta_even = beta.num % 2 == 0
            even_prefix = sec_bin[0] == 2
            if beta_even == even_prefix:
                y = beta
            else:
                y = S256Field(P - beta.num)

        else:
            raise ValueError(
                f"unknown SEC prefix {sec_bin[0]}, expected 0x02, 0x03 or 0x04"
            )
        return cls(x, y)

    def hash160(self, compressed=True):
        """hash160 of this point's SEC encoding, compressed or not."""
        return helper.hash160(self.sec(compressed))

    def address(self, compressed=True, testnet=False):
        """P2PKH address: Base58Check of prefix (0x00 mainnet, 0x6f testnet) + hash160."""
        prefix = b"\x6f" if testnet else b"\x00"
        return helper.encode_base58_checksum(prefix + self.hash160(compressed))


# Generator point of secp256k1.
G = S256Point(
    0x79BE667EF9DCBBAC55A06295CE870B07029BFCDB2DCE28D959F2815B16F81798,
    0x483ADA7726A3C4655DA4FBFC0E1108A8FD17B448A68554199C47D08FFB10D4B8,
)


class Signature:
    """ECDSA signature: the pair (r, s)."""

    def __init__(self, r, s):
        """Store the signature values r and s."""
        self.r = r
        self.s = s

    def der(self):
        """DER encoding: 0x30 + length + 0x02-tagged r and s, minimal big-endian."""
        r_bytes = self.r.to_bytes(32, byteorder="big").lstrip(b"\x00")
        if r_bytes >= b"\x80":
            r_bytes = b"\x00" + r_bytes
        r_bytes = b"\x02" + len(r_bytes).to_bytes(1, byteorder="big") + r_bytes
        s_bytes = self.s.to_bytes(32, byteorder="big").lstrip(b"\x00")
        if s_bytes >= b"\x80":
            s_bytes = b"\x00" + s_bytes
        s_bytes = b"\x02" + len(s_bytes).to_bytes(1, byteorder="big") + s_bytes
        result = (
            b"\x30"
            + len(r_bytes + s_bytes).to_bytes(1, byteorder="big")
            + r_bytes
            + s_bytes
        )
        return result


class PrivateKey:
    """secp256k1 private key: the secret e and its public point e * G."""

    def __init__(self, secret):
        """Store the secret and compute the public point secret * G."""
        self.secret = secret
        self.point = secret * G

    def hex(self):
        """Return the secret as 64 lowercase hex digits, zero-padded."""
        return f"{self.secret:064x}"

    def sign(self, z):
        """Return the low-S ECDSA Signature of z, using a deterministic nonce."""
        k = self.deterministic_k(z)
        r = (k * G).x.num
        k_inv = pow(k, N - 2, N)
        s = (z + r * self.secret) * k_inv % N
        if s > N // 2:
            s = N - s
        return Signature(r, s)

    def deterministic_k(self, z):
        """Return the nonce k in [1, N - 1] for z, derived with HMAC-SHA256
        following RFC 6979 §3.2 (conformance not claimed)."""
        K = b"\x00" * 32
        V = b"\x01" * 32
        if z > N:
            z -= N
        secret_bytes = self.secret.to_bytes(32, byteorder="big")
        z_bytes = z.to_bytes(32, byteorder="big")
        K = hmac.new(K, V + b"\x00" + secret_bytes + z_bytes, hashlib.sha256).digest()
        V = hmac.new(K, V, hashlib.sha256).digest()
        K = hmac.new(K, V + b"\x01" + secret_bytes + z_bytes, hashlib.sha256).digest()
        V = hmac.new(K, V, hashlib.sha256).digest()
        while True:
            V = hmac.new(K, V, hashlib.sha256).digest()
            candidate = int.from_bytes(V, "big")
            if 1 <= candidate < N:
                return candidate
            else:
                K = hmac.new(K, V + b"\x00", hashlib.sha256).digest()
                V = hmac.new(K, V, hashlib.sha256).digest()

    def wif(self, compressed=True, testnet=False):
        """WIF: Base58Check of prefix (0x80/0xef) + 32-byte secret + 0x01 if compressed."""
        prefix = b"\xef" if testnet else b"\x80"
        suffix = b"\x01" if compressed else b""
        return helper.encode_base58_checksum(
            prefix + self.secret.to_bytes(32, "big") + suffix
        )
