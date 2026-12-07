import ollama
from search import search

MODEL = "llama3.2"
MIN_SCORE = 6  # below this, the evidence is too weak

RULES = """You answer questions about company policies.
Use ONLY the sections given. Do not use outside knowledge.
After each fact, cite it like [Policy, Version, Section].
If a section is marked OLD VERSION, say it is an old version
and prefer the current one, unless the question asks to compare.
If the sections do not answer the question, reply exactly:
I can't find this in the policy documents."""

def version_number(v):
    digits = "".join(c for c in str(v) if c.isdigit())
    return int(digits) if digits else 0

def answer(question, role="employee"):
    found = search(question, role, top_k=5)
    if not found or found[0][0] < MIN_SCORE:
        return "I can't find this in the policy documents.", []

    # Newest version of each policy among the found sections
    newest = {}
    for _, s in found:
        p = s.get("policy", s["file"])
        newest[p] = max(newest.get(p, 0), version_number(s.get("version")))

    parts = []
    for _, s in found:
        p = s.get("policy", s["file"])
        old = version_number(s.get("version")) < newest[p]
        label = "OLD VERSION" if old else "CURRENT"
        parts.append(
            f"[{p}, {s.get('version', '')}, {s['section']}] "
            f"({label}, effective {s.get('effective_date', 'unknown')})\n{s['text']}"
        )
    context = "\n\n".join(parts)

    reply = ollama.chat(
        model=MODEL,
        messages=[
            {"role": "system", "content": RULES},
            {"role": "user", "content": f"Sections:\n{context}\n\nQuestion: {question}"},
        ],
        options={"temperature": 0},  # 0 = no creativity, stick to the facts
    )
    return reply["message"]["content"], [s for _, s in found]

if __name__ == "__main__":
    for q, role in [
        ("When must travel expense claims be submitted?", "employee"),
        ("How did the claim deadline change from v1 to v2?", "employee"),
        ("What is the appraisal rating scale?", "employee"),
        ("Are exceptions automatically approved?", "employee"),
    ]:
        text, _ = answer(q, role)
        print(f"\nQ: {q}\nA: {text}")