"""BiblioTech : gestion en ligne de commande d'une bibliotheque municipale.

Commandes et regles metier : voir README.md.
"""

import os
import sys
from collections import Counter
from dataclasses import dataclass
from datetime import date, datetime, timedelta

DATA = os.environ.get("BIBLIOTECH_DATA", "data")
TODAY = None
DEBUG = False

# Regles metier (voir README.md)
LOAN_DAYS = {"book": 21, "dvd": 7, "magazine": 3}
DEFAULT_LOAN_DAYS = 21
MAX_LOANS = {"standard": 3, "student": 5, "premium": 8}
DEFAULT_MAX_LOANS = 3
DAILY_FEE = {"book": 0.5, "dvd": 1.0, "magazine": 0.2}
DEFAULT_DAILY_FEE = 0.5
FEE_RATE = {"standard": 1, "student": 0.5, "premium": 0}
DEFAULT_FEE_RATE = 1
TOP_BOOKS_COUNT = 3

DATE_FORMAT = "%Y-%m-%d"

EXIT_OK = 0
EXIT_USAGE = 1
EXIT_REFUSED = 2

EXPORT_COLUMNS = [
    "loan_id",
    "member",
    "title",
    "start",
    "due",
    "returned",
    "days_late",
    "fee",
]


@dataclass(frozen=True)
class OverdueLoan:
    """Un emprunt en retard, pret a etre affiche ou rappele."""

    loan_id: str
    member_name: str
    member_email: str
    title: str
    days_late: int
    fee: float


def read_csv_rows(filename):
    """Lignes non vides d'un fichier de DATA, sans l'en-tete, decoupees."""
    with open(os.path.join(DATA, filename), encoding="utf-8") as f:
        lines = f.readlines()
    return [line.strip().split(";") for line in lines[1:] if line.strip()]


def parse_book(row):
    return {
        "id": row[0],
        "title": row[1],
        "author": row[2],
        "kind": row[3],
        "price": float(row[4]),
        "copies": int(row[5]),
    }


def parse_member(row):
    return {
        "id": row[0],
        "name": row[1],
        "email": row[2],
        "type": row[3],
        "active": row[4] == "1",
    }


def parse_loan(row):
    try:
        fee = float(row[6])
    except (ValueError, IndexError):
        fee = 0
    return {
        "id": row[0],
        "member": row[1],
        "book": row[2],
        "start": row[3],
        "due": row[4],
        "returned": row[5],
        "fee": fee,
    }


def find_by_id(items, item_id):
    """Premier element portant cet identifiant, ou None."""
    return next((item for item in items if item["id"] == item_id), None)


