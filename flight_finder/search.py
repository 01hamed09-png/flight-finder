"""
Logique de recherche pour une mission, avec 2 modes :

1. Mode DÉCOUVERTE (scan exhaustif) : teste toutes les combinaisons pour
   identifier les meilleures fenêtres de dates. À utiliser 1-2× au début
   ou 1× par semaine.

2. Mode SURVEILLANCE (scan ciblé) : surveille uniquement les meilleures
   fenêtres déjà identifiées. Utilisé par le robot 4×/jour pour détecter
   les baisses de prix.
"""
from datetime import date, datetime, timedelta
from typing import Optional
from concurrent.futures import ThreadPoolExecutor, as_completed
from itertools import product
import logging

from .apify_client import ApifyFlightClient
from .missions import expand_airports

logger = logging.getLogger(__name__)


def daterange(start: date, end: date, step: int = 1):
    d = start
    while d <= end:
        yield d
        d += timedelta(days=step)


def _parse_date(s: str) -> date:
    return datetime.strptime(s, "%Y-%m-%d").date()


def search_one_combo(
    client: ApifyFlightClient,
    origin: str,
    destination: str,
    dep_date: date,
    ret_date: date,
    adults: int,
    children: int = 0,
    max_results: int = 50,
) -> Optional[dict]:
    """
    Recherche pour une combinaison précise (origine, destination, dates).
    Apify retourne plusieurs offres ; on garde la moins chère.
    """
    try:
        offers = client.search_flights(
            origin=origin,
            destination=destination,
            departure_date=dep_date.isoformat(),
            return_date=ret_date.isoformat(),
            adults=adults,
            children=children,
            max_results=max_results,
        )
    except ValueError as e:
        raise
    except Exception as e:
        logger.warning(f"Erreur recherche {origin}->{destination} {dep_date}: {e}")
        return None

    valid = [o for o in offers if o.get("price") is not None]
    if not valid:
        return None

    best = min(valid, key=lambda o: o["price"])
    return {
        "origin": origin,
        "destination": destination,
        "departure_date": dep_date.isoformat(),
        "return_date": ret_date.isoformat(),
        "duration": (ret_date - dep_date).days,
        "price": best["price"],
        "currency": best.get("currency", "EUR"),
        "outbound": best.get("outbound"),
        "inbound": best.get("inbound"),
        "url": best.get("url"),
        "label": best.get("label"),
        "all_offers_count": len(valid),
    }


def _build_all_combinations(mission: dict) -> list[tuple]:
    """
    Construit TOUTES les combinaisons possibles : chaque jour × chaque durée
    × chaque paire d'aéroports. Pas d'échantillonnage.

    Respecte les paramètres de la mission :
    - Si duration_flex = 0 : teste UNIQUEMENT la durée idéale (économique)
    - Si duration_flex > 0 : teste duration ± flex jours
    - Si try_alt_airports = False : un seul aéroport (le principal du groupe)
    - Si try_alt_airports = True : tous les aéroports du groupe
    """
    period_start = _parse_date(mission["period_start"])
    period_end = _parse_date(mission["period_end"])
    duration = mission["duration_days"]
    flex = mission.get("duration_flex", 0)

    # Durées : si flex=0, juste la durée idéale (le moins cher)
    if flex == 0:
        durations = [duration]
    else:
        durations = list(range(max(1, duration - flex), duration + flex + 1))

    # Aéroports : si try_alt désactivé, on prend juste le code tel quel
    # (sans expansion). Pour PAR : ça donnera ["PAR"] qui ne marche pas en API,
    # donc on prend le PREMIER aéroport du groupe (le principal).
    if mission.get("try_alt_airports"):
        origins = expand_airports(mission["origin"])
        destinations = expand_airports(mission["destination"])
    else:
        # Aéroport principal seulement
        origin_list = expand_airports(mission["origin"])
        dest_list = expand_airports(mission["destination"])
        origins = [origin_list[0]]
        destinations = [dest_list[0]]

    tasks = []
    for dep in daterange(period_start, period_end, step=1):  # JOUR PAR JOUR
        for dur in durations:
            ret = dep + timedelta(days=dur)
            for o, d in product(origins, destinations):
                tasks.append((o, d, dep, ret))

    return tasks


