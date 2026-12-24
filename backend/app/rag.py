"""Note storage and retrieval on a local Chroma store.

Only the MCP server (and the ingest script) use this module.
"""
from functools import lru_cache
from pathlib import Path

from app import config
from app.llm import get_embeddings
from langchain_chroma import Chroma
from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter
from pypdf import PdfReader


@lru_cache(maxsize=1)
def get_vectorstore():
    return Chroma(
        collection_name="course_notes",
        embedding_function=get_embeddings(),
        persist_directory=str(config.CHROMA_DIR),
    )


def ingest_file(path: Path) -> int:
    """Add one note file, replacing any chunks stored for it earlier."""
    if path.suffix.lower() == ".pdf":
        docs = [Document(page_content=page.extract_text() or "", metadata={"page": i})
                for i, page in enumerate(PdfReader(path).pages)]
    else:
        docs = [Document(page_content=path.read_text(encoding="utf-8-sig"), metadata={})]

    splitter = RecursiveCharacterTextSplitter(chunk_size=800, chunk_overlap=150)
    chunks = splitter.split_documents(docs)
    if not chunks:
        return 0  # e.g. a scanned PDF with no text layer
    for c in chunks:
        c.metadata["source"] = path.name

    store = get_vectorstore()
    old_ids = store.get(where={"source": path.name})["ids"]
    if old_ids:
        store.delete(ids=old_ids)
    store.add_documents(chunks, ids=[f"{path.name}:{i}" for i in range(len(chunks))])
    return len(chunks)


def search(query: str, k: int = 4) -> str:
    docs = get_vectorstore().similarity_search(query, k=k)
    if not docs:
        return "No relevant notes found."
    parts = []
    for d in docs:
        page = d.metadata.get("page")
        where = d.metadata.get("source", "unknown")
        if page is not None:
            where += f", page {page + 1}"
        parts.append(f"[{where}]\n{d.page_content}")
    return "\n\n---\n\n".join(parts)
