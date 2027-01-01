# BiblioTech v1.3
# gestion de la bibliotheque municipale
# auteur : stagiaire 2019, modifie par plusieurs personnes depuis

import os
import sys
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
        return days, late_fee(days, book, member)

    def active_loan_count(self, member_id):
        return sum(loan["member"] == member_id for loan in self.open_loans())

    def available_copies(self, book_id):
        borrowed = sum(loan["book"] == book_id for loan in self.open_loans())
        return self.find_book(book_id)["copies"] - borrowed

    # emprunter un document
    def borrow(self, mid, bid):
        mb = self.find_member(mid)
        if mb is not None:
            bk = self.find_book(bid)
            if bk is not None:
                if mb["active"]:
                    # verif retards
                    late = False
                    for x in self.loans:
                        if x["member"] == mid and x["returned"] == "":
                            if datetime.strptime(x["due"], "%Y-%m-%d").date() < get_today():
                                late = True
                    if not late:
                        # verif nombre max
                        mx = MAX_LOANS.get(mb["type"], DEFAULT_MAX_LOANS)
                        if self.active_loan_count(mid) < mx:
                            deja = False
                            for x in self.loans:
                                if x["member"] == mid and x["book"] == bid and x["returned"] == "":
                                    deja = True
                            if not deja:
                                if self.available_copies(bid) > 0:
                                    # duree selon le type
                                    d = LOAN_DAYS.get(bk["kind"], DEFAULT_LOAN_DAYS)
                                    t = get_today()
                                    due = t + timedelta(days=d)
                                    mx2 = 0
                                    for x in self.loans:
                                        if int(x["id"][1:]) > mx2:
                                            mx2 = int(x["id"][1:])
                                    new_id = "L" + str(mx2 + 1).zfill(3)
                                    self.loans.append({"id": new_id, "member": mid, "book": bid, "start": str(t), "due": str(due), "returned": "", "fee": 0})
                                    self.save()
                                    print("Emprunt " + new_id + " enregistre : " + bk["title"] + " pour " + mb["name"] + ", retour avant le " + str(due))
                                    return True
                                else:
                                    print("Refus : plus d'exemplaire disponible")
                                    return False
                            else:
                                print("Refus : deja emprunte par ce membre")
                                return False
                        else:
                            print("Refus : limite d'emprunts atteinte (" + str(mx) + ")")
                            return False
                    else:
                        print("Refus : emprunts en retard")
                        return False
                else:
                    print("Refus : membre inactif")
                    return False
            else:
                print("Erreur : livre inconnu")
                return False
        else:
            print("Erreur : membre inconnu")
            return False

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

    def overdue(self):
        """Affiche les retards et envoie un rappel a chaque emprunteur."""
        late_loans = self.overdue_loans()
        if not late_loans:
            print("Aucun retard.")
            return
        total = 0
        for loan in late_loans:
            days, fee = self.loan_fee(loan, get_today())
            total += fee
            member = self.find_member(loan["member"])
            title = self.find_book(loan["book"])["title"]
            print(
                f"{loan['id']} | {member['name']} | {title} | "
                f"{days} jour(s) | {fee:.2f} EUR"
            )
            send_reminder(member, title, days)
        print(f"Total des penalites en cours : {total:.2f} EUR")

    def report(self):
        data2 = {}
        print("=== RAPPORT BIBLIOTECH ===")
        print("Date : " + str(get_today()))
        c = 0
        for x in self.books:
            c = c + x["copies"]
        print("Titres : " + str(len(self.books)) + " (" + str(c) + " exemplaires)")
        a = 0
        for x in self.members:
            if x["active"]:
                a = a + 1
        print("Membres : " + str(len(self.members)) + " dont " + str(a) + " actifs")
        en_cours = 0
        en_retard = 0
        encaisse = 0
        a_payer = 0
        for x in self.loans:
            if x["returned"] == "":
                en_cours = en_cours + 1
                due = datetime.strptime(x["due"], "%Y-%m-%d").date()
                if due < get_today():
                    en_retard = en_retard + 1
                    bk = self.find_book(x["book"])
                    mb = self.find_member(x["member"])
                    j = (get_today() - due).days
                    a_payer = a_payer + late_fee(j, bk, mb)
            else:
                encaisse = encaisse + x["fee"]
            if x["book"] in data2:
                data2[x["book"]] = data2[x["book"]] + 1
            else:
                data2[x["book"]] = 1
        print("Emprunts : " + str(len(self.loans)) + " au total, " + str(en_cours) + " en cours, " + str(en_retard) + " en retard")
        print("Penalites encaissees : " + "%.2f" % encaisse + " EUR")
        print("Penalites en attente : " + "%.2f" % a_payer + " EUR")
        # par type
        k = {}
        for x in self.loans:
            bk = self.find_book(x["book"])
            if bk["kind"] in k:
                k[bk["kind"]] += 1
            else:
                k[bk["kind"]] = 1
        for kk in sorted(k.keys()):
            print("  - " + kk + " : " + str(k[kk]) + " emprunt(s)")
        # top 3
        lst = []
        for key in data2:
            lst.append((-data2[key], self.find_book(key)["title"]))
        lst.sort()
        print("Top " + str(TOP_BOOKS_COUNT) + " :")
        i = 0
        for x in lst:
            if i < TOP_BOOKS_COUNT:
                print("  " + str(i + 1) + ". " + x[1] + " (" + str(-x[0]) + ")")
            i = i + 1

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

