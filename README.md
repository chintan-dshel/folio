# Folio — Research Intelligence

A local-first PDF research assistant with real synthesis.
Upload documents. Ask questions. Extract themes. Compare sources. Find contradictions.

---

## What it does

| Feature | Description |
|---------|-------------|
| Q&A | Ask questions about your PDFs. Answers stream in real time with page-level sources. |
| Key Themes | Extract the 5 most important themes across all uploaded documents. |
| Compare | Analyse how documents agree and disagree on any topic you name. |
| Contradictions | Surface tensions and inconsistencies between sources. |

---

## Quick Start (Claude API — recommended)

1. Install Python 3.10+ from [python.org](https://python.org)
2. Get a free Anthropic API key from [console.anthropic.com](https://console.anthropic.com)
3. Double-click `Run-Folio.bat`
4. Paste your API key in the sidebar
5. Upload PDFs → Process → Ask

No Ollama needed. Embeddings run locally via a built-in ONNX model (downloads ~80 MB on first use).

---

## Local Ollama Mode (fully offline)

For users who cannot send data to external APIs:

1. Install [Ollama](https://ollama.com)
2. Pull the required models:
   ```
   ollama pull llama3.2
   ollama pull mxbai-embed-large
   ```
3. Double-click `Run-Folio.bat`
4. Select **Local Ollama** in the sidebar
5. Click **Test Ollama connection** to verify setup

---

## Architecture

```
folio/
├── app.py              ← Streamlit UI (Q&A + Synthesis tabs)
├── core/
│   ├── models.py       ← LLM clients, embeddings factory, streaming
│   ├── ingestion.py    ← PDF loading, chunking, vector store (Chroma)
│   └── retrieval.py    ← Retrieval helpers and synthesis prompt builders
├── tests/
│   ├── qa_checklist.md ← 30+ functional QA test cases
│   └── uat_personas.md ← UAT scenarios for 5 user personas
└── chroma_db/          ← Created at runtime (gitignored)
```

### Design decisions

- **Absolute path for Chroma** — anchored to the `folio/` directory so the app works regardless of where `streamlit run` is invoked from.
- **ChromaDB's built-in ONNX embeddings** — used in Claude API mode so no Ollama is required for the portfolio demo path.
- **Multi-query retrieval for synthesis** — four sweep queries per synthesis request to ensure broad document coverage, not just top-k global similarity.
- **Streaming first** — all LLM output streams; no spinner-then-dump pattern.
- **Deprecated chains removed** — uses `langchain_core` prompt templates + direct retriever invoke; no `RetrievalQA` chain.

---

## Requirements

```
streamlit, anthropic, langchain-core, langchain-text-splitters,
langchain-community, langchain-ollama, langchain-chroma, chromadb, pypdf
```

See `requirements.txt` for pinned versions.
