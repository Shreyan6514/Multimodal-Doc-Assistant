import json
import pandas as pd
import streamlit as st
from processor import LOG_FILE, answer_question, extract_document

st.set_page_config(page_title="Multimodal Document Assistant", layout="wide")
st.title("Multimodal Document Assistant")
st.caption("Text • Images / Scanned Docs (OCR) • PDFs & Tables • Spreadsheets • Local QA (Ollama llama3.2:3b)")

tab_upload, tab_eval, tab_logs = st.tabs(["Upload & Extract", "Formats & Limitations", "Processing Logs"])

with tab_upload:
    uploaded = st.file_uploader(
        "Upload a document (PNG, JPG, PDF, CSV, XLSX, TXT)",
        type=["png", "jpg", "jpeg", "pdf", "csv", "xlsx", "txt"],
    )
    if uploaded:
        with st.spinner(f"Extracting content from {uploaded.name}..."):
            result = extract_document(uploaded.getvalue(), uploaded.name)
            st.session_state["doc_result"] = result
            st.session_state["doc_name"] = uploaded.name

    if "doc_result" in st.session_state:
        res = st.session_state["doc_result"]
        st.success(f"Processed **{st.session_state['doc_name']}** as **{res['type']}**")
        st.json(res["metadata"])

        if res["tables"]:
            st.subheader(f"Extracted Tables ({len(res['tables'])})")
            for idx, df in enumerate(res["tables"]):
                st.dataframe(df, use_container_width=True)

        st.subheader("Extracted Text / OCR Output")
        st.text_area("Content", value=res["text"], height=220)

        st.subheader("Ask a Question About This Document")
        question = st.text_input("Question", value="What is the main topic or key value in this document?")
        if st.button("Ask Local LLM", type="primary"):
            with st.spinner("Generating answer..."):
                ans = answer_question(res["text"], question)
            st.markdown(f"**Answer:** {ans}")

with tab_eval:
    st.subheader("Supported Formats & Known Limitations")
    st.table(pd.DataFrame([
        {"Format": "PNG / JPG / JPEG", "Pipeline": "Pillow + Tesseract OCR", "Limitation": "Accuracy drops on low-res, rotated, or handwritten scans"},
        {"Format": "PDF", "Pipeline": "pdfplumber text & table parser", "Limitation": "Scanned PDFs without embedded text require image conversion + OCR"},
        {"Format": "CSV / XLSX", "Pipeline": "pandas DataFrame extraction", "Limitation": "Complex merged cells or embedded charts are ignored"},
        {"Format": "TXT", "Pipeline": "UTF-8 decode", "Limitation": "Large files truncated to 4,000 chars for local LLM QA context"},
    ]))

with tab_logs:
    st.subheader("Processing Metrics (`logs/multimodal_metrics.jsonl`)")
    if LOG_FILE.exists():
        rows = [json.loads(line) for line in LOG_FILE.read_text(encoding="utf-8").splitlines() if line.strip()]
        if rows:
            st.dataframe(pd.DataFrame(rows).iloc[::-1], use_container_width=True)
    else:
        st.info("No documents processed yet.")