class Library:
    def __init__(self):
        self.books = []
        self.members = []
        self.loans = []
        self.load()

    def load(self):
        """Charge les documents, les membres et les emprunts."""
        self.books = [parse_book(row) for row in read_csv_rows("books.csv")]
        self.members = [parse_member(row) for row in read_csv_rows("members.csv")]
        self.loans = [parse_loan(row) for row in read_csv_rows("loans.csv")]
        if DEBUG:
            print("chargement ok", len(self.books), len(self.members), len(self.loans))

    def save(self):
        """Reecrit le fichier des emprunts."""
        with open(os.path.join(DATA, "loans.csv"), "w", encoding="utf-8") as f:
            f.write("id;member_id;book_id;start;due;returned;fee\n")
            for x in self.loans:
                fields = [x["id"], x["member"], x["book"], x["start"], x["due"]]
                f.write(";".join([*fields, x["returned"], f"{x['fee']:.2f}"]) + "\n")

    def find_book(self, book_id):
        return find_by_id(self.books, book_id)

    def find_member(self, member_id):
        return find_by_id(self.members, member_id)

    def find_loan(self, loan_id):
        return find_by_id(self.loans, loan_id)

    def open_loans(self):
        """Emprunts pas encore rendus."""
        return [loan for loan in self.loans if not is_returned(loan)]

    def overdue_loans(self):
        """Emprunts en retard, du plus ancien au plus recent."""
        late_loans = [loan for loan in self.open_loans() if is_overdue(loan)]
        return sorted(late_loans, key=lambda loan: (loan["due"], loan["id"]))

    def loan_fee(self, loan, end):
        """Jours de retard et penalite d'un emprunt a la date end."""
        days = days_late(loan, end)
        book = self.find_book(loan["book"])
        member = self.find_member(loan["member"])
        return days, late_fee(days, book["kind"], member["type"], book["price"])

    def active_loan_count(self, member_id):
        return sum(loan["member"] == member_id for loan in self.open_loans())

    def available_copies(self, book_id):
        borrowed = sum(loan["book"] == book_id for loan in self.open_loans())
        return self.find_book(book_id)["copies"] - borrowed

    def has_overdue_loan(self, member_id):
        return any(loan["member"] == member_id for loan in self.overdue_loans())

    def is_borrowing(self, member_id, book_id):
        return any(
            loan["member"] == member_id and loan["book"] == book_id
            for loan in self.open_loans()
        )

    def next_loan_id(self):
        last_number = max((int(loan["id"][1:]) for loan in self.loans), default=0)
        return f"L{last_number + 1:03d}"

    def refusal_reason(self, member, book):
        """Motif de refus, ou None. L'ordre des regles fixe le message affiche."""
        if not member["active"]:
            return "membre inactif"
        if self.has_overdue_loan(member["id"]):
            return "emprunts en retard"
        limit = MAX_LOANS.get(member["type"], DEFAULT_MAX_LOANS)
        if self.active_loan_count(member["id"]) >= limit:
            return f"limite d'emprunts atteinte ({limit})"
        if self.is_borrowing(member["id"], book["id"]):
            return "deja emprunte par ce membre"
        if self.available_copies(book["id"]) <= 0:
            return "plus d'exemplaire disponible"
        return None

    def create_loan(self, member, book):
        """Cree l'emprunt, l'enregistre et le renvoie."""
        start = get_today()
        days = LOAN_DAYS.get(book["kind"], DEFAULT_LOAN_DAYS)
        loan = {
            "id": self.next_loan_id(),
            "member": member["id"],
            "book": book["id"],
            "start": str(start),
            "due": str(start + timedelta(days=days)),
            "returned": "",
            "fee": 0,
        }
        self.loans.append(loan)
        self.save()
        return loan

    def borrow(self, member_id, book_id):
        """Emprunte un document. Renvoie True si l'emprunt est accepte."""
        member = self.find_member(member_id)
        if member is None:
            print("Erreur : membre inconnu")
            return False
        book = self.find_book(book_id)
        if book is None:
            print("Erreur : livre inconnu")
            return False
        reason = self.refusal_reason(member, book)
        if reason is not None:
            print(f"Refus : {reason}")
            return False
        loan = self.create_loan(member, book)
        print(
            f"Emprunt {loan['id']} enregistre : {book['title']} pour "
            f"{member['name']}, retour avant le {loan['due']}"
        )
        return True

    def return_loan(self, loan_id):
        """Enregistre le retour d'un emprunt et sa penalite eventuelle."""
        loan = self.find_loan(loan_id)
        if loan is None:
            print("Erreur : emprunt inconnu")
            return
        if is_returned(loan):
            print("Erreur : emprunt deja rendu")
            return
        today = get_today()
        days, fee = self.loan_fee(loan, today)
        loan["returned"] = str(today)
        loan["fee"] = fee
        self.save()
        title = self.find_book(loan["book"])["title"]
        print(
            f"Retour enregistre : {title}. Retard : {days} jour(s). "
            f"Penalite : {fee:.2f} EUR"
        )

    def find_overdue_loans(self):
        """Retards prets a etre affiches ou rappeles, sans rien afficher."""
        return [self.describe_overdue(loan) for loan in self.overdue_loans()]

    def describe_overdue(self, loan):
        days, fee = self.loan_fee(loan, get_today())
        member = self.find_member(loan["member"])
        return OverdueLoan(
            loan_id=loan["id"],
            member_name=member["name"],
            member_email=member["email"],
            title=self.find_book(loan["book"])["title"],
            days_late=days,
            fee=fee,
        )

    def overdue(self):
        """Affiche les retards et envoie un rappel a chaque emprunteur."""
        print_overdue_loans(self.find_overdue_loans())

    def report(self):
        """Affiche le rapport d'activite."""
        print("=== RAPPORT BIBLIOTECH ===")
        print(f"Date : {get_today()}")
        self.print_collection_summary()
        self.print_loan_summary()
        self.print_loans_by_kind()
        self.print_top_books()

    def print_collection_summary(self):
        copies = sum(book["copies"] for book in self.books)
        active = sum(member["active"] for member in self.members)
        print(f"Titres : {len(self.books)} ({copies} exemplaires)")
        print(f"Membres : {len(self.members)} dont {active} actifs")

    def print_loan_summary(self):
        late_loans = self.overdue_loans()
        collected = sum(loan["fee"] for loan in self.loans if is_returned(loan))
        pending = sum(self.loan_fee(loan, get_today())[1] for loan in late_loans)
        print(
            f"Emprunts : {len(self.loans)} au total, {len(self.open_loans())} "
            f"en cours, {len(late_loans)} en retard"
        )
        print(f"Penalites encaissees : {collected:.2f} EUR")
        print(f"Penalites en attente : {pending:.2f} EUR")

    def print_loans_by_kind(self):
        counts = Counter(self.find_book(loan["book"])["kind"] for loan in self.loans)
        for kind in sorted(counts):
            print(f"  - {kind} : {counts[kind]} emprunt(s)")

    def print_top_books(self):
        counts = Counter(loan["book"] for loan in self.loans)
        titles = [(self.find_book(key)["title"], n) for key, n in counts.items()]
        ranking = sorted(titles, key=lambda item: (-item[1], item[0]))
        print(f"Top {TOP_BOOKS_COUNT} :")
        for rank, (title, count) in enumerate(ranking[:TOP_BOOKS_COUNT], start=1):
            print(f"  {rank}. {title} ({count})")

    def export(self, filename, sep=";"):
        """Exporte tous les emprunts, avec leur retard et leur penalite."""
        with open(filename, "w", encoding="utf-8") as f:
            f.write(sep.join(EXPORT_COLUMNS) + "\n")
            for loan in self.loans:
                end = parse_date(loan["returned"]) if is_returned(loan) else get_today()
                days, fee = self.loan_fee(loan, end)
                fields = [
                    loan["id"],
                    self.find_member(loan["member"])["name"],
                    self.find_book(loan["book"])["title"],
                    loan["start"],
                    loan["due"],
                    loan["returned"],
                    str(days),
                    f"{fee:.2f}",
                ]
                f.write(sep.join(fields) + "\n")
        print(f"Export termine : {len(self.loans)} lignes dans {filename}")


