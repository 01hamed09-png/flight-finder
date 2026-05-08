# ✈️ Flight Finder

Surveillance intelligente et automatisée des prix de billets d'avion. Crée des "missions" de surveillance pour tes voyages, et un robot t'envoie des alertes Telegram **uniquement quand un bon plan est détecté**.

## 🎯 Ce qu'il fait que les comparateurs ne font pas

- 🔄 **Scan continu 24/7** sur un serveur gratuit (GitHub Actions) — pas besoin de PC allumé
- 🚨 **Détection d'erreurs tarifaires** (chutes >30% en 24h)
- 🎯 **Détection d'anomalies statistiques** (prix < moyenne historique - 1 écart-type)
- 📉 **Alertes "nouveau minimum"** sur la période
- 🗓️ **Fenêtre glissante** : teste plusieurs combinaisons (date départ × durée × aéroports)
- ✈️ **Aéroports alternatifs en parallèle** (CDG/ORY/BVA, JFK/EWR/LGA…)
- 📱 **Alertes Telegram** filtrées intelligemment (pas de spam)
- 📊 **Historique permanent** des prix observés
- 🎛️ **Interface graphique** pour gérer plusieurs voyages simultanés

## 📡 Données

Utilise **Apify** + le scraper **Google Flights** = mêmes prix que tu vois sur Google Flights, incluant Ryanair/easyJet/Wizz Air/Norwegian.

**Coût** : 0€ — 5$ de crédit Apify gratuit chaque mois (sans carte bancaire) = ~21 700 résultats de vols.

## 🚀 Installation

👉 **Tu n'es pas programmeur ?** Lis [GUIDE_INSTALLATION.md](GUIDE_INSTALLATION.md) — guide pas-à-pas en français pour débutants (30-40 min).

### Pour les développeurs pressés

```bash
git clone <ton-repo>
cd flight-finder
pip install -r requirements.txt
cp .env.example .env  # remplir avec APIFY_API_TOKEN + Telegram
streamlit run app.py
```

Pour le mode 24/7 : push sur GitHub avec les Secrets configurés (`APIFY_API_TOKEN`, `TELEGRAM_BOT_TOKEN`, `TELEGRAM_CHAT_ID`), le workflow `.github/workflows/monitor.yml` s'occupe du reste.

## 🔧 Architecture

```
flight-finder/
├── app.py                       # Interface Streamlit (ton PC)
├── robot.py                     # Script exécuté par GitHub Actions
├── flight_finder/
│   ├── apify_client.py          # Wrapper Apify Google Flights Scraper
│   ├── missions.py              # Gestion des missions (CRUD)
│   ├── search.py                # Logique de scan (fenêtre glissante)
│   ├── analyzer.py              # Détection bons plans (4 types d'alertes)
│   ├── notifier.py              # Notifications Telegram
│   └── storage.py               # Historique JSON versionné dans Git
├── data/
│   ├── missions.json            # Tes voyages à surveiller
│   ├── price_history.json       # Toutes les observations
│   └── alerts_log.json          # Anti-spam des alertes
├── .github/workflows/monitor.yml # Cron 4×/jour gratuit
├── requirements.txt
├── .env.example
└── GUIDE_INSTALLATION.md        # Guide pour non-programmeurs
```

## 🔔 Types d'alertes Telegram

| Type | Déclencheur | Sévérité |
|---|---|---|
| `error_fare` | Baisse ≥30% en 24h | 🚨 Critical |
| `anomaly_low` | Prix < moyenne - 1σ ET prix < moyenne × 0.9 | 🎯 High |
| `new_minimum` | Nouveau prix le plus bas observé sur ≥7 jours | 📉 High |
| `significant_drop` | Baisse ≥15% en 24h | 📊 Medium |
| `below_target` | Prix sous le seuil défini par l'utilisateur | ✅ Medium |

Anti-spam : chaque type d'alerte ne se déclenche qu'une fois par 24h par mission (sauf `critical`).

## ⚙️ Personnalisation

Les seuils d'alertes sont en haut de `flight_finder/analyzer.py` :
```python
ANOMALY_STD_THRESHOLD = 1.0
DROP_24H_THRESHOLD_PCT = 15
ERROR_FARE_THRESHOLD_PCT = 30
MIN_OBSERVATIONS_FOR_STATS = 5
```

Fréquence du robot : `.github/workflows/monitor.yml`, ligne `cron`.

Limites de scan (pour rester dans le quota Apify) : `robot.py` et `app.py`, paramètres `max_combinations` et `max_results_per_combo`.

## 💰 Estimation des coûts

| Usage | Consommation | Crédit utilisé |
|---|---|---|
| 1 mission, 4 scans/jour | ~80 résultats × 4 = 320/jour | ~$1.92/mois |
| 3 missions, 4 scans/jour | ~960/jour | ~$5.76/mois ⚠️ légèrement au-dessus du gratuit |
| 1 mission intensive (12 scans/jour) | ~960/jour | ~$5.76/mois |

Tu restes confortablement dans le crédit gratuit avec **1-2 missions actives**. Au-delà, soit tu réduis `max_combinations`, soit tu passes au plan Starter Apify ($29/mois pour 70k résultats).

## 📜 Licence

Usage personnel uniquement.
