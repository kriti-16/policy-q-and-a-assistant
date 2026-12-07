import re
from answer import answer

REFUSAL = "I can't find this in the policy documents."
STOP = set("""the a an and or of to in on for is are be with by as at from that this
it its within must can may will not any all your you their they should after before
than per""".split())

def numbers(text):
    return set(re.findall(r"\d+(?:\.\d+)?", text))

def key_words(text):
    return {w for w in re.findall(r"[a-z]+", text.lower())
            if len(w) > 3 and w not in STOP}

def strip_citations(text):
    return re.sub(r"\[[^\[\]]*\]", "", text)

def version_num(v):
    d = "".join(c for c in str(v) if c.isdigit())
    return int(d) if d else 0

def check_answer(text, sections, comparing=False):
    body = strip_citations(text)
    all_text = " ".join(s["section"] + " " + s["text"] for s in sections)

    # Check 1: every number in the answer exists in the found sections
    missing = numbers(body) - numbers(all_text)
    if missing:
        return False, [], f"numbers not in sources: {missing}"

    # Check 2: most key words appear in the found sections
    words = key_words(body)
    if words:
        covered = len(words & key_words(all_text)) / len(words)
        if covered < 0.6:
            return False, [], f"only {covered:.0%} of words found in sources"

    # Code picks the citations: rank sections by how much of the answer they hold
    ranked = []
    for s in sections:
        s_text = s["section"] + " " + s["text"]
        score = 3 * len(numbers(body) & numbers(s_text)) + len(words & key_words(s_text))
        ranked.append((score, s))
    ranked.sort(key=lambda x: x[0], reverse=True)
    best = ranked[0][0]
    used = [s for score, s in ranked if score >= best * 0.7 and score > 0]

    # Hide old versions unless the question is a comparison
    if not comparing:
        newest = {}
        for s in used:
            p = s.get("policy")
            newest[p] = max(newest.get(p, 0), version_num(s.get("version")))
        used = [s for s in used if version_num(s.get("version")) == newest[s.get("policy")]]
    if not used:
        used = sections[:1]
    return True, used, ""

def ask(question, role="employee"):
    text, sections = answer(question, role)
    if REFUSAL.lower() in text.lower() or not sections:
        return {"answer": REFUSAL, "sources": [], "verified": True}

    comparing = any(w in question.lower() for w in ["change", "compare", "differ", "v1", "old"])
    ok, used, reason = check_answer(text, sections, comparing)
    if not ok:
        print(f"  (blocked: {reason}) model wrote: {text[:200]}")
        return {"answer": REFUSAL, "sources": [], "verified": False}

    sources = [f"{s.get('policy')}, {s.get('version')}, {s['section']}"
               f" (effective {s.get('effective_date')})" for s in used]
    return {"answer": strip_citations(text).strip(), "sources": sources, "verified": True}

if __name__ == "__main__":
    for q, role in [
        ("When must travel expense claims be submitted?", "employee"),
        ("How did the claim deadline change from v1 to v2?", "employee"),
        ("What is the appraisal rating scale?", "employee"),
        ("What is the appraisal rating scale?", "manager"),
    ]:
        r = ask(q, role)
        print(f"\nQ: {q} ({role})\nA: {r['answer']}")
        for src in r["sources"]:
            print("   Source:", src)
        print("Verified:", r["verified"])