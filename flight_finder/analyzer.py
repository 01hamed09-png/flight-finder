"""
Détection intelligente de bons plans.
Plusieurs signaux complémentaires pour ne pas rater une opportunité ET ne pas spammer.
"""
import statistics
from typing import Optional
from . import storage


# Seuils d'alertes (ajustables)
ANOMALY_STD_THRESHOLD = 1.0      # Prix < moyenne - 1 écart-type = anomalie
DROP_24H_THRESHOLD_PCT = 15      # Baisse de 15%+ en 24h = error fare possible
ERROR_FARE_THRESHOLD_PCT = 30    # Baisse de 30%+ = très probablement error fare
MIN_OBSERVATIONS_FOR_STATS = 5   # Min d'observations pour calculer une moyenne fiable


def analyze_results(mission: dict, results: list[dict]) -> dict:
    """
    Analyse les résultats d'un scan et détermine s'il faut alerter.

    Returns:
        Un dict avec:
        - 'best_now': la meilleure offre actuelle
        - 'alerts': liste d'alertes à envoyer (vide si rien d'intéressant)
        - 'stats': statistiques pour info
    """
    if not results:
        return {"best_now": None, "alerts": [], "stats": {}}

    best_now = results[0]  # Déjà trié par prix croissant
    current_price = best_now["price"]

    alerts = []
    stats = {"current_price": current_price, "results_count": len(results)}

    # --- Récupérer l'historique sur 30 jours pour cette mission ---
    history = storage.get_history(mission_id=mission["id"], days_back=30)

    # On garde uniquement les prix mins par scan (pas chaque combo)
    # Pour ça, on groupe par timestamp et prend le min
    if history:
        # Grouper par jour pour avoir un point par jour
        from collections import defaultdict
        by_day = defaultdict(list)
        for h in history:
            day = h["timestamp"] // 86400
            by_day[day].append(h["price"])
        daily_mins = [min(prices) for prices in by_day.values()]

        if len(daily_mins) >= MIN_OBSERVATIONS_FOR_STATS:
            mean = statistics.mean(daily_mins)
            std = statistics.stdev(daily_mins) if len(daily_mins) > 1 else 0
            min_observed = min(daily_mins)
            max_observed = max(daily_mins)

            stats.update({
                "historical_mean": round(mean, 2),
                "historical_std": round(std, 2),
                "historical_min": round(min_observed, 2),
                "historical_max": round(max_observed, 2),
                "observations": len(daily_mins),
            })

            # --- Alerte 1 : Prix anormalement bas par rapport à l'historique ---
            anomaly_threshold = mean - ANOMALY_STD_THRESHOLD * std
            if current_price < anomaly_threshold and current_price < mean * 0.9:
                savings_pct = (mean - current_price) / mean * 100
                alerts.append({
                    "type": "anomaly_low",
                    "severity": "high",
                    "title": "🎯 Prix anormalement bas !",
                    "message": (
                        f"Prix actuel : {current_price:.0f}€\n"
                        f"Moyenne 30j : {mean:.0f}€\n"
                        f"Économie : {savings_pct:.0f}% ({mean - current_price:.0f}€)\n"
                        f"Min historique : {min_observed:.0f}€"
                    ),
                    "details": {
                        "price": current_price,
                        "mean": mean,
                        "savings_pct": savings_pct,
                    }
                })

            # --- Alerte 2 : Nouveau minimum historique ---
            if current_price < min_observed and len(daily_mins) >= 7:
                alerts.append({
                    "type": "new_minimum",
                    "severity": "high",
                    "title": "📉 NOUVEAU MINIMUM !",
                    "message": (
                        f"Prix actuel : {current_price:.0f}€\n"
                        f"Ancien minimum : {min_observed:.0f}€\n"
                        f"C'est le prix le plus bas observé en {len(daily_mins)} jours."
                    ),
                    "details": {
                        "price": current_price,
                        "previous_min": min_observed,
                    }
                })

        # --- Alerte 3 : Chute brutale en 24h (error fare possible) ---
        recent = [h for h in history if h["timestamp"] >= (history[-1]["timestamp"] - 86400)]
        if recent:
            yesterday_min = min(h["price"] for h in recent)
            if yesterday_min > 0:
                drop_pct = (yesterday_min - current_price) / yesterday_min * 100
                if drop_pct >= ERROR_FARE_THRESHOLD_PCT:
                    alerts.append({
                        "type": "error_fare",
                        "severity": "critical",
                        "title": "🚨 ERROR FARE POSSIBLE - AGIR VITE !",
                        "message": (
                            f"Chute de {drop_pct:.0f}% en 24h !\n"
                            f"Hier : {yesterday_min:.0f}€\n"
                            f"Maintenant : {current_price:.0f}€\n"
                            f"⚠️ Ces prix disparaissent souvent en quelques heures."
                        ),
                        "details": {
                            "previous": yesterday_min,
                            "current": current_price,
                            "drop_pct": drop_pct,
                        }
                    })
                elif drop_pct >= DROP_24H_THRESHOLD_PCT:
                    alerts.append({
                        "type": "significant_drop",
                        "severity": "medium",
                        "title": "📊 Baisse significative de prix",
                        "message": (
                            f"Baisse de {drop_pct:.0f}% depuis hier.\n"
                            f"Hier : {yesterday_min:.0f}€\n"
                            f"Maintenant : {current_price:.0f}€"
                        ),
                        "details": {
                            "previous": yesterday_min,
                            "current": current_price,
                            "drop_pct": drop_pct,
                        }
                    })

    # --- Alerte 4 : Sous le prix max acceptable défini par l'utilisateur ---
    max_price = mission.get("max_acceptable_price")
    if max_price and current_price <= max_price:
        # Ne pas spammer si on a déjà alerté sur ce point récemment
        if not storage.has_alerted_recently(mission["id"], "below_target", hours=72):
            alerts.append({
                "type": "below_target",
                "severity": "medium",
                "title": "✅ Sous ton prix cible !",
                "message": (
                    f"Prix actuel : {current_price:.0f}€\n"
                    f"Ton seuil : {max_price:.0f}€\n"
                    f"Tu peux acheter dès maintenant si tu es prêt."
                ),
                "details": {
                    "price": current_price,
                    "target": max_price,
                }
            })

    # Filtrer les alertes déjà envoyées récemment (anti-spam)
    final_alerts = []
    for alert in alerts:
        # On laisse passer les alertes critiques même si récentes
        if alert["severity"] == "critical":
            final_alerts.append(alert)
        elif not storage.has_alerted_recently(mission["id"], alert["type"], hours=24):
            final_alerts.append(alert)

    return {
        "best_now": best_now,
        "alerts": final_alerts,
        "stats": stats,
    }


def format_offer_summary(offer: dict, mission: dict) -> str:
    """Formate une offre pour affichage dans une notification."""
    lines = [
        f"✈️ {offer['origin']} → {offer['destination']}",
        f"📅 {offer['departure_date']} → {offer['return_date']} ({offer['duration']}j)",
        f"💰 {offer['price']:.0f}€ pour {mission.get('adults', 1)} pers.",
    ]

    if offer.get("outbound"):
        ob = offer["outbound"]
        stops = "direct" if ob["stops"] == 0 else f"{ob['stops']} escale(s)"
        carriers = ", ".join(ob["carriers"])
        lines.append(f"   Aller : {stops}, {carriers}")

    if offer.get("inbound"):
        ib = offer["inbound"]
        stops = "direct" if ib["stops"] == 0 else f"{ib['stops']} escale(s)"
        carriers = ", ".join(ib["carriers"])
        lines.append(f"   Retour : {stops}, {carriers}")

    return "\n".join(lines)
