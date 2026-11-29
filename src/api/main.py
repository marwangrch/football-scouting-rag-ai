import sqlite3
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from src.engine.orchestrator import answer_question

# 1. Initialisation de l'application FastAPI
app = FastAPI(
    title="Football Data & RAG Scouting API",
    description="API hybride combinant Text-to-SQL (SQLite) et RAG Documentaire (ChromaDB + PDF) avec Gemini.",
    version="1.0.0"
)


# 2. Modèles de données Pydantic (Validation des entrées JSON)
class AskRequest(BaseModel):
    question: str = Field(
        ...,
        description="La question posée en langage naturel",
        examples=["Combien de buts a marqué Mbappé et quel est son style de jeu ?"]
    )
    top_k: int = Field(
        default=4,
        ge=1,
        le=10,
        description="Nombre d'extraits PDF à récupérer dans ChromaDB"
    )


# 3. Route de santé (Healthcheck)
@app.get("/health")
def health_check():
    return {"status": "ok", "message": "L'API Football RAG & SQL est opérationnelle."}


# 4. Route principale : Poser une question à l'IA (SQL + RAG)
@app.post("/ask")
def ask_assistant(request: AskRequest):
    if not request.question.strip():
        raise HTTPException(status_code=400, detail="La question ne peut pas être vide.")

    result = answer_question(question=request.question, top_k=request.top_k)
    return result


# 5. Route Data : Récupérer le Top Buteurs par championnat pour les graphiques
@app.get("/stats/top-scorers")
def get_top_scorers(comp: str = "Tous", limit: int = 10):
    conn = sqlite3.connect("data/football.db")
    cursor = conn.cursor()

    if comp and comp != "Tous":
        cursor.execute(
            'SELECT Player, Squad, Comp, Pos, Age, Gls, Ast, "G+A", Min FROM players_stats WHERE Comp = ? ORDER BY Gls DESC LIMIT ?',
            (comp, limit)
        )
    else:
        cursor.execute(
            'SELECT Player, Squad, Comp, Pos, Age, Gls, Ast, "G+A", Min FROM players_stats ORDER BY Gls DESC LIMIT ?',
            (limit,)
        )

    columns = [desc[0] for desc in cursor.description]
    rows = cursor.fetchall()
    conn.close()

    return {"players": [dict(zip(columns, row)) for row in rows]}
