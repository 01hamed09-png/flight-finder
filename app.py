"""
Flight Finder — Interface Streamlit
Lance avec : streamlit run app.py
"""
import os
from datetime import date, datetime, timedelta
from pathlib import Path
import json

import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from dotenv import load_dotenv

from flight_finder import (
    ApifyFlightClient,
    TelegramNotifier,
    missions as missions_module,
    storage,
    search,
    analyzer,
)
from flight_finder.comparators import get_all_comparator_links

load_dotenv()

st.set_page_config(
    page_title="Flight Finder",
    page_icon="✈️",
    layout="wide",
)

st.markdown("""
<style>
    h1 { color: #1e3a8a; }
    .stMetric {
        background: linear-gradient(135deg, #1e3a8a15, #1e3a8a08);
        padding: 1rem;
        border-radius: 8px;
        border-left: 4px solid #3b82f6;
    }
    .mission-card {
        background: #f8fafc;
        padding: 1rem;
        border-radius: 8px;
        margin-bottom: 1rem;
        border: 1px solid #e2e8f0;
    }
</style>
""", unsafe_allow_html=True)

st.title("✈️ Flight Finder")
st.caption("Surveillance intelligente des prix de billets d'avion. Crée une mission, le robot s'occupe du reste.")

# ---------- Sidebar : config API ----------
with st.sidebar:
    st.header("🔑 Configuration")

    with st.expander("Token Apify", expanded=not bool(os.getenv("APIFY_API_TOKEN"))):
        st.caption("Récupère ton token gratuit sur "
                    "[console.apify.com/settings/integrations](https://console.apify.com/settings/integrations)")
        apify_token = st.text_input("API Token", value=os.getenv("APIFY_API_TOKEN", ""),
                                       type="password",
                                       help="Format : apify_api_xxxxxxxx...")

        if st.button("💾 Sauvegarder dans .env"):
            env_path = Path(".env")
            content = f"APIFY_API_TOKEN={apify_token}\n"
            tg_token_save = os.getenv("TELEGRAM_BOT_TOKEN", "")
            tg_chat_save = os.getenv("TELEGRAM_CHAT_ID", "")
            if tg_token_save:
                content += f"TELEGRAM_BOT_TOKEN={tg_token_save}\n"
            if tg_chat_save:
                content += f"TELEGRAM_CHAT_ID={tg_chat_save}\n"
            env_path.write_text(content)
            st.success("✅ Sauvegardé !")

    with st.expander("Telegram (alertes)"):
        tg_token = st.text_input("Bot Token",
                                    value=os.getenv("TELEGRAM_BOT_TOKEN", ""),
                                    type="password")
        tg_chat = st.text_input("Chat ID",
                                   value=os.getenv("TELEGRAM_CHAT_ID", ""))
        if st.button("📤 Tester Telegram"):
            notifier = TelegramNotifier(tg_token, tg_chat)
            if notifier.send("✅ Test Flight Finder — la connexion fonctionne !"):
                st.success("Message envoyé !")
            else:
                st.error("Échec. Vérifie tes paramètres.")

# ---------- Onglets principaux ----------
tab_missions, tab_create, tab_history, tab_test, tab_alerts = st.tabs([
    "📋 Mes missions", "➕ Nouvelle mission", "📊 Historique des prix",
    "🔍 Test manuel", "🔔 Alertes envoyées"
])

