"""Chapter 1 tests: FieldElement, derived from specs/ch-01.md only.

Default domain (spec): every a (and b) in F_p for p = 31 and p = 2; cross-field
cases pair every a in F_31 with every b in F_2, in both orders. Property tests
parametrize (a, p) and loop over b, c, n inside, reporting the failing tuple.
"""

import operator
from functools import reduce

import pytest

from pybtc.ecc import FieldElement


class Sub(FieldElement):
    pass


PRIMES = (31, 2)
ELEMENTS = [(num, p) for p in PRIMES for num in range(p)]
NONZERO = [(num, p) for num, p in ELEMENTS if num != 0]
OUT_OF_RANGE = [(num, p) for p in PRIMES for num in (-1, p, p + 1)]

NON_FE = [3, 3.0, None, "3", (3, 13)]

BINARY_OPS = [operator.add, operator.sub, operator.mul, operator.truediv]
BINARY_IDS = ["+", "-", "*", "/"]
REFLECTED_OPS = [operator.add, operator.sub, operator.truediv]
REFLECTED_IDS = ["+", "-", "/"]


def exponents(p):
    return range(-2 * (p - 1), 2 * (p - 1) + 1)


def defined_powers(num, p):
    """Exponents in range for which num ** n is defined (0 ** n<0 raises)."""
    return [n for n in exponents(p) if not (num == 0 and n < 0)]


def right_operands(op, p):
    """Every b in F_p, except 0 as a divisor."""
    return range(1, p) if op is operator.truediv else range(p)


def non_fe_for(op):
    # `a * 3` is scalar multiplication: out of scope.
    if op is operator.mul:
        return [x for x in NON_FE if type(x) is not int]
    return NON_FE


def assert_raises(exc, fn, *args):
    """Like pytest.raises around fn(*args), but names the failing args.

    Used inside loops, where a bare pytest.raises would not say which case failed.
    """
    try:
        fn(*args)
    except exc:
        return
    except Exception as e:
        msg = f"expected {exc.__name__}, got {type(e).__name__} for {args!r}"
        raise AssertionError(msg) from e
    pytest.fail(f"{exc.__name__} not raised for {args!r}")


def state(x):
    return (x.num, x.prime)


# --- __init__ / attributes ---------------------------------------------------


@pytest.mark.parametrize("num, p", ELEMENTS)
def test_init_stores_num_and_prime(num, p):
    assert state(FieldElement(num, p)) == (num, p)


@pytest.mark.parametrize("num, p", OUT_OF_RANGE)
def test_init_rejects_num_out_of_range(num, p):
    with pytest.raises(ValueError):
        FieldElement(num, p)


# --- __repr__ ----------------------------------------------------------------


def test_repr_example():
    assert repr(FieldElement(7, 13)) == "FieldElement_13(7)"


@pytest.mark.parametrize("num, p", ELEMENTS)
def test_repr_format(num, p):
    assert repr(FieldElement(num, p)) == f"FieldElement_{p}({num})"


# --- __eq__ / __ne__ ---------------------------------------------------------


@pytest.mark.parametrize("num, p", ELEMENTS)
def test_eq_same_num_and_prime(num, p):
    a, b = FieldElement(num, p), FieldElement(num, p)
    assert (a == b) is True
    assert (a != b) is False


@pytest.mark.parametrize("num, p", ELEMENTS)
def test_eq_different_num(num, p):
    a = FieldElement(num, p)
    for other in range(p):
        if other == num:
            continue
        b = FieldElement(other, p)
        assert (a == b) is False, (num, other, p)
        assert (a != b) is True, (num, other, p)


@pytest.mark.parametrize("num", range(31))
def test_eq_different_prime(num):
    a = FieldElement(num, 31)
    for other in range(2):
        b = FieldElement(other, 2)
        assert (a == b) is False, (num, other)
        assert (b == a) is False, (num, other)
        assert (a != b) is True, (num, other)
        assert (b != a) is True, (num, other)


@pytest.mark.parametrize("num, p", ELEMENTS)
def test_eq_none_and_non_fe(num, p):
    a = FieldElement(num, p)
    for x in [None, *NON_FE]:
        assert (a == x) is False, (num, p, x)
        assert (x == a) is False, (num, p, x)
        assert (a != x) is True, (num, p, x)
        assert (x != a) is True, (num, p, x)


