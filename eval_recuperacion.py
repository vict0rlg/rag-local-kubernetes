import json
import os
from pathlib import Path

from langchain_chroma import Chroma
from langchain_ollama import OllamaEmbeddings

BASE_URL = os.getenv("OLLAMA_BASE_URL", "http://localhost:8081")
KS = (4, 6)

emb = OllamaEmbeddings(model="bge-m3", base_url=BASE_URL)
db = Chroma(collection_name="apuntes", embedding_function=emb,
            persist_directory="chroma_db")
preguntas = json.loads(Path("eval/preguntas.json").read_text(encoding="utf-8"))


def cuerpo(doc):
    return doc.page_content.split("\n", 1)[-1]


def primera(hits, test):
    return next((i for i, (d, _) in enumerate(hits, 1) if test(d)), None)


filas = []
print(" id  dist  sec  lit  pregunta")
for p in preguntas:
    hits = db.similarity_search_with_score(p["pregunta"], k=max(KS))
    fila = {"id": p["id"], "pregunta": p["pregunta"],
            "tiene_respuesta": p["tiene_respuesta"], "mejor": hits[0][1],
            "pos_seccion": None, "pos_literal": None}
    if p["tiene_respuesta"]:
        fila["pos_seccion"] = primera(
            hits, lambda d: any(s in d.metadata["seccion"] for s in p["secciones"]))
        fila["pos_literal"] = primera(hits, lambda d: p["literal"] in cuerpo(d))
    filas.append(fila)
    sec = fila["pos_seccion"] or "-"
    lit = fila["pos_literal"] or "-"
    print(f"{p['id']:>3}  {fila['mejor']:.3f}  {sec:>3}  {lit:>3}  {p['pregunta'][:58]}",
          flush=True)

con = [f for f in filas if f["tiene_respuesta"]]
sin = [f for f in filas if not f["tiene_respuesta"]]

print("\nRecuperación (preguntas con respuesta):")
for k in KS:
    s = sum(1 for f in con if f["pos_seccion"] and f["pos_seccion"] <= k)
    l = sum(1 for f in con if f["pos_literal"] and f["pos_literal"] <= k)
    print(f"  K={k}: sección correcta {s}/{len(con)} · literal presente {l}/{len(con)}")

print("\nUmbral sobre la distancia del mejor trozo:")
print("  umbral  con_respuesta_rechazadas  sin_respuesta_aceptadas")
for t in (0.80, 0.84, 0.88, 0.90, 0.92, 0.94, 0.96, 1.00):
    rech = sum(1 for f in con if f["mejor"] > t)
    acep = sum(1 for f in sin if f["mejor"] <= t)
    print(f"  {t:.2f}    {rech:>3}/{len(con)}                     {acep}/{len(sin)}")

Path("eval/resultados_recuperacion.json").write_text(
    json.dumps(filas, ensure_ascii=False, indent=2), encoding="utf-8")
