import os
from pypdf import PdfReader
import chromadb

pdf_folder = "data/raw/scouting_reports"

def split_text_into_chunks(text, chunk_size=800, chunk_overlap=150):
    # On nettoie les retours à la ligne multiples
    text = " ".join(text.split())
    chunks = []
    start = 0
    while start < len(text):
        end = start + chunk_size
        chunks.append(text[start:end])
        start += chunk_size - chunk_overlap
    return chunks

client = chromadb.PersistentClient(path="data/chroma_db")

try:
    client.delete_collection("scouting_pdfs")
except Exception:
    pass

collection = client.create_collection(name="scouting_pdfs")

ids = []
documents = []
metadatas = []

for filename in os.listdir(pdf_folder):
    if not filename.endswith(".pdf"):
        continue
    filepath = os.path.join(pdf_folder, filename)
    print(f"Lecture de {filename}...")
    reader = PdfReader(filepath)
    
    for page_num, page in enumerate(reader.pages):
        text = page.extract_text()
        if not text:
            continue
        chunks = split_text_into_chunks(text)
        for chunk_idx, chunk in enumerate(chunks):
            ids.append(f"{filename}_p{page_num}_c{chunk_idx}")
            documents.append(chunk)
            metadatas.append({
                "source": filename,
                "page": page_num + 1
            })

# Insertion par lots (batchs) de 200 dans ChromaDB
batch_size = 200
for i in range(0, len(ids), batch_size):
    collection.add(
        ids=ids[i:i+batch_size],
        documents=documents[i:i+batch_size],
        metadatas=metadatas[i:i+batch_size]
    )
    print(f"Vectorisation : {min(i+batch_size, len(ids))} / {len(ids)} chunks...")

print("Terminé ! Total chunks dans ChromaDB :", collection.count())