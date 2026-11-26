import json
import sys
from pathlib import Path


def cargar(ruta):
    lines = Path(ruta).read_text(encoding="utf-8").splitlines()
    return {json.loads(l)["id"]: json.loads(l) for l in lines if l.strip()}


pregs = {p["id"]: p for p in json.loads(Path("eval/preguntas.json").read_text(encoding="utf-8"))}
sin = cargar("eval/gen_qwen2.5-7b_sin_rag.jsonl")
rag = cargar("eval/gen_qwen2.5-7b_k6.jsonl")
SOLO_REV = "--solo-rev" in sys.argv

for pid, p in pregs.items():
    s, r = sin[pid], rag[pid]
    if SOLO_REV and s["ok"]:
        continue
    print("=" * 72)
    print(f"#{pid} | {p['pregunta']}")
    if p["tiene_respuesta"]:
        print(f"Literal esperado: {p['literal']}")
    print(f"SIN RAG [{'OK' if s['ok'] else 'REV'}, {s['seg']}s]: {s['respuesta'].strip()}")
    print(f"CON RAG [{'OK' if r['ok'] else 'REV'}, {r['seg']}s]: {r['respuesta'].strip()}")
