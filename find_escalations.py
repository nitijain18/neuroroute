import json
from router import BASE

d = json.load(open(BASE / "data" / "results" / "adaptive.json"))
for r in d.values():
    if r["path"] in ("easy->medium", "easy->high", "medium->high"):
        print(r["path"], "|", r["query"], "->", r["answer"], "| correct:", r["correct"])
        for e in r["events"]:
            print("     ", e)