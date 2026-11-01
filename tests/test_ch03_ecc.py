"""Chapter 3 tests: FieldElement.__rmul__, Point over finite fields, scalar
multiplication, secp256k1 and ECDSA, derived from specs/ch-03.md only.

Default domain (spec): every non-singular curve y**2 == x**3 + a*x + b over F_p,
p in {3, 5, 7, 11}: 178 curves. E is the list of the curve's points (I first),
found with int arithmetic only. Tests are parametrized by curve and loop over
points, pairs, triples and scalars inside, reporting the curve and the points
involved.

Chapter 3 names are accessed as `ecc.<Name>` inside the tests (spec, Expected
state): a name missing from `pybtc.ecc` makes each test fail on its own instead of
breaking collection.
"""

import itertools
import operator
from typing import NamedTuple

import pytest

from pybtc import ecc

# Spec literals (Constants). Needed at collection time to build the signature set.
P_LITERAL = 2**256 - 2**32 - 977
N_LITERAL = 0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFEBAAEDCE6AF48A03BBFD25E8CD0364141


class FESub(ecc.FieldElement):
    """`class Sub(FieldElement)`, as in chapter 1."""


class PointSub(ecc.Point):
    """`class Sub(Point)`, as in chapter 2."""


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


# --- default domain: finite-field curves ----------------------------------------


class Curve(NamedTuple):
    p: int
    a: int
    b: int
    points: tuple  # finite points as int (x, y) pairs


def generate_curves():
    """Every non-singular (p, a, b), with its finite points found with int arithmetic."""
    curves = []
    for p in (3, 5, 7, 11):
        for a, b in itertools.product(range(p), repeat=2):
            if (4 * a**3 + 27 * b**2) % p == 0:
                continue
            points = tuple(
                (x, y)
                for x, y in itertools.product(range(p), repeat=2)
                if (y**2 - x**3 - a * x - b) % p == 0
            )
            curves.append(Curve(p, a, b, points))
    return curves


CURVES = generate_curves()
CURVES_P7 = [c for c in CURVES if c.p <= 7]


def n_E(c):
    return len(c.points) + 1


def curve_id(c):
    return f"p{c.p}-a{c.a}-b{c.b}"


parametrize_curves = pytest.mark.parametrize("c", CURVES, ids=curve_id)
parametrize_curves_p7 = pytest.mark.parametrize("c", CURVES_P7, ids=curve_id)


class Domain(NamedTuple):
    F: object  # F(v) = FieldElement(v % p, p)
    a_F: object
    b_F: object
    ZERO: object
    I: object
    E: list


def build(c):
    def F(v):
        return ecc.FieldElement(v % c.p, c.p)

    a_F, b_F = F(c.a), F(c.b)
    I = ecc.Point(None, None, a_F, b_F)
    E = [I] + [ecc.Point(F(x), F(y), a_F, b_F) for x, y in c.points]
    return Domain(F, a_F, b_F, F(0), I, E)


def neg(Y, d):
    """Test notation -Y: I for the point at infinity (-I = I)."""
    if Y.x is None:
        return d.I
    return ecc.Point(Y.x, d.F(-Y.y.num), d.a_F, d.b_F)


def show(X):
    if not isinstance(X, ecc.Point):
        return repr(X)
    if X.x is None:
        return "I"
    return f"({X.x.num}, {X.y.num})"


def where(c, *items):
    """Failure context: the curve and each (label, value) involved."""
    parts = ", ".join(f"{label}={show(v)}" if label else str(v) for label, v in items)
    return f"{curve_id(c)}: {parts}"


def snapshot(X):
    """Attribute objects of X with their (num, prime), to detect in-place changes."""
    return [(v, None if v is None else (v.num, v.prime)) for v in (X.x, X.y, X.a, X.b)]


def is_unchanged(X, snap):
    """X's attributes are the same objects, with unchanged num and prime."""
    for current, (obj, value) in zip((X.x, X.y, X.a, X.b), snap):
        if current is not obj:
            return False
        if current is not None and (current.num, current.prime) != value:
            return False
    return True


