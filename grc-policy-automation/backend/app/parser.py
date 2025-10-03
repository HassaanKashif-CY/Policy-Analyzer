from pdfminer.high_level import extract_text
from docx import Document
import os

def extract_clauses(filepath):
    """
    Extract text from PDF or DOCX or plain text file.
    Return list of clauses dicts: {'id': int, 'text': str}
    Clause splitting is naive: split on double newline or on headings.
    """
    _, ext = os.path.splitext(filepath)
    ext = ext.lower()
    text = ''
    try:
        if ext == '.pdf':
            text = extract_text(filepath)
        elif ext in ('.docx', '.doc'):
            doc = Document(filepath)
            text = '\n'.join([p.text for p in doc.paragraphs if p.text and p.text.strip()])
        else:
            with open(filepath, 'r', encoding='utf-8', errors='ignore') as f:
                text = f.read()
    except Exception as e:
        # fallback: return empty
        return []

    # Normalize and split into clauses
    lines = [ln.strip() for ln in text.splitlines()]
    # join consecutive non-empty lines into paragraphs
    paras = []
    cur = []
    for ln in lines:
        if ln == '':
            if cur:
                paras.append(' '.join(cur).strip())
                cur = []
        else:
            cur.append(ln)
    if cur:
        paras.append(' '.join(cur).strip())

    # if still empty, return whole text as single clause
    if not paras and text.strip():
        paras = [text.strip()]

    # Filter out very short paras
    paras = [p for p in paras if len(p) > 10]

    return [{'id': i, 'text': p} for i, p in enumerate(paras)]
