import os
from dotenv import load_dotenv
from google import genai
from google.genai import types

from src.engine.sql_agent import query_sql_db
from src.engine.rag_agent import search_rag

load_dotenv()
client = genai.Client(
    api_key=os.getenv("GEMINI_API_KEY"),
    http_options=types.HttpOptions(timeout=15000)
)

MODELS_TO_TRY = ["gemini-3.1-flash-lite", "gemini-3.5-flash-lite", "gemini-3.5-flash", "gemini-3.6-flash"]


def answer_question(question: str, top_k: int = 4) -> dict:
    """
    1. Interroge la base SQL (statistiques chiffrées)
    2. Interroge la base vectorielle ChromaDB (rapports PDF)
    3. Génère une réponse synthétique avec le LLM
    """
    # Étape 1 : Récupérer les données chiffrées via l'Agent SQL
    sql_data = query_sql_db(question)

    # Étape 2 : Récupérer les extraits de documents PDF via l'Agent RAG
    rag_chunks = search_rag(question, top_k=top_k)

    # Formater les extraits RAG pour le prompt du LLM
    rag_context = ""
    for i, chunk in enumerate(rag_chunks, 1):
        rag_context += f"[Extrait {i} - Source: {chunk['source']}, Page {chunk['page']}]\n{chunk['content']}\n\n"

    # Étape 3 : Construire le Prompt final (Augmented Generation)
    prompt = f"""Tu es un assistant expert en Data Science et Scouting Football.
Réponds à la question de l'utilisateur en combinant de manière fluide et structurée les deux sources d'informations ci-dessous :

--- SOURCE 1 : BASE DE DONNÉES SQL (Statistiques saison 2025-2026) ---
Requête SQL exécutée : {sql_data['sql_query']}
Résultats SQL : {sql_data['results']}
Erreur SQL éventuelle : {sql_data['error']}

--- SOURCE 2 : RAPPORTS PDF (RAG Vectoriel ChromaDB) ---
{rag_context}

Consignes :
1. Appuie-toi sur les Résultats SQL pour donner les statistiques chiffrées exactes (buts, passes, minutes, âge, club...).
2. Appuie-toi sur les Extraits de Rapports PDF pour apporter l'analyse qualitative (style de jeu, parcours, forces, contexte) en citant le nom du fichier PDF source et la page entre parenthèses.
3. Si l'une des deux sources ne contient rien de pertinent pour la question, utilise simplement celle qui est pertinente.
4. Réponds en français, de manière claire et professionnelle (utilise des listes à puces si pertinent).

Question de l'utilisateur : {question}
Réponse :"""

    final_answer = "Désolé, le modèle LLM est temporairement indisponible."
    for model_name in MODELS_TO_TRY:
        try:
            response = client.models.generate_content(
                model=model_name,
                contents=prompt
            )
            final_answer = response.text.strip()
            break
        except Exception:
            print(f"Modèle {model_name} indisponible, bascule sur le suivant...")

    return {
        "question": question,
        "answer": final_answer,
        "sql_query": sql_data["sql_query"],
        "sql_results": sql_data["results"],
        "rag_sources": rag_chunks
    }


if __name__ == "__main__":
    test_question = (
        "Quelles sont les statistiques de buts et passes décisives de Kylian Mbappé cette saison, "
        "et que disent les rapports PDF sur son style de jeu ?"
    )
    result = answer_question(test_question)
    print("=== QUESTION ===")
    print(result["question"])
    print("\n=== REQUÊTE SQL UTILISÉE ===")
    print(result["sql_query"])
    print("\n=== SOURCES PDF (RAG) UTILISÉES ===")
    for s in result["rag_sources"]:
        print(f"- {s['source']} (Page {s['page']})")
    print("\n=== RÉPONSE FINALE DE L'IA ===")
    print(result["answer"])
