"""
Script principal du robot de surveillance.
Exécuté automatiquement par GitHub Actions toutes les 6 heures.

Pour chaque mission active :
1. Lance un scan complet
2. Analyse les résultats (anomalies, error fares, etc.)
3. Envoie des alertes Telegram si nécessaire
4. Sauvegarde l'historique
"""
import os
import sys
import logging
from pathlib import Path

# Ajout du dossier parent au path pour permettre l'import
sys.path.insert(0, str(Path(__file__).resolve().parent))

from flight_finder import (
    ApifyFlightClient,
    TelegramNotifier,
    missions as missions_module,
    storage,
    search,
    analyzer,
)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
)
logger = logging.getLogger(__name__)


def run():
    logger.info("🤖 Démarrage du robot Flight Finder")

    # Vérification env vars
    if not os.getenv("APIFY_API_TOKEN"):
        logger.error("❌ Token Apify manquant (APIFY_API_TOKEN)")
        sys.exit(1)

    client = ApifyFlightClient()
    notifier = TelegramNotifier()

    if not notifier.is_configured():
        logger.warning("⚠️ Telegram non configuré, alertes désactivées")

    # Charger les missions actives
    active_missions = missions_module.get_active_missions()
    if not active_missions:
        logger.info("Aucune mission active. Sortie.")
        return

    logger.info(f"📋 {len(active_missions)} mission(s) active(s)")

    summary = {}

    for mission in active_missions:
        logger.info(f"\n--- Mission : {mission['name']} ---")
        try:
            # Choix du mode :
            # - Si la mission a déjà des target_combinations → SURVEILLANCE (peu coûteux)
            # - Sinon → DÉCOUVERTE (premier scan, plus coûteux mais nécessaire)
            target_combos = mission.get("target_combinations", [])

            if target_combos:
                logger.info(f"  🎯 Mode SURVEILLANCE ({len(target_combos)} combinaisons cibles)")
                results = search.surveillance_scan(
                    client, mission, target_combos,
                    max_workers=4, max_results_per_combo=30,
                )
            else:
                logger.info(f"  🔍 Mode DÉCOUVERTE (premier scan, peut être long)")
                results = search.discovery_scan(
                    client, mission,
                    max_workers=4, max_results_per_combo=30,
                    max_combinations=500,
                )
                # Sauvegarder le top 10 pour les prochains cycles
                if results:
                    from datetime import datetime as dt
                    top_combos = search.extract_top_combinations(results, top_n=10)
                    missions_module.update_mission(mission["id"], {
                        "target_combinations": top_combos,
                        "last_discovery_at": dt.utcnow().isoformat(),
                    })
                    logger.info(f"  📌 Top 10 combinaisons sauvegardé pour surveillance future")

            logger.info(f"  ✓ {len(results)} offres trouvées")

            if not results:
                summary[mission["name"]] = {"best_now": None}
                continue

            # 2. Sauvegarder l'historique (toutes les observations)
            for r in results:
                storage.record_observation(
                    mission_id=mission["id"],
                    origin=r["origin"],
                    destination=r["destination"],
                    departure_date=r["departure_date"],
                    return_date=r["return_date"],
                    price=r["price"],
                    currency=r.get("currency", "EUR"),
                    duration=r["duration"],
                )

            # 3. Analyser pour détecter les bons plans
            analysis = analyzer.analyze_results(mission, results)
            summary[mission["name"]] = {
                "best_now": analysis["best_now"],
                "stats": analysis["stats"],
                "alerts_count": len(analysis["alerts"]),
            }

            best = analysis["best_now"]
            logger.info(f"  💰 Meilleur prix : {best['price']:.0f}€ "
                        f"({best['departure_date']} → {best['return_date']})")

            # 4. Envoyer les alertes
            for alert in analysis["alerts"]:
                logger.info(f"  🚨 Alerte : {alert['title']}")
                if notifier.is_configured():
                    sent = notifier.send_alert(mission, alert, best)
                    if sent:
                        storage.record_alert(mission["id"], alert["type"],
                                              alert["details"])
                        logger.info("    → Alerte envoyée")
                    else:
                        logger.warning("    → Échec envoi")

        except Exception as e:
            logger.error(f"❌ Erreur sur mission {mission['name']}: {e}",
                          exc_info=True)
            continue

    logger.info("\n✅ Robot terminé")
    return summary


if __name__ == "__main__":
    run()
