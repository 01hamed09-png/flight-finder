"""
Génération de liens vers les principaux comparateurs de vols.

Le robot trouve un bon prix sur Google Flights, mais au moment d'acheter,
on vérifie sur Kayak, Skyscanner, Kiwi, Opodo pour voir si l'un d'eux
propose le même vol moins cher (ce qui arrive souvent).
"""
from datetime import datetime
from urllib.parse import urlencode


def _format_date_short(iso_date: str, fmt: str) -> str:
    """Convertit '2026-11-05' au format demandé par chaque site."""
    d = datetime.strptime(iso_date, "%Y-%m-%d")
    return d.strftime(fmt)


def kayak_url(origin: str, destination: str, dep_date: str,
              ret_date: str, adults: int = 1) -> str:
    """
    URL Kayak. Format : /flights/CDG-DPS/2026-11-05/2026-11-19/2adults
    """
    return (f"https://www.kayak.fr/flights/"
            f"{origin}-{destination}/{dep_date}/{ret_date}/{adults}adults")


def skyscanner_url(origin: str, destination: str, dep_date: str,
                    ret_date: str, adults: int = 1) -> str:
    """
    URL Skyscanner. Format date : YYMMDD.
    """
    dep_short = _format_date_short(dep_date, "%y%m%d")
    ret_short = _format_date_short(ret_date, "%y%m%d")
    return (f"https://www.skyscanner.fr/transport/vols/"
            f"{origin.lower()}/{destination.lower()}/{dep_short}/{ret_short}/"
            f"?adultsv2={adults}&cabinclass=economy")


def kiwi_url(origin: str, destination: str, dep_date: str,
             ret_date: str, adults: int = 1) -> str:
    """
    URL Kiwi.com. Format date : DD-MM-YYYY.
    """
    dep_kiwi = _format_date_short(dep_date, "%d-%m-%Y")
    ret_kiwi = _format_date_short(ret_date, "%d-%m-%Y")
    return (f"https://www.kiwi.com/fr/search/results/"
            f"{origin.lower()}/{destination.lower()}/{dep_kiwi}/{ret_kiwi}"
            f"?adults={adults}")


def opodo_url(origin: str, destination: str, dep_date: str,
              ret_date: str, adults: int = 1) -> str:
    """
    URL Opodo. Construit une URL de recherche basique qui pré-remplit les champs.
    """
    params = {
        "departureDate": dep_date,
        "returnDate": ret_date,
        "departureLocation": origin,
        "arrivalLocation": destination,
        "adults": adults,
    }
    return f"https://www.opodo.fr/vols/?{urlencode(params)}"


def google_flights_url(origin: str, destination: str, dep_date: str,
                         ret_date: str) -> str:
    """URL Google Flights de fallback (si l'URL fournie par Apify est manquante)."""
    return (f"https://www.google.com/travel/flights?q=flights+from+"
            f"{origin}+to+{destination}+on+{dep_date}+through+{ret_date}")


def get_all_comparator_links(origin: str, destination: str,
                                dep_date: str, ret_date: str,
                                adults: int = 1) -> list[dict]:
    """
    Retourne la liste de tous les liens vers les comparateurs principaux.

    Returns:
        Liste de dicts {name, url, emoji}
    """
    return [
        {"name": "Kayak", "emoji": "🦘",
         "url": kayak_url(origin, destination, dep_date, ret_date, adults)},
        {"name": "Skyscanner", "emoji": "🔭",
         "url": skyscanner_url(origin, destination, dep_date, ret_date, adults)},
        {"name": "Kiwi.com", "emoji": "🥝",
         "url": kiwi_url(origin, destination, dep_date, ret_date, adults)},
        {"name": "Opodo", "emoji": "🌍",
         "url": opodo_url(origin, destination, dep_date, ret_date, adults)},
    ]
