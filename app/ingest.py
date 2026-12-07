from pathlib import Path
from pypdf import PdfReader
from docx import Document

DATA = Path("data")

def text_of(el):
    return "".join(t.text or "" for t in el.iter() if t.tag.endswith("}t"))

def read_docx(path):
    lines = []
    for block in Document(path).element.body.iterchildren():
        tag = block.tag.split("}")[-1]
        if tag == "p":
            lines.append(text_of(block))
        elif tag == "tbl":  # tables, kept in their place in the document
            for row in block.iter():
                if row.tag.endswith("}tr"):
                    cells = [text_of(c).strip() for c in row if c.tag.endswith("}tc")]
                    lines.append(" | ".join(cells))
    return "\n".join(lines)

def read_file(path):
    if path.suffix == ".pdf":
        return "\n".join(p.extract_text() or "" for p in PdfReader(path).pages)
    if path.suffix == ".docx":
        return read_docx(path)
    if path.suffix == ".txt":
        return path.read_text(encoding="utf-8")
    return None

if __name__ == "__main__":
    for f in DATA.iterdir():
        text = read_file(f)
        if text:
            print(f"{f.name}: {len(text)} characters")