import json, re
from pathlib import Path
from rank_bm25 import BM25Okapi

SECTIONS = json.loads(Path("sections.json").read_text(encoding="utf-8"))

def words(text):
    return re.findall(r"[a-z0-9]+", text.lower())

def search(question, role="employee", top_k=5):
    # Rule 1: keep only sections this role may see
    allowed = [s for s in SECTIONS
               if role == "manager" or s.get("access_role") != "manager"]

    # Score every allowed section against the question
    bm25 = BM25Okapi([words(s["section"] + " " + s["text"]) for s in allowed])
    scores = bm25.get_scores(words(question))

    # Rule 2: lower the score of old versions
    results = []
    for s, score in zip(allowed, scores):
        if "superseded" in str(s.get("status", "")).lower():
            score *= 0.7
        results.append((score, s))

    results.sort(key=lambda x: x[0], reverse=True)
    return [(round(score, 2), s) for score, s in results[:top_k] if score > 0]

if __name__ == "__main__":
    tests = [
        ("When must travel expense claims be submitted?", "employee"),
        ("How many days of paid annual leave do I get?", "employee"),
        ("What is the appraisal rating scale?", "employee"),
        ("What is the appraisal rating scale?", "manager"),
    ]
    for q, role in tests:
        print(f"\nQ: {q}  (role: {role})")
        for score, s in search(q, role, top_k=3):
            print(f"  {score:6}  {s['policy']} {s['version']} | {s['section']}")