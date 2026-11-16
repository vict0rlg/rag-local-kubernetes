import os
import re
import shutil
import sys
import time
from pathlib import Path

from langchain_chroma import Chroma
from langchain_core.documents import Document
from langchain_ollama import OllamaEmbeddings
from langchain_text_splitters import RecursiveCharacterTextSplitter

BASE_URL = os.getenv("OLLAMA_BASE_URL", "http://localhost:8081")
EMBED_MODEL = os.getenv("EMBED_MODEL", "bge-m3")
DB_DIR = os.getenv("CHROMA_DIR", "chroma_db")
CHUNK_SIZE = 800
CHUNK_OVERLAP = 100
HEADING = re.compile(r"^(#{1,3}) +(.+?)\s*$")

args = [a for a in sys.argv[1:] if not a.startswith("--")]
DOCS_DIR = Path(args[0] if args else "docs_propios")
DRY_RUN = "--dry-run" in sys.argv


def sections(text):
    """Secciones por encabezados # ## ### en columna 0 (ignora vallados)."""
    path, buf, out, in_fence = [], [], [], False

    def flush():
        body = "\n".join(buf).strip()
        if body:
            out.append((" > ".join(path) or "(inicio)", body))

    for line in text.splitlines():
        if line.startswith("```"):
            in_fence = not in_fence
        m = None if in_fence else HEADING.match(line)
        if m:
            flush()
            buf.clear()
            title = re.sub(r"\\(.)", r"\1", m.group(2))
            path[:] = path[: len(m.group(1)) - 1] + [title]
        buf.append(line)
    flush()
    return out


def main():
    files = sorted(DOCS_DIR.glob("*.md"))
    if not files:
        sys.exit(f"No hay .md en {DOCS_DIR}")
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=CHUNK_SIZE,
        chunk_overlap=CHUNK_OVERLAP,
        separators=["\n\n", "\n", " ", ""],
    )
    docs = []
    for f in files:
        for path, body in sections(f.read_text(encoding="utf-8")):
            for i, part in enumerate(splitter.split_text(body)):
                docs.append(
                    Document(
                        page_content=f"[{path}]\n{part}",
                        metadata={"archivo": f.name, "seccion": path, "parte": i},
                    )
                )
    sizes = sorted(len(d.page_content) for d in docs)
    print(f"{len(files)} fichero(s) -> {len(docs)} trozos "
          f"(mediana {sizes[len(sizes) // 2]} car., máx {sizes[-1]})")
    if DRY_RUN:
        for k in (0, len(docs) // 2, len(docs) - 1):
            print(f"\n--- trozo {k} ---\n{docs[k].page_content}")
        return
    shutil.rmtree(DB_DIR, ignore_errors=True)
    emb = OllamaEmbeddings(model=EMBED_MODEL, base_url=BASE_URL)
    db = Chroma(collection_name="apuntes", embedding_function=emb,
                persist_directory=DB_DIR)
    t0 = time.time()
    for i in range(0, len(docs), 16):
        db.add_documents(docs[i:i + 16])
        print(f"  {min(i + 16, len(docs))}/{len(docs)} ({time.time() - t0:.0f}s)",
              flush=True)
    print(f"Indexado en {time.time() - t0:.0f}s -> {DB_DIR}/")


main()