def test_eq_subclass_example():
    assert (FieldElement(3, 13) == Sub(3, 13)) is True
    assert (Sub(3, 13) == FieldElement(3, 13)) is True
    assert (FieldElement(3, 13) != Sub(3, 13)) is False
    assert (Sub(3, 13) != FieldElement(3, 13)) is False


@pytest.mark.parametrize("num, p", ELEMENTS)
def test_eq_subclass_symmetric(num, p):
    a = FieldElement(num, p)
    for other in range(p):
        s = Sub(other, p)
        expected = num == other
        assert (a == s) is expected, (num, other, p)
        assert (s == a) is expected, (num, other, p)
        assert (a != s) is not expected, (num, other, p)
        assert (s != a) is not expected, (num, other, p)


# --- binary operations: + - * / ----------------------------------------------


@pytest.mark.parametrize("op", BINARY_OPS, ids=BINARY_IDS)
@pytest.mark.parametrize("num, p", ELEMENTS)
def test_binary_op_rejects_non_fe_right(op, num, p):
    a = FieldElement(num, p)
    for x in non_fe_for(op):
        assert_raises(TypeError, op, a, x)


@pytest.mark.parametrize("op", REFLECTED_OPS, ids=REFLECTED_IDS)
@pytest.mark.parametrize("num, p", ELEMENTS)
def test_binary_op_rejects_non_fe_left(op, num, p):
    a = FieldElement(num, p)
    for x in NON_FE:
        assert_raises(TypeError, op, x, a)


@pytest.mark.parametrize("op", BINARY_OPS, ids=BINARY_IDS)
@pytest.mark.parametrize("num", range(31))
def test_binary_op_rejects_different_primes(op, num):
    # Zero divisors included: TypeError wins over ZeroDivisionError.
    a = FieldElement(num, 31)
    for other in range(2):
        b = FieldElement(other, 2)
        assert_raises(TypeError, op, a, b)
        assert_raises(TypeError, op, b, a)


@pytest.mark.parametrize("op", BINARY_OPS, ids=BINARY_IDS)
@pytest.mark.parametrize("num, p", ELEMENTS)
def test_binary_op_result_type_and_prime(op, num, p):
    for other in right_operands(op, p):
        for left, right in [
            (FieldElement, FieldElement),
            (Sub, Sub),
            (FieldElement, Sub),
            (Sub, FieldElement),
        ]:
            r = op(left(num, p), right(other, p))
            context = (left.__name__, num, right.__name__, other, p)
            assert type(r) is left, context
            assert r.prime == p, context


@pytest.mark.parametrize("op", BINARY_OPS, ids=BINARY_IDS)
@pytest.mark.parametrize("num, p", ELEMENTS)
def test_binary_op_returns_new_object(op, num, p):
    a = FieldElement(num, p)
    for other in right_operands(op, p):
        b = FieldElement(other, p)
        r = op(a, b)
        assert r is not a, (num, other, p)
        assert r is not b, (num, other, p)


@pytest.mark.parametrize("op", BINARY_OPS, ids=BINARY_IDS)
@pytest.mark.parametrize("num, p", ELEMENTS)
def test_binary_op_does_not_modify_operands(op, num, p):
    a = FieldElement(num, p)
    for other in right_operands(op, p):
        b = FieldElement(other, p)
        op(a, b)
        assert state(a) == (num, p), (num, other, p)
        assert state(b) == (other, p), (num, other, p)


@pytest.mark.parametrize("num, p", ELEMENTS)
def test_identity_operations_return_new_object(num, p):
    a, zero, one = FieldElement(num, p), FieldElement(0, p), FieldElement(1, p)
    for label, r, other in [
        ("a + 0", a + zero, zero),
        ("a - 0", a - zero, zero),
        ("a * 1", a * one, one),
        ("a / 1", a / one, one),
        ("a ** 1", a**1, None),
    ]:
        assert r is not a, (label, num, p)
        assert r is not other, (label, num, p)


# --- augmented assignments ---------------------------------------------------


def _iadd(x, y):
    x += y
    return x


def _isub(x, y):
    x -= y
    return x


def _imul(x, y):
    x *= y
    return x


def _itruediv(x, y):
    x /= y
    return x