def discovery_scan(
    client: ApifyFlightClient,
    mission: dict,
    max_workers: int = 4,
    max_results_per_combo: int = 50,
    max_combinations: int = 500,
    progress_callback=None,
) -> list[dict]:
    """
    Mode DÉCOUVERTE : scan exhaustif pour identifier les meilleures fenêtres.
    Coûteux en crédit Apify mais trouve les VRAIS meilleurs prix.

    Args:
        max_results_per_combo: 50 par défaut (on veut être exhaustif)
        max_combinations: hard limit de sécurité (500 = ~$5 à $10 selon la chance)
        progress_callback: fonction(current, total) optionnelle pour la progression

    Returns:
        Liste de TOUTES les offres trouvées triées par prix.
    """
    tasks = _build_all_combinations(mission)
    total_tasks = len(tasks)

    if total_tasks > max_combinations:
        logger.warning(f"Mission {mission['name']}: {total_tasks} combinaisons, "
                       f"on coupe à {max_combinations}")
        tasks = tasks[:max_combinations]
        total_tasks = max_combinations

    logger.info(f"🔍 SCAN DÉCOUVERTE — {mission['name']}: {total_tasks} combinaisons à tester "
                f"(estimé : ~{total_tasks * max_results_per_combo} résultats Apify)")

    results = []
    completed = 0
    fatal_error = None

    with ThreadPoolExecutor(max_workers=max_workers) as ex:
        futures = [
            ex.submit(
                search_one_combo, client, o, d, dep, ret,
                mission.get("adults", 1),
                mission.get("children", 0),
                max_results_per_combo,
            )
            for (o, d, dep, ret) in tasks
        ]
        for fut in as_completed(futures):
            completed += 1
            if progress_callback:
                progress_callback(completed, total_tasks)
            try:
                res = fut.result()
                if res:
                    results.append(res)
            except ValueError as e:
                fatal_error = e
                break

    if fatal_error:
        raise fatal_error

    results.sort(key=lambda r: r["price"])
    logger.info(f"✅ Scan découverte: {len(results)} offres valides récupérées")
    return results


def surveillance_scan(
    client: ApifyFlightClient,
    mission: dict,
    target_combinations: list[dict],
    max_workers: int = 4,
    max_results_per_combo: int = 30,
    progress_callback=None,
) -> list[dict]:
    """
    Mode SURVEILLANCE : ne teste QUE les combinaisons identifiées comme
    intéressantes. Beaucoup moins de combinaisons = beaucoup moins coûteux.

    Args:
        target_combinations: liste de dicts avec origin, destination,
            departure_date, return_date (ce qu'on veut surveiller)

    Returns:
        Liste des offres pour les combinaisons surveillées, triées par prix.
    """
    if not target_combinations:
        logger.warning("Aucune combinaison cible pour la surveillance")
        return []

    logger.info(f"🎯 SCAN SURVEILLANCE — {mission['name']}: "
                f"{len(target_combinations)} combinaisons cibles")

    adults = mission.get("adults", 1)
    children = mission.get("children", 0)

    results = []
    completed = 0
    fatal_error = None

    with ThreadPoolExecutor(max_workers=max_workers) as ex:
        futures = []
        for combo in target_combinations:
            dep = _parse_date(combo["departure_date"])
            ret = _parse_date(combo["return_date"])
            futures.append(ex.submit(
                search_one_combo, client,
                combo["origin"], combo["destination"], dep, ret,
                adults, children, max_results_per_combo,
            ))

        for fut in as_completed(futures):
            completed += 1
            if progress_callback:
                progress_callback(completed, len(target_combinations))
            try:
                res = fut.result()
                if res:
                    results.append(res)
            except ValueError as e:
                fatal_error = e
                break

    if fatal_error:
        raise fatal_error

    results.sort(key=lambda r: r["price"])
    return results


def extract_top_combinations(results: list[dict], top_n: int = 10) -> list[dict]:
    """
    À partir d'un scan découverte, extrait les N meilleures combinaisons
    à mettre sous surveillance. On garde des combinaisons diverses (pas
    juste 10 fois la même date à 1 euro près).
    """
    if not results:
        return []

    # On dé-duplique par (origin, destination, departure_date, return_date)
    seen = set()
    unique = []
    for r in results:
        key = (r["origin"], r["destination"], r["departure_date"], r["return_date"])
        if key not in seen:
            seen.add(key)
            unique.append(r)
        if len(unique) >= top_n:
            break

    return [
        {
            "origin": r["origin"],
            "destination": r["destination"],
            "departure_date": r["departure_date"],
            "return_date": r["return_date"],
            "discovered_price": r["price"],
        }
        for r in unique
    ]


# --- Compatibilité ascendante : on garde scan_mission qui fait du discovery
def scan_mission(
    client: ApifyFlightClient,
    mission: dict,
    max_workers: int = 4,
    max_combinations: int = 200,
    max_results_per_combo: int = 30,
    smart_sampling: bool = False,  # Désactivé par défaut maintenant
) -> list[dict]:
    """
    Alias historique vers discovery_scan (pour compatibilité).
    Note : smart_sampling est désormais ignoré (toujours False).
    """
    return discovery_scan(
        client, mission,
        max_workers=max_workers,
        max_results_per_combo=max_results_per_combo,
        max_combinations=max_combinations,
    )
