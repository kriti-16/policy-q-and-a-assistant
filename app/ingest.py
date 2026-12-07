from pathlib import Path
from pypdf import PdfReader
from docx import Document

DATA = Path("data")

def read_file(path):
    if path.suffix == ".pdf":
        return "\n".join(p.extract_text() or "" for p in PdfReader(path).pages)
    if path.suffix == ".docx":
        return "\n".join(p.text for p in Document(path).paragraphs)
    if path.suffix == ".txt":
        return path.read_text(encoding="utf-8")
    return None

if __name__ == "__main__":
    for f in DATA.iterdir():
        text = read_file(f)
        if text:
            print(f"{f.name}: {len(text)} characters")
            print(text[:200], "\n---")