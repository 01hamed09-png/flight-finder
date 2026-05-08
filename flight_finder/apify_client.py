"""
Client Apify pour le scraper Google Flights.

Utilise l'actor automation-lab/google-flights-scraper qui extrait les données
réelles de Google Flights (donc inclut Ryanair, easyJet, Wizz, Norwegian, etc.).

Tarif : ~$0.0002/résultat = $5 gratuit/mois ≈ 21 700 résultats/mois.
Documentation : https://apify.com/automation-lab/google-flights-scraper
"""
import os
import time
import logging
from typing import Optional
import requests

logger = logging.getLogger(__name__)

ACTOR_ID = "automation-lab~google-flights-scraper"
APIFY_API_BASE = "https://api.apify.com/v2"


class ApifyFlightClient:
    """Client pour le scraper Google Flights via l'API Apify."""

    def __init__(self, api_token: Optional[str] = None):
        self.api_token = api_token or os.getenv("APIFY_API_TOKEN")
        if not self.api_token:
            raise ValueError(
                "Token Apify manquant. Définis APIFY_API_TOKEN dans tes variables "
                "d'environnement. Récupère-le sur https://console.apify.com/settings/integrations"
            )

    def search_flights(
        self,
        origin: str,
        destination: str,
        departure_date: str,
        return_date: Optional[str] = None,
        adults: int = 1,
        children: int = 0,
        cabin_class: str = "economy",
        currency: str = "EUR",
        max_results: int = 20,
        timeout_seconds: int = 180,
    ) -> list[dict]:
        """
        Lance une recherche Google Flights et attend le résultat.

        Args:
            origin: code IATA aéroport départ (ex: "CDG")
            destination: code IATA aéroport arrivée (ex: "DPS")
            departure_date: format "YYYY-MM-DD"
            return_date: format "YYYY-MM-DD" (None = aller simple)
            adults: nombre d'adultes (1-9)
            children: nombre d'enfants (2-11 ans)
            cabin_class: economy / premium_economy / business / first
            currency: code devise (EUR, USD, GBP...)
            max_results: nombre max de résultats (1-200, mais ~20 suffit)
            timeout_seconds: timeout total pour le scan

        Returns:
            Liste de dicts normalisés (offres avec prix, durée, escales, etc.)
        """
        run_input = {
            "origin": origin.upper(),
            "destination": destination.upper(),
            "departureDate": departure_date,
            "adults": adults,
            "children": children,
            "cabinClass": cabin_class,
            "currency": currency,
            "maxResults": max_results,
        }
        if return_date:
            run_input["returnDate"] = return_date

        # 1) Lancer le scraper en mode synchrone (run-sync-get-dataset-items)
        # Cet endpoint démarre l'actor, attend la fin, et renvoie les résultats.
        url = (f"{APIFY_API_BASE}/acts/{ACTOR_ID}/run-sync-get-dataset-items"
               f"?token={self.api_token}&timeout={timeout_seconds}")

        try:
            resp = requests.post(
                url,
                json=run_input,
                timeout=timeout_seconds + 30,
            )
        except requests.exceptions.Timeout:
            logger.warning(f"Timeout Apify sur {origin}->{destination} {departure_date}")
            return []
        except requests.exceptions.RequestException as e:
            logger.error(f"Erreur réseau Apify : {e}")
            return []

        if resp.status_code == 401:
            logger.error("Token Apify invalide")
            raise ValueError("Token Apify invalide. Vérifie APIFY_API_TOKEN.")

        if resp.status_code == 402:
            logger.error("Crédit Apify épuisé")
            raise ValueError("Crédit Apify épuisé. Vérifie ton compte sur console.apify.com")

        if resp.status_code != 201 and resp.status_code != 200:
            logger.error(f"Apify a répondu {resp.status_code} : {resp.text[:200]}")
            return []

        try:
            raw_results = resp.json()
        except ValueError:
            logger.error(f"Réponse Apify non-JSON : {resp.text[:200]}")
            return []

        if not isinstance(raw_results, list):
            logger.warning(f"Réponse Apify inattendue : {type(raw_results)}")
            return []

        total_passengers = adults + children
        return [self._normalize_offer(r, total_passengers) for r in raw_results if r]

    @staticmethod
    def _normalize_offer(raw: dict, total_passengers: int = 1) -> dict:
        """
        Convertit un résultat brut du scraper en format unifié pour l'analyzer.

        IMPORTANT : Google Flights affiche le prix PAR PERSONNE.
        On multiplie par total_passengers pour avoir le prix TOTAL du voyage.
        On garde aussi price_per_person pour info.
        """
        try:
            price_per_person = raw.get("price")
            if price_per_person is None:
                return {"price": None, "error": "no price"}

            price_per_person = float(price_per_person)
            price_total = price_per_person * total_passengers

            stops = raw.get("stops", 0)
            airline = raw.get("airline", "")
            airlines = raw.get("airlines", [airline] if airline else [])

            # On simule la même structure outbound/inbound qu'avant
            # (Google Flights renvoie un seul objet par "vol", on le met dans outbound)
            outbound = {
                "duration": raw.get("duration", ""),
                "stops": stops,
                "departure_airport": raw.get("departureAirport", raw.get("origin", "")),
                "departure_time": raw.get("departureTime", ""),
                "arrival_airport": raw.get("arrivalAirport", raw.get("destination", "")),
                "arrival_time": raw.get("arrivalTime", ""),
                "carriers": airlines if airlines else [airline],
            }

            return {
                "price": price_total,  # prix TOTAL pour tous les passagers
                "price_per_person": price_per_person,  # prix unitaire pour info
                "passengers": total_passengers,
                "currency": raw.get("currency", "EUR"),
                "outbound": outbound,
                "inbound": None,
                "label": raw.get("label"),  # "Best", "Cheapest", "Fastest" si présent
                "carbon_kg": raw.get("carbonEmissionKg"),
                "url": raw.get("url"),
            }
        except (KeyError, ValueError, TypeError) as e:
            return {"price": None, "error": str(e)}
