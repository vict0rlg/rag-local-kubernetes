import json
import time
from pathlib import Path

from rag_graph import K, MODEL, SYSTEM_RAG, db, llm

preguntas = json.loads(Path("eval/preguntas.json").read_text(encoding="utf-8"))
salida = Path(f"eval/gen_{MODEL.replace(':', '-')}_k{K}.jsonl")
salida.touch()


def leer():
    return [json.loads(l) for l in salida.read_text(encoding="utf-8").splitlines()
            if l.strip()]


hechas = {f["id"] for f in leer()}
print(f"Modelo {MODEL} · K={K} · ya hechas: {len(hechas)}", flush=True)

for p in preguntas:
    if p["id"] in hechas:
        continue
    hits = db.similarity_search_with_score(p["pregunta"], k=K)
    contexto = "\n\n".join(
        f"--- Fragmento {i} ---\n{d.page_content}" for i, (d, _) in enumerate(hits, 1)
    )
    user = f"Fragmentos de los apuntes:\n\n{contexto}\n\nPregunta: {p['pregunta']}"
    t0 = time.time()
    respuesta = llm.invoke([("system", SYSTEM_RAG), ("human", user)]).content
    seg = round(time.time() - t0)
    rechazo = "no aparece en los apuntes" in respuesta.lower()
    if p["tiene_respuesta"]:
        ok = (not rechazo) and p["literal"].lower() in respuesta.lower()
    else:
        ok = rechazo
    fila = {"id": p["id"], "pregunta": p["pregunta"],
            "tiene_respuesta": p["tiene_respuesta"], "ok": ok, "rechazo": rechazo,
            "seg": seg, "mejor": round(hits[0][1], 3), "respuesta": respuesta}
    with salida.open("a", encoding="utf-8") as f:
        f.write(json.dumps(fila, ensure_ascii=False) + "\n")
    print(f"{p['id']:>3} {'OK ' if ok else 'REV'} {seg:>4}s rechazo={rechazo!s:<5} "
          f"{p['pregunta'][:55]}", flush=True)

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
