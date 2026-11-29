import chromadb

client = chromadb.PersistentClient(path="data/chroma_db")
collection = client.get_collection(name="scouting_pdfs")

def search_rag(question: str, top_k: int = 4):
    results = collection.query(
        query_texts=[question],
        n_results=top_k
    )
    
    # results["documents"][0] contient la liste des chunks trouvés
    # results["metadatas"][0] contient la liste des dicts {"source": ..., "page": ...}
    chunks = results["documents"][0]
    metadatas = results["metadatas"][0]
    
    formatted_results = []
    for chunk, meta in zip(chunks, metadatas):
        formatted_results.append({
            "source": meta["source"],
            "page": meta["page"],
            "content": chunk
        })
        
    return formatted_results

if __name__ == "__main__":
    question_test = "Quel est le style de jeu et les qualités de Kylian Mbappé ?"
    res = search_rag(question_test, top_k=3)
    for r in res:
        print(f"--- Source : {r['source']} (Page {r['page']}) ---")
        print(r["content"])
        print()