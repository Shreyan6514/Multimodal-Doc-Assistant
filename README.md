# Multimodal Document Assistant

A local-first Python application that extracts text, metadata, and structured tables from **images/scanned documents (OCR)**, **PDFs**, **spreadsheets (`CSV`/`XLSX`)**, and **plain text**, then answers questions strictly from the extracted content using a local **Ollama (`llama3.2:3b`)** model.

## Key Features
- **Multi-Format Extraction (`src/processor.py`):**
  - **Images (`PNG`/`JPG`/`JPEG`):** `Pillow` + `Tesseract OCR` (`pytesseract`) with image dimension/mode metadata.
  - **PDFs:** `pdfplumber` text and structured table extraction.
  - **Spreadsheets (`CSV`/`XLSX`):** `pandas` / `openpyxl` DataFrame parsing.
  - **Plain Text (`TXT`):** UTF-8 decoding with line/character counts.
- **Grounded Local Q&A:** Answers questions strictly from the first 4,000 characters of extracted content via Ollama `llama3.2:3b` (`temperature=0.1`).
- **Interactive Dashboard (`src/app.py`):** Streamlit UI with **Upload & Extract**, **Formats & Limitations**, and **Processing Logs** tabs.
- **Processing Logs:** Append-only `logs/multimodal_metrics.jsonl` recording timestamp, file name, type, extracted characters, and tables found.

## Quick Start
```bash
/Library/Frameworks/Python.framework/Versions/3.13/bin/python3 -m venv venv
source venv/bin/activate
pip install streamlit pytesseract pillow pdfplumber pandas openpyxl pytest reportlab ollama

# Install Tesseract OCR on macOS if needed:
brew install tesseract

# Run unit tests
pytest

# Launch the Streamlit dashboard
streamlit run src/app.py