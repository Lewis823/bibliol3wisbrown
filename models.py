"""Donnees de BiblioTech : chaque classe sait lire sa ligne de CSV."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Book:
    """Un titre du catalogue et son nombre d'exemplaires."""

    id: str
    title: str
    author: str
    kind: str
    price: float
    copies: int

    @classmethod
    def from_row(cls, row):
        book_id, title, author, kind, price, copies = row[:6]
        return cls(book_id, title, author, kind, float(price), int(copies))


@dataclass(frozen=True)
class Member:
    """Un membre de la bibliotheque."""

    id: str
    name: str
    email: str
    type: str
    active: bool

    @classmethod
    def from_row(cls, row):
        member_id, name, email, member_type, active = row[:5]
        return cls(member_id, name, email, member_type, active == "1")


@dataclass
class Loan:
    """Un emprunt ; returned et fee changent au retour du document."""

    id: str
    member_id: str
    book_id: str
    start: str
    due: str
    returned: str = ""
    fee: float = 0

    @classmethod
    def from_row(cls, row):
        try:
            fee = float(row[6])
        except (ValueError, IndexError):
            fee = 0
        return cls(*row[:6], fee)

    def to_row(self):
        """Champs de la ligne de loans.csv."""
        fields = [self.id, self.member_id, self.book_id, self.start, self.due]
        return [*fields, self.returned, f"{self.fee:.2f}"]


@dataclass(frozen=True)
class OverdueLoan:
    """Un emprunt en retard, pret a etre affiche ou rappele."""

    loan_id: str
    member_name: str
    member_email: str
    title: str
    days_late: int
    fee: float
