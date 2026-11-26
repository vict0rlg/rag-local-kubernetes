# RAG local sobre Kubernetes (`rag-local-kubernetes`)

Asistente **RAG** que responde preguntas de ciberseguridad **solo con mis apuntes de laboratorio**, citando la sección de origen y ejecutándose en local sobre Kubernetes, sin GPU ni APIs de pago.

> **Estado:** Primera versión funcional con evaluación medida. Pendiente añadir ejemplos en `docs_ejemplo/` y desplegar la app en el clúster.

## Qué es y qué no es

* **Qué es:** RAG con **Ollama**, **Kubernetes (`kind`)**, **Chroma**, **LangChain** y **LangGraph** para medir qué aporta y cuánto tarda añadir recuperación a un modelo 7B en CPU.
* **Qué no es:** No es un sistema en producción ni verdad externa; mide **fidelidad al documento**.

## Arquitectura

Dos capas conectadas mediante la API compatible con OpenAI de Ollama (`http://localhost:8081`):

1. **Kubernetes (`kind`):** Clúster `local-llm` con Ollama (`0.40.13`) en el namespace `llm` y PVC de `20 Gi`. Ejecuta `qwen2.5:7b` (`8 Gi` request, `12 Gi` límite, `OLLAMA_CONTEXT_LENGTH=8192`) y `bge-m3`.
2. **Pipeline Python:** `ingest.py` trocea Markdown por encabezados (~800 caracteres, 100 de solape) respetando bloques de código; `ask.py` y `rag_graph.py` consultan con prompt estricto (`temperature=0`).

### Flujo del grafo (`docs/grafo.mmd`)

~~~mermaid
---
config:
  flowchart:
    curve: linear
---
graph TD;
	__start__([<p>__start__</p>]):::first
	retrieve(retrieve)
	generate(generate)
	reject(reject)
	__end__([<p>__end__</p>]):::last
	__start__ --> retrieve;
	retrieve -.-> generate;
	retrieve -.-> reject;
	generate --> __end__;
	reject --> __end__;
	classDef default fill:#f2f0ff,line-height:1.2
	classDef first fill-opacity:0
	classDef last fill:#bfb6fc

~~~

## Cómo reproducirlo

