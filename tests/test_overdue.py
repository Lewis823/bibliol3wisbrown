import pytest


def test_overdue_loans_are_sorted_by_due_date(library):
    late_loans = library.find_overdue_loans()

    assert [item.loan_id for item in late_loans] == ["L003", "L004", "L005", "L007"]


def test_overdue_loans_carry_their_fee(library):
    fees = {item.loan_id: item.fee for item in library.find_overdue_loans()}

    assert fees == pytest.approx({"L003": 7.5, "L004": 6.5, "L005": 0, "L007": 0.3})


def test_finding_overdue_loans_prints_nothing(library, capsys):
    library.find_overdue_loans()

    assert capsys.readouterr().out == ""
