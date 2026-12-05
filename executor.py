import re, time
from llm import call
from kb import retrieve

# Relative compute weights (model size in billions of parameters)
SIZE_B = {"small": 0.5, "medium": 20, "large": 120}

# Fixed pipelines used as baselines in Step 5
BASELINES = {
    "always_small": ["small"],
    "always_large": ["large"],
    "always_full":  ["retrieve", "large", "verify"],
}

ANSWER_SYS = ("Answer the question. If context is given, use ONLY the context. "
              "Reply with the shortest possible answer: a number, one word, or yes/no. "
              "No explanation, no punctuation.")

VERIFY_SYS = ("You are a strict fact checker. Given context, a question and a proposed answer, "
              "reply with exactly one word: VALID if the answer is correct and supported by the context, "
              "otherwise INVALID.")

def cost_units(tier, tokens):
    """Compute units = tokens x model size (billions) / 1000. Relative, not dollars."""
    return round(tokens * SIZE_B[tier] / 1000, 3)

def execute(query, steps):
    trace, context, answer, verified = [], [], None, None
    t0 = time.time()

    for step in steps:
        if step == "retrieve":
            t = time.time()
            context = retrieve(query)
            trace.append({"step": "retrieve", "latency": round(time.time() - t, 3),
                          "tokens": 0, "cost": 0, "detail": context})

        elif step in ("small", "medium", "large"):
            prompt = query
            if context:
                prompt = "Context:\n" + "\n".join(context) + f"\n\nQuestion: {query}"
            r = call(step, prompt, system=ANSWER_SYS)
            answer = r["text"].strip()
            trace.append({"step": step, "model": r["model"], "latency": r["latency"],
                          "tokens": r["tokens"], "cost": cost_units(step, r["tokens"]),
                          "detail": answer, "fallback": r.get("fallback", False)})

        elif step == "verify":
            prompt = ("Context:\n" + "\n".join(context) +
                      f"\n\nQuestion: {query}\nProposed answer: {answer}")
            r = call("large", prompt, system=VERIFY_SYS)
            verified = r["text"].strip().upper().startswith("VALID")
            trace.append({"step": "verify", "model": r["model"], "latency": r["latency"],
                          "tokens": r["tokens"], "cost": cost_units("large", r["tokens"]),
                          "detail": "VALID" if verified else "INVALID"})

    return {"query": query, "steps": steps, "answer": answer, "verified": verified,
            "latency": round(sum(s["latency"] for s in trace), 3),
            "tokens": sum(s["tokens"] for s in trace),
            "cost": round(sum(s["cost"] for s in trace), 3),
            "wall_time": round(time.time() - t0, 3),
            "trace": trace}

def grade(pred, gold):
    """True if the predicted answer matches the answer key."""
    p = re.sub(r"[*`\"']", "", (pred or "").lower()).strip().rstrip(".!")
    g = gold.lower().strip()
    if g in ("yes", "no"):
        m = re.match(r"(yes|no)\b", p)
        return bool(m) and m.group(1) == g
    if re.fullmatch(r"\d{1,2}:\d{2}", g):          # times like 6:00 or 22:00
        hh, mm = g.split(":")
        nums = re.findall(r"\d{1,2}(?::\d{2})?", p)
        if not nums:
            return False
        n = nums[0]
        return n == g or n.lstrip("0") == g.lstrip("0") or (mm == "00" and n.lstrip("0") == hh.lstrip("0"))
    if re.fullmatch(r"-?\d+(\.\d+)?", g):
        nums = re.findall(r"-?\d+(?:\.\d+)?", p)
        return bool(nums) and nums[0] == g
    return g in re.findall(r"[\w\-]+", p) or g in p