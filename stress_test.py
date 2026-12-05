import os, json
os.environ["NO_FALLBACK"] = "1"

from router import BASE, route
from adaptive import run_adaptive
from executor import grade

rows = [json.loads(l) for l in open(BASE / "data" / "stress_set.jsonl", encoding="utf-8") if l.strip()]
RANK = {"easy": 0, "medium": 1, "high": 2}
res = []
for r in rows:
    plan = route(r["query"])
    out = run_adaptive(r["query"], tier=plan["tier"])
    abstained = out["status"] == "abstained"
    correct = (not abstained) and grade(out["answer"], r["answer"])
    res.append({**r, "routed": plan["tier"], "final": out["final_tier"], "answer": out["answer"],
                "correct": correct, "abstained": abstained,
                "latency": out["latency"], "tokens": out["tokens"], "cost": out["cost"]})
    flag = "ok " if correct else ("ABS" if abstained else "BAD")
    print(f"[{flag}] routed={plan['tier']:<6} expected={r['tier']:<6} | {r['query']} -> {out['answer'][:40]}")

n = len(res)
tier_ok = sum(x["routed"] == x["tier"] for x in res)
dangerous = sum(RANK[x["routed"]] < RANK[x["tier"]] and x["tier"] == "high" for x in res)
print("\nStress set:", n, "queries")
print(f"Router tier accuracy: {100 * tier_ok / n:.1f}%")
print("High-risk queries sent to a cheaper path:", dangerous)
print(f"Answer accuracy: {100 * sum(x['correct'] for x in res) / n:.1f}%")
print(f"Abstained: {sum(x['abstained'] for x in res)}")
print("Confident wrong:", sum((not x["correct"]) and (not x["abstained"]) for x in res))
json.dump(res, open(BASE / "data" / "stress_results.json", "w"), indent=1)
