"""Regles metier de BiblioTech (voir README.md) : aucune lecture, aucun affichage."""

LOAN_DAYS = {"book": 21, "dvd": 7, "magazine": 3}
DEFAULT_LOAN_DAYS = 21
MAX_LOANS = {"standard": 3, "student": 5, "premium": 8}
DEFAULT_MAX_LOANS = 3
DAILY_FEE = {"book": 0.5, "dvd": 1.0, "magazine": 0.2}
DEFAULT_DAILY_FEE = 0.5
FEE_RATE = {"standard": 1, "student": 0.5, "premium": 0}
DEFAULT_FEE_RATE = 1


def loan_days(kind: str) -> int:
    """Duree d'emprunt en jours."""
    return LOAN_DAYS.get(kind, DEFAULT_LOAN_DAYS)


def loan_limit(member_type: str) -> int:
    """Nombre maximum d'emprunts simultanes."""
    return MAX_LOANS.get(member_type, DEFAULT_MAX_LOANS)


def late_fee(days_late: int, kind: str, member_type: str, price: float) -> float:
    """Penalite de retard, reduite selon le membre et plafonnee au prix."""
    if days_late <= 0:
        return 0.0
    fee = days_late * DAILY_FEE.get(kind, DEFAULT_DAILY_FEE)
    fee = fee * FEE_RATE.get(member_type, DEFAULT_FEE_RATE)
    return round(min(fee, price), 2)