# ============================================================
# TAB 1 : Liste des missions
# ============================================================
with tab_missions:
    missions_list = missions_module.load_missions()

    if not missions_list:
        st.info("👉 Tu n'as encore aucune mission. Va dans l'onglet **Nouvelle mission** pour en créer une.")
    else:
        st.subheader(f"{len(missions_list)} mission(s) configurée(s)")

        for mission in missions_list:
            with st.container():
                cols = st.columns([4, 1, 1, 1])
                with cols[0]:
                    status = "🟢 Active" if mission.get("enabled") else "⚪ Désactivée"
                    st.markdown(f"### {mission['name']} {status}")
                    st.caption(
                        f"`{mission['origin']}` → `{mission['destination']}` | "
                        f"📅 {mission['period_start']} → {mission['period_end']} | "
                        f"⏱ {mission['duration_days']}j (±{mission.get('duration_flex', 2)}) | "
                        f"👥 {mission.get('adults', 1)} pers."
                    )

                    # Dernier prix observé
                    best = storage.get_best_recent_price(mission["id"], days_back=30)
                    if best:
                        ts = datetime.fromtimestamp(best["timestamp"])
                        st.caption(f"💰 Meilleur prix observé (30j) : "
                                    f"**{best['price']:.0f}€** "
                                    f"({best['departure_date']} → {best['return_date']}, "
                                    f"vu le {ts.strftime('%d/%m %Hh%M')})")
                    else:
                        st.caption("⏳ Pas encore de données collectées. Le robot collectera au prochain cycle.")

                with cols[1]:
                    new_state = st.toggle("Active", value=mission.get("enabled", True),
                                           key=f"toggle_{mission['id']}")
                    if new_state != mission.get("enabled"):
                        missions_module.update_mission(mission["id"], {"enabled": new_state})
                        st.rerun()

                with cols[2]:
                    if st.button("✏️ Éditer", key=f"edit_{mission['id']}"):
                        st.session_state["editing_mission"] = mission["id"]

                with cols[3]:
                    if st.button("🗑️", key=f"del_{mission['id']}"):
                        missions_module.delete_mission(mission["id"])
                        st.rerun()

                st.divider()

        # Édition d'une mission
        if "editing_mission" in st.session_state:
            mid = st.session_state["editing_mission"]
            mission = missions_module.get_mission(mid)
            if mission:
                with st.form(f"edit_form_{mid}"):
                    st.subheader(f"Édition : {mission['name']}")
                    new_name = st.text_input("Nom", value=mission["name"])
                    cc1, cc2 = st.columns(2)
                    new_origin = cc1.text_input("Origine", value=mission["origin"])
                    new_dest = cc2.text_input("Destination", value=mission["destination"])
                    cc3, cc4 = st.columns(2)
                    new_start = cc3.date_input("Début période",
                                                  value=datetime.strptime(mission["period_start"], "%Y-%m-%d").date())
                    new_end = cc4.date_input("Fin période",
                                                value=datetime.strptime(mission["period_end"], "%Y-%m-%d").date())
                    cc5, cc6, cc7 = st.columns(3)
                    new_dur = cc5.number_input("Durée (j)", 1, 60, mission["duration_days"])
                    new_flex = cc6.number_input("Flex ±j", 0, 10, mission.get("duration_flex", 0),
                                                  help="0 = uniquement durée idéale (économique)")
                    new_adults = cc7.number_input("Adultes", 1, 9, mission.get("adults", 1))
                    cc8, cc9 = st.columns(2)
                    new_nonstop = cc8.checkbox("Direct uniquement", value=mission.get("non_stop", False))
                    new_alt = cc9.checkbox("Aéroports alternatifs",
                                              value=mission.get("try_alt_airports", False),
                                              help="Décoché = un seul aéroport (économique)")
                    new_max = st.number_input("Prix max acceptable (€, 0 = pas de limite)",
                                                 0.0, 99999.0,
                                                 float(mission.get("max_acceptable_price") or 0))
                    cs1, cs2 = st.columns(2)
                    if cs1.form_submit_button("💾 Sauvegarder", type="primary"):
                        missions_module.update_mission(mid, {
                            "name": new_name,
                            "origin": new_origin.upper(),
                            "destination": new_dest.upper(),
                            "period_start": new_start.isoformat(),
                            "period_end": new_end.isoformat(),
                            "duration_days": new_dur,
                            "duration_flex": new_flex,
                            "adults": new_adults,
                            "non_stop": new_nonstop,
                            "try_alt_airports": new_alt,
                            "max_acceptable_price": new_max if new_max > 0 else None,
                        })
                        del st.session_state["editing_mission"]
                        st.rerun()
                    if cs2.form_submit_button("Annuler"):
                        del st.session_state["editing_mission"]
                        st.rerun()

