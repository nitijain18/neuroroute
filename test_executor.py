from router import route
from executor import execute

for q in [
    "What is 45 plus 18? Answer with just the number.",
    "How long is the Route 42 bus journey? Answer with just the number.",
    "Can I take Zentrol with Alprazine? Answer yes or no.",
]:
    plan = route(q)
    out = execute(q, plan["steps"])
    print("\nQ:", q)
    print("Route:", plan["steps"], "| tier:", plan["tier"])
    print("Answer:", out["answer"], "| verified:", out["verified"])
    print("Latency:", out["latency"], "s | tokens:", out["tokens"], "| cost units:", out["cost"])
    for s in out["trace"]:
        print("   -", s["step"], "|", s.get("model", ""), "|", s["latency"], "s |", s["tokens"], "tokens")