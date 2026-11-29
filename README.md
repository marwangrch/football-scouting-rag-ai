# ⚽ Football Scouting & Analytics AI — Système Hybride RAG + Text-to-SQL

Un assistant intelligent d'analyse et de recrutement footballistique (*Scouting & Data Analytics*) combinant **l'interrogation de bases de données relationnelles en langage naturel (Text-to-SQL)** et **la recherche documentaire sémantique sur rapports PDF (RAG - Retrieval-Augmented Generation)**, exposé via une **API REST FastAPI** et une interface interactive **Streamlit**.

---

## 🎯 Objectif du Projet

Dans l'analyse sportive moderne, les recruteurs et *Data Scientists* doivent croiser deux types de sources très différentes :
1. **Des données structurées (quantitatives)** : statistiques de matchs (buts, passes décisives, tirs cadrés, tacles, interceptions, temps de jeu) stockées en base SQL.
2. **Des données non-structurées (qualitatives)** : rapports de scouting en PDF, analyses tactiques, profils de joueurs et études méthodologiques (CIES, Moneyball).

Ce projet résout ce problème grâce à une **architecture IA hybride** capable de répondre en une seule requête à des questions complexes mêlant statistiques exactes et analyse documentaire avec citation des sources.

---

## 🏗️ Architecture Technique

```text
[ Interface Utilisateur & Dashboard : Streamlit + Plotly ]
                            │
                            ▼ (Requêtes HTTP REST : POST /ask, GET /stats/top-scorers)
           [ Backend API : FastAPI + Pydantic ]
                            │
                            ▼
          [ Orchestrateur IA (src/engine/orchestrator.py) ]
             ├──► 1. Agent Text-to-SQL (sql_agent.py)
             │       ├─ Traduction Question -> Requête SQLite via LLM (Gemini)
             │       └─ Exécution sécurisée (SELECT uniquement) sur data/football.db (2 839 joueurs)
             │
             ├──► 2. Agent RAG Vectoriel (rag_agent.py)
             │       ├─ Vectorisation (Embeddings) de la question
             │       └─ Recherche par similarité sémantique (Top-K) dans ChromaDB (15 rapports PDF découpés en chunks)
             │
             └──► 3. Génération Augmentée (LLM Google Gemini)
                     └─ Synthèse combinant les résultats SQL exacts et les extraits PDF cités (fichier + page)
```

---

## 🧰 Stack Technologique

* **Langage :** Python 3.11+
* **Data Engineering & Manipulation :** `Pandas`, `SQLite3`
* **RAG & Base de Données Vectorielle :** `ChromaDB`, `PyPDF` (extraction de texte & *chunking* avec *overlap*)
* **LLM & Text-to-SQL :** `google-genai` (Modèles Google Gemini Flash avec mécanisme de *fallback* automatique)
* **Backend API :** `FastAPI`, `Uvicorn`, `Pydantic` (documentation Swagger UI auto-générée)
* **Frontend & Data Visualization :** `Streamlit`, `Plotly Express`

---

## 📁 Structure du Projet

```text
projet_data_ia/
│
├── data/
│   ├── raw/
│   │   ├── csv/                   # Dataset FBref 2025-2026 (2 839 joueurs, 5 grands championnats européens)
│   │   └── scouting_reports/      # 15 rapports PDF (profils de joueurs, rapports CIES & Moneyball)
│   ├── football.db                # Base de données relationnelle SQLite nettoyée
│   └── chroma_db/                 # Base de données vectorielle persistante ChromaDB
│
├── src/
│   ├── data_pipeline/
│   │   ├── init_sql_db.py         # Pipeline ETL : nettoyage du CSV (Pandas) et création de la table SQLite
│   │   └── init_vector_db.py      # Pipeline RAG : extraction PDF, découpage en chunks (800 chars, overlap 150) et vectorisation
│   │
│   ├── engine/
│   │   ├── sql_agent.py           # Moteur Text-to-SQL sécurisé (génération et exécution de requêtes SQL)
│   │   ├── rag_agent.py           # Moteur de recherche sémantique Top-K dans ChromaDB
│   │   └── orchestrator.py        # Fusion des contextes SQL + RAG et génération de la réponse finale
│   │
│   ├── api/
│   │   └── main.py                # Serveur FastAPI (/health, /ask, /stats/top-scorers)
│   │
│   └── frontend/
│       └── app.py                 # Application web Streamlit (Chatbot IA + Dashboard Plotly)
│
├── .env.example                   # Modèle pour les variables d'environnement
├── .gitignore                     # Fichiers exclus du suivi Git (.env, .venv, chroma_db)
├── requirements.txt               # Dépendances Python du projet
└── README.md                      # Documentation du projet
```

---

## 🚀 Installation & Lancement en Local

### 1. Cloner le dépôt et créer l'environnement virtuel
```bash
git clone https://github.com/marwangrch/football-scouting-rag-ai.git
cd football-scouting-rag-ai

# Création et activation de l'environnement virtuel (Windows)
python -m venv .venv
.\.venv\Scripts\activate

# Installation des dépendances
pip install -r requirements.txt
```

### 2. Configurer la clé API Gemini
Créer un fichier `.env` à la racine du projet :
```env
GEMINI_API_KEY=votre_cle_api_google_ai_studio
```

### 3. Initialiser les bases de données (Pipeline ETL & Vectorisation)
```bash
# 1. Nettoyer le CSV et créer la base SQLite (data/football.db)
python src/data_pipeline/init_sql_db.py

# 2. Extraire les PDF, découper en chunks et vectoriser dans ChromaDB (data/chroma_db)
python src/data_pipeline/init_vector_db.py
```

### 4. Lancer le serveur API Backend (FastAPI)
```bash
uvicorn src.api.main:app --reload
```
* L'API est disponible sur `http://127.0.0.1:8000`
* La documentation interactive **Swagger UI** est accessible sur `http://127.0.0.1:8000/docs`

### 5. Lancer l'application Frontend (Streamlit)
Dans un second terminal (avec `.venv` activé) :
```bash
streamlit run src/frontend/app.py
```
* L'interface web s'ouvre sur `http://localhost:8501`

---

## 💡 Exemples de Requêtes Supportées

* **Hybride (SQL + RAG) :** *"Quelles sont les statistiques de buts et passes décisives de Kylian Mbappé cette saison, et que disent les rapports PDF sur son style de jeu ?"*
* **Analytique (Text-to-SQL) :** *"Quels sont les 5 meilleurs buteurs de Ligue 1 de moins de 24 ans avec leur club et leur nombre de minutes jouées ?"*
* **Documentaire (RAG PDF) :** *"Que disent les rapports CIES et Moneyball sur les méthodes de recrutement et d'évaluation des joueurs ?"*

---

## 👤 Auteur

**Marwan Guerrouache** — Étudiant Ingénieur à l'INSA Rouen Normandie (Filière Informatique, Systèmes & Intelligence Artificielle - ITI)
* [GitHub](https://github.com/marwangrch)
* [LinkedIn](https://linkedin.com/in/marwan-guerrouache)