def test_domain_counts():
    assert len(CURVES) == 178
    assert sum(n_E(c) for c in CURVES) == 1800
    assert sum(n_E(c) ** 2 for c in CURVES) == 20946
    assert sum(n_E(c) ** 3 for c in CURVES) == 268344
    assert sum(c.p**2 - len(c.points) for c in CURVES) == 14300
    assert sum(n_E(c) * (2 * n_E(c) + 1) for c in CURVES) == 43692
    assert sum(n_E(c) * (n_E(c) + 1) for c in CURVES) == 22746
    assert sum(n_E(c) * (n_E(c) + 1) ** 2 for c in CURVES_P7) == 43356


# --- FieldElement.__rmul__ (chapter 1 domain) -----------------------------------

PRIMES = (31, 2)
ELEMENTS = [(num, p) for p in PRIMES for num in range(p)]
FE_CLASSES = [ecc.FieldElement, FESub]


def coefficients(p):
    return range(-2 * p, 2 * p + 1)


@pytest.mark.parametrize("cls", FE_CLASSES, ids=["FieldElement", "Sub"])
@pytest.mark.parametrize("num, p", ELEMENTS)
def test_fe_rmul_int(cls, num, p):
    for k in coefficients(p):
        a = cls(num, p)
        r = k * a
        context = (cls.__name__, k, num, p)
        assert r == ecc.FieldElement((k * num) % p, p), context
        assert type(r) is cls, context
        assert r is not a, context
        assert (a.num, a.prime) == (num, p), context


@pytest.mark.parametrize("num, p", ELEMENTS)
def test_fe_rmul_literals(num, p):
    a = ecc.FieldElement(num, p)
    assert 0 * a == ecc.FieldElement(0, p)
    assert 1 * a == a
    assert 2 * a == a + a


@pytest.mark.parametrize("num, p", ELEMENTS)
def test_fe_rmul_rejects_non_int(num, p):
    a = ecc.FieldElement(num, p)
    for x in [3.0, None, "3", (3, 13)]:
        assert_raises(TypeError, operator.mul, x, a, msg=f"{x!r} * {a!r}")


# --- Point.__init__, __eq__, __ne__ ---------------------------------------------


@parametrize_curves
def test_init_points_of_E(c):
    d = build(c)
    for x, y in c.points:
        X = ecc.Point(d.F(x), d.F(y), d.a_F, d.b_F)
        assert (X.x, X.y, X.a, X.b) == (d.F(x), d.F(y), d.a_F, d.b_F), where(
            c, ("", (x, y))
        )


@parametrize_curves
def test_init_off_curve_raises(c):
    d = build(c)
    on_curve = set(c.points)
    for x, y in itertools.product(range(c.p), repeat=2):
        if (x, y) in on_curve:
            continue
        assert_raises(
            ValueError,
            ecc.Point,
            d.F(x),
            d.F(y),
            d.a_F,
            d.b_F,
            msg=where(c, ("", (x, y))),
        )


@parametrize_curves
def test_eq_ne_is_identity_on_E(c):
    d = build(c)
    for X, Y in itertools.product(d.E, repeat=2):
        msg = where(c, ("X", X), ("Y", Y))
        assert (X == Y) is (X is Y), msg
        assert (X != Y) is (X is not Y), msg


# --- Point.__add__ ---------------------------------------------------------------


@parametrize_curves
def test_add_general_rules(c):
    d = build(c)
    for X, Y in itertools.product(d.E, repeat=2):
        snap_x, snap_y = snapshot(X), snapshot(Y)
        r = X + Y
        msg = where(c, ("X", X), ("Y", Y), ("X + Y", r))
        assert r is not X, msg
        assert r is not Y, msg
        assert type(r) is ecc.Point, msg
        assert is_unchanged(X, snap_x), msg
        assert is_unchanged(Y, snap_y), msg


@parametrize_curves
def test_add_rejects_other_curve(c):
    d = build(c)
    J_a = ecc.Point(None, None, d.a_F + d.F(1), d.b_F)
    J_b = ecc.Point(None, None, d.a_F, d.b_F + d.F(1))
    for X in d.E:
        for label, J in (("J_a", J_a), ("J_b", J_b)):
            msg = where(c, ("X", X), ("", label))
            assert_raises(TypeError, operator.add, X, J, msg="X + J: " + msg)
            assert_raises(TypeError, operator.add, J, X, msg="J + X: " + msg)


# --- invariants: group ---------------------------------------------------------


