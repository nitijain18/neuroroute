import json
from router import BASE
from executor import grade

for f in (BASE / "data" / "results").glob("*.json"):
    d = json.load(open(f))
    for r in d.values():
        r["correct"] = (not r["abstained"]) and grade(r["answer"], r["gold"])
    json.dump(d, open(f, "w"), indent=1)
    print("regraded", f.name)