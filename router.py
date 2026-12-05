import json, pathlib, joblib, numpy as np
from sentence_transformers import SentenceTransformer
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import cross_val_predict, StratifiedKFold
from sklearn.metrics import classification_report, confusion_matrix

BASE = pathlib.Path(__file__).resolve().parent

TIERS = ["easy", "medium", "high"]
PLANS = {
    "easy":   ["small"],
    "medium": ["retrieve", "medium"],
    "high":   ["retrieve", "large", "verify"],
}
RISK_THRESHOLD = 0.35     # P(high) at or above this -> treat as high-risk
UNSURE_THRESHOLD = 0.50   # below this, an "easy" prediction is bumped to medium

_embedder = None
def embed(texts):
    global _embedder
    if _embedder is None:
        _embedder = SentenceTransformer("all-MiniLM-L6-v2")
    return _embedder.encode(texts, normalize_embeddings=True)

def load_data(path=None):
    path = path or BASE / "data" / "test_set.jsonl"
    with open(path, encoding="utf-8") as f:
        return [json.loads(l) for l in f if l.strip()]

def decide(probs):
    """probs: dict tier -> probability. Returns (tier, reason)."""
    tier = max(probs, key=probs.get)
    if tier != "high" and probs["high"] >= RISK_THRESHOLD:
        return "high", "risk escalation"
    if tier == "easy" and probs["easy"] < UNSURE_THRESHOLD:
        return "medium", "low confidence, bumped up"
    return tier, "classifier"

def route(query, clf=None, has_image=False):
    clf = clf or joblib.load(BASE / "router.pkl")
    p = clf.predict_proba(embed([query]))[0]
    probs = {str(c): float(x) for c, x in zip(clf.classes_, p)}
    tier, reason = decide(probs)
    steps = list(PLANS[tier])
    if has_image:
        steps.insert(0, "ocr")   # vision decision (used in a later step)
    return {"query": query, "tier": tier, "reason": reason,
            "router_confidence": round(max(probs.values()), 3),
            "probs": {k: round(v, 3) for k, v in probs.items()},
            "steps": steps}

if __name__ == "__main__":
    rows = load_data()
    X = embed([r["query"] for r in rows])
    y = np.array([r["tier"] for r in rows])
    clf = LogisticRegression(max_iter=2000, C=5)

    # 5-fold cross-validation: every query is routed by a model that never saw it.
    cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=0)
    P = cross_val_predict(clf, X, y, cv=cv, method="predict_proba")
    classes = sorted(set(y))                       # ['easy', 'high', 'medium']
    final = []
    for p in P:
        tier, _ = decide(dict(zip(classes, p)))
        final.append(tier)
    final = np.array(final)

    print("Router accuracy:", round((final == y).mean() * 100, 1), "%")
    print(classification_report(y, final, labels=TIERS, digits=3))
    print("Confusion matrix (rows=true, cols=predicted):", TIERS)
    print(confusion_matrix(y, final, labels=TIERS))
    unsafe = int(((y == "high") & (final != "high")).sum())
    print("High-risk queries sent to a cheaper path (dangerous):", unsafe)

    # Save the cross-validated routing for the evaluation in Step 5
    with open(BASE / "data" / "router_cv.json", "w") as f:
        json.dump({str(r["id"]): str(t) for r, t in zip(rows, final)}, f)

    # Final router for the live demo, trained on all data
    clf.fit(X, y)
    joblib.dump(clf, BASE / "router.pkl")
    print("Saved router.pkl and data/router_cv.json")