"""Elliptic-curve cryptography primitives (Programming Bitcoin, chapters 1-2).

Classes: FieldElement (chapter 1), Point (chapter 2).

Educational code: not constant-time, not hardened. Never use it with real keys.
"""

from fractions import Fraction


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
        """Equal if same coordinates and same curve; False if other is not a Point."""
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
        elif self.x == other.x and self.y == -other.y:
            x = None
            y = None
        elif self.x != other.x:
            s = Fraction(other.y - self.y, other.x - self.x)
            x = s**2 - self.x - other.x
            y = s * (self.x - x) - self.y
        else:  # self == other
            s = Fraction(3 * self.x**2 + self.a, 2 * self.y)
            x = s**2 - 2 * self.x
            y = s * (self.x - x) - self.y
        return type(self)(x, y, a, b)
