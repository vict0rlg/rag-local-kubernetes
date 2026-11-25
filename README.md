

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
