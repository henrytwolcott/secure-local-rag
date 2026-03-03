"""
RAG Assistant — Orchestrates document retrieval and local LLM generation.

Part of SecureRAG: All inference happens via Ollama on localhost.
No data is transmitted to external services.
"""

import os
from typing import List, Dict, Optional

# --- Privacy: disable Ollama telemetry ---
os.environ["OLLAMA_ANALYTICS"] = "false"
os.environ["OLLAMA_TELEMETRY"] = "false"

import ollama
from document_processor import DocumentProcessor
from vector_store import VectorStore


class RAGAssistant:
    """Local RAG system combining document retrieval with Ollama LLM generation."""

    def __init__(
        self,
        llm_model: str = "llama3.1:8b",
        embedding_model: str = "all-MiniLM-L6-v2",
        persist_directory: str = "./chroma_db",
    ):
        self.llm_model = llm_model
        self.conversation_history: List[Dict] = []

        self.doc_processor = DocumentProcessor(chunk_size=1000, chunk_overlap=200)
        self.vector_store = VectorStore(
            persist_directory=persist_directory,
            embedding_model=embedding_model,
        )

    # ------------------------------------------------------------------
    # Document management
    # ------------------------------------------------------------------

    def add_document(self, file_path: str, filename: str = None) -> Dict:
        """Add a document to the knowledge base."""
        chunks = self.doc_processor.process_document(file_path, filename)

        if chunks and chunks[0].get("metadata", {}).get("error"):
            return {"status": "error", "message": chunks[0]["text"], "chunks_added": 0}

        added = self.vector_store.add_documents(chunks)
        return {"status": "success", "message": f"Added {added} chunks from {filename}", "chunks_added": added}

    def clear_knowledge_base(self):
        """Remove all documents from the knowledge base."""
        self.vector_store.clear()

    def get_stats(self) -> Dict:
        """Return knowledge base statistics."""
        return self.vector_store.get_stats()

    # ------------------------------------------------------------------
    # Query pipeline
    # ------------------------------------------------------------------

    def query_with_context(
        self,
        question: str,
        n_results: int = 5,
        include_sources: bool = True,
    ) -> Dict:
        """
        Answer a question using retrieved document context.

        Args:
            question: The user's natural language question.
            n_results: Number of document chunks to retrieve.
            include_sources: Whether to return source citations.

        Returns:
            Dict with 'answer' and optional 'sources'.
        """
        # Retrieve relevant chunks
        results = self.vector_store.query(question, n_results=n_results)

        if not results["documents"] or not results["documents"][0]:
            return {
                "answer": "I don't have any relevant documents to answer that question. Please upload some documents first.",
                "sources": [],
            }

        # Build context from retrieved chunks
        context_parts = []
        sources = []
        for i, (doc, meta) in enumerate(zip(results["documents"][0], results["metadatas"][0])):
            context_parts.append(f"[Source {i + 1} — {meta.get('filename', 'unknown')}]:\n{doc}")
            sources.append({
                "filename": meta.get("filename", "unknown"),
                "chunk": meta.get("chunk_index", 0),
                "text_preview": doc[:200] + "..." if len(doc) > 200 else doc,
            })

        context = "\n\n".join(context_parts)

        # Construct prompt
        system_prompt = (
            "You are a helpful assistant that answers questions based on the provided document context. "
            "Always base your answers on the provided context. If the context does not contain enough "
            "information to answer the question, say so. Cite which source(s) you used."
        )

        messages = [{"role": "system", "content": system_prompt}]
        # Include conversation history for follow-up questions
        messages.extend(self.conversation_history[-6:])
        messages.append({
            "role": "user",
            "content": f"Context from documents:\n\n{context}\n\nQuestion: {question}",
        })

        # Generate answer via local Ollama
        response = ollama.chat(model=self.llm_model, messages=messages)
        answer = response["message"]["content"]

        # Update conversation history
        self.conversation_history.append({"role": "user", "content": question})
        self.conversation_history.append({"role": "assistant", "content": answer})

        result = {"answer": answer}
        if include_sources:
            result["sources"] = sources
        return result

    def chat(self, message: str) -> str:
        """Simple chat without RAG context (general conversation mode)."""
        self.conversation_history.append({"role": "user", "content": message})

        response = ollama.chat(
            model=self.llm_model,
            messages=[{"role": "system", "content": "You are a helpful assistant."}]
            + self.conversation_history[-10:],
        )
        answer = response["message"]["content"]
        self.conversation_history.append({"role": "assistant", "content": answer})
        return answer

    def reset_conversation(self):
        """Clear conversation history."""
        self.conversation_history = []
