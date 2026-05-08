"""
Stockage de l'historique des prix observés.
Format JSON pour être facilement versionné dans le repo Git
(important pour que GitHub Actions puisse persister les données).
"""
import json
import time
from pathlib import Path
from typing import Optional

HISTORY_FILE = Path(__file__).resolve().parent.parent / "data" / "price_history.json"


def _ensure_file():
    HISTORY_FILE.parent.mkdir(parents=True, exist_ok=True)
    if not HISTORY_FILE.exists():
        HISTORY_FILE.write_text(
            json.dumps({"observations": []}, indent=2),
            encoding="utf-8"
        )


def _load() -> dict:
    _ensure_file()
    return json.loads(HISTORY_FILE.read_text(encoding="utf-8"))


def _save(data: dict):
    HISTORY_FILE.write_text(
        json.dumps(data, indent=2, ensure_ascii=False),
        encoding="utf-8"
    )


def record_observation(
    mission_id: str,
    origin: str,
    destination: str,
    departure_date: str,
    return_date: Optional[str],
    price: float,
    currency: str = "EUR",
    duration: Optional[int] = None,
):
    """Enregistre un prix observé."""
    data = _load()
    data["observations"].append({
        "mission_id": mission_id,
        "origin": origin,
        "destination": destination,
        "departure_date": departure_date,
        "return_date": return_date,
        "duration": duration,
        "price": price,
        "currency": currency,
        "timestamp": int(time.time()),
    })
    _save(data)


def record_batch(observations: list[dict]):
    """Enregistre plusieurs observations d'un coup (plus rapide)."""
    data = _load()
    now = int(time.time())
    for obs in observations:
        obs["timestamp"] = now
        data["observations"].append(obs)
    _save(data)


def get_history(
    mission_id: Optional[str] = None,
    origin: Optional[str] = None,
    destination: Optional[str] = None,
    departure_date: Optional[str] = None,
    return_date: Optional[str] = None,
    days_back: Optional[int] = None,
) -> list[dict]:
    """Retourne l'historique filtré."""
    data = _load()
    obs = data["observations"]

    if mission_id:
        obs = [o for o in obs if o.get("mission_id") == mission_id]
    if origin:
        obs = [o for o in obs if o.get("origin") == origin]
    if destination:
        obs = [o for o in obs if o.get("destination") == destination]
    if departure_date:
        obs = [o for o in obs if o.get("departure_date") == departure_date]
    if return_date is not None:
        obs = [o for o in obs if o.get("return_date") == return_date]
    if days_back:
        cutoff = int(time.time()) - days_back * 86400
        obs = [o for o in obs if o.get("timestamp", 0) >= cutoff]

    return sorted(obs, key=lambda o: o.get("timestamp", 0))


def get_best_recent_price(mission_id: str, days_back: int = 30) -> Optional[dict]:
    """Retourne la meilleure offre récente pour une mission."""
    obs = get_history(mission_id=mission_id, days_back=days_back)
    if not obs:
        return None
    return min(obs, key=lambda o: o["price"])


def get_alerts_log_path() -> Path:
    """Chemin du log d'alertes envoyées (pour ne pas spammer)."""
    return HISTORY_FILE.parent / "alerts_log.json"


def has_alerted_recently(mission_id: str, alert_type: str, hours: int = 6) -> bool:
    """Vérifie si une alerte du même type a été envoyée récemment (anti-spam)."""
    log_path = get_alerts_log_path()
    if not log_path.exists():
        return False
    log = json.loads(log_path.read_text(encoding="utf-8"))
    cutoff = time.time() - hours * 3600
    for entry in log.get("alerts", []):
        if (entry["mission_id"] == mission_id
            and entry["type"] == alert_type
            and entry["timestamp"] >= cutoff):
            return True
    return False


def record_alert(mission_id: str, alert_type: str, details: dict):
    """Enregistre qu'une alerte a été envoyée."""
    log_path = get_alerts_log_path()
    log_path.parent.mkdir(parents=True, exist_ok=True)
    if log_path.exists():
        log = json.loads(log_path.read_text(encoding="utf-8"))
    else:
        log = {"alerts": []}
    log["alerts"].append({
        "mission_id": mission_id,
        "type": alert_type,
        "details": details,
        "timestamp": int(time.time()),
    })
    log_path.write_text(
        json.dumps(log, indent=2, ensure_ascii=False),
        encoding="utf-8"
    )


def get_recent_alerts(limit: int = 50) -> list[dict]:
    """Retourne les dernières alertes envoyées."""
    log_path = get_alerts_log_path()
    if not log_path.exists():
        return []
    log = json.loads(log_path.read_text(encoding="utf-8"))
    alerts = sorted(log.get("alerts", []),
                     key=lambda a: a.get("timestamp", 0), reverse=True)
    return alerts[:limit]
