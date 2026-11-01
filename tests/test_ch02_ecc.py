"""Chapter 2 tests: Point, derived from specs/ch-02.md only.

Default domain (spec): every x1, y1, x2, y2 int in [-3, 3] with x1 < x2, minus the
singular curves: 1011 combinations. Each one defines the curve through P = (x1, y1)
and Q = (x2, y2), and the test list S = [I, P, -P, Q, -Q, P + Q]. Tests are
parametrized by combination and loop over pairs and triples of S inside, reporting
the combination and the elements involved.
"""

import itertools
import operator
from fractions import Fraction
from typing import NamedTuple

import pytest

from pybtc.ecc import FieldElement, Point


class Sub(Point):
    pass


class Combo(NamedTuple):
    x1: int
    y1: int
    x2: int
    y2: int
    a: Fraction
    b: Fraction


def generate_combinations():
    """Every x1 < x2 grid combination, with the curve (a, b) through both points."""
    grid = range(-3, 4)
    combos = []
    for x1, y1, x2, y2 in itertools.product(grid, repeat=4):
        if not x1 < x2:
            continue
        a = Fraction((y1**2 - x1**3) - (y2**2 - x2**3), x1 - x2)
        b = y1**2 - x1**3 - a * x1
        combos.append(Combo(x1, y1, x2, y2, a, b))
    return combos


def is_singular(c):
    return 4 * c.a**3 + 27 * c.b**2 == 0


RAW_COMBINATIONS = generate_combinations()
COMBINATIONS = [c for c in RAW_COMBINATIONS if not is_singular(c)]

LABELS = ("I", "P", "-P", "Q", "-Q", "P+Q")

NON_POINT = [3, Fraction(3), None, "3", (2, 5), FieldElement(3, 13)]


def combo_id(c):
    return f"P({c.x1},{c.y1})Q({c.x2},{c.y2})"


def neg(X, a, b):
    """Test notation -X: X itself for the point at infinity (-I = I)."""
    if X.x is None:
        return X
    return Point(X.x, -X.y, a, b)


def build(c):
    """Return P, Q, I and the labelled test list S for a combination.

    P + Q is the only element computed by the code under test.
    """
    P = Point(Fraction(c.x1), Fraction(c.y1), c.a, c.b)
    Q = Point(Fraction(c.x2), Fraction(c.y2), c.a, c.b)
    I = Point(None, None, c.a, c.b)
    S = [I, P, neg(P, c.a, c.b), Q, neg(Q, c.a, c.b), P + Q]
    return P, Q, I, list(zip(LABELS, S))


def state(X):
    return (X.x, X.y, X.a, X.b)


def show(X):
    if not isinstance(X, Point):
        return repr(X)
    return f"({X.x}, {X.y}; a={X.a}, b={X.b})"


def where(c, *items):
    """Failure context: the combination and each (label, value) involved."""
    parts = ", ".join(f"{label}={show(X)}" for label, X in items)
    return f"{combo_id(c)} a={c.a} b={c.b}: {parts}"


def assert_raises(exc, fn, *args, msg=""):
    """Like pytest.raises around fn(*args), but names the failing case.

    Used inside loops, where a bare pytest.raises would not say which case failed.
    """
    try:
        fn(*args)
    except exc:
        return
    except Exception as e:
        raise AssertionError(
            f"expected {exc.__name__}, got {type(e).__name__}: {msg}"
        ) from e
    pytest.fail(f"{exc.__name__} not raised: {msg}")


def assert_eq_ne(u, v, expected, msg=""):
    """u == v and v == u are `expected`; u != v and v != u are its opposite."""
    assert (u == v) is expected, f"u == v is not {expected}: {msg}"
    assert (v == u) is expected, f"v == u is not {expected}: {msg}"
    assert (u != v) is (not expected), f"u != v is not {not expected}: {msg}"
    assert (v != u) is (not expected), f"v != u is not {not expected}: {msg}"


parametrize_combos = pytest.mark.parametrize("c", COMBINATIONS, ids=combo_id)


# --- default domain sanity -------------------------------------------------


def test_domain_counts():
    singular = [c for c in RAW_COMBINATIONS if is_singular(c)]
    assert len(RAW_COMBINATIONS) == 1029
    assert len(singular) == 18
    assert len(COMBINATIONS) == 1011
    assert len({(c.a, c.b) for c in COMBINATIONS}) == 259


def test_domain_no_singular_curves():
    for c in COMBINATIONS:
        assert 4 * c.a**3 + 27 * c.b**2 != 0, combo_id(c)


def test_domain_coordinates_are_int():
    for c in COMBINATIONS:
        for v in (c.x1, c.y1, c.x2, c.y2):
            assert type(v) is int, combo_id(c)


def test_domain_excludes_curve_5_7():
    assert (5, 7) not in {(c.a, c.b) for c in COMBINATIONS}


# --- __init__ ----------------------------------------------------------------


