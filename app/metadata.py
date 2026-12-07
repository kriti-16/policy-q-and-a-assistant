import json
from pathlib import Path
from openpyxl import load_workbook

def load_metadata():
    sheet = load_workbook("data/policy_qa_dataset.xlsx")["Dataset"]
    rows = list(sheet.iter_rows(values_only=True))
    headers = rows[0]
    info = {}
    for row in rows[1:]:
        if row[1]:
            r = dict(zip(headers, row))
            info[r["File name"]] = {
                "policy": r["Policy"],
                "version": r["Version"],
                "effective_date": str(r["Effective date"]),
                "access_role": r["Access role"],
            }
    return info

if __name__ == "__main__":
    info = load_metadata()
    sections = json.loads(Path("sections.json").read_text(encoding="utf-8"))
    missing = set()
    for s in sections:
        details = info.get(s["file"])
        if details:
            s.update(details)
        else:
            missing.add(s["file"])
    Path("sections.json").write_text(json.dumps(sections, indent=2), encoding="utf-8")
    print(f"Added details to {len(sections)} sections")
    if missing:
        print("No Excel row for:", missing)