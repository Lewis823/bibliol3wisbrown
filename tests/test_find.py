import pytest


@pytest.mark.parametrize(
    ("method", "item_id"),
    [("find_book", "B001"), ("find_member", "M001"), ("find_loan", "L001")],
)
def test_existing_id_is_found(library, method, item_id):
    assert getattr(library, method)(item_id)["id"] == item_id


@pytest.mark.parametrize("method", ["find_book", "find_member", "find_loan"])
def test_unknown_id_returns_none(library, method):
    assert getattr(library, method)("X999") is None
