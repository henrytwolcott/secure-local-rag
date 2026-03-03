"""
SecureRAG — Streamlit Interface
Local RAG system with document upload, semantic search, and cited answers.

🔒 All processing happens on localhost. No data leaves your machine.
"""

import os
import sys
import tempfile

# =========================================================================
# PRIVACY: Disable ALL telemetry before importing any libraries
# =========================================================================
os.environ["OLLAMA_ANALYTICS"] = "false"
os.environ["OLLAMA_TELEMETRY"] = "false"
os.environ["ANONYMIZED_TELEMETRY"] = "false"
os.environ["HF_HUB_DISABLE_TELEMETRY"] = "1"
os.environ["STREAMLIT_BROWSER_GATHER_USAGE_STATS"] = "false"
os.environ["STREAMLIT_TELEMETRY"] = "false"
# =========================================================================

import streamlit as st
from rag_assistant import RAGAssistant


# ---------------------------------------------------------------------------
# Session state
# ---------------------------------------------------------------------------

def init_session():
    defaults = {
        "messages": [],
        "rag_assistant": None,
        "rag_mode": True,
    }
    for key, val in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = val


@st.cache_resource
def get_rag_assistant(model_name: str = "llama3.1:8b") -> RAGAssistant:
    return RAGAssistant(llm_model=model_name)


# ---------------------------------------------------------------------------
# UI
# ---------------------------------------------------------------------------

def main():
    st.set_page_config(page_title="SecureRAG", page_icon="🔒", layout="wide")
    init_session()

    # --- Sidebar -----------------------------------------------------------
    with st.sidebar:
        st.markdown("## 🔒 SecureRAG")
        st.caption("100 % Local · Air-Gapped · Private")

        st.markdown("---")

        # Model selector
        selected_model = st.selectbox(
            "LLM Model",
            ["llama3.1:8b", "llama3.1:70b", "mistral", "gemma2"],
            index=0,
        )

        # RAG toggle
        st.session_state.rag_mode = st.toggle("📚 RAG Mode", value=True)

        st.markdown("---")

        # Document upload
        st.markdown("### 📄 Upload Documents")
        uploaded_files = st.file_uploader(
            "Choose files",
            type=["pdf", "docx", "txt"],
            accept_multiple_files=True,
            label_visibility="collapsed",
        )

        if uploaded_files and st.button("⚡ Process Documents", use_container_width=True):
            if st.session_state.rag_assistant is None:
                with st.spinner("Initialising RAG system…"):
                    st.session_state.rag_assistant = get_rag_assistant(selected_model)

            for uploaded_file in uploaded_files:
                with st.spinner(f"Processing {uploaded_file.name}…"):
                    with tempfile.NamedTemporaryFile(delete=False, suffix=os.path.splitext(uploaded_file.name)[1]) as tmp:
                        tmp.write(uploaded_file.getvalue())
                        tmp_path = tmp.name

                    result = st.session_state.rag_assistant.add_document(tmp_path, uploaded_file.name)
                    os.unlink(tmp_path)

                    if result["status"] == "success":
                        st.success(f"✓ {uploaded_file.name} — {result['chunks_added']} chunks")
                    else:
                        st.error(f"✗ {uploaded_file.name}: {result['message']}")

            st.balloons()

        st.markdown("---")

        # Knowledge base stats
        st.markdown("### 📊 Knowledge Base")
        if st.session_state.rag_assistant is not None:
            stats = st.session_state.rag_assistant.get_stats()
            col1, col2 = st.columns(2)
            col1.metric("Documents", stats["total_documents"])
            col2.metric("Chunks", stats["total_chunks"])

            if stats["documents"]:
                with st.expander("📋 Document List"):
                    for doc in stats["documents"]:
                        st.text(f"• {doc}")

            if st.button("🗑️ Clear Knowledge Base", use_container_width=True):
                st.session_state.rag_assistant.clear_knowledge_base()
                st.success("Knowledge base cleared.")
                st.rerun()
        else:
            st.info("No documents uploaded yet.")

        st.markdown("---")

        # Privacy status
        st.markdown("### 🔒 Privacy Status")
        st.success("✓ All processing is local")
        st.info("No data leaves your machine")

        st.markdown("---")
        if st.button("🗑️ Clear Conversation", use_container_width=True):
            st.session_state.messages = []
            if st.session_state.rag_assistant:
                st.session_state.rag_assistant.reset_conversation()
            st.rerun()

    # --- Main chat area ----------------------------------------------------
    st.title("🔒 SecureRAG")
    st.caption("Upload documents and ask questions — fully offline & private")

    if st.session_state.rag_mode:
        st.info("🔍 RAG Mode — answers grounded in your uploaded documents")
    else:
        st.info("💬 Chat Mode — general conversation (no document context)")

    # Display history
    for msg in st.session_state.messages:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])
            if "sources" in msg and msg["sources"]:
                with st.expander(f"📚 Sources ({len(msg['sources'])})"):
                    for i, src in enumerate(msg["sources"]):
                        st.markdown(f"**{i + 1}. {src['filename']}** (Chunk {src['chunk']})")
                        st.text(src["text_preview"])
                        st.markdown("---")

    # Chat input
    if prompt := st.chat_input("Ask me anything about your documents…"):
        if st.session_state.rag_assistant is None:
            with st.spinner("Initialising RAG system…"):
                st.session_state.rag_assistant = get_rag_assistant(selected_model)

        st.session_state.messages.append({"role": "user", "content": prompt})
        with st.chat_message("user"):
            st.markdown(prompt)

        with st.chat_message("assistant"):
            placeholder = st.empty()
            try:
                if st.session_state.rag_mode:
                    with st.spinner("Searching documents…"):
                        result = st.session_state.rag_assistant.query_with_context(prompt, n_results=5, include_sources=True)
                    answer = result["answer"]
                    sources = result.get("sources", [])
                    placeholder.markdown(answer)

                    if sources:
                        with st.expander(f"📚 Sources ({len(sources)})"):
                            for i, src in enumerate(sources):
                                st.markdown(f"**{i + 1}. {src['filename']}** (Chunk {src['chunk']})")
                                st.text(src["text_preview"])
                                st.markdown("---")

                    st.session_state.messages.append({"role": "assistant", "content": answer, "sources": sources})
                else:
                    with st.spinner("Thinking…"):
                        answer = st.session_state.rag_assistant.chat(prompt)
                    placeholder.markdown(answer)
                    st.session_state.messages.append({"role": "assistant", "content": answer})

            except Exception as e:
                error_msg = f"⚠️ Error: {str(e)}"
                placeholder.error(error_msg)
                st.session_state.messages.append({"role": "assistant", "content": error_msg})


if __name__ == "__main__":
    main()
