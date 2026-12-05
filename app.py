"""Streamlit interface. Run: streamlit run app.py"""
import os

import streamlit as st

import rag

st.set_page_config(page_title="Telecom Rights Helper", page_icon="📶",
                   initial_sidebar_state="auto")

# Keys can live in .streamlit/secrets.toml
try:
    for name in rag.PROVIDERS:
        if name in st.secrets:
            os.environ[name] = st.secrets[name]
except FileNotFoundError:
    pass

# (icon, title, question asked, short card text)
TOPICS = [
    (":material/swap_horiz:", "Switch operator", "How do I port my mobile number?", "Port your number"),
    (":material/gavel:", "Complaints", "My complaint was not resolved. What can I do?", "Appeal a complaint"),
    (":material/phone_disabled:", "Spam calls", "How do I stop spam calls?", "Block unwanted calls"),
    (":material/money_off:", "Unwanted charges", "How do I deactivate a value added service?", "Stop paid services"),
    (":material/receipt_long:", "Bills", "Can I get an itemised bill for my prepaid connection?", "Check your charges"),
    (":material/wifi:", "Broadband", "What is the minimum speed of broadband?", "Speed and rules"),
]
AVATARS = {"user": ":material/person:", "assistant": ":material/support_agent:"}
BADGES = {
    "answered": ("Answered from TRAI documents", "green", ":material/verified:"),
    "related": ("Closest information, not a direct answer", "orange", ":material/info:"),
    "refused": ("Outside my documents", "gray", ":material/block:"),
}

st.html("""<style>
.block-container {max-width: 820px; padding-top: 4.5rem;}
.hero {background: linear-gradient(135deg, #4f46e5, #7c3aed); color: #fff; border-radius: 20px;
       padding: 28px 30px; margin-bottom: 8px; box-shadow: 0 10px 30px rgba(79,70,229,.25);}
.hero h1 {color: #fff; font-size: 1.9rem; margin: 0 0 6px; padding: 0;}
.hero p {margin: 0; opacity: .92;}
[data-testid="stChatMessage"] {background: #fff; border: 1px solid #e3e6f0; border-radius: 16px;
       padding: 14px 16px; box-shadow: 0 2px 8px rgba(23,32,51,.04);}
[data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatarUser"],
       [aria-label="Chat message from user"]) {background: #eef0ff; border-color: #dcdffb;}
.st-key-topics button {min-height: 92px; justify-content: flex-start; text-align: left;
       background: #fff; transition: transform .12s, box-shadow .12s;}
.st-key-topics button p {font-size: .95rem;}
@media (max-width: 640px) {
  .block-container {padding-top: 4rem;}
  .hero {padding: 18px;} .hero h1 {font-size: 1.35rem;}
  .st-key-topics button {min-height: 60px;}
  .hero p {display: none;}
  .st-key-topics [data-testid="stHorizontalBlock"] {flex-direction: row; flex-wrap: wrap; gap: .5rem;}
  .st-key-topics [data-testid="stColumn"] {min-width: calc(50% - .5rem); flex: 1 1 calc(50% - .5rem);}
}
.st-key-topics button:hover {transform: translateY(-2px); box-shadow: 0 8px 20px rgba(79,70,229,.15);}
</style>""")


def ask(text):
    st.session_state.pending = text


def clear():
    st.session_state.history = []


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

history = st.session_state.setdefault("history", [])
configured = rag.provider()

with st.sidebar:
    st.markdown("### :material/cell_tower: Telecom Rights Helper")
    st.button("New chat", icon=":material/add_comment:", on_click=clear, type="primary", width="stretch")
    st.markdown("**Quick questions**")
    for icon, title, example, _ in TOPICS[:4]:
        st.button(title, icon=icon, key=f"side_{title}", on_click=ask, args=(example,), width="stretch")
    st.button("Try an off-topic one", icon=":material/help:", on_click=ask,
              args=("Which phone should I buy?",), width="stretch")
    with st.expander("About this assistant"):
        st.write(f"Searches {count} passages from TRAI FAQ pages and the 2018 Consumer Handbook, "
                 "then writes an answer with sources.")
        st.caption(f"Answer model: {configured[0]} ({configured[2]})" if configured else "No answer model set.")
    st.caption("Student project, not an official TRAI service.")

if not configured:
    st.warning("No API key: sources are shown, but no answer is written.")


def show_sources(sources, label):
    with st.expander(f"{label} ({len(sources)})", icon=":material/menu_book:"):
        for i, source in enumerate(sources, start=1):
            with st.container(border=True):
                st.markdown(f"**[{i}] [{source['source']}]({source['url']})**")
                st.caption(f"{source['dated']} · match {max(source['score'], 0):.0%}")
                st.text(source["text"])


def show(result):
    status = result["status"]
    if status in BADGES:
        text, color, icon = BADGES[status]
        st.badge(text, color=color, icon=icon)
    if status == "error":
        st.error(result["answer"], icon=":material/error:")
    else:
        st.markdown(result["answer"])
    if status in ("answered", "related"):
        show_sources(result["sources"], "Sources")
    elif status == "refused" and result.get("closest"):
        show_sources(result["closest"], "Closest text found, not used")
    elif status == "error" and result["sources"]:
        show_sources(result["sources"], "Relevant passages found")


typed = st.chat_input("Ask about porting, complaints, recharges, spam calls...", max_chars=500)
question = (typed or st.session_state.pop("pending", None) or "").strip()

if not history and not question:
    st.html("""<div class="hero"><h1>How can I help with your telecom problem?</h1>
    <p>Plain answers about your rights as a mobile or broadband user in India,
    with the TRAI source shown.</p></div>""")
    with st.container(key="topics"):
        for row in (TOPICS[:3], TOPICS[3:]):
            for column, (icon, title, example, short) in zip(st.columns(3), row):
                column.button(f"**{title}**  \n{short}", icon=icon, key=f"card_{title}",
                              on_click=ask, args=(example,), width="stretch")
    st.caption("Pick a topic or type below. You can follow up with “more details”.")

for past_question, past_result in history:
    st.chat_message("user", avatar=AVATARS["user"]).write(past_question)
    with st.chat_message("assistant", avatar=AVATARS["assistant"]):
        show(past_result)

if question:
    st.chat_message("user", avatar=AVATARS["user"]).write(question)
    with st.chat_message("assistant", avatar=AVATARS["assistant"]):
        try:
            with st.spinner("Searching the TRAI documents..."):
                previous = next((r["topic"] for _, r in reversed(history) if r.get("topic")), None)
                result = rag.answer(question, previous)
        except Exception as error:
            result = {"status": "error", "answer": f"Search failed: {error}", "sources": []}
        show(result)
    history.append((question, result))
