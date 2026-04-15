"""
LLM clients, embeddings factory, and streaming helpers.
Supports: Claude API (primary) and Local Ollama (secondary).
"""

from __future__ import annotations

from typing import Generator, List

from langchain_core.embeddings import Embeddings

# ---------------------------------------------------------------------------
# Defaults
# ---------------------------------------------------------------------------

DEFAULT_OLLAMA_URL = "http://localhost:11434"
DEFAULT_OLLAMA_CHAT_MODEL = "llama3.2"
DEFAULT_OLLAMA_EMBED_MODEL = "mxbai-embed-large"

CLAUDE_MODELS = {
    "Haiku 4.5 — fast & cheap": "claude-haiku-4-5-20251001",
    "Sonnet 4.6 — best quality": "claude-sonnet-4-6",
}
DEFAULT_CLAUDE_MODEL_LABEL = "Haiku 4.5 — fast & cheap"


# ---------------------------------------------------------------------------
# Embeddings
# ---------------------------------------------------------------------------

class ChromaBuiltinEmbeddings(Embeddings):
    """
    Uses ChromaDB's built-in ONNX embedding model (all-MiniLM-L6-v2).
    Downloads ~80 MB on first use. No Ollama or API key required.
    """

    def __init__(self) -> None:
        from chromadb.utils.embedding_functions import DefaultEmbeddingFunction
        self._ef = DefaultEmbeddingFunction()

    def embed_documents(self, texts: List[str]) -> List[List[float]]:
        # .tolist() converts numpy.float32 → Python float, which chromadb's validator requires
        return [v.tolist() for v in self._ef(texts)]

    def embed_query(self, text: str) -> List[float]:
        return self._ef([text])[0].tolist()


def get_embeddings(settings: dict) -> Embeddings:
    """Return the appropriate embeddings object for the current mode."""
    if settings["mode"] == "Claude API":
        return ChromaBuiltinEmbeddings()

    from langchain_ollama import OllamaEmbeddings
    return OllamaEmbeddings(
        model=settings["embed_model"],
        base_url=settings["ollama_url"],
    )


# ---------------------------------------------------------------------------
# LLM streaming
# ---------------------------------------------------------------------------

def stream_llm(prompt: str, settings: dict) -> Generator[str, None, None]:
    """Yield text tokens from the configured LLM."""
    if settings["mode"] == "Claude API":
        yield from _stream_claude(prompt, settings["api_key"], settings["chat_model"])
    else:
        yield from _stream_ollama(prompt, settings["chat_model"], settings["ollama_url"])


def _stream_claude(prompt: str, api_key: str, model: str) -> Generator[str, None, None]:
    import anthropic
    client = anthropic.Anthropic(api_key=api_key)
    with client.messages.stream(
        model=model,
        max_tokens=2048,
        messages=[{"role": "user", "content": prompt}],
    ) as stream:
        for text in stream.text_stream:
            yield text


def _stream_ollama(prompt: str, model: str, base_url: str) -> Generator[str, None, None]:
    from langchain_ollama import ChatOllama
    llm = ChatOllama(model=model, temperature=0, base_url=base_url)
    for chunk in llm.stream(prompt):
        yield getattr(chunk, "content", str(chunk))


# ---------------------------------------------------------------------------
# Connection tests
# ---------------------------------------------------------------------------

def test_claude_key(api_key: str) -> tuple[bool, str]:
    """Quick sanity-check: list models to verify the key is valid."""
    try:
        import anthropic
        client = anthropic.Anthropic(api_key=api_key)
        client.models.list(limit=1)
        return True, "API key is valid."
    except Exception as exc:
        return False, f"API key check failed: {exc}"


def test_ollama_connection(
    ollama_url: str, chat_model: str, embed_model: str
) -> tuple[bool, list[str], str]:
    """Verify Ollama is running and both models are available."""
    import json
    import traceback
    from urllib import request

    messages: list[str] = []
    try:
        req = request.Request(f"{ollama_url.rstrip('/')}/api/tags", method="GET")
        with request.urlopen(req, timeout=15) as resp:
            data = json.loads(resp.read().decode())
        available = {item.get("name", "") for item in data.get("models", [])}
        messages.append("Connected to Ollama.")

        if not any(n.startswith(chat_model) for n in available):
            return False, messages + [f"Chat model not found: {chat_model}. Run: ollama pull {chat_model}"], ""
        messages.append(f"Chat model ready: {chat_model}")

        if not any(n.startswith(embed_model) for n in available):
            return False, messages + [f"Embed model not found: {embed_model}. Run: ollama pull {embed_model}"], ""
        messages.append(f"Embed model ready: {embed_model}")

        from langchain_ollama import ChatOllama, OllamaEmbeddings
        ChatOllama(model=chat_model, temperature=0, base_url=ollama_url).invoke("Reply with the single word: ok")
        messages.append("Chat model test passed.")

        vec = OllamaEmbeddings(model=embed_model, base_url=ollama_url).embed_query("test")
        if not vec:
            return False, messages + ["Embedding test returned empty vector."], ""
        messages.append(f"Embedding test passed (dim={len(vec)}).")
        return True, messages, ""
    except Exception as exc:
        detail = "".join(traceback.format_exception(type(exc), exc, exc.__traceback__))
        return False, messages + [f"Error: {exc}"], detail