def _ipow(x, n):
    x **= n
    return x


AUGMENTED = [
    (_iadd, operator.add),
    (_isub, operator.sub),
    (_imul, operator.mul),
    (_itruediv, operator.truediv),
]
AUGMENTED_IDS = ["+=", "-=", "*=", "/="]


@pytest.mark.parametrize("aug, op", AUGMENTED, ids=AUGMENTED_IDS)
@pytest.mark.parametrize("num, p", ELEMENTS)
def test_augmented_assignment_rebinds(aug, op, num, p):
    for other in right_operands(op, p):
        a = FieldElement(num, p)
        c = a
        a = aug(a, FieldElement(other, p))
        assert a is not c, (num, other, p)
        assert state(c) == (num, p), (num, other, p)


@pytest.mark.parametrize("num, p", ELEMENTS)
def test_augmented_pow_rebinds(num, p):
    for n in defined_powers(num, p):
        a = FieldElement(num, p)
        c = a
        a = _ipow(a, n)
        assert a is not c, (num, n, p)
        assert state(c) == (num, p), (num, n, p)


# --- __pow__ -----------------------------------------------------------------


@pytest.mark.parametrize("num, p", ELEMENTS)
def test_pow_rejects_non_int_exponent(num, p):
    # Zero base included: TypeError wins over ZeroDivisionError.
    a = FieldElement(num, p)
    for e in [2.0, "2", None]:
        assert_raises(TypeError, operator.pow, a, e)
    for other in range(p):
        assert_raises(TypeError, operator.pow, a, FieldElement(other, p))


@pytest.mark.parametrize("num, p", ELEMENTS)
def test_pow_rejects_non_fe_base(num, p):
    a = FieldElement(num, p)
    for x in NON_FE:
        assert_raises(TypeError, operator.pow, x, a)


@pytest.mark.parametrize("num, p", ELEMENTS)
def test_pow_result_type_new_object_and_unmodified(num, p):
    for n in defined_powers(num, p):
        for cls in (FieldElement, Sub):
            base = cls(num, p)
            r = base**n
            context = (cls.__name__, num, n, p)
            assert type(r) is cls, context
            assert r.prime == p, context
            assert r is not base, context
            assert state(base) == (num, p), context


@pytest.mark.parametrize("p", PRIMES)
def test_zero_to_positive_power_is_zero(p):
    for n in exponents(p):
        if n > 0:
            assert state(FieldElement(0, p) ** n) == (0, p), (n, p)


@pytest.mark.parametrize("p", PRIMES)
def test_zero_to_zero_is_one(p):
    assert state(FieldElement(0, p) ** 0) == (1, p)


@pytest.mark.parametrize("p", PRIMES)
def test_zero_to_negative_power_raises(p):
    zero = FieldElement(0, p)
    for n in exponents(p):
        if n < 0:
            assert_raises(ZeroDivisionError, operator.pow, zero, n)


# --- __truediv__ -------------------------------------------------------------


@pytest.mark.parametrize("num, p", ELEMENTS)
def test_division_by_zero_raises(num, p):
    with pytest.raises(ZeroDivisionError):
        FieldElement(num, p) / FieldElement(0, p)


# --- invariants: exponentiation ----------------------------------------------


@pytest.mark.parametrize("num, p", NONZERO)
def test_fermat_little_theorem(num, p):
    assert FieldElement(num, p) ** (p - 1) == FieldElement(1, p)


@pytest.mark.parametrize("num, p", NONZERO)
def test_pow_exponent_reduces_mod_p_minus_1(num, p):
    a = FieldElement(num, p)
    for n in exponents(p):
        assert a**n == a ** (n % (p - 1)), (num, n, p)


@pytest.mark.parametrize("num, p", NONZERO)
def test_pow_minus_one_is_inverse(num, p):
    a = FieldElement(num, p)
    assert a**-1 * a == FieldElement(1, p)


# --- invariants: division ----------------------------------------------------


@pytest.mark.parametrize("num, p", ELEMENTS)
def test_division_undoes_multiplication(num, p):
    a = FieldElement(num, p)
    for other in range(1, p):
        b = FieldElement(other, p)
        assert (a / b) * b == a, (num, other, p)


# --- invariants: field axioms and comparison ---------------------------------


