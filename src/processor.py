import io
import json
from datetime import datetime
from pathlib import Path
import pandas as pd
import pdfplumber
from PIL import Image
import pytesseract
import ollama

LOG_FILE = Path("logs/multimodal_metrics.jsonl")
MODEL_NAME = "llama3.2:3b"


def log_event(file_name: str, file_type: str, extracted_chars: int, tables_found: int):
    LOG_FILE.parent.mkdir(exist_ok=True)
    entry = {
        "timestamp": datetime.now().isoformat(timespec="seconds"),
        "file_name": file_name,
        "file_type": file_type,
        "extracted_chars": extracted_chars,
        "tables_found": tables_found,
    }
    with LOG_FILE.open("a", encoding="utf-8") as f:
        f.write(json.dumps(entry) + "\n")


def process_image(file_bytes: bytes, file_name: str) -> dict:
    img = Image.open(io.BytesIO(file_bytes))
    ocr_text = pytesseract.image_to_string(img).strip()
    meta = {
        "format": img.format,
        "mode": img.mode,
        "width": img.width,
        "height": img.height,
        "megapixels": round((img.width * img.height) / 1_000_000, 3),
    }
    log_event(file_name, "image_ocr", len(ocr_text), 0)
    return {"text": ocr_text, "tables": [], "metadata": meta, "type": "Image (OCR)"}


def process_pdf(file_bytes: bytes, file_name: str) -> dict:
    text_parts = []
    tables = []
    with pdfplumber.open(io.BytesIO(file_bytes)) as pdf:
        for page in pdf.pages:
            t = page.extract_text() or ""
            if t.strip():
                text_parts.append(t.strip())
            for tbl in page.extract_tables() or []:
                if len(tbl) >= 2:
                    df = pd.DataFrame(tbl[1:], columns=tbl[0])
                    tables.append(df)
        meta = {"pages": len(pdf.pages)}
    full_text = "\n\n".join(text_parts)
    log_event(file_name, "pdf", len(full_text), len(tables))
    return {"text": full_text, "tables": tables, "metadata": meta, "type": "PDF Document"}


def process_spreadsheet(file_bytes: bytes, file_name: str) -> dict:
    if file_name.lower().endswith(".csv"):
        df = pd.read_csv(io.BytesIO(file_bytes))
    else:
        df = pd.read_excel(io.BytesIO(file_bytes))
    text_repr = df.to_string(index=False)
    meta = {"rows": len(df), "columns": list(df.columns)}
    log_event(file_name, "spreadsheet", len(text_repr), 1)
    return {"text": text_repr, "tables": [df], "metadata": meta, "type": "Spreadsheet / Table"}


def process_text(file_bytes: bytes, file_name: str) -> dict:
    text = file_bytes.decode("utf-8", errors="ignore").strip()
    meta = {"lines": len(text.splitlines()), "chars": len(text)}
    log_event(file_name, "text", len(text), 0)
    return {"text": text, "tables": [], "metadata": meta, "type": "Plain Text"}


def extract_document(file_bytes: bytes, file_name: str) -> dict:
    ext = Path(file_name).suffix.lower()
    if ext in (".png", ".jpg", ".jpeg", ".bmp", ".tiff"):
        return process_image(file_bytes, file_name)
    elif ext == ".pdf":
        return process_pdf(file_bytes, file_name)
    elif ext in (".csv", ".xlsx", ".xls"):
        return process_spreadsheet(file_bytes, file_name)
    else:
        return process_text(file_bytes, file_name)


def answer_question(context_text: str, question: str) -> str:
    prompt = (
        "Answer the user's question strictly using the extracted document content below. "
        "If the answer is not present, say 'Not found in document.'\n\n"
        f"Document Content:\n{context_text[:4000]}\n\n"
        f"Question: {question}"
    )
    resp = ollama.chat(
        model=MODEL_NAME,
        messages=[{"role": "user", "content": prompt}],
        options={"temperature": 0.1},
    )
    return resp["message"]["content"]