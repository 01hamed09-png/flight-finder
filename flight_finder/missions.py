"""
Gestion des "missions" : un voyage à surveiller.
Chaque mission contient destination, période, durée, préférences, etc.
Stocké dans data/missions.json pour être facilement éditable et versionné.
"""
import json
import uuid
from pathlib import Path
from datetime import datetime
from typing import Optional

MISSIONS_FILE = Path(__file__).resolve().parent.parent / "data" / "missions.json"

# Groupes d'aéroports populaires (Bali = DPS, le seul international)
AIRPORT_GROUPS = {
    "PAR": ["CDG", "ORY", "BVA"],
    "NYC": ["JFK", "EWR", "LGA"],
    "LON": ["LHR", "LGW", "STN", "LTN"],
    "TYO": ["NRT", "HND"],
    "MIL": ["MXP", "LIN", "BGY"],
    "ROM": ["FCO", "CIA"],
    "BCN": ["BCN"],
    "MAD": ["MAD"],
    "BER": ["BER"],
    "BKK": ["BKK", "DMK"],
    "DPS": ["DPS"],          # Bali
    "CGK": ["CGK", "HLP"],   # Jakarta (option si Bali via Jakarta)
    "SIN": ["SIN"],          # Singapour (hub fréquent vers Bali)
    "KUL": ["KUL"],          # Kuala Lumpur (hub fréquent vers Bali)
    "DXB": ["DXB"],
    "IST": ["IST", "SAW"],
    "LIS": ["LIS"],
    "RAK": ["RAK"],
    "AGA": ["AGA"],
    "CMN": ["CMN"],
    "SFO": ["SFO", "OAK", "SJC"],
    "LAX": ["LAX", "BUR", "SNA", "LGB"],
}


def expand_airports(code: str) -> list[str]:
    """Si code est un groupe (ex: PAR), renvoie tous les aéroports."""
    code = code.upper()
    return AIRPORT_GROUPS.get(code, [code])


def _ensure_file():
    MISSIONS_FILE.parent.mkdir(parents=True, exist_ok=True)
    if not MISSIONS_FILE.exists():
        MISSIONS_FILE.write_text(json.dumps({"missions": []}, indent=2))


def load_missions() -> list[dict]:
    """Charge toutes les missions depuis le fichier JSON."""
    _ensure_file()
    data = json.loads(MISSIONS_FILE.read_text())
    return data.get("missions", [])


def save_missions(missions: list[dict]):
    """Sauvegarde toutes les missions."""
    _ensure_file()
    MISSIONS_FILE.write_text(json.dumps({"missions": missions}, indent=2,
                                          ensure_ascii=False))


def create_mission(
    name: str,
    origin: str,
    destination: str,
    period_start: str,
    period_end: str,
    duration_days: int,
    duration_flex: int = 0,
    adults: int = 1,
    non_stop: bool = False,
    try_alt_airports: bool = False,
    max_acceptable_price: Optional[float] = None,
    enabled: bool = True,
) -> dict:
    """
    Crée une nouvelle mission.

    Args:
        name: nom lisible (ex: "Bali novembre 2026")
        origin: code IATA ou groupe (ex: "PAR")
        destination: code IATA ou groupe (ex: "DPS")
        period_start: début de période ISO (ex: "2026-11-01")
        period_end: fin de période ISO (ex: "2026-11-30")
        duration_days: durée idéale du séjour
        duration_flex: ±N jours autour de la durée idéale (ex: 2 = teste 12,13,14,15,16)
        adults: nombre de voyageurs
        non_stop: vols directs uniquement
        try_alt_airports: tester les aéroports alternatifs
        max_acceptable_price: prix max au-delà duquel ne pas alerter (None = pas de limite)
        enabled: la mission est-elle active ?
    """
    return {
        "id": str(uuid.uuid4())[:8],
        "name": name,
        "origin": origin.upper(),
        "destination": destination.upper(),
        "period_start": period_start,
        "period_end": period_end,
        "duration_days": duration_days,
        "duration_flex": duration_flex,
        "adults": adults,
        "non_stop": non_stop,
        "try_alt_airports": try_alt_airports,
        "max_acceptable_price": max_acceptable_price,
        "enabled": enabled,
        "target_combinations": [],  # Rempli après un scan découverte
        "last_discovery_at": None,  # Date du dernier scan découverte
        "created_at": datetime.utcnow().isoformat(),
    }


def add_mission(mission: dict):
    missions = load_missions()
    missions.append(mission)
    save_missions(missions)


def update_mission(mission_id: str, updates: dict):
    missions = load_missions()
    for m in missions:
        if m["id"] == mission_id:
            m.update(updates)
            break
    save_missions(missions)


def delete_mission(mission_id: str):
    missions = load_missions()
    missions = [m for m in missions if m["id"] != mission_id]
    save_missions(missions)


def get_mission(mission_id: str) -> Optional[dict]:
    for m in load_missions():
        if m["id"] == mission_id:
            return m
    return None


def get_active_missions() -> list[dict]:
    """Retourne uniquement les missions activées."""
    return [m for m in load_missions() if m.get("enabled", True)]