@parametrize_combos
def test_init_generated_points(c):
    P = Point(Fraction(c.x1), Fraction(c.y1), c.a, c.b)
    Q = Point(Fraction(c.x2), Fraction(c.y2), c.a, c.b)
    assert state(P) == (c.x1, c.y1, c.a, c.b), where(c, ("P", P))
    assert state(Q) == (c.x2, c.y2, c.a, c.b), where(c, ("Q", Q))


@parametrize_combos
def test_init_negated_points(c):
    P = Point(Fraction(c.x1), Fraction(c.y1), c.a, c.b)
    Q = Point(Fraction(c.x2), Fraction(c.y2), c.a, c.b)
    Point(P.x, -P.y, c.a, c.b)
    Point(Q.x, -Q.y, c.a, c.b)


@parametrize_combos
def test_init_off_curve_raises(c):
    P = Point(Fraction(c.x1), Fraction(c.y1), c.a, c.b)
    Q = Point(Fraction(c.x2), Fraction(c.y2), c.a, c.b)
    for label, X in (("P", P), ("Q", Q)):
        assert_raises(
            ValueError,
            Point,
            X.x,
            X.y + 1,
            c.a,
            c.b,
            msg=where(c, (label, X)) + " with y + 1",
        )


@parametrize_combos
def test_init_infinity(c):
    Point(None, None, c.a, c.b)


@pytest.mark.parametrize(
    "args, on_curve",
    [
        ((2, 4, 5, 7), False),
        ((-1, -1, 5, 7), True),
        ((18, 77, 5, 7), True),
        ((5, 7, 5, 7), False),
    ],
    ids=["(2,4)", "(-1,-1)", "(18,77)", "(5,7)"],
)
def test_init_exercise_1(args, on_curve):
    if on_curve:
        Point(*args)
    else:
        with pytest.raises(ValueError):
            Point(*args)


# --- __eq__ / __ne__ ---------------------------------------------------------


@parametrize_combos
def test_eq_ne_same_point(c):
    _, _, _, S = build(c)
    for label, X in S:
        assert_eq_ne(X, X, True, where(c, (label, X)))
        same = Point(X.x, X.y, c.a, c.b)
        assert_eq_ne(X, same, True, where(c, (label, X), ("copy", same)))


@parametrize_combos
def test_eq_ne_non_point(c):
    _, _, _, S = build(c)
    for label, X in S:
        for v in NON_POINT:
            assert_eq_ne(X, v, False, where(c, (label, X), ("v", v)))


@parametrize_combos
def test_eq_ne_distinct_points(c):
    P, Q, I, _ = build(c)
    assert_eq_ne(P, Q, False, where(c, ("P", P), ("Q", Q)))
    assert_eq_ne(I, P, False, where(c, ("I", I), ("P", P)))
    if P.y != 0:
        minus_P = neg(P, c.a, c.b)
        assert_eq_ne(P, minus_P, False, where(c, ("P", P), ("-P", minus_P)))


@parametrize_combos
def test_eq_ne_infinity_curve_5_7(c):
    _, _, I, _ = build(c)
    other = Point(None, None, 5, 7)
    assert_eq_ne(I, other, False, where(c, ("I", I), ("other", other)))


@parametrize_combos
def test_eq_ne_subclass_symmetric(c):
    P, _, I, _ = build(c)
    sub_P = Sub(P.x, P.y, c.a, c.b)
    sub_I = Sub(None, None, c.a, c.b)
    assert_eq_ne(P, sub_P, True, where(c, ("P", P), ("Sub P", sub_P)))
    assert_eq_ne(I, sub_I, True, where(c, ("I", I), ("Sub I", sub_I)))


def test_eq_ne_int_fraction():
    u = Point(3, -7, 5, 7)
    v = Point(Fraction(3), Fraction(-7), Fraction(5), Fraction(7))
    assert_eq_ne(u, v, True)


@pytest.mark.parametrize(
    "u_args, v_args",
    [((0, 0, 1, 0), (0, 0, 5, 0)), ((1, 1, -7, 7), (1, 1, 1, -1))],
    ids=["(0,0)-a=1-vs-a=5", "(1,1)-(-7,7)-vs-(1,-1)"],
)
def test_eq_ne_same_coords_other_curve(u_args, v_args):
    assert_eq_ne(Point(*u_args), Point(*v_args), False)


@pytest.mark.parametrize(
    "u_curve, v_curve",
    [((5, 7), (5, 0)), ((5, 7), (-7, 7))],
    ids=["same-a", "same-b"],
)
def test_eq_ne_infinity_other_curve(u_curve, v_curve):
    assert_eq_ne(Point(None, None, *u_curve), Point(None, None, *v_curve), False)


# --- __add__ -----------------------------------------------------------------


