"""
Folio — Research Intelligence
A PDF research assistant with real synthesis: Q&A, cross-document comparison,
theme extraction, and contradiction detection.
"""

from __future__ import annotations

import traceback

import streamlit as st

from core.ingestion import ingest_pdfs, reset_vector_store
from core.models import (
    CLAUDE_MODELS,
    DEFAULT_CLAUDE_MODEL_LABEL,
    DEFAULT_OLLAMA_CHAT_MODEL,
    DEFAULT_OLLAMA_EMBED_MODEL,
    DEFAULT_OLLAMA_URL,
    test_claude_key,
    test_ollama_connection,
)
from core.retrieval import (
    stream_compare,
    stream_contradictions,
    stream_qa_answer,
    stream_themes,
)

# ---------------------------------------------------------------------------
# Page config
# ---------------------------------------------------------------------------

st.set_page_config(
    page_title="Folio",
    page_icon="📖",
    layout="wide",
    initial_sidebar_state="expanded",
)


# ---------------------------------------------------------------------------
# Session state defaults
# ---------------------------------------------------------------------------

def _init_session() -> None:
    defaults = {
        "messages": [],
        "vectordb_ready": False,
        "indexed_files": [],
        "last_synthesis": None,   # {"title": str, "content": str}
        "mode_choice": "Claude API",
    }
    for k, v in defaults.items():
        if k not in st.session_state:
            st.session_state[k] = v


# ---------------------------------------------------------------------------
# Settings helpers
# ---------------------------------------------------------------------------

def _get_settings() -> dict:
    mode = st.session_state.get("mode_choice", "Claude API")
    if mode == "Claude API":
        label = st.session_state.get("claude_model_label", DEFAULT_CLAUDE_MODEL_LABEL)
        return {
            "mode": "Claude API",
            "api_key": st.session_state.get("claude_api_key", "").strip(),
            "chat_model": CLAUDE_MODELS[label],
        }
    return {
        "mode": "Local Ollama",
        "ollama_url": st.session_state.get("ollama_url", DEFAULT_OLLAMA_URL).strip() or DEFAULT_OLLAMA_URL,
        "chat_model": st.session_state.get("ollama_chat_model", DEFAULT_OLLAMA_CHAT_MODEL).strip() or DEFAULT_OLLAMA_CHAT_MODEL,
        "embed_model": st.session_state.get("ollama_embed_model", DEFAULT_OLLAMA_EMBED_MODEL).strip() or DEFAULT_OLLAMA_EMBED_MODEL,
    }


def _validate_settings(settings: dict) -> str | None:
    """Return an error string if settings are incomplete, else None."""
    if settings["mode"] == "Claude API" and not settings["api_key"]:
        return "Paste your Anthropic API key in the sidebar to get started."
    return None


# ---------------------------------------------------------------------------
# Sidebar
# ---------------------------------------------------------------------------