@parametrize_curves
def test_identity(c):
    d = build(c)
    for X in d.E:
        r = X + d.I
        assert r == X, where(c, ("X", X), ("X + I", r))
        r = d.I + X
        assert r == X, where(c, ("X", X), ("I + X", r))


@parametrize_curves
def test_commutativity(c):
    d = build(c)
    for X, Y in itertools.product(d.E, repeat=2):
        lhs, rhs = X + Y, Y + X
        assert lhs == rhs, where(c, ("X", X), ("Y", Y), ("X + Y", lhs), ("Y + X", rhs))


@parametrize_curves
def test_associativity(c):
    d = build(c)
    for X, Y, Z in itertools.product(d.E, repeat=3):
        lhs, rhs = (X + Y) + Z, X + (Y + Z)
        assert lhs == rhs, where(
            c,
            ("X", X),
            ("Y", Y),
            ("Z", Z),
            ("(X + Y) + Z", lhs),
            ("X + (Y + Z)", rhs),
        )


@parametrize_curves
def test_inverse(c):
    d = build(c)
    for X in d.E:
        minus_X = neg(X, d)
        r = X + minus_X
        assert r == d.I, where(c, ("X", X), ("-X", minus_X), ("X + (-X)", r))


@parametrize_curves
def test_vertical_tangent(c):
    d = build(c)
    for X in d.E:
        if X.x is not None and X.y == d.ZERO:
            r = X + X
            assert r == d.I, where(c, ("X", X), ("X + X", r))


@parametrize_curves
def test_closure(c):
    d = build(c)
    for X, Y in itertools.product(d.E, repeat=2):
        r = X + Y
        if r.x is None:
            continue
        msg = where(c, ("X", X), ("Y", Y), ("X + Y", r))
        assert r.y**2 == r.x**3 + d.a_F * r.x + d.b_F, msg
        assert (r.a, r.b) == (d.a_F, d.b_F), msg


# --- Point.__rmul__ ------------------------------------------------------------


@parametrize_curves
def test_point_rmul_new_object_unchanged(c):
    d = build(c)
    for X in d.E:
        for k in range(2 * n_E(c) + 1):
            snap = snapshot(X)
            r = k * X
            msg = where(c, ("X", X), ("", f"k={k}"), ("k * X", r))
            assert r is not X, msg
            assert type(r) is ecc.Point, msg
            assert (r.a, r.b) == (d.a_F, d.b_F), msg
            assert is_unchanged(X, snap), msg


@parametrize_curves
def test_point_rmul_subclass(c):
    d = build(c)
    X = d.E[1] if len(d.E) > 1 else d.I
    S = PointSub(X.x, X.y, d.a_F, d.b_F)
    for k in (0, 1, 2):
        r = k * S
        assert type(r) is PointSub, where(c, ("Sub", S), ("", f"k={k}"), ("k * S", r))


# --- invariants: scalar multiplication --------------------------------------------


@parametrize_curves
def test_scalar_zero_and_one(c):
    d = build(c)
    for X in d.E:
        r = 0 * X
        assert r == d.I, where(c, ("X", X), ("0 * X", r))
        r = 1 * X
        assert r == X, where(c, ("X", X), ("1 * X", r))


@parametrize_curves
def test_scalar_group_order(c):
    d = build(c)
    n = n_E(c)
    for X in d.E:
        r = n * X
        assert r == d.I, where(c, ("X", X), ("", f"n_E={n}"), ("n_E * X", r))


@parametrize_curves
def test_scalar_successor(c):
    d = build(c)
    for X in d.E:
        for k in range(2 * n_E(c) + 1):
            lhs, rhs = (k + 1) * X, k * X + X
            assert lhs == rhs, where(
                c, ("X", X), ("", f"k={k}"), ("(k + 1) * X", lhs), ("k * X + X", rhs)
            )


@parametrize_curves
def test_scalar_reduces_mod_order(c):
    d = build(c)
    n = n_E(c)
    for X in d.E:
        for k in range(2 * n + 1):
            lhs, rhs = k * X, (k % n) * X
            assert lhs == rhs, where(
                c, ("X", X), ("", f"k={k}"), ("k * X", lhs), ("(k % n_E) * X", rhs)
            )


