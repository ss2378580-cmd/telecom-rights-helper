"""Streamlit interface. Run: streamlit run app.py"""
import os

import streamlit as st

import rag

st.set_page_config(page_title="Telecom Rights Helper", page_icon="📶")

# Keys can live in .streamlit/secrets.toml
try:
    for name in rag.PROVIDERS:
        if name in st.secrets:
            os.environ[name] = st.secrets[name]
except FileNotFoundError:
    pass

EXAMPLES = [
    "How do I port my mobile number?",
    "My complaint was not resolved. What can I do?",
    "How do I stop spam calls?",
    "Which phone should I buy?",
]

st.title("📶 Telecom Rights Helper")
st.caption("Answers from TRAI consumer information, with sources. Student project, not an official service.")


@st.cache_resource(show_spinner="Loading the search model...")
def ready():
    rag.embedder()
    try:
        return rag.client().get_collection("telecom").count()
    except Exception:  # first start on a new machine or host: build from the files in data/
        import ingest
        rag.build_index(ingest.build_chunks())
        return rag.client().get_collection("telecom").count()


try:
    count = ready()
except Exception as error:  # missing index or model
    st.error(f"The search index is not ready. Run `python ingest.py`, then reload. ({error})")
    st.stop()

with st.sidebar:
    st.subheader("About")
    st.write(f"{count} text chunks from TRAI FAQ pages and the 2018 Consumer Handbook.")
    configured = rag.provider()
    if configured:
        st.success(f"Answer model: {configured[0]} ({configured[2]})")
    else:
        st.warning("No API key: sources are shown, but no answer is written.")
    st.subheader("Try")
    for example in EXAMPLES:
        if st.button(example, width="stretch"):
            st.session_state.pending = example
    if st.button("Clear chat", width="stretch"):
        st.session_state.history = []

history = st.session_state.setdefault("history", [])


def show_sources(sources, label):
    with st.expander(label):
        for i, source in enumerate(sources, start=1):
            st.markdown(f"**[{i}] [{source['source']}]({source['url']})** · {source['dated']} "
                        f"· match {source['score']:.2f}")
            st.text(source["text"])


def show(result):
    if result["status"] == "chat":
        st.markdown(result["answer"])
    elif result["status"] == "answered":
        st.markdown(result["answer"])
        show_sources(result["sources"], "Sources")
    elif result["status"] == "related":
        st.info("My documents don't answer this directly. This is the closest information I found.")
        st.markdown(result["answer"])
        show_sources(result["sources"], "Sources")
    elif result["status"] == "refused":
        st.warning(result["answer"])
        show_sources(result["closest"], "Closest text found (not used as an answer)")
    else:
        st.error(result["answer"])
        if result["sources"]:
            show_sources(result["sources"], "Relevant passages found")


typed = st.chat_input("Ask about porting, complaints, recharges, spam calls...", max_chars=500)
question = (typed or st.session_state.pop("pending", None) or "").strip()

if not history and not question:
    st.info("Ask a question below, or pick an example on the left. You can follow up with 'more details'.")

for past_question, past_result in history:
    st.chat_message("user").write(past_question)
    with st.chat_message("assistant"):
        show(past_result)

if question:
    st.chat_message("user").write(question)
    with st.chat_message("assistant"):
        try:
            with st.spinner("Searching the documents..."):
                previous = next((r["topic"] for _, r in reversed(history) if r.get("topic")), None)
                result = rag.answer(question, previous)
        except Exception as error:
            result = {"status": "error", "answer": f"Search failed: {error}", "sources": []}
        show(result)
    history.append((question, result))