@pytest.mark.parametrize("num, p", ELEMENTS)
def test_commutativity(num, p):
    a = FieldElement(num, p)
    for other in range(p):
        b = FieldElement(other, p)
        assert a + b == b + a, (num, other, p)
        assert a * b == b * a, (num, other, p)


@pytest.mark.parametrize("num, p", ELEMENTS)
def test_associativity(num, p):
    a = FieldElement(num, p)
    for nb in range(p):
        b = FieldElement(nb, p)
        for nc in range(p):
            c = FieldElement(nc, p)
            assert (a + b) + c == a + (b + c), (num, nb, nc, p)
            assert (a * b) * c == a * (b * c), (num, nb, nc, p)


@pytest.mark.parametrize("num, p", ELEMENTS)
def test_distributivity(num, p):
    a = FieldElement(num, p)
    for nb in range(p):
        b = FieldElement(nb, p)
        for nc in range(p):
            c = FieldElement(nc, p)
            assert a * (b + c) == a * b + a * c, (num, nb, nc, p)


@pytest.mark.parametrize("num, p", ELEMENTS)
def test_subtraction_undoes_addition(num, p):
    a = FieldElement(num, p)
    for other in range(p):
        b = FieldElement(other, p)
        assert (a - b) + b == a, (num, other, p)


@pytest.mark.parametrize("num, p", ELEMENTS)
def test_ne_is_negation_of_eq(num, p):
    a = FieldElement(num, p)
    for other in range(p):
        b = FieldElement(other, p)
        assert bool(a != b) != bool(a == b), (num, other, p)


@pytest.mark.parametrize("num, p", ELEMENTS)
def test_neutral_elements(num, p):
    a = FieldElement(num, p)
    assert a + FieldElement(0, p) == a
    assert a * FieldElement(1, p) == a


@pytest.mark.parametrize("op", BINARY_OPS, ids=BINARY_IDS)
@pytest.mark.parametrize("num, p", ELEMENTS)
def test_closure_binary(op, num, p):
    a = FieldElement(num, p)
    for other in right_operands(op, p):
        r = op(a, FieldElement(other, p))
        assert 0 <= r.num < p, (num, other, p)
        assert r.prime == p, (num, other, p)


@pytest.mark.parametrize("num, p", ELEMENTS)
def test_closure_pow(num, p):
    a = FieldElement(num, p)
    for n in defined_powers(num, p):
        r = a**n
        assert 0 <= r.num < p, (num, n, p)
        assert r.prime == p, (num, n, p)


# --- test vectors (spec, Exercises 2, 4, 8) ----------------------------------


def chain(op, nums, p):
    """Apply op left to right over FieldElements built from nums in F_p."""
    return reduce(op, (FieldElement(n, p) for n in nums))


VECTORS = [
    pytest.param(lambda: chain(operator.add, (44, 33), 57), 20, 57, id="ex2-44+33"),
    pytest.param(lambda: chain(operator.sub, (9, 29), 57), 37, 57, id="ex2-9-29"),
    pytest.param(
        lambda: chain(operator.add, (17, 42, 49), 57), 51, 57, id="ex2-17+42+49"
    ),
    pytest.param(
        lambda: chain(operator.sub, (52, 30, 38), 57), 41, 57, id="ex2-52-30-38"
    ),
    pytest.param(
        lambda: chain(operator.mul, (95, 45, 31), 97), 23, 97, id="ex4-95*45*31"
    ),
    pytest.param(
        lambda: chain(operator.mul, (17, 13, 19, 44), 97),
        68,
        97,
        id="ex4-17*13*19*44",
    ),
    pytest.param(
        lambda: FieldElement(12, 97) ** 7 * FieldElement(77, 97) ** 49,
        63,
        97,
        id="ex4-12**7*77**49",
    ),
    pytest.param(lambda: chain(operator.truediv, (3, 24), 31), 4, 31, id="ex8-3/24"),
    pytest.param(lambda: FieldElement(17, 31) ** -3, 29, 31, id="ex8-17**-3"),
    pytest.param(
        lambda: FieldElement(4, 31) ** -4 * FieldElement(11, 31),
        13,
        31,
        id="ex8-4**-4*11",
    ),
]


@pytest.mark.parametrize("expr, num, p", VECTORS)
def test_vectors(expr, num, p):
    assert state(expr()) == (num, p)
