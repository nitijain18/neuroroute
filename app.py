import html, json, time
import pandas as pd
import streamlit as st
import streamlit.components.v1 as components
from PIL import Image, ImageDraw
from router import route, BASE
from adaptive import run_adaptive
from executor import execute, BASELINES
from vision import read_image
from audio import transcribe


def make_icon():
    S, k = 64, 64 / 48
    im = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([0, 0, S - 1, S - 1], radius=14, fill="#17263A")

    def bez(p0, p1, p2, p3, n=24):
        pts = []
        for i in range(n + 1):
            t = i / n
            pts.append(tuple(k * ((1 - t) ** 3 * a + 3 * (1 - t) ** 2 * t * b + 3 * (1 - t) * t * t * c + t ** 3 * e)
                             for a, b, c, e in zip(p0, p1, p2, p3)))
        return pts
    d.line(bez((12, 24), (22, 24), (22, 10), (36, 10)), fill="#4B6A94", width=3)
    d.line(bez((12, 24), (22, 24), (22, 38), (36, 38)), fill="#4B6A94", width=3)
    d.line([(12 * k, 24 * k), (36 * k, 24 * k)], fill="#5B9BFF", width=6)

    def dot(x, y, r, c):
        d.ellipse([(x - r) * k, (y - r) * k, (x + r) * k, (y + r) * k], fill=c)
    dot(9, 24, 4, "#FFFFFF"); dot(40, 10, 3, "#4B6A94"); dot(40, 38, 3, "#4B6A94"); dot(40, 24, 4, "#5B9BFF")
    return im


try:
    st.set_page_config(page_title="NeuroRoute", page_icon=make_icon(), layout="centered")
except Exception:
    st.set_page_config(page_title="NeuroRoute", page_icon="🧭", layout="centered")

LIGHT = dict(paper="#EEF1F4", panel="#FFFFFF", ink="#17263A", muted="#5E6B7A", line="#D5DBE2",
             route="#1F5FBF", good="#2C7A57", esc="#B86E00", bad="#B23A2B", bar="#B9C3CF", dots="#CBD3DC")
DARK = dict(paper="#0E1621", panel="#152131", ink="#E6ECF3", muted="#93A1B3", line="#26364A",
            route="#5B9BFF", good="#4CC38A", esc="#F0A33A", bad="#FF7A6B", bar="#3A4C63", dots="#1E2D40")

if "dark" not in st.session_state:
    st.session_state.dark = st.query_params.get("theme", "light") == "dark"
_, tcol = st.columns([5, 1])
tcol.toggle("Dark mode", key="dark")
P = DARK if st.session_state.dark else LIGHT

