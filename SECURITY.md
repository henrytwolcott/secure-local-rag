# 🛡️ Security Model

SecureRAG is designed for handling sensitive and regulated data in environments where cloud-based AI services are not permissible. This document outlines the threat model, privacy guarantees, and hardening recommendations.

---

## Threat Model

### What SecureRAG Protects Against

| Threat | Mitigation |
|--------|-----------|
| Data exfiltration to cloud AI providers | All inference is local via Ollama — no API keys, no cloud endpoints |
| Telemetry & usage tracking | All telemetry explicitly disabled across every component |
| Embedding leakage to third parties | Sentence Transformers runs locally — no calls to HuggingFace at runtime |
| Vector database phone-home | ChromaDB `anonymized_telemetry=False` enforced in code |
| Network-based data leakage | System operates on `localhost` only after initial setup |
| Accidental commit of sensitive data | `.gitignore` excludes `chroma_db/`, uploaded docs, and environment files |

### What SecureRAG Does NOT Protect Against

| Risk | Recommendation |
|------|---------------|
| Physical access to the host machine | Use full-disk encryption (FileVault on macOS, LUKS on Linux) |
| Malicious documents exploiting PDF/DOCX parsers | Only process trusted documents; keep dependencies updated |
| ChromaDB stored unencrypted on disk | Encrypt the `chroma_db/` directory or use an encrypted volume |
| Local network sniffing (Streamlit serves on 0.0.0.0) | Bind Streamlit to `localhost` only (configured by default) |
| Supply chain attacks via Python packages | Pin dependency versions; verify hashes; use `pip audit` |

---

## Telemetry Disabled — Component by Component

### 1. Ollama

```bash
export OLLAMA_ANALYTICS=false
```

Set in `start_rag.sh` before Ollama launches. Prevents anonymous usage reporting to Ollama servers.

### 2. Streamlit

Configured in `.streamlit/config.toml`:

```toml
[browser]
gatherUsageStats = false
```

Also enforced via environment variable:

```bash
export STREAMLIT_BROWSER_GATHER_USAGE_STATS=false
```

### 3. ChromaDB

Set programmatically in `vector_store.py`:

```python
chromadb.config.Settings(anonymized_telemetry=False)
```

### 4. HuggingFace / Sentence Transformers

```bash
export HF_HUB_DISABLE_TELEMETRY=1
```

After initial model download, set `TRANSFORMERS_OFFLINE=1` for full air-gap:

```bash
export TRANSFORMERS_OFFLINE=1
```

---

## Hardening Recommendations

### For Maximum Security (Air-Gapped Operation)

1. **Complete initial setup on a network-connected machine** (install packages, pull models)
2. **Disconnect from the internet**
3. **Set offline mode** in your environment:
   ```bash
   export TRANSFORMERS_OFFLINE=1
   export HF_HUB_OFFLINE=1
   ```
4. **Verify with the audit script**: `./verify_privacy.sh`

### For Ongoing Use

- Bind Streamlit to `127.0.0.1` only (default in our config)
- Do not expose port `8501` or `11434` to external networks
- Regularly run `pip audit` to check for dependency vulnerabilities
- Enable full-disk encryption on your host machine
- Consider encrypting the `chroma_db/` directory at rest
- Do not commit the `chroma_db/` folder or any uploaded documents to version control

### Network Monitoring (Optional)

To verify zero outbound traffic during operation:

```bash
# macOS — monitor outbound connections
sudo lsof -i -P | grep -E "(ollama|python|streamlit)" | grep -v localhost

# Linux — monitor with ss
ss -tnp | grep -E "(ollama|python)"
```

If the commands return no results, the system is operating in a fully local mode.

---

## Dependency Pinning

All dependencies in `requirements.txt` are pinned to specific versions to prevent supply chain attacks from compromised upstream packages. Before updating any dependency, verify the changelog and check for known vulnerabilities.

---

## Responsible Disclosure

If you discover a security issue in this project, please open a private issue or contact the maintainer directly. Do not disclose vulnerabilities publicly before a fix is available.
