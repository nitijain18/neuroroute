from adaptive import run_adaptive

tests = [
    "What is 45 plus 18? Answer with just the number.",              # should stop early
    "What is 47 times 23? Answer with just the number.",             # small model may disagree -> escalate
    "How long is the Route 42 bus journey? Answer with just the number.",
    "Can I take Zentrol with Alprazine? Answer yes or no.",          # in the knowledge base -> verified
    "Can I take Zentrol with ibuprofen? Answer yes or no.",          # NOT in the knowledge base -> should abstain
]

for q in tests:
    out = run_adaptive(q)
    print("\nQ:", q)
    print("Path:", out["start_tier"], "->", out["final_tier"], "| status:", out["status"])
    print("Answer:", out["answer"], "| confidence:", out["confidence"])
    for e in out["events"]:
        print("   *", e)
    print("   latency", out["latency"], "s | tokens", out["tokens"], "| cost units", out["cost"])