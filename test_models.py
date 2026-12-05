from llm import call

for tier in ["small", "medium", "large"]:
    r = call(tier, "What is 12 x 12? Answer with just the number.")
    print(tier, "|", r["model"], "|", r["text"].strip(), "|", r["latency"], "s |", r["tokens"], "tokens")