def _render_sidebar() -> dict:
    st.sidebar.title("📖 Folio")
    st.sidebar.caption("Research Intelligence")
    st.sidebar.divider()

    # --- Mode ---
    st.sidebar.subheader("Mode")
    st.sidebar.radio(
        "Backend",
        ["Claude API", "Local Ollama"],
        key="mode_choice",
        label_visibility="collapsed",
    )
    settings = _get_settings()

    # --- Model settings ---
    st.sidebar.subheader("Model")
    if settings["mode"] == "Claude API":
        st.sidebar.text_input(
            "Anthropic API Key",
            type="password",
            key="claude_api_key",
            placeholder="sk-ant-...",
        )
        st.sidebar.selectbox(
            "Model",
            list(CLAUDE_MODELS.keys()),
            key="claude_model_label",
        )
        if st.sidebar.button("Verify API Key", use_container_width=True):
            api_key = st.session_state.get("claude_api_key", "").strip()
            if not api_key:
                st.sidebar.error("Enter an API key first.")
            else:
                ok, msg = test_claude_key(api_key)
                (st.sidebar.success if ok else st.sidebar.error)(msg)
        st.sidebar.caption(
            "Embeddings use a local ONNX model (~80 MB download on first use). No Ollama needed."
        )

    else:
        with st.sidebar.expander("Ollama settings", expanded=True):
            st.text_input("Ollama URL", value=DEFAULT_OLLAMA_URL, key="ollama_url")
            st.text_input("Chat model", value=DEFAULT_OLLAMA_CHAT_MODEL, key="ollama_chat_model")
            st.text_input("Embedding model", value=DEFAULT_OLLAMA_EMBED_MODEL, key="ollama_embed_model")
        if st.sidebar.button("Test Ollama connection", use_container_width=True):
            ok, msgs, detail = test_ollama_connection(
                settings["ollama_url"],
                settings["chat_model"],
                settings["embed_model"],
            )
            for msg in msgs:
                (st.sidebar.success if ok and msg == msgs[-1] else st.sidebar.info)(msg)
            if not ok:
                if detail:
                    with st.sidebar.expander("Error detail"):
                        st.code(detail)

    # --- Knowledge base ---
    st.sidebar.divider()
    st.sidebar.subheader("Knowledge Base")
    uploaded = st.sidebar.file_uploader(
        "Upload PDF files",
        type=["pdf"],
        accept_multiple_files=True,
        help="Upload one or more PDFs. Click Process to index them.",
    )

    col1, col2 = st.sidebar.columns(2)
    process_clicked = col1.button("Process", use_container_width=True, type="primary")
    reset_clicked = col2.button("Reset", use_container_width=True)

    if reset_clicked:
        reset_vector_store()
        st.session_state.vectordb_ready = False
        st.session_state.indexed_files = []
        st.session_state.messages = []
        st.session_state.last_synthesis = None
        st.sidebar.success("Knowledge base cleared.")

    if process_clicked:
        err = _validate_settings(settings)
        if err:
            st.sidebar.error(err)
        elif not uploaded:
            st.sidebar.error("Upload at least one PDF first.")
        else:
            with st.sidebar.status("Processing PDFs...", expanded=True) as status:
                st.write("Loading and chunking documents...")
                ok, msg, detail, names = ingest_pdfs(uploaded, settings)
                if ok:
                    st.session_state.vectordb_ready = True
                    st.session_state.indexed_files = names
                    st.session_state.messages = []
                    st.session_state.last_synthesis = None
                    status.update(label=msg, state="complete")
                else:
                    status.update(label="Processing failed", state="error")
                    st.error(msg)
                    if detail:
                        with st.expander("Error detail"):
                            st.code(detail)

    if st.session_state.indexed_files:
        st.sidebar.divider()
        st.sidebar.caption("Indexed documents:")
        for name in st.session_state.indexed_files:
            st.sidebar.write(f"• {name}")

    return settings


# ---------------------------------------------------------------------------
# Q&A tab
# ---------------------------------------------------------------------------

def _render_qa_tab(settings: dict) -> None:
    if not st.session_state.messages:
        if st.session_state.vectordb_ready:
            st.info(
                f"**{len(st.session_state.indexed_files)} document(s) indexed.** "
                "Ask any question below — answers stream in real time with page-level sources."
            )
        else:
            st.info("Upload PDFs in the sidebar and click **Process** to begin.")

    # Render history
    for msg in st.session_state.messages:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])

    # New question
    question = st.chat_input(
        "Ask a question about your documents…",
        disabled=not st.session_state.vectordb_ready,
    )

    if question:
        err = _validate_settings(settings)
        if err:
            st.error(err)
            return

        st.session_state.messages.append({"role": "user", "content": question})
        with st.chat_message("user"):
            st.markdown(question)

        with st.chat_message("assistant"):
            try:
                with st.spinner("Searching documents…"):
                    # Kick off retrieval (fast, ~1s) before streaming
                    from core.retrieval import retrieve_for_qa, _QA_PROMPT, format_sources
                    from core.models import stream_llm
                    docs = retrieve_for_qa(question, settings)

                if not docs:
                    answer = "I couldn't find relevant information in the uploaded documents."
                    st.markdown(answer)
                else:
                    from langchain_core.prompts import PromptTemplate
                    context = "\n\n".join(d.page_content for d in docs)
                    prompt = _QA_PROMPT.format(context=context, question=question)
                    sources = format_sources(docs)

                    def _gen():
                        yield from stream_llm(prompt, settings)
                        yield sources

                    answer = st.write_stream(_gen())

            except Exception as exc:
                answer = f"Error: {exc}"
                st.error(answer)
                with st.expander("Error detail"):
                    st.code("".join(traceback.format_exception(type(exc), exc, exc.__traceback__)))

        st.session_state.messages.append({"role": "assistant", "content": answer})


# ---------------------------------------------------------------------------
# Synthesis tab
# ---------------------------------------------------------------------------

