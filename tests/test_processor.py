import sys
from pathlib import Path
from PIL import Image, ImageDraw
import io

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from processor import extract_document


def test_extract_text():
    res = extract_document(b"Invoice #1042\nTotal: EUR 500", "invoice.txt")
    assert res["type"] == "Plain Text"
    assert "EUR 500" in res["text"]


def test_extract_csv_table():
    csv_bytes = b"item,price\nLaptop,1200\nMouse,25\n"
    res = extract_document(csv_bytes, "items.csv")
    assert len(res["tables"]) == 1
    assert len(res["tables"][0]) == 2


def test_extract_image_metadata():
    img = Image.new("RGB", (300, 100), color="white")
    draw = ImageDraw.Draw(img)
    draw.text((10, 40), "TEST 123", fill="black")
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    res = extract_document(buf.getvalue(), "sample.png")
    assert res["metadata"]["width"] == 300
    assert res["metadata"]["height"] == 100