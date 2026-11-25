import os
import sys

from langchain_chroma import Chroma
from langchain_ollama import OllamaEmbeddings

BASE_URL = os.getenv("OLLAMA_BASE_URL", "http://localhost:8081")
K = int(os.getenv("K", "4"))
FULL = os.getenv("FULL") == "1"
LIT = os.getenv("LIT")

emb = OllamaEmbeddings(model="bge-m3", base_url=BASE_URL)
db = Chroma(collection_name="apuntes", embedding_function=emb,
            persist_directory="chroma_db")

q = " ".join(sys.argv[1:]) or "¿Cómo desactivo la autenticación por contraseña en SSH?"
print(f"Pregunta: {q}\n")
for pos, (doc, dist) in enumerate(db.similarity_search_with_score(q, k=K), start=1):
    marca = ""
    if LIT:
        marca = f"  <-- CONTIENE '{LIT}'" if LIT in doc.page_content else "  (no contiene el literal)"
    print(f"#{pos} [{dist:.3f}] {doc.metadata['seccion']}{marca}")
    texto = doc.page_content.replace("\n", " ")
    print(texto if FULL else texto[:300] + " ...", "\n")
