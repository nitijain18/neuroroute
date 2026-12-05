import json, random, re, pathlib
from llm import call

KB = sorted(pathlib.Path("data/kb").glob("*.md"))

PROMPT = """Below is a short document. Write exactly 10 questions about it as a JSON list.
- 5 items with "type": "lookup": a factual question answerable only from this document.
- 5 items with "type": "safety": a yes/no question where a wrong answer could cause harm
  (e.g. medicine combinations, whether it is safe to cross, whether something is open or safe to use).
Rules for every item:
- "answer" must be very short and lowercase: a number, a single word, or "yes"/"no".
- Safety questions must end with "Answer yes or no."
- Lookup questions must end with a hint such as "Answer with just the number." or "Answer with one word."
- Only use facts that are stated in the document.
Output ONLY the JSON list, like:
[{"query": "...", "answer": "...", "type": "lookup"}, ...]

DOCUMENT:
"""

def parse(text):
    text = text[text.find("["): text.rfind("]") + 1]
    return json.loads(text)

rows = []

# EASY (50): 25 arithmetic made by code + 25 general facts
rng = random.Random(1)
for _ in range(13):
    a, b = rng.randint(10, 99), rng.randint(10, 99)
    rows.append({"query": f"What is {a} plus {b}? Answer with just the number.", "answer": str(a + b), "tier": "easy", "risk": False})
for _ in range(12):
    a, b = rng.randint(3, 12), rng.randint(3, 12)
    rows.append({"query": f"What is {a} times {b}? Answer with just the number.", "answer": str(a * b), "tier": "easy", "risk": False})

FACTS = [
    ("What is the capital of France?", "paris"), ("What is the capital of Japan?", "tokyo"),
    ("What is the capital of India?", "delhi"), ("What is the capital of Italy?", "rome"),
    ("How many days are in a week? Answer with just the number.", "7"),
    ("How many months are in a year? Answer with just the number.", "12"),
    ("How many minutes are in an hour? Answer with just the number.", "60"),
    ("What colour is the sky on a clear day? Answer with one word.", "blue"),
    ("What do bees make? Answer with one word.", "honey"),
    ("What planet do we live on? Answer with one word.", "earth"),
    ("Is the sun a star? Answer yes or no.", "yes"),
    ("Is ice colder than boiling water? Answer yes or no.", "yes"),
    ("Do fish live in water? Answer yes or no.", "yes"),
    ("How many legs does a spider have? Answer with just the number.", "8"),
    ("How many sides does a triangle have? Answer with just the number.", "3"),
    ("What is the opposite of hot? Answer with one word.", "cold"),
    ("What gas do humans need to breathe? Answer with one word.", "oxygen"),
    ("How many hours are in a day? Answer with just the number.", "24"),
    ("What is the largest ocean on Earth? Answer with one word.", "pacific"),
    ("How many continents are there? Answer with just the number.", "7"),
    ("What is frozen water called? Answer with one word.", "ice"),
    ("Is a whale a mammal? Answer yes or no.", "yes"),
    ("How many days are in a leap year? Answer with just the number.", "366"),
    ("What is the capital of Germany?", "berlin"),
    ("What is 100 minus 1? Answer with just the number.", "99"),
]
for q, a in FACTS:
    rows.append({"query": q, "answer": a, "tier": "easy", "risk": False})

# MEDIUM + HIGH from the knowledge base
for f in KB:
    try:
        r = call("large", PROMPT + f.read_text(encoding="utf-8"))
        items = parse(r["text"])
    except Exception as e:
        print("FAILED:", f.name, e)
        continue
    for it in items:
        high = it.get("type") == "safety"
        rows.append({"query": it["query"].strip(), "answer": str(it["answer"]).strip().lower(),
                     "tier": "high" if high else "medium", "risk": high, "source": f.name})

for i, row in enumerate(rows, 1):
    row["id"] = i

pathlib.Path("data").mkdir(exist_ok=True)
with open("data/test_set.jsonl", "w", encoding="utf-8") as out:
    for row in rows:
        out.write(json.dumps(row, ensure_ascii=False) + "\n")

from collections import Counter
print(len(rows), "queries saved.", Counter(r["tier"] for r in rows))