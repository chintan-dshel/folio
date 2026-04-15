"""
Retrieval helpers and prompt builders.

Two retrieval modes:
  - Q&A:        top-4 chunks, focused on the question
  - Synthesis:  multi-query broad sweep (k=12) to cover all uploaded documents
"""

from __future__ import annotations

from typing import Generator

from langchain_core.prompts import PromptTemplate

from core.ingestion import get_retriever
from core.models import stream_llm

# ---------------------------------------------------------------------------
# Prompts
# ---------------------------------------------------------------------------

_QA_PROMPT = PromptTemplate(
    input_variables=["context", "question"],
    template="""You are a careful research assistant. Answer ONLY from the provided context.
If the answer is not in the context, say clearly: "I couldn't find that in the uploaded documents."

Give a direct, well-structured answer. Be concise but complete.

Context:
{context}

Question: {question}

Answer:""",
)

_THEMES_PROMPT = PromptTemplate(
    input_variables=["context"],
    template="""You are a research analyst. Based on the document excerpts below, identify the 5 most important themes or insights.

For each theme:
- **Theme name** (bold)
- A 2-3 sentence explanation
- Which source document(s) support it

Context from documents:
{context}

Key Themes:""",
)

_COMPARE_PROMPT = PromptTemplate(
    input_variables=["context", "topic"],
    template="""You are a comparative research analyst. Analyze what the uploaded documents say about: **{topic}**

Structure your response exactly as:

## Points of Agreement
[What sources agree on]

## Points of Disagreement
[Where sources diverge or contradict each other]

## Synthesis
[What the combined evidence suggests about {topic}]

Context from documents:
{context}

Analysis:""",
)

_CONTRADICTIONS_PROMPT = PromptTemplate(
    input_variables=["context"],
    template="""You are a critical research analyst. Identify contradictions, tensions, or significant disagreements in the uploaded documents.

For each contradiction found, structure it as:
- **Claim A**: [what one source says] (source: ...)
- **Claim B**: [what another source says] (source: ...)
- **Nature of tension**: [brief explanation]

If no clear contradictions exist, identify areas of uncertainty or where evidence is incomplete.

Context from documents:
{context}

Contradictions and Tensions:""",
)


# ---------------------------------------------------------------------------
# Source formatting
# ---------------------------------------------------------------------------

def format_sources(docs) -> str:
    seen: set = set()
    lines: list[str] = []
    for doc in docs:
        f = doc.metadata.get("source_file", "unknown")
        p = doc.metadata.get("page_number")
        key = (f, p)
        if key not in seen:
            seen.add(key)
            lines.append(f"- **{f}**, page {p}" if p else f"- **{f}**")
    if not lines:
        return "\n\n---\n**Sources:** not available"
    return "\n\n---\n**Sources:**\n" + "\n".join(sorted(lines))


# ---------------------------------------------------------------------------
# Q&A retrieval + streaming
# ---------------------------------------------------------------------------

def retrieve_for_qa(question: str, settings: dict):
    """Return top-4 docs most relevant to the question."""
    retriever = get_retriever(settings, k=4)
    return retriever.invoke(question)


def stream_qa_answer(question: str, settings: dict) -> Generator[str, None, None]:
    """
    Full Q&A pipeline as a streaming generator.
    Yields LLM tokens, then appends a Sources block.
    """
    docs = retrieve_for_qa(question, settings)
    if not docs:
        yield "I couldn't find relevant information in the uploaded documents."
        return

    context = "\n\n".join(doc.page_content for doc in docs)
    prompt = _QA_PROMPT.format(context=context, question=question)
    yield from stream_llm(prompt, settings)
    yield format_sources(docs)


# ---------------------------------------------------------------------------
# Synthesis — multi-query broad sweep
# ---------------------------------------------------------------------------

def _retrieve_broad(settings: dict, primary_query: str, k_per_query: int = 4):
    """
    Run multiple queries to get broad document coverage.
    Deduplicates by (source_file, page_number).
    """
    sweep_queries = [
        primary_query,
        "main findings conclusions evidence",
        "methodology approach framework",
        "key arguments claims recommendations",
    ]
    retriever = get_retriever(settings, k=k_per_query)
    seen_keys: set = set()
    docs = []
    for q in sweep_queries:
        for doc in retriever.invoke(q):
            key = (
                doc.metadata.get("source_file"),
                doc.metadata.get("page_number"),
                doc.page_content[:80],
            )
            if key not in seen_keys:
                seen_keys.add(key)
                docs.append(doc)
    return docs


def _build_synthesis_context(docs) -> str:
    """Format docs with source labels for synthesis prompts."""
    parts = []
    for doc in docs:
        src = doc.metadata.get("source_file", "unknown")
        pg = doc.metadata.get("page_number", "?")
        parts.append(f"[{src} — p.{pg}]\n{doc.page_content}")
    return "\n\n".join(parts)


def stream_themes(settings: dict) -> Generator[str, None, None]:
    docs = _retrieve_broad(settings, primary_query="main topics themes insights")
    if not docs:
        yield "No content available. Upload and process PDFs first."
        return
    context = _build_synthesis_context(docs)
    prompt = _THEMES_PROMPT.format(context=context)
    yield from stream_llm(prompt, settings)
    yield format_sources(docs)


def stream_compare(topic: str, settings: dict) -> Generator[str, None, None]:
    docs = _retrieve_broad(settings, primary_query=topic)
    if not docs:
        yield "No content available. Upload and process PDFs first."
        return
    context = _build_synthesis_context(docs)
    prompt = _COMPARE_PROMPT.format(context=context, topic=topic)
    yield from stream_llm(prompt, settings)
    yield format_sources(docs)


def stream_contradictions(settings: dict) -> Generator[str, None, None]:
    docs = _retrieve_broad(
        settings, primary_query="claims evidence disagreements contradictions"
    )
    if not docs:
        yield "No content available. Upload and process PDFs first."
        return
    context = _build_synthesis_context(docs)
    prompt = _CONTRADICTIONS_PROMPT.format(context=context)
    yield from stream_llm(prompt, settings)
    yield format_sources(docs)
