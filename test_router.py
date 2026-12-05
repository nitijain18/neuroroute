from router import route

for q in [
    "What is 45 plus 18? Answer with just the number.",
    "How long is the Route 42 bus journey? Answer with just the number.",
    "Can I take Zentrol with Alprazine? Answer yes or no.",
    "Is it safe to cross Maple Street when the signal is silent? Answer yes or no.",
]:
    print(route(q))