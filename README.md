<p align="center"><img src="assets/logo.svg" width="84" alt="NeuroRoute logo"></p>

# NeuroRoute

An inference system that designs its own pipeline for every query: the cheapest route that can still be trusted.
Built for the SpectoV National Hackathon, challenge SNH-AI-02 (Self-Optimizing AI Inference Architecture).

## What it does

A fixed pipeline sends every question through the same model. NeuroRoute decides, per question:

- which model runs (small local model, medium or large model) or whether a calculator tool is enough
- whether to retrieve from a knowledge base
- whether an attached photo needs OCR, and whether a spoken question needs speech-to-text
- whether a second model must verify the answer
- when to stop early, escalate to a bigger route, or refuse to guess

```
Input (text, voice, image)
  -> complexity and risk estimator
  -> pipeline graph
  -> execution (calculator / small / retrieval + medium / retrieval + large + verifier)
  -> confidence check
  -> stop early, escalate, or abstain
```

| Route | Used for | Pipeline |
|---|---|---|
| Easy | arithmetic, general facts | calculator, or small model with an agreement check |
| Medium | questions about the knowledge base | retrieval, medium model, grounding check |
| High risk | safety questions such as medicines | retrieval, large model, verifier; abstains if it cannot verify |

## Results

Measured on 145 questions (5 duplicate or ambiguous ones excluded). The router was cross-validated, so no question was routed by a model that trained on it.

| | Always small | Always large | Fixed full pipeline | NeuroRoute |
|---|---|---|---|---|
| Accuracy | 33.1% | 65.5% | 93.1% | 97.2% |
| High-risk questions confidently wrong | 40 | 7 | 0 | 0 |
| Average time | 0.52 s | 2.25 s | 5.21 s | 2.37 s |
| Average compute units | 0 | 29.6 | 79.6 | 34.9 |

- Router accuracy: 99.3% cross-validated on the test set, 95.2% on 21 hand-written, messier questions (0 high-risk questions sent to a cheaper route).
- Compute units are tokens times model size in billions, a relative measure rather than money.

### Limitations

- NeuroRoute's accuracy lead over the fixed pipeline comes from easy questions; on knowledge-base questions the two tie.
- NeuroRoute uses a calculator tool that the baselines do not have.
- The small local model can be confidently wrong, and agreement between its samples did not always catch it.
- The test set and knowledge base are self-made and fictional, and the stress set is small (21 questions).

## Run it

1. Install Python 3.10 or newer, [Ollama](https://ollama.com) and [Tesseract OCR](https://github.com/UB-Mannheim/tesseract/wiki) (optional, for photos).
2. Install packages and the small model:
   ```bash
   pip install -r requirements.txt
   ollama pull qwen2.5:0.5b
   ```
3. Copy `.env.example` to `.env` and add a free [Groq](https://console.groq.com) API key. Model names change, so check the Groq model list and update `MEDIUM_MODEL` and `LARGE_MODEL` if needed.
4. Train the router, then start the app:
   ```bash
   python router.py
   streamlit run app.py
   ```

To reproduce the numbers: `python evaluate.py <system>` for each of `always_small`, `always_large`, `always_full` and `adaptive`, then `python report.py`. The free Groq tier has daily token limits, so run them in batches.

## Project layout

| File | Role |
|---|---|
| `router.py` | embeddings and logistic regression router, with safety overrides |
| `adaptive.py` | execution, confidence checks, escalation, abstain |
| `executor.py`, `llm.py`, `kb.py` | model calls with caching, retrieval, grading |
| `vision.py`, `audio.py` | OCR and speech-to-text |
| `evaluate.py`, `report.py`, `stress_test.py` | evaluation and results table |
| `app.py` | Streamlit interface |
| `data/` | knowledge base, test set, saved results |

## Team
Niti Jain