# ============================================================
# TAB 2 : Création de mission
# ============================================================
with tab_create:
    st.subheader("Créer une nouvelle mission de surveillance")

    with st.form("create_mission_form"):
        name = st.text_input("Nom (ex: Bali novembre 2026)",
                                placeholder="Mon voyage à...")

        col1, col2 = st.columns(2)
        with col1:
            origin_help = "Code IATA de l'aéroport ou groupe : PAR (CDG+ORY+BVA), NYC (JFK+EWR+LGA), etc."
            origin = st.text_input("Origine (code IATA)",
                                       value="PAR", help=origin_help).upper()
        with col2:
            dest_help = "Code IATA destination : DPS (Bali), JFK, BKK, NRT, etc."
            destination = st.text_input("Destination (code IATA)",
                                            value="DPS", help=dest_help).upper()

        col3, col4 = st.columns(2)
        period_start = col3.date_input("Début de période",
                                          value=date.today() + timedelta(days=180))
        period_end = col4.date_input("Fin de période",
                                        value=date.today() + timedelta(days=210))

        col5, col6 = st.columns(2)
        duration_days = col5.number_input("Durée idéale du séjour (jours)",
                                              1, 60, 14)
        duration_flex = col6.number_input(
            "Flexibilité de durée (±jours)", 0, 10, 0,
            help=(
                "0 = teste seulement la durée idéale (économique, recommandé). "
                "1 = teste aussi durée-1 et durée+1. "
                "Chaque +1 multiplie le coût par 2 environ."
            )
        )

        col7, col8 = st.columns(2)
        adults = col7.number_input("Voyageurs", 1, 9, 2)
        max_price = col8.number_input("Prix max acceptable (€, 0 = pas de limite)",
                                          0.0, 99999.0, 0.0,
                                          help="Tu seras alerté dès que le prix passe sous ce seuil")

        col9, col10 = st.columns(2)
        non_stop = col9.checkbox("Vols directs uniquement", value=False)
        try_alt = col10.checkbox(
            "Tester aéroports alternatifs", value=False,
            help=(
                "Décoché (recommandé) : teste seulement l'aéroport principal "
                "(CDG pour Paris). "
                "Coché : teste aussi ORY et BVA → multiplie le coût par 3."
            )
        )

        # Estimation du coût en temps réel
        n_days = (period_end - period_start).days + 1
        n_durations = duration_flex * 2 + 1
        if try_alt:
            origin_count = len(missions_module.AIRPORT_GROUPS.get(origin, [origin]))
            dest_count = len(missions_module.AIRPORT_GROUPS.get(destination, [destination]))
        else:
            origin_count = 1
            dest_count = 1
        n_combos = n_days * n_durations * origin_count * dest_count
        n_results_per_scan = n_combos * 30  # 30 résultats par combo
        cost_per_scan = n_results_per_scan * 0.00023  # tarif Apify free tier

        st.info(
            f"📊 **Estimation par scan** : {n_combos} combinaisons à tester "
            f"= ~{n_results_per_scan} résultats Apify "
            f"= **~${cost_per_scan:.2f}** "
            f"(crédit gratuit mensuel : $5 → ~{int(5/cost_per_scan) if cost_per_scan > 0 else 999} scans/mois)"
        )

        submitted = st.form_submit_button("✨ Créer la mission", type="primary",
                                             use_container_width=True)
        if submitted:
            if not name:
                st.error("Donne un nom à ta mission.")
            elif period_end <= period_start:
                st.error("La fin doit être après le début.")
            else:
                m = missions_module.create_mission(
                    name=name,
                    origin=origin,
                    destination=destination,
                    period_start=period_start.isoformat(),
                    period_end=period_end.isoformat(),
                    duration_days=duration_days,
                    duration_flex=duration_flex,
                    adults=adults,
                    non_stop=non_stop,
                    try_alt_airports=try_alt,
                    max_acceptable_price=max_price if max_price > 0 else None,
                    enabled=True,
                )
                missions_module.add_mission(m)
                st.success(f"✅ Mission **{name}** créée ! Le robot la prendra au prochain cycle.")
                st.balloons()

