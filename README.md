# 🔒 SecureRAG — Air-Gapped Local RAG System

> **A fully offline, privacy-first Retrieval-Augmented Generation system. No cloud. No APIs. No data leakage. Ever.**

SecureRAG is a document Q&A system designed for environments where **data privacy is non-negotiable**. Every component — the LLM, the embedding model, the vector database, and the interface — runs entirely on your local machine. Once set up, the system operates in a fully **air-gapped** configuration with zero outbound network traffic.

Built for professionals handling **sensitive financial data, legal documents, regulated industry reports**, and any use case where uploading documents to third-party services is not an option.

---

## 🛡️ Security Architecture

| Layer | Component | Privacy Guarantee |
|-------|-----------|-------------------|
| **LLM Inference** | Ollama (Llama 3.1 8B) | Runs locally — no API calls |
| **Embeddings** | Sentence Transformers (all-MiniLM-L6-v2) | Local model — no HuggingFace telemetry |
| **Vector Database** | ChromaDB | On-disk storage — `anonymized_telemetry=False` |
| **Interface** | Streamlit | Usage stats disabled via config |
| **Telemetry** | All components | Explicitly disabled at environment level |

**Zero external network calls during operation.** See [SECURITY.md](SECURITY.md) for a full threat model and hardening guide.

---

## ✨ Features

- **Document Upload** — Ingest PDF, DOCX, and TXT files through a web interface
- **Semantic Search** — Retrieve relevant document chunks using cosine similarity over dense embeddings
- **Cited Answers** — Every response includes source citations with document name and chunk reference
- **Conversation Memory** — Follow-up questions maintain context within a session
- **Knowledge Base Management** — View stats, list documents, and clear the knowledge base on demand
- **One-Command Launch** — Start the entire stack with a single terminal command

---

## 🚀 Quick Start

### Prerequisites

- **macOS or Linux** (tested on macOS 14+)
- **Python 3.10+** with conda
- **Ollama** installed ([ollama.com](https://ollama.com))
- ~8 GB RAM minimum (16 GB recommended)

### Installation

```bash
# 1. Clone the repository
git clone https://github.com/YOUR_USERNAME/secure-local-rag.git
cd secure-local-rag

# 2. Create conda environment
conda create -n myrag python=3.11 -y
conda activate myrag

# 3. Install dependencies (one-time internet required)
pip install -r requirements.txt

# 4. Pull the LLM model (one-time internet required)
ollama pull llama3.1:8b

# 5. Run the system
chmod +x start_rag.sh
./start_rag.sh
```

> ⚠️ **After steps 3 and 4, the system never needs internet again.** You can disconnect and operate fully offline.

### One-Command Launch (after setup)

```bash
# From anywhere in your terminal:
startrag
```

To enable this alias, add to your `~/.zshrc` or `~/.bashrc`:

```bash
alias startrag='cd /path/to/secure-local-rag && ./start_rag.sh'
```

---

## 🏗️ Architecture

```
┌─────────────────────────────────────────────────┐
│                  Streamlit UI                     │
│           (localhost:8501 — no internet)          │
├─────────────────────────────────────────────────┤
│                 RAG Assistant                     │
│        (orchestration & prompt construction)      │
├──────────────────┬──────────────────────────────┤
│  Document        │       Vector Store            │
│  Processor       │       (ChromaDB)              │
│  (chunking)      │   ┌──────────────────┐       │
│                  │   │ Sentence          │       │
│                  │   │ Transformers      │       │
│                  │   │ (local embeddings)│       │
│                  │   └──────────────────┘       │
├──────────────────┴──────────────────────────────┤
│                  Ollama LLM                       │
│          (localhost:11434 — local only)           │
└─────────────────────────────────────────────────┘
          🔒 ALL PROCESSING ON LOCALHOST
```

### Data Flow

1. **Upload** → Documents ingested via Streamlit sidebar
2. **Process** → Text extracted and split into overlapping 1000-char chunks
3. **Embed** → Each chunk converted to a 384-dimensional vector locally
4. **Store** → Vectors persisted in ChromaDB on disk (`./chroma_db/`)
5. **Query** → User question embedded, top-k similar chunks retrieved
6. **Generate** → Ollama produces an answer grounded in retrieved context
7. **Cite** → Sources displayed with document name and chunk reference

---

## 📁 Project Structure

```
secure-local-rag/
├── streamlit_rag_interface.py  # Main application interface
├── rag_assistant.py            # RAG orchestration & LLM integration
├── vector_store.py             # ChromaDB vector store management
├── document_processor.py       # Document parsing & text chunking
├── requirements.txt            # Python dependencies
├── start_rag.sh                # One-command launch script
├── verify_privacy.sh           # Telemetry audit script
├── .streamlit/
│   └── config.toml             # Streamlit privacy configuration
├── SECURITY.md                 # Threat model & hardening guide
├── ARCHITECTURE.md             # Technical deep-dive
├── LICENSE                     # MIT License
└── .gitignore                  # Prevents sensitive data from being committed
```

---

## 🔐 Privacy Verification

Run the built-in audit script to confirm all telemetry is disabled:

```bash
./verify_privacy.sh
```

Expected output:

```
[✓] Ollama telemetry: DISABLED
[✓] Streamlit usage stats: DISABLED
[✓] ChromaDB telemetry: DISABLED
[✓] HuggingFace telemetry: DISABLED
[✓] No outbound connections detected
```

---

## 🧰 Tech Stack

| Component | Role | Version |
|-----------|------|---------|
| [Ollama](https://ollama.com) | Local LLM serving | Latest |
| [Llama 3.1 8B](https://llama.meta.com) | Language model | 8B params |
| [ChromaDB](https://www.trychroma.com) | Vector database | 0.4+ |
| [Sentence Transformers](https://sbert.net) | Embedding model | all-MiniLM-L6-v2 |
| [Streamlit](https://streamlit.io) | Web interface | 1.28+ |
| [PyPDF2](https://pypdf2.readthedocs.io) | PDF text extraction | 3.0+ |
| [python-docx](https://python-docx.readthedocs.io) | DOCX text extraction | 0.8+ |

---

## ⚙️ Configuration

| Environment Variable | Default | Purpose |
|---------------------|---------|---------|
| `OLLAMA_ANALYTICS` | `false` | Disable Ollama telemetry |
| `ANONYMIZED_TELEMETRY` | `false` | Disable ChromaDB telemetry |
| `HF_HUB_DISABLE_TELEMETRY` | `1` | Disable HuggingFace telemetry |
| `STREAMLIT_BROWSER_GATHER_USAGE_STATS` | `false` | Disable Streamlit stats |
| `OLLAMA_HOST` | `http://localhost:11434` | Ollama endpoint (local only) |

All variables are set automatically by `start_rag.sh`.

---

## 🤝 Contributing

Contributions are welcome. Please ensure any additions maintain the **zero-telemetry, zero-outbound-traffic** guarantee. See [SECURITY.md](SECURITY.md) for requirements.

---

## 📄 License

MIT License — see [LICENSE](LICENSE) for details.

---

<p align="center">
  <b>Your documents. Your machine. Your answers.</b><br>
  <i>SecureRAG — because privacy isn't a feature, it's the architecture.</i>
</p>
