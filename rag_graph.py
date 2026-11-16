import os
import sys
import time
from typing import TypedDict

from langchain_chroma import Chroma
from langchain_ollama import ChatOllama, OllamaEmbeddings
from langgraph.graph import END, START, StateGraph

BASE_URL = os.getenv("OLLAMA_BASE_URL", "http://localhost:8081")
MODEL = os.getenv("OLLAMA_MODEL", "qwen2.5:7b")
MAX_TOKENS = int(os.getenv("MAX_TOKENS", "400"))
K = int(os.getenv("K", "4"))
DIST_MAX = float(os.getenv("DIST_MAX", "1.1"))

SYSTEM_RAG = (
    "Eres un asistente que responde preguntas sobre unos apuntes de ciberseguridad. "
    "Responde SOLO con la información de los fragmentos proporcionados. "
    "Si la respuesta no aparece en los fragmentos, responde exactamente: "
    "'No aparece en los apuntes.' y no inventes nada. "
    "Copia los comandos, rutas y valores literalmente, sin modificarlos. "
    "Si los fragmentos contienen un aviso sobre un riesgo (por ejemplo, perder el acceso), "
    "inclúyelo. Responde en español, de forma breve y concreta."
)


class State(TypedDict, total=False):
    question: str
    hits: list
    answer: str


emb = OllamaEmbeddings(model="bge-m3", base_url=BASE_URL)
db = Chroma(collection_name="apuntes", embedding_function=emb,
            persist_directory="chroma_db")
llm = ChatOllama(model=MODEL, base_url=BASE_URL, temperature=0, num_predict=MAX_TOKENS)


def retrieve(state: State):
    return {"hits": db.similarity_search_with_score(state["question"], k=K)}


def route(state: State):
    best = min(dist for _, dist in state["hits"])
    return "generate" if best <= DIST_MAX else "reject"


def generate(state: State):
    context = "\n\n".join(
        f"--- Fragmento {i} ---\n{d.page_content}"
        for i, (d, _) in enumerate(state["hits"], 1)
    )
    user = f"Fragmentos de los apuntes:\n\n{context}\n\nPregunta: {state['question']}"
    parts = []
    for chunk in llm.stream([("system", SYSTEM_RAG), ("human", user)]):
        print(chunk.content, end="", flush=True)
        parts.append(chunk.content)
    print()
    return {"answer": "".join(parts)}


def reject(state: State):
    print("No aparece en los apuntes.")
    return {"answer": "No aparece en los apuntes."}


builder = StateGraph(State)
builder.add_node("retrieve", retrieve)
builder.add_node("generate", generate)
builder.add_node("reject", reject)
builder.add_edge(START, "retrieve")
builder.add_conditional_edges(
    "retrieve", route, {"generate": "generate", "reject": "reject"}
)
builder.add_edge("generate", END)
builder.add_edge("reject", END)
graph = builder.compile()

if __name__ == "__main__":
    if "--mermaid" in sys.argv:
        print(graph.get_graph().draw_mermaid())
        sys.exit()
    question = " ".join(a for a in sys.argv[1:] if not a.startswith("--"))
    if not question:
        sys.exit('Uso: uv run python rag_graph.py "pregunta"')
    print(f"Pregunta: {question}\n")
    t0 = time.time()
    final = graph.invoke({"question": question})
    best = min(dist for _, dist in final["hits"])
    ruta = "generate" if best <= DIST_MAX else "reject"
    print(f"\n[{MODEL} · {time.time() - t0:.0f}s · mejor distancia {best:.3f} "
          f"· umbral {DIST_MAX} · ruta: {ruta}]")
    print("Fuentes recuperadas:")
    for i, (d, dist) in enumerate(final["hits"], 1):
        print(f"  [{i}] ({dist:.3f}) {d.metadata['archivo']} · {d.metadata['seccion']}")
