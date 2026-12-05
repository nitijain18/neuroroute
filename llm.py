import os, time, json, hashlib, pathlib
from dotenv import load_dotenv
from groq import Groq
import ollama

load_dotenv()
CACHE = pathlib.Path(__file__).resolve().parent / "cache"
CACHE.mkdir(exist_ok=True)
groq_client = Groq(api_key=os.getenv("GROQ_API_KEY"))

# Model names change, so you can override them in .env if needed
MODELS = {
    "small":  ("ollama", os.getenv("SMALL_MODEL",  "qwen2.5:0.5b")),
    "medium": ("groq",   os.getenv("MEDIUM_MODEL", "openai/gpt-oss-20b")),
    "large":  ("groq",   os.getenv("LARGE_MODEL",  "openai/gpt-oss-120b")),
}
FALLBACK = ("ollama", os.getenv("FALLBACK_MODEL", "qwen2.5:0.5b"))


def _run(provider, model, msgs, temperature):
    t = time.time()
    if provider == "groq":
        r = groq_client.chat.completions.create(
            model=model, messages=msgs, temperature=temperature)
        text, tokens = r.choices[0].message.content, r.usage.total_tokens
    else:
        r = ollama.chat(model=model, messages=msgs,
                        options={"temperature": temperature})
        text = r["message"]["content"]
        tokens = (r.get("prompt_eval_count") or 0) + (r.get("eval_count") or 0)
    return {"text": text or "", "tokens": tokens,
            "latency": round(time.time() - t, 3), "model": model}


def call(tier, prompt, system=None, temperature=0, tag=""):
    provider, model = MODELS[tier]
    key = hashlib.md5(f"{model}|{system}|{prompt}|{temperature}|{tag}".encode()).hexdigest()
    f = CACHE / f"{key}.json"

    if f.exists():  # cached: keeps the ORIGINAL latency from the first call
        d = json.loads(f.read_text())
        d["cached"] = True
        return d

    msgs = ([{"role": "system", "content": system}] if system else []) \
           + [{"role": "user", "content": prompt}]

    for attempt in range(4):  # retry with backoff (handles rate limits)
        try:
            d = _run(provider, model, msgs, temperature)
            break
        except Exception as e:
            msg = str(e)
            if os.getenv("NO_FALLBACK") and "tokens per day" in msg:
                raise RuntimeError("DAILY_LIMIT reached. Rerun this command later.")
            print(f"[retry {attempt + 1}] {tier}: {msg[:150]}")
            time.sleep(2 ** attempt)
    else:  # all retries failed (this 'else' belongs to the 'for' loop)
        if os.getenv("NO_FALLBACK"):
            raise RuntimeError(f"{tier} call failed after retries")
        d = _run(*FALLBACK, msgs, temperature)
        d["fallback"] = True

    if not d.get("fallback"):  # never cache fallback answers
        f.write_text(json.dumps(d))
    d["cached"] = False
    return d