ROOT = ":root{" + ";".join(f"--{k}:{v}" for k, v in P.items()) + "}"
CSS = """
@import url('https://fonts.googleapis.com/css2?family=Bricolage+Grotesque:opsz,wght@12..96,500;12..96,700&family=Source+Sans+3:wght@400;600&display=swap');
html,body,.stApp{background:var(--paper)!important;font-family:'Source Sans 3',sans-serif}
.stApp,.stApp p,.stApp label,.stApp li,.stApp h1,.stApp h2,.stApp h3,[data-testid="stMarkdownContainer"] p,
[data-testid="stWidgetLabel"] p,[data-testid="stRadio"] label p,[data-testid="stCheckbox"] label p,
[data-testid="stToggle"] label p,[data-testid="stExpander"] summary p,[data-testid="stFileUploaderDropzone"] *{color:var(--ink)!important}
[data-testid="stCaptionContainer"],[data-testid="stCaptionContainer"] *{color:var(--muted)!important}
#MainMenu,footer,header[data-testid="stHeader"]{visibility:hidden;height:0}
.block-container{max-width:980px;padding-top:1.2rem;padding-bottom:4rem}
.hero{border:1px solid var(--line);border-radius:12px;padding:30px 30px 26px;margin:2px 0 24px;
background-color:var(--panel);background-image:radial-gradient(var(--dots) 1.2px,transparent 1.2px);background-size:20px 20px}
.brandrow{display:flex;align-items:center;gap:16px}
.brand{font-family:'Bricolage Grotesque',sans-serif;font-weight:700;font-size:42px;line-height:1;letter-spacing:-0.02em;color:var(--ink)}
.tag{font-size:19px;margin:16px 0 0;max-width:640px;color:var(--ink)!important}
.proof{font-size:16px;margin:10px 0 0;max-width:680px;color:var(--muted)!important}
.stTextInput input{background:var(--panel)!important;color:var(--ink)!important;border:1px solid var(--line)!important;border-radius:6px;font-size:18px;padding:12px 14px}
[data-baseweb="input"],[data-baseweb="base-input"]{background:var(--panel)!important;border-radius:6px}
.stTextInput input::placeholder{color:var(--muted)!important}
.stTextInput input:focus{border-color:var(--route)!important}
[data-testid="stVerticalBlockBorderWrapper"]{background:var(--panel);border:1px solid var(--line)!important;border-radius:12px}
[data-testid="stBaseButton-primary"]{background:var(--route)!important;border:0;border-radius:6px;font-weight:600;font-size:17px;padding:.55rem 1.8rem}
[data-testid="stBaseButton-primary"] p{color:#fff!important}
[data-testid="stBaseButton-secondary"]{background:transparent!important;border:1px solid var(--line)!important;border-radius:6px;font-size:14px;padding:.25rem .6rem;min-height:0}
[data-testid="stBaseButton-secondary"]:hover{border-color:var(--route)!important}
[data-testid="stFileUploaderDropzone"],[data-testid="stAudioInput"]{background:var(--paper)!important;border:1px dashed var(--line)!important;border-radius:8px}
[data-testid="stExpander"]{background:var(--panel);border:1px solid var(--line)!important;border-radius:8px}
[data-testid="stExpander"] summary{color:var(--ink)}
.stTabs [data-baseweb="tab-list"]{gap:28px;border-bottom:1px solid var(--line)}
.stTabs [data-baseweb="tab"]{font-family:'Bricolage Grotesque',sans-serif;font-size:18px;padding:8px 0;color:var(--muted)!important}
.stTabs [aria-selected="true"]{color:var(--ink)!important}
h1,h2,h3,.disp{font-family:'Bricolage Grotesque',sans-serif}
.hint{color:var(--muted)!important;font-size:15px;margin:0 0 6px}
.answer{background:var(--panel);border:1px solid var(--line);border-left:6px solid var(--good);border-radius:4px 10px 10px 4px;padding:18px 24px;margin:26px 0 8px}
.answer.refuse{border-left-color:var(--bad)}
.answer .big{font-family:'Bricolage Grotesque',sans-serif;font-weight:700;font-size:40px;line-height:1.1;color:var(--ink)}
.answer .why{font-size:17px;margin-top:6px;color:var(--good);font-weight:600}
.answer.refuse .why{color:var(--bad)}
.sec{font-family:'Bricolage Grotesque',sans-serif;font-weight:700;font-size:20px;margin:30px 0 8px;color:var(--ink)}
.lane{display:flex;align-items:flex-start;overflow-x:auto;padding:6px 0 4px}
.st{flex:1 0 96px;text-align:center;position:relative}
.st .dot{width:16px;height:16px;border-radius:50%;margin:0 auto 9px;background:var(--paper);border:2px solid var(--line);position:relative;z-index:2}
.st:not(:last-child)::after{content:"";position:absolute;top:7px;left:50%;width:100%;height:2px;background:var(--line);z-index:1}
.st.link::after{background:var(--route)}
.st.on .dot{background:var(--route);border-color:var(--route)}
.st.ok .dot{background:var(--good);border-color:var(--good)}
.st.bad .dot{background:var(--bad);border-color:var(--bad)}
.st .nm{font-weight:600;font-size:15px;color:var(--ink)}
.st .tm{font-size:13px;color:var(--muted)}
.st.off .nm{color:var(--muted);font-weight:400;opacity:.65}
.st.off .tm{opacity:.65}
.note{font-size:16px;margin:12px 0 0}
.note.esc{color:var(--esc)!important;font-weight:600}
.facts{display:flex;flex-wrap:wrap;border-top:1px solid var(--line);border-bottom:1px solid var(--line);margin-top:26px}
.facts div{flex:1 0 120px;padding:14px 18px;border-left:1px solid var(--line)}
.facts div:first-child{border-left:0;padding-left:0}
.facts b{display:block;font-family:'Bricolage Grotesque',sans-serif;font-size:24px;font-weight:700;color:var(--ink)}
.facts span{font-size:14px;color:var(--muted)}
ol.log{list-style:none;margin:6px 0 0;padding:0;counter-reset:s}
ol.log li{counter-increment:s;position:relative;padding:7px 0 7px 38px;font-size:17px;border-bottom:1px solid var(--line);color:var(--ink)!important}
ol.log li::before{content:counter(s);position:absolute;left:0;top:7px;width:24px;height:24px;border-radius:50%;background:var(--panel);border:1px solid var(--line);font-size:13px;text-align:center;line-height:22px;color:var(--muted)}
ol.log li.good{color:var(--good)!important;font-weight:600}
ol.log li.esc{color:var(--esc)!important;font-weight:600}
ol.log li.bad{color:var(--bad)!important;font-weight:600}
.cmp{font-size:17px;margin-top:6px}
.bars{margin-top:4px}
.brow{display:flex;align-items:center;gap:12px;padding:5px 0}
.bl{flex:0 0 150px;font-size:15px;color:var(--muted)}
.brow.me .bl{color:var(--ink);font-weight:600}
.bt{flex:1;height:14px;background:var(--panel);border:1px solid var(--line);border-radius:7px;overflow:hidden}
.bf{height:100%;background:var(--bar);border-radius:7px}
.brow.me .bf{background:var(--route)}
.bv{flex:0 0 62px;text-align:right;font-size:15px;font-weight:600;color:var(--ink)}
table.t{width:100%;border-collapse:collapse;font-size:15px;margin-top:6px}
table.t th,table.t td{padding:8px 10px;border-bottom:1px solid var(--line);text-align:left;color:var(--ink)}
table.t th{color:var(--muted);font-weight:600}
table.t td.n{text-align:right}
"""
st.markdown(f"<style>{ROOT}{CSS}</style>", unsafe_allow_html=True)

