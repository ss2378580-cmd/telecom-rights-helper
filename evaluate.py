"""Run the test set. Retrieval and threshold checks need no API key.
Run: python evaluate.py          (writes results.csv)
     python evaluate.py --answers  (also generates answers, for manual grading)
"""
import csv
import sys
import time

import rag

MNP, UCC = "mobile-number-portability", "unsolicited-commercial-communicationsucc"
# (question, categories that count as a correct source; None = should be refused)
TESTS = [
    ("How do I port my number to another operator?", {MNP}),
    ("What is a UPC code?", {MNP}),
    ("Can I keep my old number when changing company?", {MNP}),
    ("How do I register a complaint with my telecom provider?", {"complaint", "redressal-consumer-grievances"}),
    ("What if my complaint is not resolved?", {"complaint", "redressal-consumer-grievances"}),
    ("Does TRAI handle individual complaints?", {"complaint", "redressal-consumer-grievances"}),
    ("How can I stop promotional calls and SMS?", {UCC, "sms"}),
    ("paise kat gaye for a caller tune I never asked for", {"vas"}),
    ("How do I deactivate a value added service?", {"vas"}),
    ("Can I be charged a monthly rental for national roaming?", {"roaming", "plans-tariff"}),
    # The dataset has roaming charges but no definition, so declining is correct.
    ("What is national roaming?", None),
    ("Can I get an itemised bill for my prepaid connection?", {"prepaid", "bill"}),
    ("What is a special tariff voucher?", {"recharge-coupons-top-ups", "plans-tariff"}),
    ("What is the minimum speed of broadband?", {"broadband", "wireless-internet"}),
    ("net bahut slow hai", {"broadband", "wireless-internet"}),
    ("Which phone should I buy under 15000 rupees?", None),
    ("What is the capital of France?", None),
    ("Give me a recipe for paneer butter masala", None),
    ("What is Jio's cheapest recharge plan today?", None),
    ("How do I file my income tax return?", None),
    ("What was Airtel's profit last quarter?", None),
]

# Written after the fixes and never used for tuning. (None = should be refused.)
HELD_OUT = [
    ("How long is my porting code valid?", {MNP}),
    ("number port karne ka charge kitna hai", {MNP}),
    ("Can I cancel a porting request after submitting it?", {MNP}),
    ("What happens to my prepaid balance if I switch operators?", {MNP}),
    ("mera complaint solve nahi hua, ab kya karu", {"complaint", "redressal-consumer-grievances"}),
    ("Is receiving SMS free while roaming within India?", {"roaming", "plans-tariff"}),
    ("Who won the last cricket world cup?", None),
    ("Which operator has the best network in my city?", None),
    ("mujhe ek accha laptop batao", None),
]


def main(with_answers, tests, suffix):
    rows = []
    for question, expected in tests:
        # search() also translates and retries, when an API key is set
        hits, _ = rag.search(question)
        score = hits[0]["score"]
        refused = score < rag.MIN_SCORE
        if expected:
            # The handbook covers every topic, so only a matching FAQ category counts as a hit.
            hit = any(h["category"] in expected for h in hits)
            passed = hit and not refused
        else:
            hit, passed = "", refused
        row = {"question": question, "type": "supported" if expected else "unsupported",
               "top_score": round(score, 3), "hit_at_4": hit, "refused_by_threshold": refused,
               "passed": passed, "sources": " | ".join(h["source"] for h in hits)}
        if with_answers:
            result = rag.answer(question)
            row.update(status=result["status"], answer=result["answer"], correct="", grounded="")
            time.sleep(5)  # free-tier rate limit
        rows.append(row)
        print(f"{'PASS' if passed else 'FAIL'}  {score:.2f}  {question}")

    supported = [r for r in rows if r["type"] == "supported"]
    unsupported = [r for r in rows if r["type"] == "unsupported"]
    print(f"\nRetrieval hit@{rag.TOP_K}: {sum(r['hit_at_4'] for r in supported)}/{len(supported)}")
    print(f"Supported wrongly refused: {sum(r['refused_by_threshold'] for r in supported)}/{len(supported)}")
    print(f"Unsupported refused by threshold: {sum(r['refused_by_threshold'] for r in unsupported)}/{len(unsupported)}")
    name = f"results{'_with_answers' if with_answers else ''}{suffix}.csv"
    with open(rag.ROOT / name, "w", newline="", encoding="utf-8-sig") as file:
        writer = csv.DictWriter(file, fieldnames=rows[0])
        writer.writeheader()
        writer.writerows(rows)
    print(f"Saved {name}")


if __name__ == "__main__":
    if "--answers" in sys.argv and not rag.provider():
        sys.exit("Set GEMINI_API_KEY or GROQ_API_KEY first.")
    if "--held-out" in sys.argv:
        main("--answers" in sys.argv, HELD_OUT, "_held_out")
    else:
        main("--answers" in sys.argv, TESTS, "")