@parametrize_curves
def test_scalar_negation(c):
    d = build(c)
    n = n_E(c)
    for X in d.E:
        for k in range(n + 1):
            lhs, rhs = (n - k) * X, neg(k * X, d)
            assert lhs == rhs, where(
                c, ("X", X), ("", f"k={k}"), ("(n_E - k) * X", lhs), ("-(k * X)", rhs)
            )


@parametrize_curves_p7
def test_scalar_distributive(c):
    d = build(c)
    scalars = range(n_E(c) + 1)
    for X in d.E:
        for j, m in itertools.product(scalars, repeat=2):
            lhs, rhs = (j + m) * X, j * X + m * X
            assert lhs == rhs, where(
                c,
                ("X", X),
                ("", f"j={j}, m={m}"),
                ("(j + m) * X", lhs),
                ("j * X + m * X", rhs),
            )


@parametrize_curves_p7
def test_scalar_compatible(c):
    d = build(c)
    scalars = range(n_E(c) + 1)
    for X in d.E:
        for j, m in itertools.product(scalars, repeat=2):
            lhs, rhs = j * (m * X), (j * m) * X
            assert lhs == rhs, where(
                c,
                ("X", X),
                ("", f"j={j}, m={m}"),
                ("j * (m * X)", lhs),
                ("(j * m) * X", rhs),
            )


# --- test vectors over F_223 (Exercises 1, 2, 4, 5) ---------------------------------


def pt223(x, y):
    """Spec shorthand (x, y): a point of y**2 == x**3 + 7 over F_223."""

    def F(v):
        return ecc.FieldElement(v, 223)

    return ecc.Point(F(x), F(y), F(0), F(7))


def inf223():
    """Spec shorthand I_223."""
    return ecc.Point(None, None, ecc.FieldElement(0, 223), ecc.FieldElement(7, 223))


@pytest.mark.parametrize(
    "x, y, on_curve",
    [
        (192, 105, True),
        (17, 56, True),
        (1, 193, True),
        (200, 119, False),
        (42, 99, False),
    ],
    ids=["(192,105)", "(17,56)", "(1,193)", "(200,119)", "(42,99)"],
)
def test_exercise_1(x, y, on_curve):
    if on_curve:
        pt223(x, y)
    else:
        with pytest.raises(ValueError):
            pt223(x, y)


@pytest.mark.parametrize(
    "p1, p2, expected",
    [
        ((170, 142), (60, 139), (220, 181)),
        ((47, 71), (17, 56), (215, 68)),
        ((143, 98), (76, 66), (47, 71)),
    ],
    ids=["(170,142)+(60,139)", "(47,71)+(17,56)", "(143,98)+(76,66)"],
)
def test_exercise_2(p1, p2, expected):
    assert pt223(*p1) + pt223(*p2) == pt223(*expected)


@pytest.mark.parametrize(
    "k, point, expected",
    [
        (2, (192, 105), (49, 71)),
        (2, (143, 98), (64, 168)),
        (2, (47, 71), (36, 111)),
        (4, (47, 71), (194, 51)),
        (8, (47, 71), (116, 55)),
        (21, (47, 71), None),
    ],
    ids=[
        "2*(192,105)",
        "2*(143,98)",
        "2*(47,71)",
        "4*(47,71)",
        "8*(47,71)",
        "21*(47,71)",
    ],
)
def test_exercise_4(k, point, expected):
    want = inf223() if expected is None else pt223(*expected)
    assert k * pt223(*point) == want


@pytest.mark.parametrize("k", range(1, 8))
def test_exercise_5(k):
    r = k * pt223(15, 86)
    if k == 7:
        assert r == inf223()
    else:
        assert r != inf223()


# --- secp256k1: constants, S256Field, S256Point ---------------------------------------


@pytest.mark.parametrize(
    "name, literal",
    [("P", P_LITERAL), ("A", 0), ("B", 7), ("N", N_LITERAL)],
    ids=["P", "A", "B", "N"],
)
def test_constants(name, literal):
    value = getattr(ecc, name)
    assert type(value) is int
    assert value == literal


def test_s256field_prime():
    assert ecc.S256Field(5).prime == ecc.P


def test_s256field_ignores_prime_argument():
    assert ecc.S256Field(5, 13).prime == ecc.P


def test_s256field_eq_fieldelement():
    assert ecc.S256Field(5) == ecc.FieldElement(5, ecc.P)