LOGO = ('<svg width="52" height="52" viewBox="0 0 48 48" fill="none" xmlns="http://www.w3.org/2000/svg" aria-label="NeuroRoute logo">'
        '<rect width="48" height="48" rx="11" fill="#17263A"/>'
        '<path d="M12 24C22 24 22 10 36 10" stroke="#4B6A94" stroke-width="2.5" stroke-linecap="round"/>'
        '<path d="M12 24C22 24 22 38 36 38" stroke="#4B6A94" stroke-width="2.5" stroke-linecap="round"/>'
        '<path d="M12 24H36" stroke="#5B9BFF" stroke-width="4" stroke-linecap="round"/>'
        '<circle cx="9" cy="24" r="4" fill="#fff"/><circle cx="40" cy="10" r="3" fill="#4B6A94"/>'
        '<circle cx="40" cy="38" r="3" fill="#4B6A94"/><circle cx="40" cy="24" r="4" fill="#5B9BFF"/></svg>')

NAMES = {"always_small": "Always small model", "always_large": "Always large model",
         "always_full": "Always full pipeline", "adaptive": "NeuroRoute"}
RES = BASE / "data" / "results_table.csv"
proof = ""
if RES.exists():
    _df = pd.read_csv(RES, index_col=0)
    if {"adaptive", "always_full"} <= set(_df.index):
        a, b = _df.loc["adaptive"], _df.loc["always_full"]
        proof = (f"Tested on {int(a.n)} questions: {100 * (1 - a.avg_cost_units / b.avg_cost_units):.0f}% less compute "
                 f"and {100 * (1 - a.avg_latency_s / b.avg_latency_s):.0f}% faster than a fixed pipeline, "
                 f"with {int(a.high_risk_confident_wrong)} confident mistakes on high-risk questions.")
