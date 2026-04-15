"""
PDF ingestion pipeline: load → chunk → embed → store in Chroma.
Uses an absolute path for the vector store so it works regardless of CWD.
"""

from __future__ import annotations

import os
import shutil
import tempfile
from pathlib import Path
from typing import List

from langchain_chroma import Chroma
from langchain_community.document_loaders import PyPDFLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter

from core.models import get_embeddings

# ---------------------------------------------------------------------------
# Config
# ---------------------------------------------------------------------------

CHUNK_SIZE = 1000
CHUNK_OVERLAP = 200
COLLECTION_NAME = "folio"

# Absolute path anchored to this package's parent directory.
# Safe regardless of where `streamlit run` is invoked from.
_ROOT = Path(__file__).resolve().parent.parent
PERSIST_DIR = str(_ROOT / "chroma_db")


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def get_persist_dir() -> str:
    return PERSIST_DIR


def process_uploaded_files(uploaded_files) -> tuple[list[str], list[str]]:
    """
    Save Streamlit UploadedFile objects to temp disk paths.
    Returns (temp_paths, file_names).
    Raises ValueError for non-PDF files or empty upload.
    """
    if not uploaded_files:
        raise ValueError("Please upload at least one PDF file.")

    temp_paths: list[str] = []
    names: list[str] = []

    for f in uploaded_files:
        if not f.name.lower().endswith(".pdf"):
            raise ValueError(f"'{f.name}' is not a PDF. Only PDF files are supported.")
        tmp = tempfile.NamedTemporaryFile(delete=False, suffix=".pdf")
        tmp.write(f.getbuffer())
        tmp.close()
        temp_paths.append(tmp.name)
        names.append(f.name)

    return temp_paths, names


def load_and_chunk(file_paths: list[str], file_names: list[str]):
    """Load PDFs from disk paths and return chunked documents with metadata."""
    documents = []
    for path, name in zip(file_paths, file_names):
        loader = PyPDFLoader(path)
        docs = loader.load()
        if not docs:
            raise ValueError(f"No readable text found in '{name}'. Is it a scanned PDF?")
        for doc in docs:
            doc.metadata["page_number"] = doc.metadata.get("page", 0) + 1
            doc.metadata["source_file"] = name
        documents.extend(docs)

    splitter = RecursiveCharacterTextSplitter(
        chunk_size=CHUNK_SIZE, chunk_overlap=CHUNK_OVERLAP
    )
    return splitter.split_documents(documents)


def build_vector_store(chunks, settings: dict) -> None:
    """Wipe and rebuild the Chroma vector store from chunks."""
    reset_vector_store()
    embeddings = get_embeddings(settings)
    vs = Chroma.from_documents(
        documents=chunks,
        embedding=embeddings,
        persist_directory=PERSIST_DIR,
        collection_name=COLLECTION_NAME,
    )
    del vs  # Chroma persists automatically; release the handle


def reset_vector_store() -> None:
    if os.path.exists(PERSIST_DIR):
        shutil.rmtree(PERSIST_DIR, ignore_errors=True)


def get_retriever(settings: dict, k: int = 4):
    """Return a Chroma retriever for an already-built vector store."""
    if not os.path.exists(PERSIST_DIR):
        raise FileNotFoundError(
            "No knowledge base found. Upload PDFs and click 'Process' first."
        )
    embeddings = get_embeddings(settings)
    vs = Chroma(
        collection_name=COLLECTION_NAME,
        persist_directory=PERSIST_DIR,
        embedding_function=embeddings,
    )
    return vs.as_retriever(search_kwargs={"k": k})


def ingest_pdfs(
    uploaded_files, settings: dict
) -> tuple[bool, str, str, list[str]]:
    """
    Full ingestion pipeline.
    Returns (success, message, traceback_detail, indexed_file_names).
    """
    import traceback

    temp_paths: list[str] = []
    try:
        temp_paths, names = process_uploaded_files(uploaded_files)
        chunks = load_and_chunk(temp_paths, names)
        build_vector_store(chunks, settings)
        msg = f"Indexed {len(names)} file(s) — {len(chunks)} chunks stored."
        return True, msg, "", names
    except Exception as exc:
        detail = "".join(
            traceback.format_exception(type(exc), exc, exc.__traceback__)
        )
        return False, f"Ingestion failed: {exc}", detail, []
    finally:
        for p in temp_paths:
            try:
                os.unlink(p)
            except OSError:
                pass
