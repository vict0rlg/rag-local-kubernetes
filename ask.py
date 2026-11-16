import os
import sys
import time

from langchain_chroma import Chroma
from langchain_ollama import ChatOllama, OllamaEmbeddings

BASE_URL = os.getenv("OLLAMA_BASE_URL", "http://localhost:8081")
MODEL = os.getenv("OLLAMA_MODEL", "qwen2.5:7b")
MAX_TOKENS = int(os.getenv("MAX_TOKENS", "400"))

SYSTEM_RAG = (
    "Eres un asistente que responde preguntas sobre unos apuntes de ciberseguridad. "
    "Responde SOLO con la información de los fragmentos proporcionados. "
    "Si la respuesta no aparece en los fragmentos, responde exactamente: "
    "'No aparece en los apuntes.' y no inventes nada. "
    "Copia los comandos, rutas y valores literalmente, sin modificarlos. "
    "Responde en español, de forma breve y concreta."
)
SYSTEM_PLAIN = "Responde en español, de forma breve y concreta."

flags = [a for a in sys.argv[1:] if a.startswith("--")]
question = " ".join(a for a in sys.argv[1:] if not a.startswith("--"))
if not question:
    sys.exit('Uso: uv run python ask.py [--sin-rag|--comparar] [--k=4] "pregunta"')
K = next((int(f[4:]) for f in flags if f.startswith("--k=")), 4)

llm = ChatOllama(model=MODEL, base_url=BASE_URL, temperature=0, num_predict=MAX_TOKENS)


def generate(system, user):
    t0 = time.time()
    for chunk in llm.stream([("system", system), ("human", user)]):
        print(chunk.content, end="", flush=True)
    print(f"\n\n[{MODEL} · {time.time() - t0:.0f}s]")


def con_rag():
    emb = OllamaEmbeddings(model="bge-m3", base_url=BASE_URL)
    db = Chroma(collection_name="apuntes", embedding_function=emb,
                persist_directory="chroma_db")
    hits = db.similarity_search_with_score(question, k=K)
    context = "\n\n".join(
        f"--- Fragmento {i} ---\n{d.page_content}" for i, (d, _) in enumerate(hits, 1)
    )
    generate(SYSTEM_RAG, f"Fragmentos de los apuntes:\n\n{context}\n\nPregunta: {question}")
    print("Fuentes recuperadas:")
    for i, (d, dist) in enumerate(hits, 1):
        print(f"  [{i}] ({dist:.3f}) {d.metadata['archivo']} · {d.metadata['seccion']}")


def sin_rag():
    generate(SYSTEM_PLAIN, question)


print(f"Pregunta: {question}\n")
if "--comparar" in flags:
    print("=== SIN RAG ===")
    sin_rag()
    print("\n=== CON RAG ===")
    con_rag()
elif "--sin-rag" in flags:
    sin_rag()
else:
    con_rag()