st.markdown(f'<div class="hero"><div class="brandrow">{LOGO}<span class="brand">NeuroRoute</span></div>'
            f'<p class="tag">Every question gets its own route: the cheapest one that can still be trusted.</p>'
            f'<p class="proof">{html.escape(proof)}</p></div>', unsafe_allow_html=True)

EXAMPLES = {
    "47 times 23": "What is 47 times 23? Answer with just the number.",
    "Spider legs": "How many legs does a spider have? Answer with just the number.",
    "Bus journey time": "How long is the Route 42 bus journey? Answer with just the number.",
    "Zentrol and Alprazine": "Can I take Zentrol with Alprazine? Answer yes or no.",
    "Zentrol and ibuprofen": "Can I take Zentrol with ibuprofen? Answer yes or no.",
}
LANES = [("router", "Router"), ("ocr", "Image text"), ("calculator", "Calculator"),
         ("small", "Small model"), ("retrieve", "Retrieval"), ("medium", "Medium model"),
         ("large", "Large model"), ("verify", "Verifier")]

if "q" not in st.session_state:
    st.session_state.q = ""


def set_query(q):
    st.session_state.q = q


def lane_of(step):
    for k, _ in LANES:
        if step.lower().startswith(k):
            return k
    return None


def route_html(plan, out):
    t = {"router": 0.0}
    for s in out["trace"]:
        k = lane_of(s["step"])
        if k:
            t[k] = t.get(k, 0) + (s.get("latency") or 0)
    last = max(i for i, (k, _) in enumerate(LANES) if k in t)
    abst = out["status"] == "abstained"
    cells = []
    for i, (k, label) in enumerate(LANES):
        on = k in t
        cls = "on" if on else "off"
        if on and i < last:
            cls += " link"
        if k == "verify" and on:
            cls += " bad" if abst else " ok"
        if k == "router":
            tm = plan["tier"] + " tier"
        elif on:
            tm = f"{t[k]:.2f} s" if t[k] > 0 else "used"
        else:
            tm = "skipped"
        cells.append(f'<div class="st {cls}"><div class="dot"></div>'
                     f'<div class="nm">{label}</div><div class="tm">{tm}</div></div>')
    return '<div class="lane">' + "".join(cells) + "</div>"


def log_html(events):
    rows = []
    for e in events:
        u = e.upper()
        if u.startswith("ESCALATE"):
            c = "esc"
        elif u.startswith(("VERIFIED", "STOP")):
            c = "good"
        elif "REJECTED" in u or u.startswith("ABSTAIN"):
            c = "bad"
        else:
            c = ""
        rows.append(f'<li class="{c}">{html.escape(e)}</li>')
    return '<ol class="log">' + "".join(rows) + "</ol>"


def bars(title, df, col, fmt):
    mx = float(df[col].max()) or 1.0
    rows = []
    for k in df.index:
        v = float(df.loc[k, col])
        rows.append(f'<div class="brow{" me" if k == "adaptive" else ""}"><div class="bl">{NAMES.get(k, k)}</div>'
                    f'<div class="bt"><div class="bf" style="width:{max(2.0, 100 * v / mx):.1f}%"></div></div>'
                    f'<div class="bv">{fmt.format(v)}</div></div>')
    return f'<div class="sec">{title}</div><div class="bars">' + "".join(rows) + "</div>"


def table_html(head, rows, num_from=1):
    h = "".join(f"<th>{html.escape(str(c))}</th>" for c in head)
    body = ""
    for r in rows:
        body += "<tr>" + "".join(
            f'<td class="{"n" if i >= num_from else ""}">{html.escape(str(c))}</td>' for i, c in enumerate(r)) + "</tr>"
    return f'<table class="t"><thead><tr>{h}</tr></thead><tbody>{body}</tbody></table>'