def parse_date(text: str) -> date:
    """Convertit un texte AAAA-MM-JJ en date ; ValueError s'il est invalide."""
    return datetime.strptime(text, DATE_FORMAT).date()


def is_returned(loan):
    return loan["returned"] != ""


def is_overdue(loan):
    return not is_returned(loan) and parse_date(loan["due"]) < get_today()


def days_late(loan, end):
    """Jours de retard a la date end (0 si l'emprunt n'est pas en retard)."""
    return max((end - parse_date(loan["due"])).days, 0)


def print_overdue_loans(late_loans):
    """Affiche les retards, envoie les rappels et donne le total."""
    if not late_loans:
        print("Aucun retard.")
        return
    for item in late_loans:
        print(
            f"{item.loan_id} | {item.member_name} | {item.title} | "
            f"{item.days_late} jour(s) | {item.fee:.2f} EUR"
        )
        send_reminder(item)
    total = sum(item.fee for item in late_loans)
    print(f"Total des penalites en cours : {total:.2f} EUR")


def send_reminder(item):
    """Envoi (simule) d'un e-mail de rappel."""
    print(
        f"EMAIL -> {item.member_email} : Rappel, vous devez rendre "
        f"'{item.title}' (retard {item.days_late} jours)"
    )


def late_fee(days_late: int, kind: str, member_type: str, price: float) -> float:
    """Penalite de retard, reduite selon le membre et plafonnee au prix."""
    if days_late <= 0:
        return 0.0
    fee = days_late * DAILY_FEE.get(kind, DEFAULT_DAILY_FEE)
    fee = fee * FEE_RATE.get(member_type, DEFAULT_FEE_RATE)
    return round(min(fee, price), 2)


def get_today():
    """Date du jour, ou date simulee avec --today."""
    return date.today() if TODAY is None else TODAY


def cmd_list(lib):
    for book in lib.books:
        available = lib.available_copies(book["id"])
        print(
            f"{book['id']} | {book['title']} | {book['author']} | {book['kind']} | "
            f"{available}/{book['copies']} disponible(s)"
        )


def cmd_members(lib):
    for member in lib.members:
        status = "actif" if member["active"] else "inactif"
        count = lib.active_loan_count(member["id"])
        print(
            f"{member['id']} | {member['name']} | {member['type']} | {status} | "
            f"{count} emprunt(s) en cours"
        )


# commande -> (fonction, arguments attendus apres le nom de la commande)
COMMANDS = {
    "list": (cmd_list, []),
    "members": (cmd_members, []),
    "borrow": (Library.borrow, ["<id_membre>", "<id_document>"]),
    "return": (Library.return_loan, ["<id_emprunt>"]),
    "overdue": (Library.overdue, []),
    "report": (Library.report, []),
    "export": (Library.export, ["<fichier.csv>"]),
}


def process(args):
    """Execute une commande et renvoie le code de sortie."""
    lib = Library()
    if not args:
        print(
            "Usage : python bibliotech.py <commande> [arguments] [--today AAAA-MM-JJ]"
        )
        print("Commandes : " + ", ".join(COMMANDS))
        return EXIT_USAGE
    name, params = args[0], args[1:]
    if name not in COMMANDS:
        print(f"Commande inconnue : {name}")
        return EXIT_USAGE
    command, expected = COMMANDS[name]
    if len(params) < len(expected):
        print(f"Usage : {name} {' '.join(expected)}")
        return EXIT_USAGE
    accepted = command(lib, *params[: len(expected)])
    return EXIT_REFUSED if accepted is False else EXIT_OK


def main(argv):
    """Lit les options --today et --debug, puis execute la commande."""
    global TODAY, DEBUG
    args = list(argv)
    if "--today" in args:
        i = args.index("--today")
        TODAY = parse_date(args[i + 1])
        del args[i : i + 2]
    if "--debug" in args:
        DEBUG = True
        args.remove("--debug")
    return process(args)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
