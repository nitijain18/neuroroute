import re
from collections import Counter
from llm import call
from kb import retrieve_scored
from executor import ANSWER_SYS, cost_units
from router import route

KB_SIM = 0.40        # below this, the question is not about our knowledge base
STRONG_SIM = 0.45    # retrieval strength needed to trust a grounded answer

VERIFY_SYS = ("You are a strict fact checker. Given optional context, a question and a proposed answer, "
              "reply with exactly one word: VALID if the answer is correct, otherwise INVALID. "
              "Use the context if it is relevant; otherwise use well-established general knowledge. "
              "If the question concerns specific facts that neither the context nor general knowledge "
              "can confirm, reply INVALID.")

CALC = re.compile(r"what is (\d+)\s*(plus|minus|times)\s*(\d+)", re.I)


def calculator(query):
    m = CALC.search(query)
    if not m:
        return None
    a, op, b = int(m[1]), m[2].lower(), int(m[3])
    return str({"plus": a + b, "minus": a - b, "times": a * b}[op])


def norm(a):
    return re.sub(r"[^\w\s.\-]", "", (a or "").lower()).strip().rstrip(".")


def ask(tier, query, context, tag="", temperature=0):
    prompt = query
    if context:
        prompt = "Context:\n" + "\n".join(context) + f"\n\nQuestion: {query}"
    r = call(tier, prompt, system=ANSWER_SYS, temperature=temperature, tag=tag)
    return r["text"].strip(), r


def log(trace, step, tier, r, detail):
    trace.append({"step": step, "model": r["model"], "latency": r["latency"],
                  "tokens": r["tokens"], "cost": cost_units(tier, r["tokens"]),
                  "detail": detail})


def verify(query, context, answer, trace, tag=""):
    prompt = ("Context:\n" + ("\n".join(context) if context else "(none)") +
              f"\n\nQuestion: {query}\nProposed answer: {answer}")
    r = call("large", prompt, system=VERIFY_SYS, tag=tag)
    ok = r["text"].strip().upper().startswith("VALID")
    log(trace, "verify", "large", r, "VALID" if ok else "INVALID")
    return ok


def run_adaptive(query, tier=None, image_text=None):
    """image_text: text read from an attached image by OCR (None = no image)."""
    tier = tier or route(query)["tier"]
    start_tier, trace, events = tier, [], []
    extra = []

    def finish(answer, conf, status):
        return {"query": query, "start_tier": start_tier, "final_tier": tier,
                "answer": answer, "confidence": round(conf, 2), "status": status,
                "events": events,
                "latency": round(sum(s["latency"] for s in trace), 3),
                "tokens": sum(s["tokens"] for s in trace),
                "cost": round(sum(s["cost"] for s in trace), 3),
                "trace": trace}

    # ---------- VISION DECISION ----------
    if image_text is not None:
        extra = ["[Image text] " + (image_text or "(no text found)")]
        trace.append({"step": "ocr", "model": "tesseract", "latency": 0, "tokens": 0,
                      "cost": 0, "detail": (image_text or "")[:120]})
        events.append("VISION: image attached, OCR text added as evidence")
        if tier == "easy":
            tier = "medium"
            events.append("ESCALATE easy -> medium: question about an image needs evidence")
    else:
        events.append("VISION: no image attached, OCR skipped")

    # ---------- TOOL: calculator ----------
    c = calculator(query)
    if c is not None and image_text is None:
        trace.append({"step": "calculator", "model": "python", "latency": 0,
                      "tokens": 0, "cost": 0, "detail": c})
        events.append("TOOL: calculator used (exact answer, zero model cost)")
        return finish(c, 1.0, "answered")

    # ---------- EASY PATH ----------
    if tier == "easy":
        raw = []
        for i in range(3):
            a, r = ask("small", query, [], tag=f"s{i}", temperature=0 if i == 0 else 0.8)
            raw.append(a)
            log(trace, f"small #{i+1}", "small", r, a)
        top, n = Counter(norm(a) for a in raw).most_common(1)[0]
        if n == 3:
            events.append("STOP EARLY: all 3 small-model samples agree")
            return finish(raw[0], 1.0, "answered")
        events.append(f"ESCALATE easy -> medium: only {n}/3 samples agree")
        tier = "medium"

    # ---------- MEDIUM PATH ----------
    if tier == "medium":
        ctx, sims = retrieve_scored(query)
        use_kb = sims[0] >= KB_SIM
        ctx = ctx if use_kb else []
        if extra:
            ctx, use_kb = extra + ctx, True
        trace.append({"step": "retrieve", "model": "", "latency": 0, "tokens": 0, "cost": 0,
                      "detail": f"top similarity {sims[0]:.2f} -> " +
                                ("using evidence" if use_kb else "not a KB question, skipped")})
        a1, r1 = ask("medium", query, ctx)
        log(trace, "medium", "medium", r1, a1)
        if use_kb:
            grounded = bool(norm(a1)) and norm(a1) in norm(" ".join(ctx))
            strong = sims[0] >= STRONG_SIM or bool(extra)
            if grounded and strong:
                events.append(f"STOP: answer found in retrieved text (similarity {sims[0]:.2f})")
                return finish(a1, 0.9, "answered")
            events.append("ESCALATE medium -> high: answer not grounded in retrieved text")
        else:
            a2, r2 = ask("medium", query, [], tag="m2", temperature=0.7)
            log(trace, "medium #2", "medium", r2, a2)
            if norm(a1) == norm(a2):
                events.append("STOP: two medium samples agree (general question)")
                return finish(a1, 0.85, "answered")
            events.append("ESCALATE medium -> high: medium samples disagree")
        tier = "high"

    # ---------- HIGH PATH ----------
    for attempt, k in enumerate([4, 8]):
        ctx, sims = retrieve_scored(query, k=k)
        ctx = ctx if sims[0] >= KB_SIM else []
        ctx = extra + ctx
        trace.append({"step": "retrieve", "model": "", "latency": 0, "tokens": 0, "cost": 0,
                      "detail": f"k={k}, top similarity {sims[0]:.2f}"})
        a, r = ask("large", query, ctx, tag=f"h{attempt}")
        log(trace, "large", "large", r, a)
        if verify(query, ctx, a, trace, tag=f"v{attempt}"):
            events.append("VERIFIED by second check")
            return finish(a, 0.95, "answered")
        events.append(f"verifier REJECTED answer (attempt {attempt+1})")
    events.append("ABSTAIN: could not verify, refer to a human")
    return finish("ABSTAIN: unable to verify. Please check with a person or a trusted source.",
                  0.0, "abstained")