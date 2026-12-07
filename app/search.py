import json, re
from pathlib import Path
from rank_bm25 import BM25Okapi

SECTIONS = json.loads(Path("sections.json").read_text(encoding="utf-8"))

# Access role values in the Excel that everyone may see
OPEN_TO_ALL = {"all", "employee"}

# British and American spellings mean the same thing
SAME = {"labor": "labour", "organization": "organisation",
        "behavior": "behaviour", "center": "centre"}
COMPARE_WORDS = ["change", "compare", "differ", "v1", "old", "previous"]

def words(text):
    return [SAME.get(w, w) for w in re.findall(r"[a-z0-9]+", text.lower())]

def version_num(v):
    d = "".join(c for c in str(v) if c.isdigit())
    return int(d) if d else 0

def is_comparison(question):
    return any(w in question.lower() for w in COMPARE_WORDS)

def can_see(section, role):
    access = str(section.get("access_role", "")).strip().lower()
    if role == "manager":
        return access in OPEN_TO_ALL or access == "manager"
    return access in OPEN_TO_ALL

def search(question, role="employee", top_k=5):
    # Rule 1: keep only sections this role may see
    allowed = [s for s in SECTIONS if can_see(s, role)]
    if not allowed:
        print("WARNING: no sections available. Run app/metadata.py first.")
        return []

    # Score every allowed section against the question
    bm25 = BM25Okapi([words(s["section"] + " " + s["text"]) for s in allowed])
    scores = bm25.get_scores(words(question))

    # Newest version of each policy
    newest = {}
    for s in allowed:
        p = s.get("policy", s["file"])
        newest[p] = max(newest.get(p, 0), version_num(s.get("version")))

    # Rule 2: lower old versions, except when the question compares versions
    comparing = is_comparison(question)
    results = []
    for s, score in zip(allowed, scores):
        p = s.get("policy", s["file"])
        if not comparing and version_num(s.get("version")) < newest[p]:
            score *= 0.7
        results.append((score, s))

    results.sort(key=lambda x: x[0], reverse=True)
    k = top_k + 3 if comparing else top_k  # comparisons need both versions
    return [(round(score, 2), s) for score, s in results[:k] if score > 0]

if __name__ == "__main__":
    tests = [
        ("When must travel expense claims be submitted?", "employee"),
        ("What changed in the claim deadline between v1 and v2?", "employee"),
        ("Does the human rights policy prohibit forced labor?", "employee"),
        ("What is the appraisal rating scale?", "employee"),
        ("What is the appraisal rating scale?", "manager"),
    ]
    for q, role in tests:
        print(f"\nQ: {q}  (role: {role})")
        for score, s in search(q, role, top_k=3):
            print(f"  {score:6}  {s.get('policy', s['file'])} {s.get('version', '')} | {s['section']}")