def speak_button(text):
    ink, bg, ln = P["ink"], P["panel"], P["line"]
    components.html(
        f"<button id='b' style='padding:6px 14px;font-size:15px;cursor:pointer;border:1px solid {ln};"
        f"border-radius:6px;background:{bg};color:{ink}'>Read the answer aloud</button>"
        "<script>const t=" + json.dumps(text) + ";"
        "function go(){window.speechSynthesis.cancel();"
        "window.speechSynthesis.speak(new SpeechSynthesisUtterance(t));}"
        "document.getElementById('b').onclick=go;try{go();}catch(e){}</script>", height=46)


tab_ask, tab_ev = st.tabs(["Ask", "Evidence"])

with tab_ask:
    with st.container(border=True):
        st.markdown('<p class="hint">Start with an example, or type your own question.</p>', unsafe_allow_html=True)
        cols = st.columns(len(EXAMPLES))
        for c, (label, q) in zip(cols, EXAMPLES.items()):
            c.button(label, on_click=set_query, args=(q,), width="stretch")
        mode = st.radio("How do you want to ask?", ["Type", "Speak"], horizontal=True)
        audio = None
        if mode == "Speak":
            audio = st.audio_input("Record your question")
        else:
            st.text_input("Your question", key="q", placeholder="For example: Can I take Zentrol with Alprazine?")
        img = st.file_uploader("Attach a photo, such as a medicine label (optional)", type=["png", "jpg", "jpeg"])
        compare = st.checkbox("Also run the fixed full pipeline on the same question, to compare")
        go = st.button("Ask", type="primary")

    if go:
        query, stt_s = st.session_state.q.strip(), None
        if mode == "Speak":
            if audio is None:
                st.warning("Record a question first, then press Ask.")
                st.stop()
            try:
                t0 = time.time()
                query = transcribe(audio)
                stt_s = round(time.time() - t0, 2)
            except Exception as e:
                st.error("Speech-to-text failed: " + str(e))
                st.stop()
        if not query:
            st.warning("Type or record a question first.")
            st.stop()
        image_text = None
        if img is not None:
            try:
                image_text = read_image(img)
            except Exception as e:
                st.error("Could not read the image. Check that Tesseract is installed. " + str(e))
        with st.spinner("Choosing a route..."):
            plan = route(query)
            out = run_adaptive(query, tier=plan["tier"], image_text=image_text)
            fx = execute(query, BASELINES["always_full"]) if compare else None
        out["events"].insert(0, f"Heard by Whisper in {stt_s} s" if stt_s is not None
                             else "No voice input, speech-to-text skipped")
        st.session_state.res = dict(plan=plan, out=out, fx=fx, image_text=image_text)

    res = st.session_state.get("res")
    if res:
        plan, out, fx = res["plan"], res["out"], res["fx"]
        abst = out["status"] == "abstained"
        joined = " ".join(out["events"]).lower()
        if abst:
            big, why = "I can't verify this one.", "Please check with a person or a trusted source."
        else:
            big = html.escape(out["answer"])
            why = ("Checked by a second model" if "verified" in joined else
                   "Computed exactly, no model used" if "calculator" in joined else
                   "Stopped early because the answer held up")
        st.markdown(f'<div class="answer {"refuse" if abst else ""}"><div class="big">{big}</div>'
                    f'<div class="why">{html.escape(why)}</div></div>', unsafe_allow_html=True)
        speak_button("I could not verify an answer. Please check with a person or a trusted source."
                     if abst else out["answer"])
        if res["image_text"] is not None:
            st.caption("Text read from your photo: " + (res["image_text"] or "nothing found"))

        st.markdown('<div class="sec">The route it took</div>', unsafe_allow_html=True)
        st.markdown(route_html(plan, out), unsafe_allow_html=True)
        if out["start_tier"] != out["final_tier"]:
            st.markdown(f'<p class="note esc">Started on the {out["start_tier"]} route and escalated to '
                        f'{out["final_tier"]} because it was not sure enough.</p>', unsafe_allow_html=True)
        else:
            st.markdown(f'<p class="note">Handled on the {out["final_tier"]} route with no escalation.</p>',
                        unsafe_allow_html=True)
        st.markdown(f'<div class="facts"><div><b>{out["latency"]} s</b><span>Time</span></div>'
                    f'<div><b>{out["tokens"]}</b><span>Tokens</span></div>'
                    f'<div><b>{out["cost"]}</b><span>Compute units</span></div>'
                    f'<div><b>{out["confidence"]}</b><span>Confidence</span></div></div>', unsafe_allow_html=True)
        if fx:
            def pct(x, y):
                return "n/a" if not y else f"{100 * (y - x) / y:.0f}% less"
            st.markdown(f'<p class="cmp">The fixed full pipeline needed {fx["latency"]} s and {fx["tokens"]} tokens '
                        f'for the same question. NeuroRoute used {pct(out["latency"], fx["latency"])} time and '
                        f'{pct(out["tokens"], fx["tokens"])} tokens.</p>', unsafe_allow_html=True)

        st.markdown('<div class="sec">What it decided, step by step</div>', unsafe_allow_html=True)
        st.markdown(log_html(out["events"]), unsafe_allow_html=True)
        with st.expander("Model calls"):
            rows = [[s["step"], s.get("model", ""), s["latency"], s["tokens"], s["cost"], str(s["detail"])[:80]]
                    for s in out["trace"]]
            st.markdown(table_html(["Step", "Model", "Seconds", "Tokens", "Units", "Detail"], rows, num_from=2),
                        unsafe_allow_html=True)
        with st.expander("How the router scored the question"):
            rows = "".join(f'<div class="brow"><div class="bl">{k}</div><div class="bt"><div class="bf" '
                           f'style="width:{max(2.0, 100 * v):.0f}%;background:var(--route)"></div></div>'
                           f'<div class="bv">{v:.2f}</div></div>' for k, v in plan["probs"].items())
            st.markdown('<div class="bars">' + rows + "</div>", unsafe_allow_html=True)