@parametrize_combos
def test_add_new_object_operands_unchanged(c):
    _, _, _, S = build(c)
    for (lx, X), (ly, Y) in itertools.product(S, repeat=2):
        before_x, before_y = state(X), state(Y)
        r = X + Y
        msg = where(c, (lx, X), (ly, Y), ("X + Y", r))
        assert r is not X, msg
        assert r is not Y, msg
        assert state(X) == before_x, msg
        assert state(Y) == before_y, msg
        assert type(r) is Point, msg


@parametrize_combos
def test_iadd_rebinds(c):
    _, _, _, S = build(c)
    for (lx, X), (ly, Y) in itertools.product(S, repeat=2):
        orig = X
        before = state(orig)
        x = orig
        x += Y
        msg = where(c, (lx, orig), (ly, Y), ("X += Y", x))
        assert x is not orig, msg
        assert x == orig + Y, msg
        assert state(orig) == before, msg


@parametrize_combos
def test_add_rejects_non_point(c):
    _, _, _, S = build(c)
    for label, X in S:
        for v in NON_POINT:
            msg = where(c, (label, X), ("v", v))
            assert_raises(TypeError, operator.add, X, v, msg="X + v: " + msg)
            assert_raises(TypeError, operator.add, v, X, msg="v + X: " + msg)


@parametrize_combos
def test_add_subclass_result_type(c):
    P, Q, _, _ = build(c)
    r = Sub(P.x, P.y, c.a, c.b) + Q
    assert isinstance(r, Sub), where(c, ("Sub P + Q", r))
    r = Sub(None, None, c.a, c.b) + P
    assert isinstance(r, Sub), where(c, ("Sub I + P", r))
    r = P + Sub(Q.x, Q.y, c.a, c.b)
    assert type(r) is Point, where(c, ("P + Sub Q", r))


@parametrize_combos
def test_add_rejects_other_curve(c):
    P, _, I, _ = build(c)
    other = Point(-1, -1, 5, 7)
    for label, X in (("P", P), ("I", I)):
        msg = where(c, (label, X), ("other", other))
        assert_raises(TypeError, operator.add, X, other, msg="X + other: " + msg)
        assert_raises(TypeError, operator.add, other, X, msg="other + X: " + msg)


@pytest.mark.parametrize(
    "rhs_args", [(0, 0, 5, 0), (1, 1, -7, 7)], ids=["same-a", "same-b"]
)
def test_add_rejects_other_curve_literals(rhs_args):
    with pytest.raises(TypeError):
        Point(-1, -1, 5, 7) + Point(*rhs_args)


def test_add_vertical_tangent_literal():
    assert Point(0, 0, 1, 0) + Point(0, 0, 1, 0) == Point(None, None, 1, 0)


def test_add_exercise_4():
    assert Point(2, 5, 5, 7) + Point(-1, -1, 5, 7) == Point(3, -7, 5, 7)


def test_add_exercise_6():
    assert Point(-1, -1, 5, 7) + Point(-1, -1, 5, 7) == Point(18, 77, 5, 7)


# --- invariants --------------------------------------------------------------


@parametrize_combos
def test_identity(c):
    _, _, I, S = build(c)
    for label, X in S:
        r = X + I
        assert r == X, where(c, (label, X), ("X + I", r))
        r = I + X
        assert r == X, where(c, (label, X), ("I + X", r))


@parametrize_combos
def test_commutativity(c):
    _, _, _, S = build(c)
    for (lx, X), (ly, Y) in itertools.product(S, repeat=2):
        lhs, rhs = X + Y, Y + X
        assert lhs == rhs, where(c, (lx, X), (ly, Y), ("X + Y", lhs), ("Y + X", rhs))


@parametrize_combos
def test_associativity(c):
    _, _, _, S = build(c)
    for (lx, X), (ly, Y), (lz, Z) in itertools.product(S, repeat=3):
        lhs, rhs = (X + Y) + Z, X + (Y + Z)
        assert lhs == rhs, where(
            c, (lx, X), (ly, Y), (lz, Z), ("(X + Y) + Z", lhs), ("X + (Y + Z)", rhs)
        )


@parametrize_combos
def test_inverse(c):
    _, _, I, S = build(c)
    for label, X in S:
        minus_X = neg(X, c.a, c.b)
        r = X + minus_X
        assert r == I, where(c, (label, X), ("-X", minus_X), ("X + (-X)", r))


@parametrize_combos
def test_vertical_tangent(c):
    _, _, I, S = build(c)
    for label, X in S:
        if X.x is not None and X.y == 0:
            r = X + X
            assert r == I, where(c, (label, X), ("X + X", r))


@parametrize_combos
def test_closure(c):
    _, _, _, S = build(c)
    for (lx, X), (ly, Y) in itertools.product(S, repeat=2):
        r = X + Y
        if r.x is None:
            continue
        msg = where(c, (lx, X), (ly, Y), ("X + Y", r))
        assert r.y**2 == r.x**3 + c.a * r.x + c.b, msg
        assert (r.a, r.b) == (c.a, c.b), msg