def parse_date(text):
    return datetime.strptime(text, DATE_FORMAT).date()


def is_returned(loan):
    return loan["returned"] != ""


def is_overdue(loan):
    return not is_returned(loan) and parse_date(loan["due"]) < get_today()


def days_late(loan, end):
    """Jours de retard a la date end (0 si l'emprunt n'est pas en retard)."""
    return max((end - parse_date(loan["due"])).days, 0)


def send_reminder(member, title, days):
    """Envoi (simule) d'un e-mail de rappel."""
    print(
        f"EMAIL -> {member['email']} : Rappel, vous devez rendre "
        f"'{title}' (retard {days} jours)"
    )


def late_fee(days, book, member):
    """Penalite de retard : reduite selon le membre, plafonnee au prix."""
    if days <= 0:
        return 0
    fee = days * DAILY_FEE.get(book["kind"], DEFAULT_DAILY_FEE)
    fee = fee * FEE_RATE.get(member["type"], DEFAULT_FEE_RATE)
    return round(min(fee, book["price"]), 2)


def get_today():
    global TODAY
    if TODAY is None:
        return date.today()
    return TODAY


def process(args):
    global TODAY
    lib = Library()
    if len(args) == 0:
        print("Usage : python bibliotech.py <commande> [arguments] [--today AAAA-MM-JJ]")
        print("Commandes : list, members, borrow, return, overdue, report, export")
        return 1
    cmd = args[0]
    if cmd == "list":
        for x in lib.books:
            n = lib.available_copies(x["id"])
            print(x["id"] + " | " + x["title"] + " | " + x["author"] + " | " + x["kind"] + " | " + str(n) + "/" + str(x["copies"]) + " disponible(s)")
    elif cmd == "members":
        for x in lib.members:
            if x["active"]:
                s = "actif"
            else:
                s = "inactif"
            print(x["id"] + " | " + x["name"] + " | " + x["type"] + " | " + s + " | " + str(lib.active_loan_count(x["id"])) + " emprunt(s) en cours")
    elif cmd == "borrow":
        if len(args) < 3:
            print("Usage : borrow <id_membre> <id_document>")
            return 1
        r = lib.borrow(args[1], args[2])
        if not r:
            return 2
    elif cmd == "return":
        if len(args) < 2:
            print("Usage : return <id_emprunt>")
            return 1
        lib.return_loan(args[1])
    elif cmd == "overdue":
        lib.overdue()
    elif cmd == "report":
        lib.report()
    elif cmd == "export":
        if len(args) < 2:
            print("Usage : export <fichier.csv>")
            return 1
        lib.export(args[1], ";")
    else:
        print("Commande inconnue : " + cmd)
        return 1
    return 0


if __name__ == "__main__":
    a = sys.argv[1:]
    if "--today" in a:
        i = a.index("--today")
        TODAY = datetime.strptime(a[i + 1], "%Y-%m-%d").date()
        a = a[:i] + a[i + 2:]
    if "--debug" in a:
        DEBUG = True
        a.remove("--debug")
    sys.exit(process(a))