Requisitos: Docker, `kind` (`v0.33.0`), `kubectl` (`v1.37.2`), `uv` y Python `3.12`. Tras desplegar Ollama siguiendo la guía de [Alex Jones](https://axjns.dev/blog/k8s-local-llm) (`kindest/node:v1.37.0`, `qwen2.5:7b`, `8Gi`/`12Gi`, `OLLAMA_CONTEXT_LENGTH=8192`):

~~~bash
kubectl -n llm exec deploy/ollama -- ollama pull bge-m3
kubectl -n llm port-forward svc/ollama 8081:80

git clone git@github.com:vict0rlg/rag-local-kubernetes.git
cd rag-local-kubernetes
uv sync
uv run python ingest.py ruta/a/tus_markdowns
uv run python ask.py --comparar --k=6 "¿Cómo desactivo la autenticación por contraseña en SSH?"
~~~

Variables: `OLLAMA_BASE_URL` (`http://localhost:8081`), `OLLAMA_MODEL` (`qwen2.5:7b`), `EMBED_MODEL` (`bge-m3`), `CHROMA_DIR` (`chroma_db`), `MAX_TOKENS` (`400`), `K` (`4`), `DIST_MAX` (`1.1`).

## Decisiones y evaluación

* **Solo CPU y `bge-m3`:** VirtualBox no expone GPU; modelo multilingüe por estar el texto en español.
* **Umbral desactivado (`DIST_MAX=1.1`):** Las distancias L2 se solapan; el rechazo recae en el prompt estricto.

Evaluado sobre **25 preguntas** (`eval/preguntas.json`, fuera del repo): **21 con respuesta** en el cuaderno y **4 fuera de temario** (Kubernetes, Nginx, SELinux, WireGuard), comparando el modelo solo (`eval_generacion.py --sin-rag`) frente al RAG (`K=6`) con `comparar_eval.py`.

### 1. Recuperación (`bge-m3` + Chroma)

| Configuración | Sección correcta | Literal exacto | Notas |
| :--- | :---: | :---: | :--- |
| **`K=4`** | 19 / 21 | 18 / 21 | Falla pregunta 5 (`MaxAuthTries` recomendado) y 2 de detalle |
| **`K=6`** | **20 / 21** | **20 / 21** | Recupera todo salvo pregunta 5 (mejor distancia `1,047`) |

### 2. Comparativa Sin RAG vs. Con RAG (`qwen2.5:7b` en CPU, 25 preguntas)

| Métrica | Sin RAG (LLM solo) | Con RAG (`K=6`) | Diferencia |
| :--- | :---: | :---: | :--- |
| **Acierto exacto (filtro automático, /21)** | 5 / 21 (23,8 %) | **17 / 21 (81,0 %)** | +12 preguntas |
| **Fiel al laboratorio (revisión manual, /21)** | 5 / 21 (23,8 %) | **18 / 21 (85,7 %)** | +13 preguntas |
| **Válidas en Linux general pero distintas (/21)** | 2 / 21 (#8, #16) | 1 / 21 (#16, incompleta) | — |
| **Respuestas genéricas sin datos del lab (/21)** | 8 / 21 | **0 / 21** | Ancla rutas y valores |
| **Errores graves o alucinaciones (/21)** | 6 / 21 | **0 / 21** (2 rechazos: #5, #20) | Elimina alucinaciones |
| **Rechazo fuera de temario (/4)** | 0 / 4 | **4 / 4** (`"No aparece..."`) | Evita inventar |
| **Tiempo medio por pregunta (25)** | **62 s** | 109,68 s | 1,77× más lento |

### 3. Hallazgos, entorno y próximos pasos

* **Qué falla sin RAG:** En 6/21 inventa comandos o reglas (invierte la precedencia de `sshd_config.d`, confunde SSH con Apache, niega `john.pot`, inventa el paquete `pwquality` y confunde el *sticky bit*); en 8/21 da respuestas genéricas (`RSA`, `/etc/ssh/sshd_config`, `minlen=8` en vez de `12`, `MaxAuthTries` 4–6 en vez de `3`, omite `Lynis`).
* **Límites observados:** La distancia L2 no separa (`0,48–1,05` vs. `0,90–1,00`); recuperar no garantiza usar (en #20 `ubuntu-desktop-minimal` sale 2.º con `0,818` pero la rechaza); repetir consulta bajó de `87 s` a `4 s` por caché.
* **Entorno y próximos pasos:** VirtualBox Ubuntu `22.04.5` (6 vCPUs, ~32 GB RAM), `qwen2.5:7b` a **~2,1–4,9 tokens/s**. Pendiente: ejemplos OWASP en `docs_ejemplo/`, FastAPI en `kind` y búsqueda híbrida.
## Créditos y licencias

### Despliegue del LLM en Kubernetes

El despliegue de Ollama en un clúster kind sigue la guía de **Alex Jones**:

- Artículo: [From Zero to Serving a Model on Kubernetes, on Your Own Machine](https://axjns.dev/blog/k8s-local-llm)
- Repositorio: [AlexsJones/axjns-k8s-local-llm](https://github.com/AlexsJones/axjns-k8s-local-llm), con licencia Apache 2.0 según indica su autor (consulta el `LICENSE` del repositorio para los términos exactos).

**Este repositorio no incluye ni redistribuye ficheros de su proyecto.** Para reproducir el despliegue hay que clonar su repositorio y aplicar los cambios que indico en "Cómo reproducirlo" sobre su manifiesto; esos ficheros y sus cambios quedan sujetos a su licencia. Las medidas, la evaluación y el código de la app (`ingest.py`, `ask.py`, `rag_graph.py` y el resto) son trabajo mío.

### Herramientas

- [llmfit](https://github.com/AlexsJones/llmfit) (MIT), también de Alex Jones, para estimar qué modelos caben en la máquina.
- [Ollama](https://ollama.com), [kind](https://kind.sigs.k8s.io), [LangChain](https://github.com/langchain-ai/langchain), [LangGraph](https://github.com/langchain-ai/langgraph), [Chroma](https://www.trychroma.com) y [uv](https://github.com/astral-sh/uv), cada uno bajo su propia licencia.
- Modelos: Qwen2.5 (generación) y `bge-m3` (embeddings), cada uno bajo la licencia de su autor.

### Licencia de este repositorio

El código de este repositorio se distribuye bajo licencia MIT (ver `LICENSE`). Mis apuntes de clase no se incluyen y no están cubiertos por esta licencia.
