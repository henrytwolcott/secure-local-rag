"""
Document Processor — Extracts and chunks text from PDF, DOCX, and TXT files.

Part of SecureRAG: All processing happens locally with zero network calls.
"""

import os
from typing import List, Dict


class DocumentProcessor:
    """Extract text from documents and split into overlapping chunks."""

    def __init__(self, chunk_size: int = 1000, chunk_overlap: int = 200):
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap

    def process_document(self, file_path: str, filename: str = None) -> List[Dict]:
        """
        Process a document file and return chunked text with metadata.

        Args:
            file_path: Path to the document file.
            filename: Original filename (used in metadata).

        Returns:
            List of dicts with 'text' and 'metadata' keys.
        """
        if filename is None:
            filename = os.path.basename(file_path)

        ext = os.path.splitext(filename)[1].lower()

        try:
            if ext == ".pdf":
                text = self._extract_pdf(file_path)
            elif ext == ".docx":
                text = self._extract_docx(file_path)
            elif ext == ".txt":
                text = self._extract_txt(file_path)
            else:
                return [{"text": f"Unsupported file type: {ext}", "metadata": {"filename": filename, "error": True}}]
        except Exception as e:
            return [{"text": f"Error processing {filename}: {str(e)}", "metadata": {"filename": filename, "error": True}}]

        chunks = self._chunk_text(text)
        return [
            {"text": chunk, "metadata": {"filename": filename, "chunk_index": i}}
            for i, chunk in enumerate(chunks)
        ]

    def _extract_pdf(self, file_path: str) -> str:
        """Extract text from a PDF file using PyPDF2."""
        from PyPDF2 import PdfReader

        reader = PdfReader(file_path)
        text_parts = []
        for page in reader.pages:
            page_text = page.extract_text()
            if page_text:
                text_parts.append(page_text)
        return "\n".join(text_parts)

    def _extract_docx(self, file_path: str) -> str:
        """Extract text from a DOCX file using python-docx."""
        from docx import Document

        doc = Document(file_path)
        return "\n".join(para.text for para in doc.paragraphs if para.text.strip())

    def _extract_txt(self, file_path: str) -> str:
        """Read plain text file."""
        with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
            return f.read()

    def _chunk_text(self, text: str) -> List[str]:
        """
        Split text into overlapping chunks.

        Uses a sliding window approach with configurable size and overlap
        to ensure semantic continuity across chunk boundaries.
        """
        if not text or not text.strip():
            return []

        chunks = []
        start = 0
        while start < len(text):
            end = start + self.chunk_size
            chunk = text[start:end].strip()
            if chunk:
                chunks.append(chunk)
            start += self.chunk_size - self.chunk_overlap
        return chunks


if __name__ == "__main__":
    processor = DocumentProcessor()
    sample = "This is a test document. " * 100
    chunks = processor._chunk_text(sample)
    print(f"Sample text length: {len(sample)}")
    print(f"Chunks created: {len(chunks)}")
    print(f"First chunk length: {len(chunks[0])}")