# ============================================================
# TAB 3 : Historique des prix
# ============================================================
with tab_history:
    missions_list = missions_module.load_missions()
    if not missions_list:
        st.info("Aucune mission. Crée-en une d'abord.")
    else:
        mission_choice = st.selectbox(
            "Choisir une mission",
            options=missions_list,
            format_func=lambda m: m["name"],
        )

        history = storage.get_history(mission_id=mission_choice["id"])

        if not history:
            st.info("⏳ Pas encore de données collectées. Le robot doit avoir tourné au moins une fois.")
        else:
            df = pd.DataFrame(history)
            df["datetime"] = pd.to_datetime(df["timestamp"], unit="s")
            df["date_jour"] = df["datetime"].dt.date

            # Stats globales
            col1, col2, col3, col4 = st.columns(4)
            col1.metric("Observations", len(df))
            col2.metric("Prix min", f"{df['price'].min():.0f} €")
            col3.metric("Prix moyen", f"{df['price'].mean():.0f} €")
            col4.metric("Prix max", f"{df['price'].max():.0f} €")

            st.divider()

            # Évolution dans le temps
            st.subheader("📈 Évolution du prix minimum jour par jour")
            daily = df.groupby("date_jour")["price"].min().reset_index()
            fig = px.line(daily, x="date_jour", y="price",
                          title="Prix minimum observé chaque jour",
                          labels={"date_jour": "Jour d'observation", "price": "Prix min (€)"},
                          markers=True)
            fig.update_traces(line_color="#3b82f6", line_width=3)
            st.plotly_chart(fig, use_container_width=True)

            # Heatmap des prix par date de départ
            st.subheader("📅 Carte des prix par date de départ (dernier scan)")
            latest_ts = df["timestamp"].max()
            latest = df[df["timestamp"] >= latest_ts - 3600]  # dernière heure

            if not latest.empty:
                by_dep = latest.groupby("departure_date")["price"].min().reset_index()
                by_dep["departure_date"] = pd.to_datetime(by_dep["departure_date"])
                fig2 = px.bar(
                    by_dep, x="departure_date", y="price",
                    color="price", color_continuous_scale="RdYlGn_r",
                    title="Meilleur prix par date de départ (dernier scan)",
                    labels={"departure_date": "Date de départ", "price": "Prix (€)"},
                )
                st.plotly_chart(fig2, use_container_width=True)

            # Table top 10 meilleures offres jamais vues
            st.subheader("🏆 Top 10 meilleures offres observées")
            top10 = df.nsmallest(10, "price")[
                ["origin", "destination", "departure_date", "return_date",
                 "duration", "price", "datetime"]
            ].rename(columns={
                "origin": "Origine", "destination": "Destination",
                "departure_date": "Départ", "return_date": "Retour",
                "duration": "Durée", "price": "Prix (€)", "datetime": "Vu le",
            })
            top10["Vu le"] = top10["Vu le"].dt.strftime("%d/%m %Hh%M")
            st.dataframe(
                top10.style.format({"Prix (€)": "{:.0f}"}),
                hide_index=True, use_container_width=True,
            )

