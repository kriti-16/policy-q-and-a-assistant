import json, re
from pathlib import Path
from ingest import read_file, DATA

# A heading is a line starting with a number like "4." or "9.1" or "Section 4"
HEADING = re.compile(r"^\s*(Section\s+)?(\d+(\.\d+)*)[.)]?\s+\S", re.IGNORECASE)

def split_sections(text, file_name):
    sections, current = [], None
    for line in text.splitlines():
        if HEADING.match(line):
            if current:
                sections.append(current)
            current = {"file": file_name, "section": line.strip()[:80], "text": ""}
        elif current:
            current["text"] += line + "\n"
    if current:
        sections.append(current)

    # Fallback: no headings found, so cut into equal pieces
    if len(sections) < 2:
        size = 1000
        sections = [
            {"file": file_name, "section": f"Part {i // size + 1}", "text": text[i:i + size]}
            for i in range(0, len(text), size)
        ]
    return sections

if __name__ == "__main__":
    all_sections = []
    for f in DATA.iterdir():
        text = read_file(f)
        if text:
            parts = split_sections(text, f.name)
            print(f"{f.name}: {len(parts)} sections")
            all_sections.extend(parts)

    Path("sections.json").write_text(json.dumps(all_sections, indent=2), encoding="utf-8")
    print(f"Saved {len(all_sections)} sections to sections.json")