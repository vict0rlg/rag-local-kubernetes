import os
import sys

from langchain_chroma import Chroma
from langchain_ollama import OllamaEmbeddings

BASE_URL = os.getenv("OLLAMA_BASE_URL", "http://localhost:8081")
emb = OllamaEmbeddings(model="bge-m3", base_url=BASE_URL)
db = Chroma(collection_name="apuntes", embedding_function=emb,
            persist_directory="chroma_db")

q = " ".join(sys.argv[1:]) or "¿Cómo desactivo la autenticación por contraseña en SSH?"
print(f"Pregunta: {q}\n")
for doc, dist in db.similarity_search_with_score(q, k=4):
    print(f"[{dist:.3f}] {doc.metadata['seccion']}")
    print(doc.page_content[:300].replace("\n", " "), "...\n")
