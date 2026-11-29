import requests
import pandas as pd
import plotly.express as px
import streamlit as st

API_URL = "http://127.0.0.1:8000"

# Configuration de la page Streamlit
st.set_page_config(
    page_title="Football Scouting AI - RAG & SQL",
    page_icon="⚽",
    layout="wide"
)

st.title("⚽ Assistant Data Science & Scouting Football (RAG + Text-to-SQL)")
st.caption("Architecture Hybride : Base relationnelle SQLite (Stats 2025-2026) + Base vectorielle ChromaDB (Rapports PDF) exposées via FastAPI.")

# Barre latérale (Sidebar) : Statut de l'API et réglages
with st.sidebar:
    st.header("⚙️ Configuration")
    try:
        health = requests.get(f"{API_URL}/health", timeout=3)
        if health.status_code == 200:
            st.success("🟢 API FastAPI connectée")
        else:
            st.error("🔴 Erreur API FastAPI")
    except Exception:
        st.error("🔴 API FastAPI non détectée. Lance `uvicorn src.api.main:app --reload`")

    top_k = st.slider("Nombre d'extraits PDF (Top-K RAG)", min_value=1, max_value=8, value=4)

    st.divider()
    st.subheader("💡 Exemples de questions")
    st.markdown("""
    - *Combien de buts et passes décisives a Kylian Mbappé cette saison et que disent les rapports PDF sur son style de jeu ?*
    - *Quels sont les 5 meilleurs buteurs de Ligue 1 cette saison ?*
    - *Compare les statistiques d'Erling Haaland et Harry Kane et résume leurs profils.*
    - *Que dit le rapport CIES ou Moneyball sur le recrutement dans le football ?*
    """)

# Création de 2 onglets : Chatbot IA et Dashboard Data
tab_chat, tab_dashboard = st.tabs(["🤖 Assistant IA (SQL + RAG)", "📊 Dashboard Data Science"])

# ==========================================
# ONGLET 1 : CHATBOT HYBRIDE (TEXT-TO-SQL + RAG)
# ==========================================
with tab_chat:
    # Initialiser l'historique de conversation dans la session Streamlit
    if "messages" not in st.session_state:
        st.session_state.messages = []

    # Afficher les anciens messages
    for msg in st.session_state.messages:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])
            if msg["role"] == "assistant" and "details" in msg:
                details = msg["details"]
                col1, col2 = st.columns(2)
                with col1:
                    with st.expander("🗄️ Requête & Résultats SQL (Text-to-SQL)"):
                        st.code(details.get("sql_query", ""), language="sql")
                        if details.get("sql_results"):
                            st.dataframe(pd.DataFrame(details["sql_results"]), use_container_width=True)
                        else:
                            st.info("Aucun résultat SQL retourné.")
                with col2:
                    with st.expander("📄 Sources PDF utilisées (RAG ChromaDB)"):
                        for src in details.get("rag_sources", []):
                            st.markdown(f"**📘 {src['source']} (Page {src['page']})**")
                            st.caption(src["content"][:350] + "...")

    # Zone de saisie de la question utilisateur
    user_question = st.chat_input("Pose ta question sur les statistiques ou les rapports de scouting...")

    if user_question:
        # 1. Afficher la question de l'utilisateur
        st.session_state.messages.append({"role": "user", "content": user_question})
        with st.chat_message("user"):
            st.markdown(user_question)

        # 2. Appeler l'API FastAPI (POST /ask)
        with st.chat_message("assistant"):
            with st.spinner("Recherche dans SQLite + ChromaDB et génération de la réponse..."):
                try:
                    response = requests.post(
                        f"{API_URL}/ask",
                        json={"question": user_question, "top_k": top_k},
                        timeout=60
                    )
                    if response.status_code == 200:
                        data = response.json()
                        st.markdown(data["answer"])

                        col1, col2 = st.columns(2)
                        with col1:
                            with st.expander("🗄️ Requête & Résultats SQL (Text-to-SQL)"):
                                st.code(data.get("sql_query", ""), language="sql")
                                if data.get("sql_results"):
                                    st.dataframe(pd.DataFrame(data["sql_results"]), use_container_width=True)
                                else:
                                    st.info("Aucun résultat SQL retourné.")
                        with col2:
                            with st.expander("📄 Sources PDF utilisées (RAG ChromaDB)"):
                                for src in data.get("rag_sources", []):
                                    st.markdown(f"**📘 {src['source']} (Page {src['page']})**")
                                    st.caption(src["content"][:350] + "...")

                        st.session_state.messages.append({
                            "role": "assistant",
                            "content": data["answer"],
                            "details": data
                        })
                    else:
                        st.error(f"Erreur de l'API ({response.status_code}) : {response.text}")
                except Exception as e:
                    st.error(f"Impossible de joindre l'API FastAPI : {e}")

# ==========================================
# ONGLET 2 : DASHBOARD DATA SCIENCE
# ==========================================
with tab_dashboard:
    st.subheader("📊 Exploration Interactive des Performances (Top 5 Ligues Européennes)")

    col_filter1, col_filter2 = st.columns([2, 1])
    with col_filter1:
        selected_comp = st.selectbox(
            "Filtrer par Championnat :",
            ["Tous", "Ligue 1", "Premier League", "La Liga", "Serie A", "Bundesliga"]
        )
    with col_filter2:
        limit_players = st.slider("Nombre de joueurs à afficher :", min_value=5, max_value=30, value=15)

    try:
        res = requests.get(
            f"{API_URL}/stats/top-scorers",
            params={"comp": selected_comp, "limit": limit_players},
            timeout=10
        )
        if res.status_code == 200:
            players_list = res.json().get("players", [])
            if players_list:
                df_top = pd.DataFrame(players_list)

                # Graphique 1 : Bar chart Buts + Passes décisives
                fig_bar = px.bar(
                    df_top,
                    x="Player",
                    y=["Gls", "Ast"],
                    title=f"Top {limit_players} Buteurs & Passeurs ({selected_comp})",
                    labels={"value": "Total", "Player": "Joueur", "variable": "Statistique"},
                    barmode="group",
                    hover_data=["Squad", "Comp", "Age", "Min"]
                )
                st.plotly_chart(fig_bar, use_container_width=True)

                # Tableau de données complet
                st.dataframe(df_top, use_container_width=True)
            else:
                st.warning("Aucune donnée trouvée pour ce filtre.")
    except Exception as e:
        st.error(f"Erreur lors de la récupération des statistiques via l'API : {e}")