def test_s256field_add_type():
    assert type(ecc.S256Field(2) + ecc.S256Field(3)) is ecc.S256Field


def test_s256point_curve():
    assert ecc.G.a == ecc.S256Field(0)
    assert ecc.G.b == ecc.S256Field(7)


def test_s256point_ignores_a_b():
    point = ecc.S256Point(ecc.G.x.num, ecc.G.y.num, 5, 13)
    assert point.a == ecc.S256Field(0)
    assert point.b == ecc.S256Field(7)


def test_s256point_from_field_elements():
    assert ecc.S256Point(ecc.G.x, ecc.G.y) == ecc.G


def test_s256point_infinity():
    assert ecc.S256Point(None, None).x is None


def test_s256point_off_curve_raises():
    with pytest.raises(ValueError):
        ecc.S256Point(ecc.G.x.num, ecc.G.y.num + 1)


# --- S256Point.__rmul__ ------------------------------------------------------------


def test_s256_rmul_order():
    assert ecc.N * ecc.G == ecc.S256Point(None, None)


def test_s256_rmul_reduces_mod_n():
    assert (ecc.N + 5) * ecc.G == 5 * ecc.G


def test_s256_rmul_negative():
    assert (-1) * ecc.G == ecc.S256Point(ecc.G.x.num, ecc.P - ecc.G.y.num)


def test_s256_rmul_type():
    assert type(5 * ecc.G) is ecc.S256Point


@pytest.mark.parametrize("offset", [0, 1], ids=["N", "N+1"])
def test_point_rmul_secp256k1_without_reduction(offset):
    G = ecc.G
    G_plain = ecc.Point(G.x, G.y, G.a, G.b)
    expected = ecc.Point(None, None, G.a, G.b) if offset == 0 else G_plain
    assert (ecc.N + offset) * G_plain == expected


# --- verify: Exercise 6 ------------------------------------------------------------

EX6_POINT = (
    0x887387E452B8EACC4ACFDE10D9AAF7F6D9A0F975AABB10D006E4DA568744D06C,
    0x61DE6D95231CD89026E286DF3B6AE4A894A3378E393E93A0F45B666329A0AE34,
)


@pytest.mark.parametrize(
    "z, r, s",
    [
        (
            0xEC208BAA0FC1C19F708A9CA96FDEFF3AC3F230BB4A7BA4AEDE4942AD003C0F60,
            0xAC8D1C87E51D0D441BE8B3DD5B05C8795B48875DFFE00B7FFCFAC23010D3A395,
            0x68342CEFF8935EDEDD102DD876FFD6BA72D6A427A3EDB13D26EB0781CB423C4,
        ),
        (
            0x7C076FF316692A3D7EB3C3BB0F8B1488CF72E1AFCD929E29307032997A838A3D,
            0xEFF69EF2B1BD93A66ED5219ADD4FB51E11A840F404876325A1E8FFE0529A2C,
            0xC7207FEE197D27C618AEA621406F6BF5EF6FCA38681D82B2F06FDDBDCE6FEAB6,
        ),
    ],
    ids=["sig1", "sig2-high-S"],
)
def test_verify_exercise_6(z, r, s):
    point = ecc.S256Point(*EX6_POINT)
    assert point.verify(z, ecc.Signature(r, s)) is True


def test_verify_total_at_infinity_is_false():
    # u = N - 1, v = 1: total = (N - 1) * G + G = I.
    assert ecc.G.verify(ecc.N - 1, ecc.Signature(1, 1)) is False


# --- PrivateKey, Signature, sign, deterministic_k ---------------------------------------

E_VALUES = [(1, "1"), (12345, "12345"), (N_LITERAL - 1, "N-1")]
Z_VALUES = [
    (0, "0"),
    (1, "1"),
    (12345, "12345"),
    (N_LITERAL - 1, "N-1"),
    (N_LITERAL + 1, "N+1"),
    (2**256 - 1, "2**256-1"),
]
SIGNATURE_SET = [
    pytest.param(e, z, id=f"e={e_id}-z={z_id}")
    for (e, e_id), (z, z_id) in itertools.product(E_VALUES, Z_VALUES)
]
parametrize_signature_set = pytest.mark.parametrize("e, z", SIGNATURE_SET)
parametrize_e = pytest.mark.parametrize(
    "e", [e for e, _ in E_VALUES], ids=[i for _, i in E_VALUES]
)


