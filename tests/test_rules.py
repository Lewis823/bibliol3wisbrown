"""Tests de la pénalité de retard, avec des valeurs calculées à la main."""

import pytest

from rules import late_fee, loan_days, loan_limit


@pytest.mark.parametrize(
    ("days_late", "kind", "member_type", "price", "expected"),
    [
        pytest.param(0, "book", "standard", 20, 0, id="rendu a temps"),
        pytest.param(-3, "book", "standard", 20, 0, id="rendu en avance"),
        pytest.param(1, "book", "standard", 20, 0.5, id="premier jour de retard"),
        pytest.param(4, "book", "standard", 20, 2, id="livre"),
        pytest.param(4, "dvd", "standard", 20, 4, id="dvd"),
        pytest.param(4, "magazine", "standard", 20, 0.8, id="magazine"),
        pytest.param(4, "vinyle", "standard", 20, 2, id="type de document inconnu"),
        pytest.param(10, "dvd", "student", 20, 5, id="etudiant a moitie prix"),
        pytest.param(10, "dvd", "premium", 20, 0, id="premium gratuit"),
        pytest.param(4, "book", "autre", 20, 2, id="type de membre inconnu"),
        pytest.param(100, "book", "standard", 12.5, 12.5, id="plafond au prix"),
        pytest.param(40, "dvd", "student", 15, 15, id="plafond apres reduction"),
    ],
)
def test_late_fee(days_late, kind, member_type, price, expected):
    assert late_fee(days_late, kind, member_type, price) == pytest.approx(expected)


def test_late_fee_is_rounded_to_the_cent():
    # 3 x 0.2 vaut 0.6000000000000001 en Python : approx ne verrait pas l'oubli
    assert late_fee(3, "magazine", "standard", 20) == 0.6


@pytest.mark.parametrize(
    ("kind", "expected"), [("book", 21), ("dvd", 7), ("magazine", 3), ("vinyle", 21)]
)
def test_loan_days(kind, expected):
    assert loan_days(kind) == expected


@pytest.mark.parametrize(
    ("member_type", "expected"),
    [("standard", 3), ("student", 5), ("premium", 8), ("autre", 3)],
)
def test_loan_limit(member_type, expected):
    assert loan_limit(member_type) == expected
