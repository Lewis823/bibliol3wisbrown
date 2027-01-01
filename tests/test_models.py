import pytest

from models import Book, Loan, Member


def test_book_is_read_from_a_csv_row():
    book = Book.from_row(["B001", "Dune", "Herbert", "book", "12.5", "3"])

    assert book == Book("B001", "Dune", "Herbert", "book", 12.5, 3)


def test_price_is_never_executed_as_code():
    with pytest.raises(ValueError):
        Book.from_row(["B001", "Dune", "Herbert", "book", "6 + 6", "3"])


@pytest.mark.parametrize(("flag", "active"), [("1", True), ("0", False)])
def test_member_activity_is_read_from_the_flag(flag, active):
    member = Member.from_row(["M001", "Ada", "ada@exemple.fr", "student", flag])

    assert member.active is active


def test_loan_survives_a_round_trip():
    row = ["L001", "M001", "B001", "2026-10-01", "2026-10-22", "2026-10-20", "1.50"]

    assert Loan.from_row(row).to_row() == row


def test_missing_fee_counts_as_zero():
    loan = Loan.from_row(["L001", "M001", "B001", "2026-10-01", "2026-10-22", "", ""])

    assert loan.fee == 0