# ============================================================
# TAB 4 : Test manuel d'une mission
# ============================================================
with tab_test:
    st.subheader("Lancer une recherche maintenant")

    missions_list = missions_module.load_missions()
    if not missions_list:
        st.info("Crée d'abord une mission.")
    else:
        m = st.selectbox("Mission à tester", missions_list,
                          format_func=lambda x: x["name"])

        # Calcul du nombre de combinaisons pour info
        from datetime import datetime as dt2
        period_start_dt = dt2.strptime(m["period_start"], "%Y-%m-%d").date()
        period_end_dt = dt2.strptime(m["period_end"], "%Y-%m-%d").date()
        n_days = (period_end_dt - period_start_dt).days + 1
        n_durations = m.get("duration_flex", 0) * 2 + 1
        n_origins = (len(missions_module.AIRPORT_GROUPS.get(m["origin"], [m["origin"]]))
                      if m.get("try_alt_airports") else 1)
        n_dests = (len(missions_module.AIRPORT_GROUPS.get(m["destination"], [m["destination"]]))
                    if m.get("try_alt_airports") else 1)
        total_combos = n_days * n_durations * n_origins * n_dests
        adults_m = m.get("adults", 1)
        results_per_combo = 30  # On demande 30 résultats par combo (vs 15 avant)

        st.markdown("---")

        st.markdown("### 🔍 Mode Découverte (scan exhaustif)")
        st.caption("Teste TOUTES les combinaisons pour trouver les meilleures fenêtres. "
                    "À utiliser une première fois, puis 1× par semaine pour rafraîchir.")

        col1, col2, col3 = st.columns(3)
        col1.metric("Combinaisons à tester", f"{total_combos}")
        col2.metric("Durée estimée", f"{max(1, total_combos * 30 // 60 // 4)} min",
                     help="Avec 4 recherches en parallèle")
        cost_estimate = total_combos * results_per_combo * 0.00023
        col3.metric("Crédit Apify estimé", f"~${cost_estimate:.2f}",
                     help=f"Sur ton crédit gratuit de $5/mois")

        if st.button("🔍 Lancer un scan DÉCOUVERTE", type="primary",
                       use_container_width=True):
            token_to_use = apify_token or os.getenv("APIFY_API_TOKEN")

            if not token_to_use:
                st.error("Configure d'abord ton token Apify dans la sidebar.")
            else:
                try:
                    client = ApifyFlightClient(token_to_use)
                    progress_bar = st.progress(0, text="Démarrage du scan exhaustif...")
                    status_text = st.empty()

                    def update_progress(current, total):
                        pct = current / total
                        progress_bar.progress(pct, text=f"Scan en cours : {current}/{total} combinaisons")

                    results = search.discovery_scan(
                        client, m,
                        max_workers=4,
                        max_results_per_combo=30,
                        max_combinations=500,
                        progress_callback=update_progress,
                    )
                    progress_bar.progress(1.0, text="✅ Scan terminé !")

                    if not results:
                        st.warning("Aucune offre trouvée.")
                    else:
                        # Sauvegarder l'historique
                        for r in results:
                            storage.record_observation(
                                mission_id=m["id"],
                                origin=r["origin"], destination=r["destination"],
                                departure_date=r["departure_date"],
                                return_date=r["return_date"],
                                price=r["price"], currency=r.get("currency", "EUR"),
                                duration=r["duration"],
                            )

                        # Identifier le top et le sauvegarder dans la mission
                        top_combos = search.extract_top_combinations(results, top_n=10)
                        missions_module.update_mission(m["id"], {
                            "target_combinations": top_combos,
                            "last_discovery_at": dt2.utcnow().isoformat(),
                        })

                        analysis = analyzer.analyze_results(m, results)
                        best = analysis["best_now"]

                        st.success(f"✅ Scan découverte terminé ! "
                                    f"{len(results)} offres trouvées. "
                                    f"Top 10 sauvegardé pour la surveillance future.")

                        # Récupérer les détails complets de la meilleure offre
                        full_best = next(
                            (r for r in results
                             if r["origin"] == best["origin"]
                             and r["destination"] == best["destination"]
                             and r["departure_date"] == best["departure_date"]
                             and r["return_date"] == best["return_date"]),
                            None
                        )

                        st.markdown("### 🏆 Meilleure offre trouvée")
                        col_a, col_b, col_c = st.columns(3)
                        col_a.metric(f"Prix total ({adults_m} pers.)",
                                       f"{best['price']:.0f} €",
                                       help=f"Soit {best['price']/adults_m:.0f} €/personne")
                        col_b.metric("Durée", f"{best['duration']} jours")
                        col_c.metric("Trajet", f"{best['origin']} → {best['destination']}")

                        st.markdown(f"**📅 Dates :** {best['departure_date']} → {best['return_date']}")

                        if full_best and full_best.get("outbound"):
                            ob = full_best["outbound"]
                            stops_text = "✈️ Direct" if ob.get("stops", 0) == 0 else f"✈️ {ob['stops']} escale(s)"
                            carriers_text = ", ".join(ob.get("carriers", []) or ["?"])
                            st.markdown(f"**{stops_text}** • Compagnie(s) : {carriers_text}")
                            if ob.get("duration"):
                                st.markdown(f"**⏱️ Durée du vol :** {ob['duration']}")

                        # Liens vers tous les comparateurs (Google Flights + Kayak/Sky/Kiwi/Opodo)
                        st.markdown("### 🔗 Comparer cette offre sur d'autres sites")
                        st.caption("💡 Les prix peuvent varier d'un comparateur à l'autre. "
                                    "Vérifie sur 2-3 sites avant d'acheter.")

                        comparator_links = get_all_comparator_links(
                            best['origin'], best['destination'],
                            best['departure_date'], best['return_date'],
                            adults_m
                        )

                        cols_links = st.columns(len(comparator_links) + 1)
                        # Google Flights en premier
                        gflights_url = (full_best.get("url") if full_best and full_best.get("url")
                                          else f"https://www.google.com/travel/flights?q=flights+from+"
                                               f"{best['origin']}+to+{best['destination']}+on+{best['departure_date']}+through+{best['return_date']}")
                        cols_links[0].link_button("🔍 Google Flights", gflights_url,
                                                     use_container_width=True)
                        for i, link in enumerate(comparator_links):
                            cols_links[i + 1].link_button(
                                f"{link['emoji']} {link['name']}",
                                link['url'], use_container_width=True
                            )

                        if analysis["alerts"]:
                            st.markdown("### 🔔 Alertes déclenchées")
                            for alert in analysis["alerts"]:
                                st.info(f"**{alert['title']}**\n\n{alert['message']}")

                        # Top 10 offres
                        st.markdown("### 🏅 Top 10 offres trouvées")
                        df_results = pd.DataFrame(results[:10])[
                            ["origin", "destination", "departure_date",
                             "return_date", "duration", "price"]
                        ].rename(columns={
                            "origin": "Départ", "destination": "Arrivée",
                            "departure_date": "Date départ", "return_date": "Date retour",
                            "duration": "Durée (j)",
                            "price": f"Prix total {adults_m} pers. (€)"
                        })
                        st.dataframe(df_results, hide_index=True, use_container_width=True)

                except ValueError as ve:
                    st.error(f"❌ {ve}")
                except Exception as e:
                    st.error(f"Erreur : {e}")

        st.markdown("---")

        st.markdown("### 🎯 Mode Surveillance (scan ciblé)")

        if not m.get("target_combinations"):
            st.warning("⚠️ Lance d'abord un scan **Découverte** pour identifier les meilleures "
                        "combinaisons à surveiller.")
        else:
            n_targets = len(m["target_combinations"])
            last_disc = m.get("last_discovery_at", "jamais")
            if last_disc != "jamais":
                last_disc_dt = dt2.fromisoformat(last_disc)
                last_disc = last_disc_dt.strftime("%d/%m/%Y à %Hh%M UTC")

            st.caption(f"Surveille uniquement les **{n_targets} meilleures combinaisons** "
                        f"identifiées lors du dernier scan découverte ({last_disc}).")

            cost_surv = n_targets * 30 * 0.00023
            col1, col2 = st.columns(2)
            col1.metric("Combinaisons surveillées", n_targets)
            col2.metric("Crédit estimé", f"~${cost_surv:.3f}")

            with st.expander("Voir les combinaisons surveillées"):
                st.dataframe(pd.DataFrame(m["target_combinations"]),
                              hide_index=True, use_container_width=True)

            if st.button("🎯 Lancer un scan SURVEILLANCE", use_container_width=True):
                token_to_use = apify_token or os.getenv("APIFY_API_TOKEN")
                if not token_to_use:
                    st.error("Configure d'abord ton token Apify.")
                else:
                    try:
                        client = ApifyFlightClient(token_to_use)
                        progress_bar = st.progress(0)

                        def update_progress(c, t):
                            progress_bar.progress(c/t, text=f"{c}/{t}")

                        results = search.surveillance_scan(
                            client, m, m["target_combinations"],
                            max_workers=4, max_results_per_combo=30,
                            progress_callback=update_progress,
                        )

                        if not results:
                            st.warning("Aucune offre trouvée.")
                        else:
                            for r in results:
                                storage.record_observation(
                                    mission_id=m["id"],
                                    origin=r["origin"], destination=r["destination"],
                                    departure_date=r["departure_date"],
                                    return_date=r["return_date"],
                                    price=r["price"], currency=r.get("currency", "EUR"),
                                    duration=r["duration"],
                                )

                            analysis = analyzer.analyze_results(m, results)
                            best = analysis["best_now"]

                            st.success(f"✅ Surveillance OK : meilleur prix actuel "
                                        f"**{best['price']:.0f}€** ({adults_m} pers.)")

                            full_best = next(
                                (r for r in results
                                 if r["origin"] == best["origin"]
                                 and r["departure_date"] == best["departure_date"]
                                 and r["return_date"] == best["return_date"]),
                                None
                            )
                            # Liens vers tous les comparateurs
                            st.markdown("**🔗 Comparer sur d'autres sites :**")
                            comparator_links = get_all_comparator_links(
                                best['origin'], best['destination'],
                                best['departure_date'], best['return_date'],
                                adults_m
                            )

                            cols_links = st.columns(len(comparator_links) + 1)
                            gflights_url = (full_best.get("url") if full_best and full_best.get("url")
                                              else f"https://www.google.com/travel/flights?q=flights+from+"
                                                   f"{best['origin']}+to+{best['destination']}+on+{best['departure_date']}+through+{best['return_date']}")
                            cols_links[0].link_button("🔍 Google Flights", gflights_url,
                                                         use_container_width=True)
                            for i, link in enumerate(comparator_links):
                                cols_links[i + 1].link_button(
                                    f"{link['emoji']} {link['name']}",
                                    link['url'], use_container_width=True
                                )

                            if analysis["alerts"]:
                                for alert in analysis["alerts"]:
                                    st.info(f"**{alert['title']}**\n\n{alert['message']}")

                            df_surv = pd.DataFrame(results)[
                                ["origin", "destination", "departure_date",
                                 "return_date", "duration", "price"]
                            ].rename(columns={
                                "origin": "Départ", "destination": "Arrivée",
                                "departure_date": "Date départ", "return_date": "Date retour",
                                "duration": "Durée (j)",
                                "price": f"Prix {adults_m} pers. (€)"
                            })
                            st.dataframe(df_surv, hide_index=True, use_container_width=True)

                    except ValueError as ve:
                        st.error(f"❌ {ve}")
                    except Exception as e:
                        st.error(f"Erreur : {e}")

# ============================================================
# TAB 5 : Alertes envoyées
# ============================================================
with tab_alerts:
    st.subheader("Historique des alertes envoyées")
    alerts = storage.get_recent_alerts(limit=50)

    if not alerts:
        st.info("Aucune alerte envoyée pour le moment.")
    else:
        missions_dict = {m["id"]: m["name"] for m in missions_module.load_missions()}
        for alert in alerts:
            ts = datetime.fromtimestamp(alert["timestamp"])
            mission_name = missions_dict.get(alert["mission_id"], "Mission supprimée")
            with st.expander(f"🔔 {alert['type']} — {mission_name} — "
                              f"{ts.strftime('%d/%m/%Y %Hh%M')}"):
                st.json(alert["details"])
