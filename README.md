# Agentic RAG System

A production-grade mini Agentic RAG (Retrieval-Augmented Generation) system aligned with the practical assignment (**Agentic RAG + Data Pipeline + Conversational Flow**). It uses Python with **LangChain-free** agents (direct Ollama HTTP APIs), **Qdrant** for vectors, optional **Redis** for caching, and **Streamlit** for the UI.

## UI preview

Streamlit chat: ask questions with **Answer** and **Sources** from your ingested PDFs and URLs.

<p align="center">
  <img src="docs/images/streamlit-ui-screenshot.png" alt="Streamlit RAG chat — question, Answer, and Sources" width="92%">
</p>

### Quick start (clone from GitHub)

1. Install [Python 3.10+](https://www.python.org/downloads/) and [Ollama](https://ollama.com) — start the Ollama application before pulls.
2. Clone the repo and from the **repository root** run **one** launcher:
   - **CMD:** `run.bat`
   - **PowerShell:** `.\run.ps1`  
     (first time on Windows you may need: `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`)
   - **Linux / macOS / Git Bash:** `chmod +x run.sh && ./run.sh`

What they do **in order:** create `venv` → `pip install -r requirements.txt` → copy/create `.env` from `.env.example` → `ollama pull` (three models) → **`python scripts/run_pipeline.py`** → **`python scripts/test_system.py`** → **`streamlit run ui/streamlit_app.py`** (browser: **http://localhost:8501**).

Add your PDFs under `data/pdfs/` and URLs in `data/urls.txt` (sample lines may exist). If the pipeline step errors (e.g. embedded Qdrant locked), stop Streamlit/other Python using the project and run **`python scripts/run_pipeline.py`** again or use **Run Pipeline** in the sidebar.

## Compliance with `Practical_Task.docx` (green flag)

The codebase implements the specification end-to-end: **data pipeline (PDF + URL → chunk → embed → vector DB)**, **two-agent reasoning (Retrieval → Answering)** with **conversation memory**, **context-aware retrieval**, **retry + fallback when nothing relevant is found**, **stopping rules**, and **combined memory + RAG** for questions about prior chat. Output follows **`Answer:` / `Sources:`** as required.

| Requirement (brief) | Status |
|----------------------|--------|
| Ingest PDF + website URL | `data/pdfs/`, `data/urls.txt`, `scripts/run_pipeline.py` |
| Extract, clean, normalize, chunk, embed, store in open-source vector DB | `app/pipeline/*`, `app/vectorstore/qdrant_store.py` |
| Metadata: source type, file/URL, chunk ID, text length | Payload in Qdrant upsert |
| Conversation memory (user + final answers only in history) | `MemoryAgent` stores Q/A pairs; summaries omit “internal reasoning” |
| Retrieval uses current query + memory (+ optional reformulated query) | `reformulate_query` in `RetrievalAgent` |
| Retrieval Agent: search, retry (reformulated → original), fallback message | `app/agents/retrieval_agent.py`, `app/main.py` |
| Answering Agent: citations from metadata, contradictions, graceful no-chunk replies | `app/agents/answering_agent.py` |
| Stopping: goodbye / repeat / no chunks after retry / (optional completeness) | Exit phrases, repeat detection, consecutive retrieval failures |
| Past conversation retrieval: priority memory → vectors → fallback | Answering prompt order + memory in `answer(..., memory=)` |
| Output format: `Answer:` and numbered `Sources:` | `AnsweringAgent` |

**Stack note:** The brief allows LangChain / LangGraph / pure Python agents; this project uses **pure Python agents** with Ollama. Vector DB preference is **Qdrant** (embedded local or server). Embeddings use the open-source model **`nomic-embed-text`** via Ollama (fits “BGE / Instructor / SBERT”-class open models).

## Extra capabilities (beyond the Word brief)

These are intentional additions, not substitutions:

- **Embedded Qdrant** (`QDRANT_USE_EMBEDDED=true`): no Docker required; default data dir `~/.viitorcloud_rag/qdrant_data` (override with `QDRANT_LOCAL_PATH`).
- **MemoryAgent summarization** (`phi3:mini`): rolling summary after enough turns, plus recent Q/A window for retrieval and answering.
- **Redis cache**: embedding and final-answer caching with graceful disable if Redis is down.
- **Streamlit UI** with **Run Pipeline** from the sidebar.
- **Repeat-query detection** via embedding cosine similarity (assignment text suggests handling repeats; this implements it explicitly).

## Architecture

```
User Query
    |
    v
ConversationEngine (app/main.py)
    |
    ├── MemoryAgent      → rolling summary via phi3:mini
    ├── RetrievalAgent   → query reformulation + Qdrant search
    └── AnsweringAgent   → structured answer + citations via mistral:7b
```

## Agent Flow

```
[User Input]
     |
     v
[Exit Check] → "bye/done/thanks" → End Session
     |
     v
[Redis Cache Check] → Hit → Return Cached Answer
     |
     v
[Repeat Detection] → Similar Query → Return Previous Answer
     |
     v
[Memory Agent] → Get Conversation Summary
     |
     v
[Retrieval Agent]
   1. Reformulate query with memory context
   2. Embed query → Qdrant cosine search
   3. If no results → retry with original query
   4. If still empty → increment failure counter; two consecutive failures → fallback line
     |
     v
[Answering Agent]
   1. Build context from chunks + conversation memory (memory first, then KB)
   2. Generate answer via mistral:7b
   3. Attach source citations
     |
     v
[Memory Update] + [Cache Result]
     |
     v
[Response to User]
```

## Prerequisites

- Python 3.10+
- [Ollama](https://ollama.com) running locally
- Qdrant: **embedded** (default) **or** [Qdrant](https://qdrant.tech) in Docker
- [Redis](https://redis.io) optional (caching); the app runs if Redis is unavailable

## Setup

### 1. Pull Ollama models

```bash
ollama pull mistral:7b-instruct
ollama pull nomic-embed-text
ollama pull phi3:mini
```

### 2. Start services (optional / server Qdrant)

```bash
# Qdrant server (only if QDRANT_USE_EMBEDDED=false)
docker run -p 6333:6333 qdrant/qdrant

# Redis (optional)
docker run -p 6379:6379 redis:alpine
```

### 3. Install dependencies

```bash
python -m venv venv
venv\Scripts\activate        # Windows
pip install -r requirements.txt
```

### 4. Configure environment

Copy or edit `.env`. Defaults: embedded Qdrant at `~/.viitorcloud_rag/qdrant_data`, Ollama at `http://localhost:11434`.

## Running

### Step 1: Add your data

- Drop PDFs into `data/pdfs/`
- Add URLs to `data/urls.txt` (one per line)

### Step 2: Run the pipeline

```bash
python scripts/run_pipeline.py
```

### Step 3: Launch the UI

```bash
streamlit run ui/streamlit_app.py
```

Or use the **Run Pipeline** button inside the UI.

## Testing

```bash
pytest scripts/test_system.py -v
```

Or:

```bash
python scripts/test_system.py
```

Full end-to-end checks require Ollama models and (for retrieval tests) an indexed Qdrant collection.

## Stopping conditions

| Trigger | Behavior |
|---------|----------|
| "bye / done / thanks" (and similar) | Session ends gracefully |
| Repeated semantically similar question | Prior answer reused |
| Two consecutive retrieval failures (after internal retry) | Fallback line per brief |
| Redis TTL | Cache expires after 1 hour |

## Performance

- Redis caching avoids redundant embeddings and duplicate answers
- Batch embedding (16 at a time)
- Query reformulation reduces irrelevant retrievals
- Target response time: under ~10 seconds on typical hardware
