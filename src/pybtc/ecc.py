"""Finite field arithmetic (Programming Bitcoin, chapter 1)."""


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

    def _validate_binary_operand(self, other):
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
        if not self._validate_binary_operand(other):
            return NotImplemented
        num = (self.num + other.num) % self.prime
        return type(self)(num, self.prime)

    def __sub__(self, other):
        """Field subtraction: (a - b) mod p."""
        if not self._validate_binary_operand(other):
            return NotImplemented
        num = (self.num - other.num) % self.prime
        return type(self)(num, self.prime)

    def __mul__(self, other):
        """Field multiplication: (a * b) mod p."""
        if not self._validate_binary_operand(other):
            return NotImplemented
        num = (self.num * other.num) % self.prime
        return type(self)(num, self.prime)

    def __pow__(self, exponent):
        """Raise to an integer power, negative exponents included.

        The exponent is reduced mod (p - 1) by Fermat's little theorem. Zero is handled
        separately: 0**n is 0 for n > 0, 1 for n = 0, ZeroDivisionError for n < 0.
        """
        if type(exponent) is not int:
            raise TypeError(f"exponent must be an int, not {type(exponent).__name__}")
        if self.num == 0:
            if exponent < 0:
                raise ZeroDivisionError(
                    f"0 cannot be raised to a negative power in F_{self.prime}"
                )
            elif exponent == 0:
                return type(self)(1, self.prime)
            else:
                return type(self)(0, self.prime)
        reduced_exponent = exponent % (self.prime - 1)
        num = pow(self.num, reduced_exponent, self.prime)
        return type(self)(num, self.prime)

    def __truediv__(self, other):
        """Field division: a * b^(p-2). Raise ZeroDivisionError if b is zero."""
        if not self._validate_binary_operand(other):
            return NotImplemented
        if other.num == 0:
            raise ZeroDivisionError(f"division by zero in F_{self.prime}")
        # Fermat: b^(p-1) = 1 for b != 0, so b^(p-2) is the inverse of b
        return self * other ** (self.prime - 2)
