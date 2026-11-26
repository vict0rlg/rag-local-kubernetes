import json
import sys
import time
from pathlib import Path

from rag_graph import K, MODEL, SYSTEM_RAG, db, llm

SIN_RAG = "--sin-rag" in sys.argv
SYSTEM_PLAIN = "Responde en español, de forma breve y concreta."
preguntas = json.loads(Path("eval/preguntas.json").read_text(encoding="utf-8"))
sufijo = "sin_rag" if SIN_RAG else f"k{K}"
salida = Path(f"eval/gen_{MODEL.replace(':', '-')}_{sufijo}.jsonl")
salida.touch()


def leer():
    return [json.loads(l) for l in salida.read_text(encoding="utf-8").splitlines()
            if l.strip()]


hechas = {f["id"] for f in leer()}
modo = "SIN RAG" if SIN_RAG else f"K={K}"
print(f"Modelo {MODEL} · {modo} · ya hechas: {len(hechas)}", flush=True)

for p in preguntas:
    if p["id"] in hechas:
        continue
    if SIN_RAG:
        mejor = None
        msgs = [("system", SYSTEM_PLAIN), ("human", p["pregunta"])]
    else:
        hits = db.similarity_search_with_score(p["pregunta"], k=K)
        mejor = round(hits[0][1], 3)
        ctx = "\n\n".join(
            f"--- Fragmento {i} ---\n{d.page_content}" for i, (d, _) in enumerate(hits, 1)
        )
        user = f"Fragmentos de los apuntes:\n\n{ctx}\n\nPregunta: {p['pregunta']}"
        msgs = [("system", SYSTEM_RAG), ("human", user)]
    t0 = time.time()
    respuesta = llm.invoke(msgs).content
    seg = round(time.time() - t0)
    rechazo = "no aparece en los apuntes" in respuesta.lower()
    ok = ((not rechazo) and p["literal"].lower() in respuesta.lower()) if p["tiene_respuesta"] else rechazo
    fila = {"id": p["id"], "pregunta": p["pregunta"],
            "tiene_respuesta": p["tiene_respuesta"], "ok": ok, "rechazo": rechazo,
            "seg": seg, "mejor": mejor, "respuesta": respuesta}
    with salida.open("a", encoding="utf-8") as f:
        f.write(json.dumps(fila, ensure_ascii=False) + "\n")
    print(f"{p['id']:>3} {'OK ' if ok else 'REV'} {seg:>4}s {p['pregunta'][:55]}", flush=True)

filas = leer()
con = [f for f in filas if f["tiene_respuesta"]]
sin = [f for f in filas if not f["tiene_respuesta"]]
print("\nCon respuesta en los apuntes:")
print(f"  literal correcto: {sum(f['ok'] for f in con)}/{len(con)}")
print(f"  rechazos indebidos: {sum(f['rechazo'] for f in con)}/{len(con)}")
print("Sin respuesta en los apuntes:")
print(f"  rechazo correcto: {sum(f['ok'] for f in sin)}/{len(sin)}")
if filas:
    print(f"Tiempo medio por pregunta: {sum(f['seg'] for f in filas) / len(filas):.0f}s")
