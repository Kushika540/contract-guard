import io
import re
import pymupdf as fitz
from pathlib import Path

SUPPORTED = (".txt", ".pdf", ".docx", ".png", ".jpg", ".jpeg")


class DocumentError(Exception):
    pass
_engine = None


def _ocr_text(img_bytes):
    """Read the text in one image with RapidOCR (offline) and return it as paragraphs."""
    global _engine
    if _engine is None:
        try:
            from rapidocr_onnxruntime import RapidOCR
        except ImportError:
            from rapidocr import RapidOCR
        _engine = RapidOCR()
    out = _engine(img_bytes)
    if hasattr(out, "txts"):                       # newer rapidocr
        lines = list(out.txts or [])
    else:                                          # rapidocr_onnxruntime returns (results, timings)
        lines = [r[1] for r in (out[0] or [])]
    paras, cur = [], ""
    for t in lines:                                # join lines into sentences, break after . : ;
        cur = (cur + " " + t).strip()
        if re.search(r"[.:;]$", t):
            paras.append(cur)
            cur = ""
    if cur:
        paras.append(cur)
    return "\n\n".join(paras)


def _pdf_ocr(data, max_pages=15):
    doc = fitz.open(stream=data, filetype="pdf")
    return "\n\n".join(_ocr_text(p.get_pixmap(dpi=200).tobytes("png")) for p in list(doc)[:max_pages])


def _continues(prev, nxt):
    """True if a paragraph ends mid-sentence and the next one carries it on (a page break in the middle of a sentence)."""
    return not re.search(r'[.:;?!)\]"”]\s*$', prev) and nxt[:1].islower()


def _pdf(data):
    doc = fitz.open(stream=data, filetype="pdf")
    paras = []
    for page in doc:
        first = True                           # first real text block on this page?
        for b in page.get_text("blocks", sort=True):
            if b[6] != 0:                      # skip images
                continue
            t = " ".join(b[4].split())
            if not t or re.fullmatch(r"\d{1,3}", t):   # empty, or a lone page number
                continue
            if first and paras and _continues(paras[-1], t):
                paras[-1] += " " + t           # join the sentence split by the page break
            else:
                paras.append(t)
            first = False
    return "\n\n".join(paras)


def _docx(data):
    from docx import Document
    doc = Document(io.BytesIO(data))
    paras = [p.text.strip() for p in doc.paragraphs if p.text.strip()]
    for table in doc.tables:                   # table text is added at the end
        for row in table.rows:
            cells = [c.text.strip() for c in row.cells if c.text.strip()]
            if cells:
                paras.append(" | ".join(cells))
    return "\n\n".join(paras)


def clean(text):
    text = text.replace("\r\n", "\n").replace("\r", "\n").replace("\x0c", "\n")
    text = text.replace("\xa0", " ").replace("­", "")
    # page-number noise: whole lines like "Page 4 of 10" / "- 4 -", and inline "Page -4-"
    text = re.sub(r"(?im)^\s*[-–]?\s*page\s*[-–]?\s*\d+(?:\s*of\s*\d+)?\s*[-–]?\s*$", "", text)
    text = re.sub(r"(?i)\bpage\s*-\s*\d+\s*-", " ", text)
    text = re.sub(r"[ \t]+\n", "\n", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def load_bytes(data, filename):
    ext = Path(filename).suffix.lower()
    if ext == ".txt":
        text = data.decode("utf-8", errors="ignore")
    elif ext == ".pdf":
        text = _pdf(data)
        if len(clean(text)) < 200:                 # no text inside: a scanned PDF, so read it with OCR
            text = _pdf_ocr(data)
    elif ext == ".docx":
        text = _docx(data)
    elif ext in (".png", ".jpg", ".jpeg"):
        text = _ocr_text(data)
    elif ext == ".docx":
        text = _docx(data)
    else:
        raise DocumentError(f"Unsupported file type '{ext}'. Use one of {SUPPORTED}.")
    text = clean(text)
    if len(text) < 200:
        raise DocumentError("Almost no text was found, even after trying OCR.")
    return text