def test_private_key_hex():
    assert ecc.PrivateKey(12345).hex() == "0" * 60 + "3039"


@parametrize_signature_set
def test_private_key_attributes(e, z):
    key = ecc.PrivateKey(e)
    assert type(key.secret) is int
    assert key.point == e * ecc.G
    assert type(key.point) is ecc.S256Point


@parametrize_signature_set
def test_signature_attribute_types(e, z):
    sig = ecc.PrivateKey(e).sign(z)
    assert type(sig.r) is int
    assert type(sig.s) is int


@parametrize_signature_set
def test_sign_does_not_store_k(e, z):
    key = ecc.PrivateKey(e)
    sig = key.sign(z)
    assert set(vars(key)) == {"secret", "point"}
    assert set(vars(sig)) == {"r", "s"}


@parametrize_signature_set
def test_deterministic_k_range_and_repeatable(e, z):
    key = ecc.PrivateKey(e)
    k = key.deterministic_k(z)
    assert type(k) is int
    assert 1 <= k <= ecc.N - 1
    assert key.deterministic_k(z) == k


@parametrize_signature_set
def test_sign_verifies(e, z):
    key = ecc.PrivateKey(e)
    assert key.point.verify(z, key.sign(z)) is True


@parametrize_signature_set
def test_sign_deterministic(e, z):
    key = ecc.PrivateKey(e)
    sig = key.sign(z)
    again_r, again_s = key.sign(z).r, key.sign(z).s
    assert (sig.r, sig.s) == (again_r, again_s)


@parametrize_signature_set
def test_sign_low_s(e, z):
    sig = ecc.PrivateKey(e).sign(z)
    assert 1 <= sig.s <= ecc.N // 2


@parametrize_signature_set
def test_verify_accepts_high_s(e, z):
    key = ecc.PrivateKey(e)
    sig = key.sign(z)
    assert key.point.verify(z, ecc.Signature(sig.r, ecc.N - sig.s)) is True


@parametrize_signature_set
def test_verify_rejects_tampered_z(e, z):
    key = ecc.PrivateKey(e)
    sig = key.sign(z)
    assert key.point.verify(z + 1, sig) is False


@parametrize_e
def test_sign_reduces_z_above_n(e):
    key = ecc.PrivateKey(e)
    above, reduced = key.sign(ecc.N + 1), key.sign(1)
    assert (above.r, above.s) == (reduced.r, reduced.s)


@parametrize_e
def test_sign_distinct_nonces(e):
    key = ecc.PrivateKey(e)
    r_by_residue = {}
    for z, _ in Z_VALUES:
        if z % ecc.N not in r_by_residue:
            r_by_residue[z % ecc.N] = key.sign(z).r
    rs = list(r_by_residue.values())
    assert len(set(rs)) == len(rs), r_by_residue


# --- Exercise 7 -------------------------------------------------------------------

EX7_E = 12345
EX7_K = 1234567890
EX7_Z = 0x969F6056AA26F7D2795FD013FE88868D09C9F6AED96965016E1936AE47060D48
EX7_R = 0x2B698A0F0A4041B77E63488AD48C23E8E8838DD1FB7520408B121697B782EF22
EX7_S = 0x1DBC63BFEF4416705E602A7B564161167076D8B20990A0F26F316CFF2CB0BC1A


def test_exercise_7_public_key():
    assert ecc.PrivateKey(EX7_E).point == ecc.S256Point(
        0xF01D6B9018AB421DD410404CB869072065522BF85734008F105CF385A023A80F,
        0x0EBA29D0F0C5408ED681984DC525982ABEFCCD9F7FF01DD26DA4999CF3F6A295,
    )


def test_exercise_7_r():
    assert (EX7_K * ecc.G).x.num == EX7_R


def test_exercise_7_s():
    N = ecc.N
    assert (EX7_Z + EX7_R * EX7_E) * pow(EX7_K, N - 2, N) % N == EX7_S


def test_exercise_7_verify():
    point = ecc.PrivateKey(EX7_E).point
    assert point.verify(EX7_Z, ecc.Signature(EX7_R, EX7_S)) is True