def _render_synthesis_tab(settings: dict) -> None:
    if not st.session_state.vectordb_ready:
        st.info("Upload and process PDFs to unlock synthesis features.")
        return

    num_files = len(st.session_state.indexed_files)
    st.caption(
        f"**{num_files} document(s) indexed.** "
        + ("Comparison and contradiction detection work best with 2+ documents." if num_files < 2 else "")
    )
    st.divider()

    # --- Action buttons ---
    col1, col2, col3 = st.columns(3)
    run_themes = col1.button(
        "Extract Key Themes",
        use_container_width=True,
        help="Identify the 5 most important themes across all documents.",
    )
    run_contradictions = col3.button(
        "Find Contradictions",
        use_container_width=True,
        help="Surface tensions and disagreements between documents.",
        disabled=num_files < 2,
    )

    # Compare section
    compare_topic = st.text_input(
        "Topic for comparison",
        placeholder="e.g., AI governance, risk management, organisational change",
        key="compare_topic_input",
    )
    run_compare = st.button(
        "Compare Documents on This Topic",
        disabled=not compare_topic or num_files < 2,
        type="primary" if compare_topic and num_files >= 2 else "secondary",
    )
    if num_files < 2 and (run_compare or compare_topic):
        st.caption("⚠ Add a second document to enable comparison.")

    # --- Run synthesis ---
    err = _validate_settings(settings)
    if err and (run_themes or run_compare or run_contradictions):
        st.error(err)
        return

    try:
        if run_themes:
            st.subheader("Key Themes")
            with st.spinner("Scanning documents…"):
                from core.retrieval import _retrieve_broad, _build_synthesis_context
                docs = _retrieve_broad(settings, "main topics themes insights")
            if docs:
                from core.retrieval import _THEMES_PROMPT
                from core.models import stream_llm
                from core.retrieval import format_sources
                context = _build_synthesis_context(docs)
                prompt = _THEMES_PROMPT.format(context=context)

                def _themes_gen():
                    yield from stream_llm(prompt, settings)
                    yield format_sources(docs)

                result = st.write_stream(_themes_gen())
                st.session_state.last_synthesis = {"title": "Key Themes", "content": result}

        elif run_compare and compare_topic:
            st.subheader(f"Comparing: {compare_topic}")
            with st.spinner("Scanning documents…"):
                from core.retrieval import _retrieve_broad, _build_synthesis_context
                docs = _retrieve_broad(settings, compare_topic)
            if docs:
                from core.retrieval import _COMPARE_PROMPT, format_sources
                from core.models import stream_llm
                context = _build_synthesis_context(docs)
                prompt = _COMPARE_PROMPT.format(context=context, topic=compare_topic)

                def _compare_gen():
                    yield from stream_llm(prompt, settings)
                    yield format_sources(docs)

                result = st.write_stream(_compare_gen())
                st.session_state.last_synthesis = {
                    "title": f"Comparing: {compare_topic}",
                    "content": result,
                }

        elif run_contradictions:
            st.subheader("Contradictions & Tensions")
            with st.spinner("Scanning documents…"):
                from core.retrieval import _retrieve_broad, _build_synthesis_context
                docs = _retrieve_broad(settings, "claims evidence disagreements")
            if docs:
                from core.retrieval import _CONTRADICTIONS_PROMPT, format_sources
                from core.models import stream_llm
                context = _build_synthesis_context(docs)
                prompt = _CONTRADICTIONS_PROMPT.format(context=context)

                def _contra_gen():
                    yield from stream_llm(prompt, settings)
                    yield format_sources(docs)

                result = st.write_stream(_contra_gen())
                st.session_state.last_synthesis = {
                    "title": "Contradictions & Tensions",
                    "content": result,
                }

        elif st.session_state.last_synthesis:
            # Show last result on reruns where no button was clicked
            s = st.session_state.last_synthesis
            st.subheader(s["title"])
            st.markdown(s["content"])

    except Exception as exc:
        st.error(f"Synthesis error: {exc}")
        with st.expander("Error detail"):
            st.code("".join(traceback.format_exception(type(exc), exc, exc.__traceback__)))

    # Clear button
    if st.session_state.last_synthesis:
        if st.button("Clear result"):
            st.session_state.last_synthesis = None
            st.rerun()


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main() -> None:
    _init_session()
    settings = _render_sidebar()

    st.title("📖 Folio")
    err = _validate_settings(settings)
    if err:
        st.warning(err)

    tab_qa, tab_synth = st.tabs(["Ask", "Synthesize"])

    with tab_qa:
        _render_qa_tab(settings)

    with tab_synth:
        _render_synthesis_tab(settings)


if __name__ == "__main__":
    main()
