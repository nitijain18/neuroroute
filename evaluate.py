import os, sys, json, time
os.environ["NO_FALLBACK"] = "1"          # never use the local fallback while evaluating

from router import BASE, load_data
from executor import execute, grade, BASELINES
from adaptive import run_adaptive

SYSTEMS = ["always_small", "always_large", "always_full", "adaptive"]
OUT = BASE / "data" / "results"
OUT.mkdir(parents=True, exist_ok=True)


def run_one(system, row, cv):
    if system == "adaptive":
        o = run_adaptive(row["query"], tier=cv[str(row["id"])])
        abstained = o["status"] == "abstained"
        path = f'{o["start_tier"]}->{o["final_tier"]}'
        events = o["events"]
    else:
        o = execute(row["query"], BASELINES[system])
        abstained, path, events = False, "fixed", []
    correct = (not abstained) and grade(o["answer"], row["answer"])
    return {"id": row["id"], "tier": row["tier"], "risk": row["risk"],
            "query": row["query"], "gold": row["answer"], "answer": o["answer"],
            "correct": correct, "abstained": abstained, "path": path,
            "latency": o["latency"], "tokens": o["tokens"], "cost": o["cost"],
            "events": events}


def run_system(system):
    rows = load_data()
    cv = json.load(open(BASE / "data" / "router_cv.json"))
    f = OUT / f"{system}.json"
    done = json.load(open(f)) if f.exists() else {}
    print(f"\n=== {system}: {len(done)}/{len(rows)} already done ===")

    for row in rows:
        key = str(row["id"])
        if key in done:
            continue
        for attempt in range(3):
            try:
                done[key] = run_one(system, row, cv)
                break
            except Exception as e:
                print(f"  query {key} failed ({e}); waiting 30 s")
                time.sleep(30)
        else:
            print(f"  query {key} skipped; rerun the script later to retry it")
            continue
        json.dump(done, open(f, "w"), indent=1)   # save after every query
        if len(done) % 10 == 0:
            print(f"  {len(done)}/{len(rows)} done")
    print(f"{system} finished: {len(done)}/{len(rows)}")


if __name__ == "__main__":
    for s in (sys.argv[1:] or SYSTEMS):
        run_system(s)