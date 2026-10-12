class FieldElement:
    def __init__(self, num, prime):
        if num < 0 or num >= prime:
            error = f"Num {num} not in the field range 0 to {prime - 1}"
            raise ValueError(error)
        self.num = num
        self.prime = prime

    def __repr__(self):
        return f"FieldElement_{self.prime}({self.num})"

    def __eq__(self, other):
        if other is None or not isinstance(other, FieldElement):
            return False
        return self.num == other.num and self.prime == other.prime

    def _validate_binary_operand(self, other):
        """Validate the operand of a binary arithmetic operation."""
        if not isinstance(other, FieldElement):
            raise TypeError(f"cannot operate on {type(self)} and {type(other)}")
        if other.prime != self.prime:
            raise TypeError(
                f"cannot operate on elements of different fields:"
                f"F_{self.prime} and F_{other.prime}"
            )

    def __add__(self, other):
        self._validate_binary_operand(other)
        num = (self.num + other.num) % self.prime
        return type(self)(num, self.prime)

    def __sub__(self, other):
        self._validate_binary_operand(other)
        num = (self.num - other.num) % self.prime
        return type(self)(num, self.prime)

    def __mul__(self, other):
        self._validate_binary_operand(other)
        num = (self.num * other.num) % self.prime
        return type(self)(num, self.prime)

    def __pow__(self, exponent):
        if type(exponent) != int:
            raise TypeError(f"exponent must be an int, not type{exponent}")
        if self.num == 0 and exponent < 0:
            raise ZeroDivisionError(
                f"0 cannot be raised to a negative power in F_{self.prime}"
            )
        num = pow(self.num, exponent, self.prime)
        return type(self)(num, self.prime)

    def __truediv__(self, other):
        self._validate_binary_operand(other)
        if other.num == 0:
            raise ZeroDivisionError(f"division by zero in F_{self.prime}")
        num = (self.num * pow(other.num, -1, self.prime)) % self.prime
        return type(self)(num, self.prime)
