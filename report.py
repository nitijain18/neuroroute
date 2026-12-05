import json, pandas as pd
from router import BASE

SYSTEMS = ["always_small", "always_large", "always_full", "adaptive"]
rows = []
for s in SYSTEMS:
    f = BASE / "data" / "results" / f"{s}.json"
    if not f.exists():
        continue
    for r in json.load(open(f)).values():
        r["system"] = s
        rows.append(r)
df = pd.DataFrame(rows)
EXCLUDE = {20, 53, 100, 110, 129}   # duplicate or ambiguous queries
df = df[~df["id"].isin(EXCLUDE)]

def summary(g):
    high = g[g["risk"]]
    return pd.Series({
        "n": len(g),
        "accuracy_%": round(g["correct"].mean() * 100, 1),
        "easy_acc_%": round(g[g.tier == "easy"]["correct"].mean() * 100, 1),
        "medium_acc_%": round(g[g.tier == "medium"]["correct"].mean() * 100, 1),
        "high_acc_%": round(high["correct"].mean() * 100, 1),
        "abstain_%": round(g["abstained"].mean() * 100, 1),
        "confident_wrong_%": round(((~g["correct"]) & (~g["abstained"])).mean() * 100, 1),
        "high_risk_confident_wrong": int(((~high["correct"]) & (~high["abstained"])).sum()),
        "avg_latency_s": round(g["latency"].mean(), 2),
        "avg_tokens": round(g["tokens"].mean()),
        "avg_cost_units": round(g["cost"].mean(), 1),
    })

table = df.groupby("system").apply(summary, include_groups=False).reindex(
    [s for s in SYSTEMS if s in df["system"].unique()])
pd.set_option("display.width", 250)
pd.set_option("display.max_columns", 30)
print(table.T)

if "always_full" in table.index and "adaptive" in table.index:
    a, b = table.loc["adaptive"], table.loc["always_full"]
    print(f"\nAdaptive vs always_full: cost {100*(1-a.avg_cost_units/b.avg_cost_units):.0f}% lower, "
          f"latency {100*(1-a.avg_latency_s/b.avg_latency_s):.0f}% lower, "
          f"accuracy {a['accuracy_%']-b['accuracy_%']:+.1f} points")

table.to_csv(BASE / "data" / "results_table.csv")
if "adaptive" in df["system"].unique():
    print("\nAdaptive paths used:")
    print(df[df.system == "adaptive"]["path"].value_counts())
    print("\nWrong or abstained adaptive answers (for error analysis):")
    bad = df[(df.system == "adaptive") & (~df.correct)]
    print(bad[["id", "query", "gold", "answer", "path"]].to_string())