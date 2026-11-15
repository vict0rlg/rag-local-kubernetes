import os
import sys

from langchain_ollama import ChatOllama

MODEL = os.getenv("OLLAMA_MODEL", "llama3.2:3b")
BASE_URL = os.getenv("OLLAMA_BASE_URL", "http://localhost:8081")

llm = ChatOllama(model=MODEL, base_url=BASE_URL, temperature=0)

pregunta = " ".join(sys.argv[1:]) or "Explica qué es un firewall en tres frases."
print(f"[{MODEL}] {pregunta}\n")
for chunk in llm.stream(pregunta):
    print(chunk.content, end="", flush=True)
print()
