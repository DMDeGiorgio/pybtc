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
