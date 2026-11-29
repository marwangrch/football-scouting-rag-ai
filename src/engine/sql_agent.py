import os
import sqlite3
from dotenv import load_dotenv
from google import genai
from google.genai import types

# 1. Charger la clé API depuis le fichier .env
load_dotenv()
# Timeout de 10s (10000 ms) pour basculer immédiatement si un serveur Google est occupé
client = genai.Client(
    api_key=os.getenv("GEMINI_API_KEY"),
    http_options=types.HttpOptions(timeout=10000)
)

DB_PATH = "data/football.db"

# Description claire des colonnes principales pour guider le LLM
SCHEMA_DESCRIPTION = """
Table: players_stats
Colonnes principales :
- Player (TEXT) : Nom du joueur (ex: 'Kylian Mbappé', 'Erling Haaland', 'Harry Kane')
- Nation (TEXT) : Code nationalité à 3 lettres (ex: 'FRA', 'ENG', 'ESP', 'BRA')
- Pos (TEXT) : Poste du joueur ('FW' = Attaquant, 'MF' = Milieu, 'DF' = Défenseur, 'GK' = Gardien)
- Squad (TEXT) : Nom du club (ex: 'Real Madrid', 'Paris S-G', 'Arsenal', 'Bayern Munich')
- Comp (TEXT) : Championnat ('Ligue 1', 'Premier League', 'La Liga', 'Serie A', 'Bundesliga')
- Age (FLOAT) : Âge du joueur
- MP (INTEGER) : Matchs joués
- Starts (INTEGER) : Titularisations
- Min (INTEGER) : Minutes jouées
- Gls (INTEGER) : Buts marqués
- Ast (INTEGER) : Passes décisives
- "G+A" (INTEGER) : Total Buts + Passes décisives (attention aux guillemets autour de "G+A")
- PK (INTEGER) : Penaltys marqués
- CrdY (INTEGER) : Cartons jaunes
- CrdR (INTEGER) : Cartons rouges
- Sh (FLOAT) : Total de tirs
- SoT (FLOAT) : Tirs cadrés
- "SoT%" (FLOAT) : Pourcentage de tirs cadrés
- TklW (FLOAT) : Tacles gagnés
- Int (FLOAT) : Interceptions
- Crs (FLOAT) : Centres
- Saves (FLOAT) : Arrêts (gardiens)
- "Save%" (FLOAT) : Pourcentage d'arrêts (gardiens)
- CS (FLOAT) : Clean sheets / Matchs sans encaisser de but (gardiens)
"""


def generate_sql_query(question: str) -> str:
    """Demande au LLM de traduire la question en requête SQLite."""
    prompt = f"""Tu es un expert en base de données SQLite sur le football.
Voici le schéma de la table :
{SCHEMA_DESCRIPTION}

Règles strictes :
1. Renvoie UNIQUEMENT la requête SQLite brute (sans balises markdown ```sql, sans texte autour).
2. Utilise LIKE '%nom%' pour chercher un joueur ou un club afin d'éviter les problèmes d'accents ou de noms partiels.
3. Limite toujours les classements à LIMIT 10 au maximum.
4. Mets toujours des guillemets doubles autour des colonnes contenant des caractères spéciaux comme "G+A", "SoT%", "Save%".

Question de l'utilisateur : {question}
Requête SQL :"""

    # On met gemini-3.1-flash-lite en premier car il répond en ~1 seconde sans file d'attente
    models_to_try = ["gemini-3.1-flash-lite", "gemini-3.5-flash-lite", "gemini-3.5-flash", "gemini-3.6-flash"]
    response = None
    for model_name in models_to_try:
        try:
            response = client.models.generate_content(
                model=model_name,
                contents=prompt
            )
            break
        except Exception as e:
            print(f"Modèle {model_name} indisponible, bascule sur le suivant...")

    if response is None:
        return ""

    sql = response.text.strip()
    sql = sql.replace("```sql", "").replace("```", "").strip()
    return sql


def query_sql_db(question: str) -> dict:
    """Génère la requête SQL, l'exécute sur football.db et renvoie le résultat."""
    sql_query = generate_sql_query(question)

    # Sécurité : on n'autorise que les requêtes de lecture (SELECT)
    if not sql_query.upper().startswith("SELECT"):
        return {
            "sql_query": sql_query,
            "results": [],
            "error": "Requête bloquée : seules les requêtes SELECT sont autorisées."
        }

    try:
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        cursor.execute(sql_query)

        columns = [desc[0] for desc in cursor.description]
        rows = cursor.fetchall()
        conn.close()

        results = [dict(zip(columns, row)) for row in rows]
        return {
            "sql_query": sql_query,
            "results": results,
            "error": None
        }
    except Exception as e:
        return {
            "sql_query": sql_query,
            "results": [],
            "error": str(e)
        }


if __name__ == "__main__":
    test_q = "Quels sont les 5 meilleurs buteurs de Ligue 1 cette saison avec leur club et leur âge ?"
    out = query_sql_db(test_q)
    print("Requête SQL générée :\n", out["sql_query"])
    print("\nRésultats de la base SQL :\n", out["results"])
    if out["error"]:
        print("Erreur :", out["error"])
