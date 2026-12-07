import csv, sys, time
from pathlib import Path
from openpyxl import load_workbook

sys.path.insert(0, "app")
from verify import ask

def load_questions():
    sheet = load_workbook("data/policy_qa_dataset.xlsx")["Test questions"]
    rows = list(sheet.iter_rows(values_only=True))
    headers = [str(h).strip().lower() if h else "" for h in rows[0]]
    return [dict(zip(headers, r)) for r in rows[1:] if r[1]]

def main():
    questions = load_questions()
    results = []
    totals = {"behaviour": 0, "accuracy": 0, "accuracy_n": 0, "source": 0, "source_n": 0}

    for i, q in enumerate(questions, 1):
        question = str(q["question"])
        role = str(q.get("role") or "employee").strip().lower()
        expect_answer = "answer" in str(q.get("expected result", "")).lower()
        must_contain = str(q.get("answer must contain") or "").strip()
        exp_source = str(q.get("expected source") or "")
        exp_section = exp_source.split("#s")[-1] if "#s" in exp_source else ""

        start = time.time()
        r = ask(question, role)
        secs = round(time.time() - start, 1)
        answered = bool(r["sources"])

        # Score 1: answered or refused correctly
        behaviour_ok = answered == expect_answer
        totals["behaviour"] += behaviour_ok

        # Score 2: answer contains the expected fact
        accuracy_ok = ""
        if expect_answer and must_contain:
            accuracy_ok = must_contain.lower() in r["answer"].lower()
            totals["accuracy"] += accuracy_ok
            totals["accuracy_n"] += 1

        # Score 3: the expected section is among the sources
        source_ok = ""
        if expect_answer and exp_section:
            source_ok = any(f", {exp_section}" in s or f" {exp_section} " in s
                            for s in r["sources"])
            totals["source"] += source_ok
            totals["source_n"] += 1

        mark = "PASS" if behaviour_ok and accuracy_ok is not False else "FAIL"
        print(f"{i:2}. [{mark}] ({role}) {question}  ({secs}s)")
        if mark == "FAIL":
            print(f"      got: {r['answer'][:150]}")

        results.append({"#": i, "question": question, "role": role,
                        "expected": "answer" if expect_answer else "refuse",
                        "got": "answer" if answered else "refuse",
                        "behaviour_ok": behaviour_ok, "accuracy_ok": accuracy_ok,
                        "source_ok": source_ok, "seconds": secs,
                        "answer": r["answer"], "sources": " | ".join(r["sources"])})

    n = len(questions)
    print("\n===== SCORES =====")
    print(f"Correct behaviour: {totals['behaviour']}/{n}")
    if totals["accuracy_n"]:
        print(f"Answer accuracy:   {totals['accuracy']}/{totals['accuracy_n']}")
    if totals["source_n"]:
        print(f"Right source:      {totals['source']}/{totals['source_n']}")

    out = Path("eval/results.csv")
    with out.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=results[0].keys())
        w.writeheader()
        w.writerows(results)
    print(f"Full results saved to {out}")

if __name__ == "__main__":
    main()