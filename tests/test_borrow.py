"""Tests des emprunts : motifs de refus, puis emprunt accepté."""

import pytest

import bibliotech


@pytest.mark.parametrize(
    ("member_id", "book_id", "message"),
    [
        ("M004", "B002", "Refus : membre inactif"),
        ("M001", "B002", "Refus : emprunts en retard"),
        ("M005", "B001", "Refus : deja emprunte par ce membre"),
        ("M005", "B003", "Refus : plus d'exemplaire disponible"),
        ("M999", "B001", "Erreur : membre inconnu"),
        ("M005", "B999", "Erreur : livre inconnu"),
    ],
)
def test_loan_is_refused(library, capsys, member_id, book_id, message):
    loan_count = len(library.loans)

    accepted = library.borrow(member_id, book_id)

    assert accepted is False
    assert capsys.readouterr().out == message + "\n"
    assert len(library.loans) == loan_count


def test_loan_is_refused_above_the_limit(library, capsys):
    assert library.borrow("M005", "B005") is True
    assert library.borrow("M005", "B002") is True
    capsys.readouterr()

    accepted = library.borrow("M005", "B007")

    assert accepted is False
    assert "limite d'emprunts atteinte (3)" in capsys.readouterr().out


def test_accepted_loan_shows_its_number_and_due_date(library, capsys):
    accepted = library.borrow("M005", "B005")

    assert accepted is True
    output = capsys.readouterr().out
    assert "Emprunt L013" in output
    assert "retour avant le 2026-10-28" in output


def test_accepted_loan_is_saved_in_the_file(library):
    library.borrow("M005", "B005")

    reloaded = bibliotech.Library()

    assert reloaded.find_loan("L013") is not None
