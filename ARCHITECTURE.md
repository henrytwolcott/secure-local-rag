# 🏗️ Architecture

## System Overview

SecureRAG implements a standard Retrieval-Augmented Generation pipeline with the critical distinction that **every component runs locally**. There are no cloud dependencies at runtime.

---

## Component Responsibilities

| Module | File | Role |
|--------|------|------|
| **Interface** | `streamlit_rag_interface.py` | Web UI for document upload, chat, and knowledge base management |
| **Orchestrator** | `rag_assistant.py` | Coordinates retrieval and generation; manages conversation history |
| **Vector Store** | `vector_store.py` | Wraps ChromaDB for embedding storage and similarity search |
| **Document Processor** | `document_processor.py` | Extracts text from PDF/DOCX/TXT and splits into overlapping chunks |

---

## Document Ingestion Pipeline

```
Upload (PDF / DOCX / TXT)
        │
        ▼
  Text Extraction
  (PyPDF2 / python-docx / plain read)
        │
        ▼
  Chunking
  (1000 chars, 200 char overlap)
        │
        ▼
  Embedding
  (Sentence Transformers — all-MiniLM-L6-v2)
  Produces 384-dimensional vectors
        │
        ▼
  Storage
  (ChromaDB — persisted to ./chroma_db/)
```

**Chunking strategy**: Fixed-size character windows with overlap ensure that semantic meaning spanning chunk boundaries is preserved in at least one chunk. The 200-character overlap was chosen to balance retrieval quality with storage efficiency.

---

## Query Pipeline

```
User Question
        │
        ▼
  Embed Query
  (same Sentence Transformers model)
        │
        ▼
  Similarity Search
  (ChromaDB cosine similarity — top 5 chunks)
        │
        ▼
  Prompt Construction
  "Based on these documents: [retrieved context]
   Answer: [user question]"
        │
        ▼
  LLM Generation
  (Ollama — Llama 3.1 8B on localhost:11434)
        │
        ▼
  Response + Source Citations
  (displayed in Streamlit interface)
```

---

## Embedding Model

The system uses **all-MiniLM-L6-v2** from the Sentence Transformers library. This model produces 384-dimensional dense vectors and is optimized for semantic similarity tasks. It runs entirely in-process — no server, no API, no network calls after the initial download.

The model is cached locally in `~/.cache/huggingface/` after the first run.

---

## Vector Storage

ChromaDB stores embeddings and metadata in a persistent SQLite-backed directory (`./chroma_db/`). Each document chunk is stored with:

- The embedding vector (384 floats)
- The original text content
- Metadata: filename, chunk index

Similarity search uses cosine distance, returning the top-k most relevant chunks for a given query embedding.

---

## LLM Integration

Ollama serves the Llama 3.1 8B model via a local HTTP API on `localhost:11434`. The RAG assistant sends prompts that include:

1. A system instruction to answer based on provided context
2. The retrieved document chunks as context
3. The user's question
4. Conversation history for follow-up questions

No conversation data or prompts leave the machine.
