import hashlib
import os

import streamlit as st

from rag import Index, ollama_selector, pdf_pages
from samples import SAMPLES, sample_pdf


st.set_page_config(page_title="PolicyLens AI", page_icon="📄")
st.title("PolicyLens AI")
st.caption("Ask questions about a policy or contract and verify the answer on its PDF page.")

with st.sidebar:
    source = st.radio("Document source", ["Public sample", "Upload a PDF"])
    if source == "Public sample":
        sample = st.selectbox("Sample document", list(SAMPLES))
        name, data = sample, sample_pdf(sample)
        st.download_button("Download sample PDF", data, f"{sample}.pdf", "application/pdf")
    else:
        upload = st.file_uploader("Policy or contract PDF", type=["pdf"], max_upload_size=15)
        name, data = (upload.name, upload.getvalue()) if upload else ("", b"")
    st.caption("Uploaded documents and chat history are kept in this browser session's server memory.")

model = os.getenv("POLICYLENS_OLLAMA_MODEL", "").strip()
key = (name, hashlib.sha256(data).digest(), model)
if st.session_state.get("document_key") != key:
    st.session_state.update(document_key=key, messages=[], index=None, error="")
    if data:
        try:
            with st.spinner("Indexing PDF pages…"):
                st.session_state.index = Index(pdf_pages(data))
        except ValueError as exc:
            st.session_state.error = str(exc)
    elif name:
        st.session_state.error = "The uploaded PDF is empty."

index = st.session_state.index
if not index:
    if st.session_state.error:
        st.error(st.session_state.error)
    else:
        st.info("Choose a public sample or upload a searchable PDF to begin.")
    st.stop()

with st.sidebar:
    st.text(name)
    st.caption(f"{len(index.chunks)} indexed passages")
    if st.button("Clear chat"):
        st.session_state.messages = []


def show_answer(answer):
    st.text(answer.text)
    if answer.evidence:
        with st.expander(f"Source · PDF page {answer.evidence.page}"):
            st.text(answer.evidence.text)


for question, answer in st.session_state.messages:
    with st.chat_message("user"):
        st.text(question)
    with st.chat_message("assistant"):
        show_answer(answer)


if question := st.chat_input("Ask a question about this document", max_chars=600):
    question = question.strip()
    if question:
        with st.chat_message("user"):
            st.text(question)
        with st.chat_message("assistant"):
            try:
                with st.spinner("Checking the document…"):
                    answer = index.ask(question, ollama_selector(model) if model else None)
            except (OSError, ValueError, KeyError, AttributeError):
                st.error("The local answer model is unavailable. Check the Ollama configuration and try again.")
            else:
                show_answer(answer)
                st.session_state.messages = (st.session_state.messages + [(question, answer)])[-30:]