with tab_ev:
    if not RES.exists():
        st.info("Run `python report.py` first. It creates the results table this tab reads.")
    else:
        df = pd.read_csv(RES, index_col=0)
        st.markdown('<div class="sec">Adaptive routing against fixed pipelines</div>', unsafe_allow_html=True)
        if proof:
            st.markdown(f'<p class="cmp">{html.escape(proof)}</p>', unsafe_allow_html=True)
        c1, c2 = st.columns(2)
        c1.markdown(bars("Accuracy (%)", df, "accuracy_%", "{:.1f}"), unsafe_allow_html=True)
        c2.markdown(bars("Average compute units", df, "avg_cost_units", "{:.1f}"), unsafe_allow_html=True)
        c3, c4 = st.columns(2)
        c3.markdown(bars("Average time (s)", df, "avg_latency_s", "{:.2f}"), unsafe_allow_html=True)
        c4.markdown(bars("High-risk answers confidently wrong", df, "high_risk_confident_wrong", "{:.0f}"),
                    unsafe_allow_html=True)
        st.markdown('<div class="sec">Full table</div>', unsafe_allow_html=True)
        head = ["Measure"] + [NAMES.get(k, k) for k in df.index]
        rows = [[m.replace("_", " ")] + [f"{df.loc[k, m]:g}" for k in df.index] for m in df.columns]
        st.markdown(table_html(head, rows), unsafe_allow_html=True)
        st.caption("Compute units are tokens times model size in billions, a relative measure rather than money. "
                   "Five duplicate or ambiguous questions were left out. The router was cross-validated, "
                   "so no question was routed by a model that trained on it.")