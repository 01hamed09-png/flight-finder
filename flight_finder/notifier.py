"""
Envoi de notifications Telegram.
Configuration : variables d'environnement TELEGRAM_BOT_TOKEN et TELEGRAM_CHAT_ID.
"""
import os
import logging
import requests

logger = logging.getLogger(__name__)


class TelegramNotifier:
    def __init__(self, bot_token: str = None, chat_id: str = None):
        self.bot_token = bot_token or os.getenv("TELEGRAM_BOT_TOKEN")
        self.chat_id = chat_id or os.getenv("TELEGRAM_CHAT_ID")

    def is_configured(self) -> bool:
        return bool(self.bot_token and self.chat_id)

    def send(self, message: str, parse_mode: str = "Markdown") -> bool:
        """Envoie un message Telegram. Retourne True si succès."""
        if not self.is_configured():
            logger.warning("Telegram non configuré, message non envoyé.")
            return False

        url = f"https://api.telegram.org/bot{self.bot_token}/sendMessage"
        try:
            resp = requests.post(url, json={
                "chat_id": self.chat_id,
                "text": message,
                "parse_mode": parse_mode,
                "disable_web_page_preview": True,
            }, timeout=10)
            resp.raise_for_status()
            return True
        except requests.exceptions.RequestException as e:
            logger.error(f"Échec envoi Telegram : {e}")
            return False

    def send_alert(self, mission: dict, alert: dict, offer: dict) -> bool:
        """Envoie une alerte formatée pour une mission."""
        from .comparators import get_all_comparator_links

        severity_emoji = {
            "critical": "🚨🚨🚨",
            "high": "🎯",
            "medium": "📊",
            "low": "ℹ️",
        }.get(alert.get("severity", "low"), "")

        message_parts = [
            f"{severity_emoji} *{alert['title']}*",
            f"_{mission['name']}_",
            "",
            alert["message"],
            "",
            "*Meilleure offre :*",
            f"✈️ `{offer['origin']} → {offer['destination']}`",
            f"📅 `{offer['departure_date']} → {offer['return_date']}` ({offer['duration']}j)",
            f"💰 *{offer['price']:.0f}€* pour {mission.get('adults', 1)} pers.",
        ]

        if offer.get("outbound"):
            ob = offer["outbound"]
            stops = "direct" if ob["stops"] == 0 else f"{ob['stops']} escale(s)"
            carriers = ", ".join(ob["carriers"])
            message_parts.append(f"  ✈ Aller : {stops}, {carriers}")

        if offer.get("inbound"):
            ib = offer["inbound"]
            stops = "direct" if ib["stops"] == 0 else f"{ib['stops']} escale(s)"
            carriers = ", ".join(ib["carriers"])
            message_parts.append(f"  ✈ Retour : {stops}, {carriers}")

        # Liens vers tous les comparateurs pour acheter
        message_parts.append("")
        message_parts.append("🔗 *Comparer avant d'acheter :*")

        # Google Flights en premier
        gflights = (offer.get("url") or
                    f"https://www.google.com/travel/flights?q=flights+from+"
                    f"{offer['origin']}+to+{offer['destination']}+on+"
                    f"{offer['departure_date']}+through+{offer['return_date']}")
        message_parts.append(f"🔍 [Google Flights]({gflights})")

        # Les 4 comparateurs
        comparator_links = get_all_comparator_links(
            offer['origin'], offer['destination'],
            offer['departure_date'], offer['return_date'],
            mission.get('adults', 1)
        )
        for link in comparator_links:
            message_parts.append(f"{link['emoji']} [{link['name']}]({link['url']})")

        return self.send("\n".join(message_parts))

    def send_summary(self, results_per_mission: dict) -> bool:
        """Envoie un résumé quotidien (optionnel)."""
        if not results_per_mission:
            return False

        lines = ["📊 *Récap quotidien Flight Finder*", ""]
        for mission_name, info in results_per_mission.items():
            lines.append(f"*{mission_name}*")
            if info.get("best_now"):
                lines.append(f"  💰 Meilleur prix : {info['best_now']['price']:.0f}€")
                lines.append(f"  📅 {info['best_now']['departure_date']} "
                             f"→ {info['best_now']['return_date']}")
            else:
                lines.append("  Aucune offre trouvée")
            lines.append("")

        return self.send("\n".join(lines))
