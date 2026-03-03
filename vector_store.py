"""
Vector Store — Local embedding storage and similarity search via ChromaDB.

Part of SecureRAG: All embeddings are generated and stored locally.
Telemetry is explicitly disabled.
"""

import os
import uuid
from typing import List, Dict, Optional

# --- Privacy: disable telemetry before any imports that phone home ---
os.environ["HF_HUB_DISABLE_TELEMETRY"] = "1"
os.environ["ANONYMIZED_TELEMETRY"] = "false"

import chromadb
from chromadb.config import Settings
from sentence_transformers import SentenceTransformer


class VectorStore:
    """Manage document embeddings using ChromaDB and Sentence Transformers."""

    def __init__(
        self,
        persist_directory: str = "./chroma_db",
        embedding_model: str = "all-MiniLM-L6-v2",
        collection_name: str = "documents",
    ):
        """
        Initialise the local vector store.

        Args:
            persist_directory: Path to persist ChromaDB data on disk.
            embedding_model: Sentence Transformer model name.
            collection_name: ChromaDB collection identifier.
        """
        self.persist_directory = persist_directory

        # Load embedding model (downloaded once, then cached locally)
        self.embedding_model = SentenceTransformer(embedding_model)

        # Initialise ChromaDB with telemetry OFF
        self.client = chromadb.PersistentClient(
            path=persist_directory,
            settings=Settings(anonymized_telemetry=False),
        )
        self.collection = self.client.get_or_create_collection(
            name=collection_name,
            metadata={"hnsw:space": "cosine"},
        )

    def add_documents(self, chunks: List[Dict]) -> int:
        """
        Add document chunks to the vector store.

        Args:
            chunks: List of dicts with 'text' and 'metadata' keys.

        Returns:
            Number of chunks added.
        """
        if not chunks:
            return 0

        texts = [c["text"] for c in chunks]
        metadatas = [c["metadata"] for c in chunks]
        ids = [str(uuid.uuid4()) for _ in chunks]

        # Generate embeddings locally
        embeddings = self.embedding_model.encode(texts).tolist()

        self.collection.add(
            documents=texts,
            embeddings=embeddings,
            metadatas=metadatas,
            ids=ids,
        )
        return len(chunks)

    def query(self, query_text: str, n_results: int = 5) -> Dict:
        """
        Search for the most relevant document chunks.

        Args:
            query_text: Natural language query.
            n_results: Number of results to return.

        Returns:
            ChromaDB query results dict with documents, metadatas, distances.
        """
        query_embedding = self.embedding_model.encode([query_text]).tolist()

        results = self.collection.query(
            query_embeddings=query_embedding,
            n_results=min(n_results, self.collection.count()),
        )
        return results

    def get_stats(self) -> Dict:
        """Return knowledge base statistics."""
        count = self.collection.count()
        all_data = self.collection.get() if count > 0 else {"metadatas": []}
        filenames = list({m.get("filename", "unknown") for m in all_data["metadatas"]})
        return {
            "total_chunks": count,
            "total_documents": len(filenames),
            "documents": sorted(filenames),
        }

    def clear(self):
        """Delete all documents from the collection."""
        self.client.delete_collection("documents")
        self.collection = self.client.get_or_create_collection(
            name="documents",
            metadata={"hnsw:space": "cosine"},
        )


if __name__ == "__main__":
    store = VectorStore(persist_directory="./test_chroma_db")
    test_chunks = [
        {"text": "Machine learning is a subset of AI.", "metadata": {"filename": "test.txt", "chunk_index": 0}},
        {"text": "Neural networks are inspired by biological neurons.", "metadata": {"filename": "test.txt", "chunk_index": 1}},
    ]
    added = store.add_documents(test_chunks)
    print(f"Added {added} chunks")
    results = store.query("What is machine learning?")
    print(f"Top result: {results['documents'][0][0][:80]}...")
    print(f"Stats: {store.get_stats()}")
